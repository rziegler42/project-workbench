# The whole test suite passes from a terminal on macOS and Linux

Status: Completed
Created: 2026-12-28
Candidate: none (a correction: the owner's run on Linux at `3e1330b` hung in one test and failed one other, so the previous plan's outcome held only on macOS with no terminal)
Specs: none

## Goal

`python3 -B -W error tests/run_all.py` passes, and finishes, when it runs with a terminal on its standard input, on macOS and on
Linux. The owner's run on ned at `3e1330b` (Linux, Python 3.14.4, git 2.53.0, umask 0002) showed two defects and some noise:

1. `test_a_submodule_is_not_entered` of the safe-git advise tests hangs: the `git add` its setup runs in the submodule starts
   the file system monitor recorder, whose `cat` reads the terminal it inherits through the test's `git()` helper
   (`packages/workbench/safe-git/tests/support_git.py`). Reproduced on macOS on 2026-12-28 at `5ddd870`: the module alone, under a
   pseudo-terminal that types nothing, stopped at that test until a 90 s limit.
2. `test_install.ProfileDefaultInstall.test_the_file_is_not_world_readable_beyond_the_stores_own_rules` fails under a umask of
   0002: the profile file is written with mode 0o664. The store's rule is that its directories are exactly 0700 and that files
   and deeper directories take the process umask (`workbench/store.py`, module docstring and `_check_directory`), so the file is
   out of reach of other users either way. The test assumes a umask of 022.
3. Three test helpers open a file and leave it to the collector, which prints `ResourceWarning` as an ignored exception under
   `-W error`: `wait_for` in `tests/test_launch.py`, `run_in_shell` in the action-review label tests and `untouched` (and one
   check after it) in the safe-git digest tests. They do not fail the run.

## Scope

- The safe-git test helper's git gets no standard input.
- The profile mode test sets the umask it assumes, for its own run.
- The three helpers close what they open.

## Non-goals

- No change to the installer or the store: the file mode follows the store's documented rule. A fixed mode for files in the
  store would be a design change for its own plan.
- No other test is changed unless the whole run under a terminal shows another hang or failure; such a finding stops the plan
  and goes to the owner.
- The flaky tests and the launch leftover recorded by the previous plan stay out.

## Assumptions and constraints

- A terminal is reproduced with a pseudo-terminal that holds standard input open and types nothing, written with Python's `pty`
  module in the agent's scratch directory. The system `script` command is not enough on macOS: when its own input ends it
  passes end of input to the child.
- The owner allowed the agent to run tests on ned, in the project folder there.
- A writes under `packages/`: the edit tools lock until the owner releases the approvals, upgrades and rerenders. B changes no
  package file.

## Completion criteria

1. `test_safegit_advise` passes under a pseudo-terminal that types nothing, on macOS and on ned, where before A it hung.
2. `test_install` passes on ned with its umask of 0002, and on macOS.
3. The modules of the three helpers print no `ResourceWarning` under `-W error`.
4. `python3 -B -W error tests/run_all.py` under such a pseudo-terminal finishes and passes on macOS and on ned.

## Increments

### Increment A — The package tests read no terminal and close their files

**Outcome:** the safe-git tests' git never reads the terminal, and the safe-git digest and action-review label tests close the
files they read.
**Dependencies:** none.
**Affected areas:** `packages/workbench/safe-git/tests/support_git.py`, `packages/workbench/safe-git/tests/test_safegit_digest.py`,
`packages/workbench/action-review/tests/test_tools_label.py`; the approvals the release writes.
**Steps:**
1. Before any change, run `test_safegit_advise` under the pseudo-terminal with a limit and see it time out at the submodule test.
2. Give `git()` in `support_git.py` `stdin=subprocess.DEVNULL`, with a comment saying why.
3. Read the files in `untouched` and the check after it in `test_safegit_digest.py`, and in `run_in_shell` in
   `test_tools_label.py`, inside a `with` block.
4. Prepare the three edits in a scratch copy, check them there, and apply them in one pass; then the owner releases the
   approvals, upgrades and rerenders.
**Verification:** in the tree after the release: `python3 -B -m unittest discover -s packages/workbench/safe-git/tests -t packages/workbench/safe-git/tests`
and the same for `packages/workbench/action-review/tests`, each under the pseudo-terminal, with no `ResourceWarning` in their
output; `test_safegit_advise` alone under the pseudo-terminal on ned; `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-28-the-suite-passes-from-a-terminal-on-macos-and-linux#A`,
holding the three files and the approvals the release wrote.

### Increment B — The installer tests hold under any umask and close their files

**Outcome:** the profile mode test passes under a umask of 0002, and `wait_for` closes what it reads.
**Dependencies:** none.
**Affected areas:** `tests/test_install.py`, `tests/test_launch.py`.
**Steps:**
1. Run the profile mode test on ned and see it fail with 0o664.
2. In that test, set the umask to 022 around the install with `os.umask`, restore it in a cleanup, and say in a comment that
   the store leaves a file's mode to the umask inside its 0700 directories.
3. Read the file in `wait_for` of `tests/test_launch.py` inside a `with` block.
**Verification:** `PYTHONPATH=tests:. python3 -B -W error -m unittest test_install test_launch` on macOS and on ned, with no
`ResourceWarning` in the output.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-28-the-suite-passes-from-a-terminal-on-macos-and-linux#B`.

## Verification for the plan as a whole

- Each increment's recorded verification stands unless a later increment changed its inputs; A and B touch different files.
- At the end, `python3 -B -W error tests/run_all.py` under the pseudo-terminal, on macOS and on ned. It is wider than either
  increment on purpose: the plan's purpose is a whole suite that finishes from a terminal, and only the whole run shows whether
  another test reads the terminal.

## Risks and sensitive actions

- A writes under `packages/`, which locks the edit tools until the owner releases the approvals, upgrades and rerenders.
- Each whole run takes about 25 minutes and starts many git and Python processes. The pseudo-terminal wrapper kills its process
  group at its limit, so a hang ends the run rather than leaving it.
- The runs on ned are over ssh, in the project folder there, which the owner allowed; they change no tracked file.

## Review record

### Increment A

- `reviewer` agent, one exchange of 6: no blocking finding. Applied: the manifest the upgrade changed is named in the Result and
  the commit (F1). The helper's own `run` in `safe-git` starts git with the standard input it inherited, unlike `run_capped`: a
  product change, which the Non-goals keep out, so it went to the owner's todo list (F6). The other findings confirmed the edits:
  no test relies on `git()` passing input, the assertions read the same, and the approvals agree with the manifest.
- Review engine (`gpt-6.1-terra`), round 1 of bound 3 at head `5ddd870`: no findings, converged.

### Increment B

- `reviewer` agent, one exchange of 6: no blocking finding, nothing applied. Noted: with the umask fixed, the assertion catches
  a mode the installer sets looser itself, and no longer a umask that would leave the file open, which is the store's rule
  (F1); the umask is set for the whole test, not only around the install, which changes nothing the test checks, because
  `with_bridges` sets its modes with `chmod` (F2). Confirmed: the cleanup restores the earlier umask, nothing in the install
  starts a thread or a child, and `wait_for` reads the file twice as before.
- Review engine (`gpt-6.1-terra`), round 1 of bound 3 at head `d46a49d`: no findings, converged.

## Deferred work

- Whether files in the guarded store should get a fixed mode rather than the umask: a design question, not raised by any
  failure once the test sets its umask.

## Result

### Increment A

- Done: `git()` in `support_git.py` passes `stdin=subprocess.DEVNULL`, with a comment; `untouched` and the check after the
  refusal in `test_safegit_digest.py`, and `run_in_shell` in `test_tools_label.py`, read inside a `with` block. Prepared and
  checked in a scratch copy, applied in one pass. The owner released the approvals (15 written, 3 stale records named) and
  upgraded; the upgrade changed `.workbench/manifest.json`. On the owner's word the 3 stale approval directories were removed
  through the remove preview.
- Before the change, at `5ddd870`: `test_safegit_advise` alone, under a pseudo-terminal that types nothing, timed out at the
  submodule test, on macOS (90 s limit) and on ned in a throwaway copy of its HEAD (60 s limit).
- Verification as run, on macOS, Python 3.15.0, git 2.54.0 (Apple Git-157), in the tree after the release, each under the
  pseudo-terminal with `-W error`: safe-git tests 739 OK, action-review tests 1136 OK, no `ResourceWarning` in either output.
  `wb check`: no problems. On ned (Linux, Python 3.14.4, git 2.53.0), in a throwaway copy of its HEAD with the three files,
  removed afterwards on the owner's word: `test_safegit_advise` 24 tests OK in 1.9 s, no `ResourceWarning`.
- Not run: the whole suite, which is the plan's close.
- Committed as `1030b83`; the 3 deleted approval records, which no review can read, as `d46a49d` with the same trailer.

### Increment B

- Done: the profile mode test sets the umask to 022 with `os.umask` and restores it in a cleanup, with a comment naming the
  store's rule; `wait_for` in `tests/test_launch.py` reads through `read_closed`, which closes the file, twice as before.
- Before the change, on ned at its HEAD `3e1330b`, umask 0002: the profile mode test alone failed with `0 != 16 : 0o664`.
- Verification as run: `PYTHONPATH=tests:. python3 -B -W error -m unittest test_install test_launch` on macOS (Python 3.15.0,
  umask 022): 146 OK, no `ResourceWarning`; the same on ned in a throwaway copy of its HEAD with the two files, removed
  afterwards: 146 OK, no `ResourceWarning`, umask 0002. Also on macOS under `umask 002`: `test_install.ProfileDefaultInstall`
  11 OK.
- Committed as `d6a0ff9`. On the owner's word, `3e1330b..d6a0ff9` was pushed to origin main and ned pulled it.

### Whole plan, at head `d6a0ff9`

- `python3 -B -W error tests/run_all.py` under the pseudo-terminal that types nothing:
  - ned (Linux, Python 3.14.4, git 2.53.0, umask 0002), in its project folder: 9803 tests in 15 roots, OK, exit 0, no
    `ResourceWarning`, in about 6.5 minutes (safe-git 739 OK in 58 s). The first try, from a plain ssh command, failed two doctor
    tests that expect `wb` on PATH, which that shell lacked; with the owner's PATH set as the owner's shell sets it, it passed.
    The PATH dependence went to the owner's todo list.
  - macOS (Python 3.15.0, git 2.54.0, Apple Git-157): 9802 of 9803 passed and no `ResourceWarning`; groundwork failed
    `test_todo_drop.TheLog.test_two_drops_at_once_leave_two_whole_lines`, one of 20 concurrent drops leaving no log line: the
    known drop-log race, which the Non-goals keep out. The groundwork root alone under the pseudo-terminal, once: 582 OK.
- Each increment's recorded verification stands: A and B touch different files, and the whole runs cover both.
- Completion criteria 1 to 3 hold. Criterion 4 holds on ned; on macOS it holds but for the known flaky drop test.
