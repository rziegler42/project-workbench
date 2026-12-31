# Three quick fixes: the reader's size error, the doctor tests' PATH and safe-git's standard input

Status: Completed
Created: 2026-12-31
Candidate: none (defects found by earlier reviews and runs, each a small correction)
Specs: safe-git

## Goal

Three small defects are fixed, each with a test that shows it:

- the project reader refuses a file over its size bound with an error of its own type, and the document check of `wb check` tells
  that refusal from other read errors by its type, not by the start of its message;
- the two doctor tests that fail when `wb` is not on the PATH of the shell that runs the suite pass there too;
- the safe-git helper's `run` starts git with no standard input, as `run_capped` already does.

## Scope

- **Increment A, the installer (outside `packages/`):**
  - `workbench/projectfs.py`: a subclass of `safefs.SafeFsError` for a file over the bound (`FileTooLarge`), raised by the read
    paths of `Writer.read_file` (the size check after the open, and the bound in `_read_all` for a file that grew while it was
    read), with the same message text as today.
  - `workbench/check.py`, `_pointers`: catch that type instead of testing the message text.
  - Tests in `tests/test_check.py`, or the nearest test file of `projectfs`: the reader raises the new type for a file over the
    bound and for one that grew while it was read; the existing too-large document check tests still pass.
- **Increment B, the tests only:**
  - `tests/test_doctor.py`, class `InAProject`, and `tests/test_delegated_action_rendering.py`, class `Readers`: each test runs
    with a PATH whose first entry is a scratch folder holding a stand-in `wb`, so the doctor's hook check finds a `wb` whatever
    the shell's PATH holds.
- **Increment C, the package, in one release:**
  - `packages/workbench/safe-git/helper/safe-git`, `run`: pass `stdin=subprocess.DEVNULL` to `subprocess.run`.
  - A test in `packages/workbench/safe-git/tests/test_safegit_git.py`: with the caller's standard input a pipe that holds data, a
    git that reads its standard input reads nothing.
  - The installed copies and the manifest the owner's upgrade writes, and the shipped approval files the release writes.

## Non-goals

- Any other change to the reader's errors, to the doctor's hook check or to how safe-git starts git.
- The other size-bound raises in `projectfs.py` (the writer and the exclude file), which no caller tells apart by text.
- A spec change: the safe-git spec says the helper scrubs git's environment, and says nothing of its standard input.

## Assumptions and constraints

- `workbench/*.py` is imported by the hooks: each edit to `projectfs.py` and `check.py` leaves the module importable, the new
  class is added before anything raises or catches it, and each file is changed in one edit.
- A write under `packages/` locks the tools until the owner releases the approvals: increment C is prepared in a scratch copy and
  applied in one pass; the owner runs the release, and the upgrade runs from its preview at `ask`.
- `run` takes no input argument, so no caller gives git anything on its standard input today.

## Completion criteria

1. A file over the reader's bound, and one that grew past it while it was read, are refused with `FileTooLarge`, and the document
   check names such a document as too large by that type.
2. The doctor tests pass with a PATH that holds no `wb`.
3. A git started by the helper's `run` reads nothing from the caller's standard input.
4. The tests named in each increment pass.

## Increments

### Increment A — A distinct error for a file over the reader's bound

**Outcome:** the reader raises `FileTooLarge` for a file over its bound, and the document check catches it by type.
**Dependencies:** none.
**Affected areas:** `workbench/projectfs.py`, `workbench/check.py`, `tests/test_check.py` or the nearest reader test file.
**Steps:**
1. Write the tests that the reader raises `FileTooLarge` for a file over the bound and for one that grew while it was read, and
   see them fail.
2. Add the class to `projectfs.py` and raise it from the two read paths, with the message text unchanged.
3. Catch it by type in `check.py`, and see the new tests and the existing too-large tests pass.
**Verification:** `python3 -B -m unittest tests.test_check tests.test_kit_readers`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-three-quick-fixes-reader-doctor-tests-safe-git-stdin#A`.

### Increment B — The doctor tests bring their own wb

**Outcome:** the two test classes pass whether or not the shell's PATH holds `wb`.
**Dependencies:** none.
**Affected areas:** `tests/test_doctor.py`, `tests/test_delegated_action_rendering.py`.
**Steps:**
1. Run the two test files with a PATH that holds no `wb` and see the two tests fail.
2. Give each class a set-up that puts a scratch folder holding a stand-in `wb` first on PATH for each test, and restores PATH after.
3. Run the two files again with that PATH and with the ordinary one, and see them pass.
**Verification:** `python3 -B -m unittest tests.test_doctor tests.test_delegated_action_rendering`;
`env PATH=/usr/bin:/bin /usr/bin/python3 -B -m unittest tests.test_doctor tests.test_delegated_action_rendering`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-three-quick-fixes-reader-doctor-tests-safe-git-stdin#B`.

### Increment C — safe-git starts git with no standard input

**Outcome:** the helper's `run` gives git `/dev/null` as its standard input; released and installed in this project.
**Dependencies:** A.
**Affected areas:** `packages/workbench/safe-git/helper/safe-git`, `packages/workbench/safe-git/tests/test_safegit_git.py`,
`.workbench/`, `workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, write the test, with a git that records what it reads from its standard input, run in a child process whose
   standard input is a pipe holding data, and see it fail.
2. Pass `stdin=subprocess.DEVNULL` in `run`, and see the test pass.
3. Apply the package files in one pass; the owner releases the approvals from the preview; run the upgrade from its preview at
   `ask`.
**Verification:** `python3 -B -m unittest discover -s packages/workbench/safe-git/tests -t packages/workbench/safe-git/tests -p 'test_safegit_*.py'`;
`wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-three-quick-fixes-reader-doctor-tests-safe-git-stdin#C`.

## Verification for the plan as a whole

Each increment's recorded verification stands: no increment changes a file another changed, so nothing is rerun. No wider run is
named: A changes one reader error type and its one caller that reads the text, B changes two test classes, and C changes one
argument of one call; the whole safe-git suite is C's own verification because every helper command goes through `run`.

## Risks and sensitive actions

- The `projectfs.py` and `check.py` edits are in modules the hooks import; a half-made edit would stop every tool. Each file is one
  edit, and the class exists before its caller names it.
- The package edit locks the tools until the owner releases the approvals; the owner runs that command.

## Review record

Increment A, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-b0d9e36b84022854`), 2 rounds of the bound 3. Round 1: two findings, both
  applied: the new tests sat in `tests/test_projectfs.py`, which the verification line does not run (moved to `tests/test_check.py`,
  which the scope allows); and the growth test called `_read_all` directly instead of growing a file under `read_file` (it now
  grows the file after the size check). Round 2, on the final files: no findings, converged.
- Reviewer agent (`reviewer`, read only), 2 exchanges of 6. Round 1: no blocking findings; the docstring named only `read_file`,
  though the shared helpers also serve `git_entry`, `git_bytes` and `replace_file` (applied: the docstring names them); the same
  growth-test point as the engine. It found no caller that depends on the exact type. Round 2: no findings.
- Left for the owner: nothing.

Increment B, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-2bc15723340a1796`), 1 round of the bound 3: no findings, converged.
- Reviewer agent (`reviewer`, read only), 1 exchange of 6: no blocking findings. Two notes, not applied: the environment patch
  restores the whole environment, not PATH alone (harmless in these classes, and the safer behaviour); and the stand-in `wb` only
  exits, which would hide a failure if a test ever ran it (the doctor's hook check only resolves it, and it found no test that runs
  it). It checked that no other doctor test in the two files depends on PATH, and that the import of `test_doctor` adds no tests.
- Left for the owner: nothing.

Increment C, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-3a8c86915c115977`), 1 round of the bound 3: no findings, converged.
- Reviewer agent (`reviewer`, read only), 1 exchange of 6: no blocking findings. It found no allowed git shape that reads standard
  input, and no way for the test to hang or leave a process (the pipe is closed after the write, and with the fix `cat` reads
  `/dev/null`). Noted, outside the increment: older approval records sit beside the two the release wrote, as after earlier
  releases.
- Left for the owner: removing the approval records this release replaced, in a commit of its own.

## Deferred work

None.

## Result

### Increment A

- Done: `workbench/projectfs.py` has `FileTooLarge`, a subclass of `safefs.SafeFsError`, raised with the message text unchanged
  by `_open_regular` (the size check after the open) and `_read_all` (the bound on the read). Those helpers also serve the reads of
  `git_entry`, `git_bytes` and `replace_file`, which now raise it too; every caller catches `SafeFsError`, so none changes.
  `workbench/check.py`, `_pointers`, catches `projectfs.FileTooLarge` by type, and any other `SafeFsError` counts as unread as
  before. The other size raises in `projectfs.py` are unchanged.
- Tests: a class `TooLarge` in `tests/test_check.py`: a file over the bound, and a file that grows from 5 to 20 bytes after its
  size check (with the bound at 10), are refused with `FileTooLarge` by `read_file`. Both failed first (no `FileTooLarge`).
- Verification as run: `python3 -B -m unittest tests.test_check tests.test_kit_readers`: 79 tests, OK. `wb check`: no problems.
  `wb run code-work check`: 161 plans, no problems.
- Not run: nothing else.

### Increment B

- Done: `tests/test_doctor.py` has a function `wb_on_path` that puts a scratch folder holding a stand-in `wb` first on PATH for the
  rest of a test, restored by a cleanup; `InAProject` and, through an import of `test_doctor`, `Readers` in
  `tests/test_delegated_action_rendering.py` call it from their set-up.
- Verification as run: before the change, `env PATH=/usr/bin:/bin /usr/bin/python3 -B -m unittest tests.test_doctor tests.test_delegated_action_rendering`:
  144 tests, 2 failures (`InAProject.test_a_governing_key_set_looser_is_a_risk_and_the_exit_is_still_zero` and
  `Readers.test_the_doctor_says_that_the_approval_depends_on_a_hook_it_cannot_see`). After: the same command, 144 tests, OK; and
  `python3 -B -m unittest tests.test_doctor tests.test_delegated_action_rendering` with the ordinary PATH, OK.
- Not run: the Linux run over a plain ssh command where the failure was first seen; the PATH-less run on macOS shows the same cause.

### Increment C

- Done: `run` in `packages/workbench/safe-git/helper/safe-git` passes `stdin=subprocess.DEVNULL`, as `run_capped` does. A test in
  `Environment` of `test_safegit_git.py` runs `H.run` in a child whose standard input is a pipe holding data, with a git that copies
  its standard input to a file, and asserts the file is empty. The owner released the approvals; the upgrade, run from its preview
  at `ask` after an acknowledgement of the review records of A and B, replaced the installed helper and the manifest and updated
  the safe-git pin.
- Verification as run: in a scratch copy, the test failed before the fix (`b'' != b'held by the caller\n'`) and passed after. On
  the real tree after the upgrade, the safe-git suite: 740 tests, OK. `wb verify packages/workbench`: 14 modules. `wb check`: no
  problems. `wb run code-work check`: 161 plans, no problems.
- Not run: the Linux run.

### The plan as a whole

Each increment's recorded verification stands: no increment changed a file another changed, so nothing was rerun. The three
increments are committed as `7644241` (A), `931bab0` (B) and `2b763ca` (C). Nothing in the plan is left undone.
