# The FreeCAD example runner leaves the skills folder as it found it

Status: Completed
Created: 2026-12-09
Candidate: none (a correction that follows from a finding: the runner left a cache folder under `packages/` on 2026-12-09)
Specs: module-contract

## Goal

Running `run_examples.py` on the module's own skills folder leaves the repository as it found it. When the plan is done, the
runner copies the skills it is asked to run into a temporary folder, runs every block against that copy, and removes the copy
when it ends, so whatever a block or the FreeCAD process it starts writes next to a skill (today `scripts/__pycache__` beside
`freecad-reverse-engineering/scripts/mesh_report.py`) is written into the copy and never into `packages/`.

The finding. On 2026-12-09 the runner was run over the in-place skills folder (plan `2026-12-08-freecad-26-refresh`, increment
J). FreeCAD imported the bundled `mesh_report.py` and wrote `scripts/__pycache__` next to it. That changed the package tree, so
the tree no longer matched its release and every agent tool was refused until the owner deleted the folder.

The first approach of this plan, now stopped (see the Result), was to tell FreeCAD not to write bytecode. Runs on 2026-12-09
showed that cannot work: FreeCAD 26.3's embedded Python ignores `PYTHONDONTWRITEBYTECODE` (`sys.flags.ignore_environment` is 1),
and the blocks of `freecad-reverse-engineering/reference.md` start nested `freecadcmd <script>` processes that the runner does
not control. Only moving what is written out of the module's tree works whatever FreeCAD does.

## Scope

- `packages/workbench/freecad/tests/run_examples.py`: `main` copies the skills folder (the module's, or the one `--skills-dir`
  names) into a fresh temporary folder, with links kept as links and any `__pycache__` left out, runs every block against the
  copy, and removes the copy when `main` ends, by a `with tempfile.TemporaryDirectory(...)` block, also on an exception. The text a block sees as `<skill folder>` is the copy's. The printed note
  says the skills were read from a temporary copy, and from which folder.
- `packages/workbench/freecad/tests/test_freecad_module.py`: tests of that.
- The runner's docstring, where it says what `--skills-dir` does and what the runner writes.
- The release records the owner's release writes: two new folders under `workbench/shipped_approvals/packages/<hash>/`, each
  holding one `approval.json` (the package and the freecad module), and the removal of the two folders of the previous release,
  `a4629f4c6050c6c0566d8632115686c5701401f4e78fc249bd1fef995ecd5fab` and
  `ce9530fc8faee0d0891b8dd5ea8ef9a97b25a8475bb6a609cc1421cf3ecf0991`, as whole folders and only on the owner's word (the
  release itself prints "remove it by hand" for every record it does not write, and this project's earlier increments removed
  the previous release's two folders each time; if the owner declines, the commit holds the two new records only). Older stale
  records are left.

## Non-goals

- Changing which blocks run, how they are marked, or any skill text.
- Telling FreeCAD not to write bytecode, by the environment or by a flag; the first approach, shown not to work.
- Making a block's own nested processes safe by any means other than the copy.
- Checking the files a block writes into the copy; they are removed with it.
- The four failing tests of the repository's root suite, and the other items on the owner's todo list.

## Assumptions and constraints

- The skills folder is small (a few hundred kilobytes) and holds no link that leaves it, so a copy per run is cheap. Step 1
  measures its size and lists any link; a link that leaves the folder stops the work, because a copy would keep it pointing at
  the module's tree.
- A block that reads another file of the skill (the bundled `mesh_report.py`) finds it in the copy at the same relative path.
- The package tree gate: any in-place edit under `packages/` locks every agent tool until the owner releases the approvals, so
  the two files are changed in a scratch copy and copied in with one command, then the owner runs `wb preview
  release-approvals` and `wb release-approvals --digest <digest>`.
- While this plan is carried out the runner is not run against the in-place skills folder before the change; the runs use a
  scratch copy of the skills and a scratch copy of the runner. After the change the in-place run is the check.
- The work is on the branch `freecad-26-refresh`; nothing is pushed.

## Completion criteria

1. A run of the changed runner over `freecad-reverse-engineering` with the in-place skills folder as its default source leaves
   no `__pycache__` under `packages/`, and `git status --short -- packages` prints the same lines before and after the run (the
   two changed files, modified, until the commit), where the same run of the unchanged runner on a scratch copy left one.
2. The result of every block is unchanged: the runner's pass, fail, live and fragment counts for all twenty skills equal the
   recorded ones (150, 0, 17, 3), and the temporary copy no longer exists after the run, also when a block fails.
3. The module's tests pass in place, including the new ones.
4. `wb check`, `wb run code-work check` and `git diff --check` report no problems.

## Increments

### Increment A — Run every block against a temporary copy of the skills

**Outcome:** the runner never reads blocks' working files from the module's tree: it runs them in a temporary copy that it
removes, and tests say so.
**Dependencies:** none.
**Affected areas:** `packages/workbench/freecad/tests/run_examples.py`; `packages/workbench/freecad/tests/test_freecad_module.py`;
the four approval record paths of the Scope (two added, two removed); the plan's own Result.
**Steps:**
1. In scratch, with a scratch copy of the runner and of the skills, list the links in the skills folder (the folder is the one
   `packages/workbench/freecad/harness/neutral/skills`; a link that leaves it stops the work) and its size, and rerun the
   2026-12-09 before-case (`freecad-reverse-engineering`, fresh copy, no cache) to see the `__pycache__` appear.
2. Test first. Patch `shutil.which` and `run_examples.provenance`, replace `run_block` with a recorder that returns
   `(True, "")`, and call `main` with `--skills-dir` set to a temporary folder holding one skill whose `reference.md` has one
   `# run: headless` block containing the text `<skill folder>`, capturing stdout. The recorder is given only the block text with
   the folder already substituted, so the copy's path is read from that text. Assert: that path is not the source folder and holds
   the skill's files; a file the recorder writes there does not appear in the source; the copy is gone after `main` returns, and
   also when the recorder raises; a `__pycache__` in the source is not copied; a link in the source is copied as a link; with
   `shutil.which` returning `None` no copy is made and `main` returns 2; an unknown skill name exits before any copy; the printed
   note names the source folder. See the tests fail.
3. Change `main`, after the unknown-skill check and the `freecadcmd` check and before the loop that reads the skills: copy `root`
   with `shutil.copytree(..., symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))` into a
   `with tempfile.TemporaryDirectory(prefix="fc-skills-")` block, use the copy for the listing, the reading and `with_folder`, and
   print the note naming the source (always, where it printed only for a `--skills-dir` other than the module's). Amend the
   docstring.
4. Run the module's tests in the scratch repository; run the changed runner, copied to scratch, on a scratch copy of the skills
   over `freecad-reverse-engineering` and see pass 7 and no `__pycache__` in the source copy; then over all twenty skills and
   see pass 150, fail 0, live 17, fragment 3, unmarked 0.
5. Ask the `reviewer` agent to review the two files and the plan's Result. Record the review in the plan.
6. Copy in with one command; ask the owner for `wb preview release-approvals` and `wb release-approvals --digest <digest>`.
   After the release, run the module's tests in place; record `git status --short -- packages`; run the changed runner on the
   in-place skills folder, over `freecad-reverse-engineering` only; then record `git status --short -- packages` again and search
   for `__pycache__` under `packages/`; the two status outputs must match and the search must find none. Read the new records and
   the preview of the removals (`wb run safe-git remove --recursive -- <the two folders>`), show them to the owner, and wait
   for the owner's word before deleting.
**Verification:** the module's tests (`env PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/freecad/tests -t packages/workbench/freecad/tests`),
the runs of steps 1 and 4 on scratch copies, the in-place module tests and runner run of step 6, `wb check`, `wb run code-work check` and
`git diff --check`. No wider run: the runner is not collected by `tests/run_all.py`, and the module's own root holds its tests.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-09-freecad-runner-writes-no-bytecode#A`, holding exactly:
the two changed files, the plan, the two new approval records and the two removed ones. `git status` before the commit shows
no other path of this plan.

## Verification for the plan as a whole

One increment, so the plan's verification is the increment's. The runner's recorded output for all twenty skills (plan
`2026-12-08-freecad-26-refresh`, J) is rerun once, in step 4, because the runner itself changes: the counts must equal the
recorded ones. The live blocks are not run by the runner and are not rerun.

## Risks and sensitive actions

- The runner starts FreeCAD processes with the owner's rights; that is unchanged. The runs of steps 1 and 4 start FreeCAD on
  scratch copies and run only at the owner's word to start the increment; the in-place run of step 6 starts it once more.
- A copy into `packages/` locks the agent's tools until the owner releases the approvals; the release is the owner's act.
- A block that depends on a path outside the skill's folder (none is known) would find it unchanged; a block that depends on
  the skill's absolute path being the module's would see the copy's. Step 4's full run, with the counts equal, shows neither
  happens.
- The temporary copy is removed by the `with` block when `main` ends, also on an exception; on a Python before 3.12 a read-only
  file in the copy could make the removal fail (the skills hold none), and a killed runner (a signal the runner cannot catch) can leave a folder
  named `fc-skills-...` in the temporary directory; both stay outside the repository.

## Review record

The first approach of this plan (an environment variable and a flag) was reviewed on 2026-12-09 and found sound on paper, then
shown not to work by the runs recorded in the Result. Its review does not stand for this text.

- Of the first text: the `reviewer` agent, one round, no blocking findings; the review engine with Codex (`ask-codex`), 3 rounds,
  converged in round 3 (one finding applied, one rejected). The engine's record is in `.workbench/workbench/review-engine/`
  under `plan-079e250c17b0d21e`.
- Of this text: the `reviewer` agent (read-only, it ran nothing), one round, one blocking finding and four not blocking, all
  applied. Blocking: criterion 1 asked for `git status` on `packages/` to be empty, which cannot hold between the copy-in and
  the commit; it now compares the status before and after the run and searches for `__pycache__`, and step 6 runs the module's
  tests in place too. Applied: the recorder test's shape (the block text carries the copy's path; the missing-`freecadcmd` and
  unknown-skill cases make no copy; the printed note), one cleanup mechanism named (`with tempfile.TemporaryDirectory`) and
  the Python-before-3.12 caveat, the order inside `main`, and a link that leaves the folder stops the work. It found no path
  in the skills that a copy changes and no concrete security risk.
- The review engine (Codex, `ask-codex`), extended by the owner from a bound of 3 to 4 for one more round on this text: round 4
  converged with no findings. Its record is in the same folder as the first rounds.

## Deferred work

None.

## Result

### The first approach, stopped at step 1 (2026-12-09)

The first text was approved by the owner (region `db6084aa…`, at `ask`) and committed as `d7174a1b`. Its step 1 was run on fresh
scratch copies of the skills with the runner copied to scratch (FreeCAD 26.3.0, Python 3.13.18), never against `packages/`:

- Before (variable unset in the caller): runner on `freecad-reverse-engineering`, pass 7, fail 0, and
  `scripts/__pycache__/mesh_report.cpython-313.pyc` appeared. The finding reproduces.
- Probe (the variable set to 1 in the caller): pass 7, fail 0, and the same `.pyc` still appeared. FreeCAD's embedded Python
  does not honour `PYTHONDONTWRITEBYTECODE`: `freecadcmd -c` with the variable set printed `sys.flags.ignore_environment` 1 and
  `sys.dont_write_bytecode` False.
- Guard only (the runner's prefix sets `sys.dont_write_bytecode = True`, variable unset): pass 7, fail 0, the `.pyc` still
  appeared. The reference's own blocks start nested `freecadcmd <script>` processes (`reference.md` lines 54 to 68, and the
  `mesh_report.py` command at line 13), which get neither the variable nor the prefix. Which block wrote the file was not found.

Neither mechanism achieved the first text's criterion 1, so the increment stopped with no file under `packages/` edited. At the
owner's word this text replaces it, built on a temporary copy. It needs the owner's new approval.

### Increment A

Approved by the owner on the rewritten text (region `0749b250…`, at `ask`; plan committed as `8626f521`, review: the `reviewer`
agent and Codex round 4, both no blocking findings left).

- Step 1: the skills folder holds no link (0) and is 520 KB. The before-case on a fresh scratch copy, unchanged runner,
  variable unset: pass 7, and `scripts/__pycache__` appeared.
- Step 2, tests first: a new class `RunnerCopy` of six tests in `test_freecad_module.py` (the block is run in a copy that is
  gone afterwards and what it writes stays in it; the copy leaves out a cache and keeps a link as a link; the copy is gone when
  a block raises; no copy without `freecadcmd`; none for an unknown skill; the note names the source). Against the unchanged
  runner, 65 tests, 4 failures (the first three and the note); the two "no copy" tests pass before the change by construction.
- Step 3, change: `main` in `run_examples.py` copies `root` with `shutil.copytree(symlinks=True, ignore=__pycache__)` into a
  `with tempfile.TemporaryDirectory(prefix="fc-skills-")` block after the unknown-skill and `freecadcmd` checks, runs every
  block against the copy, and always prints the note naming the source; the docstring says so.
- Step 4, verification in scratch (FreeCAD 26.3.0, Python 3.13.18): module tests in the scratch repository 65 OK. The changed
  runner on a fresh scratch copy of the skills over `freecad-reverse-engineering`: pass 7, fail 0, no `__pycache__` in the
  source copy; over all twenty skills: pass 150, fail 0, live 17, fragment 3, unmarked 0, exit 0, the recorded counts; no
  `fc-skills-*` folder left in the temporary directory.
- Step 5, review of the change: the `reviewer` agent (read-only, it ran nothing), recommendation "no blocking findings", six
  items. Applied: the new test class was appended after the file's `__main__` guard, so a direct run of the file skipped it (it
  is now above the guard); a positive-case `assert_called_once` so the two "no copy" tests cannot pass because the patch stopped
  taking effect; the docstring claimed more than the copy gives when a link points out of the folder (it now says so). Recorded,
  not changed: a skill name that is a link dangling in the copy is skipped silently, and a `--skills-dir` that contains the
  temporary directory copies into itself (misuse); `with_folder` now also refuses a temporary directory path with a quote or a
  backslash; the import order of the three new imports. It found no write into the module tree and no deletion outside the
  temporary folder. After the fixes: module tests in the scratch repository 65 OK.
- Step 6: the owner released the package tree. In place: the module tests 65 OK. The changed runner on the in-place skills
  folder over `freecad-reverse-engineering` (the run that caused the finding): pass 7, fail 0; `git status --short -- packages`
  printed the same two lines (the two changed files, modified) before and after; no `__pycache__` anywhere under `packages/`;
  no `fc-skills-*` folder left. Criterion 1 holds; criterion 2's counts were shown in step 4 on a scratch copy (150, 0, 17, 3, 0)
  and the in-place run was limited to the one skill, as the plan says.
- `wb check` found no problems, `wb run code-work check` found no problems, `git diff --check` clean.
- The owner approved removing the previous release's two folders (`a4629f4c…`, `ce9530fc…`) and the commit, which carries the
  trailer `Plan: 2026-12-09-freecad-runner-writes-no-bytecode#A`. The plan is set to Completed in that commit.
