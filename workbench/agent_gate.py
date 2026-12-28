"""``agent-gate <harness> <agent>``: the guard a confined agent's rendered hook runs on every call of that agent.

``docs/specs/harness-modules.md``, "The agent gate". It reads one tool call as JSON on standard input and decides
whether the agent may make it. It prints nothing and returns 0 to allow. It prints one ``refused:`` line on standard
error and returns 2 to refuse, because 2 is the only code the harness takes for a block; every other outcome, a crash
included, is a refusal, and a total deadline of ``gate_hook.DEADLINE`` seconds ends in a refusal too (a hook that is
cut off by the harness lets the call through).

The limits come from the installed module's neutral item for the agent (``.workbench/<package>/<module>/harness/
neutral/agents/<agent>.md``), read after its hash equals the one the committed manifest records, and never from the
rendered agent file, which the agent's own file tools could edit. The layout of the harness gives the tool names that
write or run and the template of the scratch directory. In order, for every call:

1. The input is one JSON object of at most ``gate_hook.MAX_TRANSPORT`` bytes with a string ``cwd``, a string
   ``session_id``, a string ``tool_name`` and an object ``tool_input``. The session id is not used.
2. ``cwd`` must be a plain absolute path. A working directory or project root at or below the scratch template's
   literal leading part (the part before its first placeholder) is a refusal, since the agent can build a project
   there.
3. The agent is declared by exactly one installed module, and declares ``writes`` or ``run``. The scratch directory
   is then filled from the layout's template, the user id, the key of the project that holds ``cwd`` (the first 16
   hex digits of its ID) and the agent name, and from nothing the harness chooses at run time (decisions
   ``2026-12-07-workbench-names-the-agent-scratch-directory`` and ``2026-12-21-agent-scratch-keyed-by-project-and-run``).
4. Only then, the levels the template adds below its literal part are made owner-only where they are missing, and
   checked: the literal part must be a real directory with the sticky bit, and each added level a real directory owned by
   the user that grants no group or other permission. A link at any of them is a refusal.
5. The tool is one the layout gives ``edit`` and the agent holds by ``writes``, or one it gives ``shell`` and the agent
   holds by ``run``; any other tool is a refusal.
6. An edit's ``file_path`` is a plain absolute path, spelled as the scratch directory is spelled, strictly below a run
   folder ``<scratch directory>/<run>/``, where ``<run>`` is a run name (``neutral.RUN_FOLDER``, checked before any
   filesystem call), with no link in any part that exists. A part that does not exist yet is placed against the scratch
   directory and is not counted as outside it.
7. A command is a string of at most ``MAX_COMMAND`` characters from a closed safe set, split on single spaces, and
   equal token for token to one pinned pattern. A ``{scratch}/{run}/<name>`` token must be the path to ``<name>`` in
   one run folder by the rules of step 6, and every such token of the pattern must name the same run. Nothing is run,
   expanded or parsed by a shell here.
8. Last, once every other check has passed, the run folder of step 6 or 7 is made owner-only where it is missing, and
   checked as the levels of step 4 are. A refused call makes no run folder.

The gate cannot tell which run name the session gave the agent; keeping runs apart in one project rests on the agent
using the name its prompt gives (decision ``2026-12-21-agent-scratch-keyed-by-project-and-run``). A refusal of a path or
a command names the scratch directory. Nothing is written in the project or the store; the only writes are the levels
of step 4, at most three for the attached harness layout's template, and the run folder of step 8.
"""

import errno
import hashlib
import os
import stat

from . import approvalcmd, gate_hook, harnesses, layout, manifest, neutral
from .gate_hook import Refusal
from .wbkit import display, project, safefs

MAX_COMMAND = 1000
MAX_TARGET = gate_hook.MAX_TARGET
USAGE = "usage: wb agent-gate <harness> <agent>\n"

BASH_FIELDS = ("command", "description", "timeout", "run_in_background")
SAFE_COMMAND = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._/-:=+@% ")
AGENT_DIR = ".workbench/%s/%s/harness/neutral/agents/%s.md"
EDIT_FIELD = "file_path"
OWNER_ONLY = stat.S_IRWXU


# --- the declared agent -----------------------------------------------------------------------


def declared(cwd, agent):
    """``(project root, project ID, neutral.Item)`` of the confined agent `agent` that exactly one installed module of the
    project holding `cwd` declares, or ``Refusal``. The module's ``module.json`` and the agent's file must each equal the hash the
    manifest records."""
    try:
        root, ident, installed = approvalcmd.installed_modules(cwd)
    except approvalcmd.ApprovalError as exc:
        raise Refusal(str(exc))
    found = []
    try:
        with safefs.Root(root, "project root") as held:
            hashes = {entry["path"]: entry["hash"] for entry in manifest.parse(held.read_file(project.MANIFEST))["files"]}
            for item in installed:
                rel = AGENT_DIR % (item.package, item.module.name, agent)
                if rel not in hashes:
                    continue
                data = held.read_file(rel, limit=neutral.MAX_ITEM_BYTES)
                if hashlib.sha256(data).hexdigest() != hashes[rel]:
                    raise Refusal("%s has changed since it was installed" % display.ascii_text(rel)[:200])
                found.append((rel, data))
    except (safefs.SafeFsError, manifest.ManifestError) as exc:
        raise Refusal(display.clean(str(exc))[:300])
    if len(found) != 1:
        raise Refusal("%d installed modules declare the agent %s; exactly one is needed"
                      % (len(found), display.ascii_text(agent)[:64]))
    try:
        items = neutral.read_items({"agents/%s.md" % agent: found[0][1]})
    except neutral.NeutralError as exc:
        raise Refusal("the agent %s cannot be read: %s" % (display.ascii_text(agent)[:64], display.clean(str(exc))[:200]))
    item = items[0]
    if not (item.writes or item.run):
        raise Refusal("the agent %s declares no writes and no run, so it is not a confined agent"
                      % display.ascii_text(agent)[:64])
    return root, ident, item


# --- the scratch directory and the paths below it ----------------------------------------------


def scratch_parts(template, uid, project, agent):
    """The components of the scratch directory the layout's `template` names for the user `uid`, the project whose ID
    is `project` and the agent `agent`, or ``Refusal``. It reads and writes nothing."""
    try:
        return layout.fill_scratch(template, uid, layout.project_key(project), agent)
    except ValueError as exc:
        raise Refusal(str(exc))


def _shown(scratch):
    return display.ascii_text("/" + "/".join(scratch))[:200]


def keep_out(template, path):
    """Refuse a `path` (a project root or working directory) at or below the literal leading part of the scratch
    `template`, the part before its first placeholder. The confined agent can write there, so a project it builds
    there, with a manifest and agent file of its own making, would otherwise be taken for the installed one."""
    literal = layout.scratch_literal(template)
    shown = [piece for piece in path.split("/") if piece]
    for spelling in (shown, [piece for piece in os.path.realpath(path).split("/") if piece]):
        if [gate_hook.fold(p) for p in spelling[:len(literal)]] == [gate_hook.fold(p) for p in literal]:
            raise Refusal("the project lies inside the directory the confined agent can write in")


LEVEL = "a level of the scratch directory"
RUN_LEVEL = "the run folder"


def _level(path, what=LEVEL):
    """``os.lstat`` of `path`, or ``Refusal``; a link is a refusal."""
    try:
        found = os.lstat(path)
    except OSError as exc:
        raise Refusal("%s cannot be examined: %s (%s)"
                      % (what, display.ascii_text(path)[:200], exc.strerror or "unknown error"))
    if stat.S_ISLNK(found.st_mode):
        raise Refusal("%s is a symbolic link: %s" % (what, display.ascii_text(path)[:200]))
    if not stat.S_ISDIR(found.st_mode):
        raise Refusal("%s is not a directory: %s" % (what, display.ascii_text(path)[:200]))
    return found


def _own_level(here, what=LEVEL):
    """Make the folder `here` owner-only where it is missing, then refuse it unless it is a real directory owned by
    the user that grants no group or other permission."""
    try:
        os.mkdir(here, OWNER_ONLY)
    except FileExistsError:
        pass
    except OSError as exc:
        raise Refusal("%s cannot be made: %s (%s)" % (what, display.ascii_text(here)[:200], exc.strerror or "unknown error"))
    found = _level(here, what)
    if found.st_uid != os.getuid():
        raise Refusal("%s is owned by another user: %s" % (what, display.ascii_text(here)[:200]))
    if stat.S_IMODE(found.st_mode) & (stat.S_IRWXG | stat.S_IRWXO):
        raise Refusal("%s grants a group or other permission: %s" % (what, display.ascii_text(here)[:200]))


def prepare(template, scratch):
    """Make the levels of the scratch directory `scratch` (its components) that `template` adds below its literal
    part, owner-only, where they are missing, and check every level; return when all hold, else ``Refusal``. The
    literal part is shared, as ``/private/tmp`` is, so it must have the sticky bit: no other user can then rename or
    remove a level the user owns. Each added level must be owned by the user and grant no group or other permission,
    so a level another user made first, or one widened since, is refused and never used."""
    literal = len(layout.scratch_literal(template))
    here = "/" + "/".join(scratch[:literal])
    if not _level(here).st_mode & stat.S_ISVTX:
        raise Refusal("the folder that holds the scratch directory is not sticky: %s" % display.ascii_text(here)[:200])
    for part in scratch[literal:]:
        here += "/" + part
        _own_level(here)


def make_run(scratch, run):
    """Make the run folder `run` of the scratch directory `scratch` (its components) owner-only where it is missing,
    and check it as ``prepare`` checks a level; return when it holds, else ``Refusal``. The caller has checked the
    call, and the run name's form, before this: it is the gate's last step."""
    if not isinstance(run, str) or not neutral.RUN_FOLDER.match(run):
        raise Refusal("the run name is not 1 to 48 of a-z, 0-9 and -, starting with a letter or digit")
    _own_level("/" + "/".join(list(scratch) + [run]), RUN_LEVEL)


def _examined(parts):
    """Refuse a link in any part of the absolute path `parts` that exists. The first part that does not exist ends
    the walk; any other error while examining a part is a refusal and never an "outside"."""
    here = ""
    for part in parts:
        here += "/" + part
        try:
            if stat.S_ISLNK(os.lstat(here).st_mode):
                raise Refusal("a part of the path is a symbolic link: %s" % display.ascii_text(part)[:80])
        except OSError as exc:
            if exc.errno in (errno.ENOENT, errno.ENOTDIR):
                return
            raise Refusal("a part of the path cannot be examined: %s" % (exc.strerror or "unknown error"))


def place(path, scratch):
    """Return the run name when the text `path` is a plain absolute path strictly below a run folder of the scratch
    directory `scratch` (its components), spelled as `scratch` is spelled, with no link in any part that exists; else
    ``Refusal``. The run name's form is checked before any filesystem call. It writes nothing."""
    if not isinstance(path, str) or not path:
        raise Refusal("the call has no path to place")
    if len(path) > MAX_TARGET or any(ord(c) < 32 or ord(c) == 127 for c in path):
        raise Refusal("the path is too long or holds a control character")
    if not path.startswith("/"):
        raise Refusal("the path is not absolute")
    parts = path[1:].split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise Refusal("the path has an empty part, '.' or '..'")
    n = len(scratch)
    if parts[:n] == scratch:
        if len(parts) == n:
            raise Refusal("the path is the scratch directory itself, not a file below it")
        if not neutral.RUN_FOLDER.match(parts[n]):
            raise Refusal("the path is not in a run folder of the scratch directory %s (a run name is 1 to 48 of a-z, "
                          "0-9 and -, starting with a letter or digit)" % _shown(scratch))
        if len(parts) == n + 1:
            raise Refusal("the path is a run folder of the scratch directory %s itself, not a file in it"
                          % _shown(scratch))
    elif len(parts) >= n and [gate_hook.fold(part) for part in parts[:n]] == [gate_hook.fold(part) for part in scratch]:
        raise Refusal("the path spells the scratch directory in another way")
    else:
        raise Refusal("the path is not below the scratch directory %s" % _shown(scratch))
    _examined(parts)
    return parts[n]


# --- a command --------------------------------------------------------------------------------


def _matches(tokens, pattern, scratch):
    """``(True, run)`` when the split command `tokens` equals `pattern` token for token, else ``(False, None)``. A
    ``{scratch}/{run}/<name>`` token equals the path to ``<name>`` in one run folder of the scratch directory, whose
    parts are then examined; every such token names the same run, which is returned (``None`` for a pattern with no
    such token). It writes nothing."""
    pieces = pattern.split(" ")
    if len(pieces) != len(tokens):
        return False, None
    inside = "/" + "/".join(scratch) + "/"
    named, runs = [], set()
    for piece, token in zip(pieces, tokens):
        if piece.startswith(neutral.RUN_PREFIX):
            rest = token[len(inside):].split("/") if token.startswith(inside) else []
            if len(rest) != 2 or rest[1] != piece[len(neutral.RUN_PREFIX):] or not neutral.RUN_FOLDER.match(rest[0]):
                return False, None
            runs.add(rest[0])
            named.append(token)
        elif piece.startswith(neutral.SCRATCH_PREFIX) or piece != token:
            return False, None
    if len(runs) > 1:
        return False, None
    for token in named:
        place(token, scratch)
    return True, (runs.pop() if runs else None)


def command_allowed(command, patterns, scratch):
    """Return the run name a matching pattern names (``None`` for one that names none) when `command` matches one of
    `patterns`; else ``Refusal``. It writes nothing."""
    if not isinstance(command, str) or not command:
        raise Refusal("the call has no command to match")
    if len(command) > MAX_COMMAND:
        raise Refusal("the command is longer than %d characters" % MAX_COMMAND)
    if not set(command) <= SAFE_COMMAND:
        raise Refusal("the command holds a character outside letters, digits, . / _ - : = + @ %% and spaces")
    tokens = command.split(" ")
    if "" in tokens:
        raise Refusal("the command has an empty token")
    for pattern in patterns:
        matched, run = _matches(tokens, pattern, scratch)
        if matched:
            return run
    raise Refusal("the command matches none of the agent's pinned commands (its scratch directory is %s)"
                  % _shown(scratch))


# --- the decision ------------------------------------------------------------------------------


def decide(facts, agent, document):
    """Return when the call in `document` (the hook input) may go ahead; ``Refusal`` otherwise. `facts` is the
    harness layout's ``agent_gate`` entry: ``(edit tool names, shell tool names, scratch template)``."""
    cwd, session = document.get("cwd"), document.get("session_id")
    tool, given = document.get("tool_name"), document.get("tool_input")
    if not (isinstance(cwd, str) and isinstance(session, str) and isinstance(tool, str)
            and isinstance(given, dict)):
        raise Refusal("the hook input needs a string cwd, a string session_id, a string tool_name and an object "
                      "tool_input")
    edits, shells, template = facts
    gate_hook.check_cwd(cwd)
    keep_out(template, cwd)
    root, ident, item = declared(cwd, agent)
    keep_out(template, root)
    scratch = scratch_parts(template, os.getuid(), ident, agent)
    prepare(template, scratch)
    if tool in edits and item.writes:
        run = place(given.get(EDIT_FIELD), scratch)
    elif tool in shells and item.run:
        if not set(given) <= set(BASH_FIELDS):
            raise Refusal("the shell call has a field the guard does not know: %s"
                          % display.ascii_text(sorted(set(given) - set(BASH_FIELDS))[0])[:40])
        run = command_allowed(given.get("command"), item.run, scratch)
    else:
        raise Refusal("the tool %s is not one the agent %s holds" % (display.ascii_text(tool)[:40],
                                                                     display.ascii_text(agent)[:64]))
    if run is not None:
        make_run(scratch, run)


def run(stdin, err, prepare_facts, agent, *, deadline=gate_hook.DEADLINE):
    """Decide the call on `stdin`. `prepare_facts` returns the harness's ``agent_gate`` entry, or raises ``Refusal``.
    The exit code is ``gate_hook.guard``'s."""

    def body(limit):
        facts = prepare_facts()
        document, _ = gate_hook.document(stdin)
        decide(facts, agent, document)

    return gate_hook.guard(err, body, deadline=deadline)


def known(distribution, harness):
    """The ``agent_gate`` entry of the known harness `harness`, or ``Refusal``."""
    facts = harnesses.known(distribution).get(harness)
    if not facts or not facts.get("agent_gate"):
        raise Refusal(harnesses.refusal_text(harness, distribution,
                                             "whose layout declares a per-agent hook and scratch directory", bool(facts)))
    return facts["agent_gate"]
