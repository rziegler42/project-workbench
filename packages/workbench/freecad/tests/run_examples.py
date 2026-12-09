"""Run the `freecad` module's examples headless and say which pass.

    python3 -B packages/workbench/freecad/tests/run_examples.py [--unmarked] [--timeout S] [--skills-dir DIR] [skill ...]

Every python block in a skill's SKILL.md and reference.md starts with a marker line: `# run: headless` (this runner runs
it, and it must assert on its result), `# run: live` (run through the MCP server, its result recorded in the plan) or
`# run: fragment` (not run). With `--unmarked`, a block with no marker is also run headless, which is how the first
baseline of unmarked skills is taken. With no skill named, every skill is run. `--skills-dir` reads the skills from
another folder, so an edited copy can be checked before it is copied into the module. The skills are copied into a temporary
folder first (links kept as links, `__pycache__` left out) and every block runs against the copy, which is removed when the
runner ends: what a block, or a FreeCAD process it starts, writes next to a skill (the bytecode of an imported script, for one)
lands in the copy and not in the module's tree, as long as no link in the skills points out of their folder (a link is copied
as a link).

A block's `<skill folder>` is replaced with the skill's folder, as an agent does. Each block runs in a fresh temporary
directory as `freecadcmd -c "exec(open(path).read())"`: run that way, an exception
prints a traceback and the process exits 1, where `freecadcmd path` prints one line and exits 0. Python's `tempfile`
in the block uses that directory too, so what a block puts in its own temporary folders is removed with it; FreeCAD's
own user configuration in the home folder is still written. The block runs with the user's rights and environment: run only
blocks you have read, at the owner's word. A block passes only when the process exits 0; a block still running at the
timeout is killed with its whole process group.

Exit status: 0 when every block run passed; 1 when one failed, or when a block has no marker and `--unmarked` was not
given; 2 when nothing ran because `freecadcmd` is not on the path. The runner is not a unit test: it starts FreeCAD once
per block, so it is run on its own and is never collected by `tests/run_all.py`.
"""

import argparse
import ast
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(MODULE, "harness", "neutral", "skills")
MARKERS = ("headless", "live", "fragment")
BLOCK = re.compile(r"^```python\n(.*?)^```[ \t]*$", re.DOTALL | re.MULTILINE)
# Any fence that opens a python block, however it is spelled or indented, so a block the parser cannot read is caught.
ANY_PYTHON_FENCE = re.compile(r"^[ \t]*(?:```|~~~)[ \t]*(?:python|py)\b", re.IGNORECASE | re.MULTILINE)
MARKER = re.compile(r"# run: (\w+)\n")
# Line-buffer the output so what a block printed before an error or a crash is kept.
UNBUFFER = ("[getattr(s, 'reconfigure', lambda **k: None)(line_buffering=True) "
            "for s in (__import__('sys').stdout, __import__('sys').stderr)]; ")
PROVENANCE = ("import sys, FreeCAD, Part; "
              "print('version', '.'.join(FreeCAD.Version()[:3]), 'build', FreeCAD.Version()[3]); "
              "print('Python', sys.version.split()[0]); print('OpenCASCADE', Part.OCC_VERSION)")
NOISE = ("Adding snap-specific PYTHONPATH", "(C) 2001-", "FreeCAD is free and open-source", "FreeCAD 2", "FreeCAD 1.")


def blocks(text):
    """Each python block of `text` as (marker or None, code), in order."""
    found = []
    for match in BLOCK.finditer(text):
        code = match.group(1)
        marker = MARKER.match(code)
        found.append((marker.group(1) if marker and marker.group(1) in MARKERS else None, code))
    return found


def asserts_at_top_level(code):
    """True when the block holds an `assert` that runs: not in a function or class body, nor in a string."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    pending = list(tree.body)
    while pending:
        node = pending.pop()
        if isinstance(node, ast.Assert):
            return True
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        pending.extend(ast.iter_child_nodes(node))
    return False


def problems(text):
    """What breaks the marking rules in `text`, one message per block, numbered from 1."""
    found = []
    parsed = blocks(text)
    for number, (marker, code) in enumerate(parsed, 1):
        if marker is None:
            found.append("block %d has no run marker" % number)
        elif marker == "headless" and not asserts_at_top_level(code):
            found.append("block %d runs headless but asserts nothing" % number)
    fences = len(ANY_PYTHON_FENCE.findall(text))
    if fences != len(parsed):
        found.append("%d python fences but %d blocks read" % (fences, len(parsed)))
    return found


def clean(output):
    return "\n".join(line for line in output.splitlines() if line.strip() and not line.startswith(NOISE))


def first_error(output):
    lines = clean(output).splitlines()
    for line in reversed(lines):
        if "Error" in line or "Exception" in line or "terminated" in line:
            return line.strip()
    return lines[-1].strip() if lines else "no output"


def run(argv, cwd, timeout, env=None):
    """Run argv in its own process group; on timeout kill the group. Return (returncode or None, output)."""
    proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
    try:
        output, _ = proc.communicate(timeout=timeout)
        return proc.returncode, output or ""
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        output, _ = proc.communicate()
        return None, output or ""


def with_folder(code, folder):
    """Put the skill's folder where a block writes `<skill folder>`, the text an agent replaces in the same way."""
    if any(c in folder for c in "\"'\\\n"):
        raise ValueError("a skill folder with a quote, a backslash or a line break: %r" % folder)
    return code.replace("<skill folder>", folder)


def run_block(command, code, timeout):
    """Run one block; return (passed, first error line or '')."""
    with tempfile.TemporaryDirectory(prefix="fc-example-") as work:
        path = os.path.join(work, "example.py")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(code)
        # Python's temporary folders go under `work`; TMPDIR is left alone because an AppImage mounts itself there.
        confine = "__import__('tempfile').tempdir = %r; " % work
        returncode, output = run([command, "-c", UNBUFFER + confine + "exec(open(%r, encoding='utf-8').read())" % path],
                                 work, timeout)
        if returncode is None:
            return False, "timed out after %g s" % timeout
        if returncode == 0:
            return True, ""
        return False, "exit %d: %s" % (returncode, first_error(output))


def provenance(command):
    with tempfile.TemporaryDirectory(prefix="fc-example-") as work:
        returncode, output = run([command, "-c", PROVENANCE], work, 120)
    lines = clean(output).splitlines() if returncode == 0 else ["FreeCAD version unknown (the version query failed)"]
    head_code, head = run(["git", "-C", MODULE, "rev-parse", "HEAD"], MODULE, 30)
    dirty_code, dirty = run(["git", "-C", MODULE, "status", "--porcelain", "--", "."], MODULE, 30)
    if head_code != 0:
        lines.append("commit unknown (not in a git checkout)")
    else:
        lines.append("commit %s%s" % (head.strip(), " (module has uncommitted changes)"
                                      if dirty_code != 0 or dirty.strip() else ""))
    return lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("skills", nargs="*", help="skill names; all when none")
    parser.add_argument("--unmarked", action="store_true", help="also run blocks with no marker, headless")
    parser.add_argument("--timeout", type=float, default=300, help="seconds per block (default 300)")
    parser.add_argument("--skills-dir", default=SKILLS,
                        help="the folder that holds the skills (default: this module's), to check edited copies first")
    args = parser.parse_args(argv)
    root = os.path.abspath(args.skills_dir)
    names = args.skills or sorted(os.listdir(root))
    unknown = [name for name in names if not os.path.isdir(os.path.join(root, name))]
    if unknown:
        parser.error("no such skill: %s" % ", ".join(unknown))
    command = shutil.which("freecadcmd")
    if command is None:
        print("skipped: freecadcmd is not on the path, so no block ran")
        return 2
    for line in provenance(command):
        print("# " + line)
    print("# skills read from a temporary copy of %s, not from the folder itself" % root)
    with tempfile.TemporaryDirectory(prefix="fc-skills-") as holder:
        source = root
        root = os.path.join(holder, "skills")
        shutil.copytree(source, root, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
        totals = {"pass": 0, "fail": 0, "live": 0, "fragment": 0, "unmarked": 0}
        for name in names:
            for leaf in ("SKILL.md", "reference.md"):
                path = os.path.join(root, name, leaf)
                if not os.path.isfile(path):
                    continue
                with open(path, encoding="utf-8") as handle:
                    found = blocks(handle.read())
                for number, (marker, code) in enumerate(found, 1):
                    label = "%s/%s#%d" % (name, leaf, number)
                    if marker in ("live", "fragment"):
                        totals[marker] += 1
                        print("%-8s %s" % (marker, label))
                        continue
                    if marker is None and not args.unmarked:
                        totals["unmarked"] += 1
                        print("%-8s %s" % ("unmarked", label))
                        continue
                    passed, error = run_block(command, with_folder(code, os.path.join(root, name)), args.timeout)
                    totals["pass" if passed else "fail"] += 1
                    print("%-8s %s%s" % ("pass" if passed else "FAIL", label, "" if passed else "  " + error))
                    sys.stdout.flush()
        print("# " + ", ".join("%s %d" % item for item in totals.items()))
        return 1 if totals["fail"] or (totals["unmarked"] and not args.unmarked) else 0


if __name__ == "__main__":
    sys.exit(main())
