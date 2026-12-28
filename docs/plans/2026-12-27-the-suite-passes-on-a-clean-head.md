# The whole test suite passes on a clean HEAD

Status: Completed
Created: 2026-12-27
Candidate: none (a correction: 47 tests fail and 1 errs on a clean checkout at `40d4ba2`, so no plan's verification can lean on the rest of the suite)
Specs: module-boundary

## Goal

`python3 -B -W error tests/run_all.py` passes on a clean checkout on macOS, and the plan asks the owner for the same run on Linux.
A run on 2026-12-27 at `40d4ba2` gave 47 failures and 1 error in four causes, besides the flaky tests; when the plan is done, these hold:

- the boundary scan covers the installer with exact exceptions, as decision
  `2026-12-27-the-boundary-scan-covers-the-installer-with-exact-exceptions` says (3 failures);
- the action-review tests and the shipped test-set tool build their scratch package again, now that `safe-git` declares a status
  line (41 failures and 1 error, a regression of plan `2026-12-22-module-hook-rendering`);
- no test reads the owner's own launcher or the owner's secret-scan setting (3 failures);
- the flaky tests on the owner's list are each fixed, or diagnosed and recorded, and the two that are deterministic are fixed.

## Scope

- `tests/test_boundary.py`, `tests/test_run.py`, the docstring of `workbench/agent_gate.py`, `docs/specs/module-boundary.md`.
- `tests/test_ack_recover_ask.py`, and the test support it uses if the fix belongs there.
- Package tests, in one package pass:
  - `packages/workbench/action-review/tests/test_actionreview_dangerous.py` and `test_actionreview_rules.py`;
  - `packages/workbench/ask-claude/tests/test_askclaude_guards.py`;
  - `packages/workbench/safe-git/tests/test_safegit_advise.py`;
  - `packages/workbench/groundwork/tests/test_groundwork_module.py`;
  - the shipped approvals the owner's release writes, and the tracked `.workbench/` files.
- Diagnosis of the flaky tests: the hook-store threaded writers test, the todo two-drops test, and the process left by
  `tests/test_launch.py` or `tests/test_wbkit_identity.py`.

## Non-goals

- Restoring the boundary rule for tests, or moving `CLAUDE_ENV_FILE` and the engine's folder name into module declarations; the
  decision keeps that open as later work.
- Any change to installer or helper behaviour. Only tests, one docstring and the specs change. A flaky test whose cause is in
  product code is recorded, not fixed here.
- A run with `packages/` emptied; the decision's consequences name it, and it stays for later.
- The Linux run itself, which is the owner's.

## Assumptions and constraints

- The decision record is accepted before increment A starts. If the owner declines it or changes it, this plan is revised.
- A write under `packages/` locks the edit tools until the owner releases the approvals, upgrades and rerenders. So every package
  edit is in increment C, built and tested in a scratch copy and applied in one pass.
- The `code-work` module's declaration and helper do not change, so this plan's approval holds after the owner's upgrade.
- The whole-suite run takes about 25 minutes on the owner's Mac (409 s for `tests/`, the rest in the packages, on 2026-12-27).

## Completion criteria

1. `tests/test_boundary.py` scans `workbench/` only, allows exactly the (path, word) pairs the decision lists, fails on a hit no pair
   covers and on a pair that matches nothing; `tests/test_run.py` takes the same rule; `workbench/agent_gate.py` names no harness.
2. `tests/test_ack_recover_ask.py` passes whatever launcher the owner's home holds.
3. The action-review package tests pass, including the 29 dangerous cases and the test-set tool's tests, and the secret-scan test
   passes whatever setting the owner's home holds.
4. The ask-claude interrupt test is skipped when the runner ignores SIGINT; the safe-git advise submodule test records through a
   program git would run; the groundwork module test turns off git maintenance before it plants its program.
5. For each of the three flaky tests, the plan's Result records how many runs were made, whether it failed, and the cause or that
   none was found; a cause outside `packages/` with a test-only fix is fixed.
6. `python3 -B -W error tests/run_all.py` passes on macOS at the end, and `module-boundary.md` says what the scan covers.

## Increments

### Increment A — The boundary scan covers the installer, with exact exceptions

**Outcome:** completion criterion 1 holds and `module-boundary.md` says so.
**Dependencies:** the decision record is accepted.
**Affected areas:** `tests/test_boundary.py`, `tests/test_run.py`, `workbench/agent_gate.py` (docstring only),
`docs/specs/module-boundary.md`.
**Steps:**
1. Write the tests first and see them fail: an installer line with a listed (path, word) pair passes; the same word in another
   installer file fails; a pair that matches nothing fails; a hit under `tests/` is not reported. Run them on a temporary tree with
   made-up words, as the existing scan tests do.
2. Change `scan` and its callers: `SCANNED` is `workbench` alone, the two conformance exemptions go, and a list of (path, word,
   decision) pairs replaces them. Replace the test of the two exemptions with one that each pair still matches.
3. Give the command scan of `tests/test_run.py` the pair for `workbench/reviewrecords.py`.
4. Reword the docstring of `workbench/agent_gate.py` so it names no harness, in one edit that leaves the module importable.
5. Update `module-boundary.md`: the installer's tests section and the boundary test's criterion.
**Verification:** `python3 -B -m unittest tests.test_boundary tests.test_run tests.test_agent_gate`, and `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-27-the-suite-passes-on-a-clean-head#A`.

### Increment B — The acknowledge and recover tests do not read the owner's launcher

**Outcome:** completion criterion 2 holds.
**Dependencies:** none.
**Affected areas:** `tests/test_ack_recover_ask.py`, and the test support it uses if the launcher path comes from there.
**Steps:**
1. Find where the warning "the `wb` launcher names the workbench in ..." reads its launcher from in these two tests, and confirm
   it is the owner's real one.
2. Point the tests at a launcher in their temporary home, as other launcher tests do, and see both pass. Then put a launcher that
   names another workbench into the real-looking place the tests used, in a temporary home, and see them still pass.
**Verification:** `python3 -B -m unittest tests.test_ack_recover_ask`, and `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-27-the-suite-passes-on-a-clean-head#B`.

### Increment C — The package tests pass, in one package pass

**Outcome:** completion criteria 3 and 4 hold.
**Dependencies:** none.
**Affected areas:** in `packages/workbench/`:
- `action-review/tests/test_actionreview_dangerous.py` and `action-review/tests/test_actionreview_rules.py`;
- `ask-claude/tests/test_askclaude_guards.py` and `ask-claude/tests/test_askclaude_cleanup.py`;
- `safe-git/tests/test_safegit_advise.py`;
- `groundwork/tests/test_groundwork_module.py`.

Outside the packages:
- the shipped approvals the owner's release writes;
- the tracked `.workbench/` files of this clone.
**Steps:**
1. In a scratch copy of the tree:
   - leave `status_line` out of the copy of the `safe-git` declaration that the dangerous cases install, as `provides` already is,
     with the reason in a comment; see the 41 tests and the error pass;
   - find where the rules test reads a secret-scan setting from the owner's home, point it at its temporary home, and see it pass;
   - skip the two ask-claude interrupt tests, in the guards and the cleanup tests, when `signal.getsignal(signal.SIGINT)` is
     `SIG_IGN`;
   - give the safe-git advise submodule test a clean filter in the inner repository as its recorder, and see the recorder fire
     when the runner's guard is taken away in a throwaway check;
   - in the groundwork module test, turn off `maintenance.auto` in the test repository before the program is planted.
2. Run each changed package's tests in the copy, then apply the copy to the tree in one pass.
3. The owner's steps: `wb release-approvals`, then `wb upgrade`, then `wb rerender`, in this clone.
**Verification:** in the copy and again after the owner's steps,
`python3 -B -m unittest discover -s packages/workbench/<package>/tests -t packages/workbench/<package>/tests` for `action-review`,
`ask-claude`, `safe-git` and `groundwork`; and `wb check`.
**Evidence:** the local commit, with the trailer `Plan: 2026-12-27-the-suite-passes-on-a-clean-head#C`. The shipped approvals and
the tracked `.workbench/` files go in a commit of their own.

### Increment D — The flaky tests are diagnosed

**Outcome:** completion criterion 5 holds.
**Dependencies:** C, so the packages are in their final state.
**Affected areas:** this plan's Result; a test file outside `packages/` if a test-only fix is found there.
**Steps:**
1. Run the hook-store threaded writers test 30 times alone and 5 times within the action-review package run; record failures
   and their output.
2. Run the todo two-drops test 50 times; record failures and their output.
3. Run `tests/test_launch.py` and `tests/test_wbkit_identity.py` each alone, and list the processes their run leaves behind.
4. For each, record the runs made, the failures seen and the cause, or that none was found. Fix a cause whose fix is a test outside
   `packages/`. Record any other fix for later.
**Verification:** the runs of steps 1 to 3, as recorded; and `wb check` if a file outside the plan changed.
**Evidence:** the local commit, with the trailer `Plan: 2026-12-27-the-suite-passes-on-a-clean-head#D`.

## Verification for the plan as a whole

- Each increment's recorded verification still stands unless a later increment changed its inputs; only C changes package files,
  and A, B and D change none.
- At the end, `python3 -B -W error tests/run_all.py` on macOS. It is wider than any increment on purpose: the plan's purpose is
  that the whole suite passes. Then the plan asks the owner to run the same command on Linux.

## Risks and sensitive actions

- C writes under `packages/`, which locks the edit tools until the owner releases the approvals, upgrades and rerenders.
- A weakens a guard: installer tests may now name real modules, and nothing catches one that should use a made-up module. The
  decision records it.
- The whole-suite run takes about 25 minutes and starts many git and Python processes; D looks for one that is left behind.
- No security review is asked for: no installer or helper behaviour changes, only tests, one docstring and specs.
- No push.

## Review record

Increment A:

- Reviewer: the `reviewer` agent (read-only). 4 rounds, the fourth past the cap of 3 on the owner's word; 4 exchanges of 6; no
  blocking findings in any round.
  - Round 1, applied: a pair counted as stale with `packages/` emptied (F1), and file and directory name hits not read as
    hits (F2). Recorded for later: `review-profiles.md` still says the boundary test allows no exemption (F3).
  - Round 2, applied: the round-1 fix let a pair whose module was renamed go unreported; the skip moved to the repository
    test and applies only when no module is declared at all.
  - Round 3: no findings.
  - Round 4, after the engine's round-3 fix: one finding, not blocking, deferred: the emptied-packages criterion near the
    middle of `module-boundary.md` is not qualified the way the later one now is. The two do not conflict with the decision;
    applying it would have needed rounds past the extended cap.
- Engine, `gpt-5.6-terra`, at head `40d4ba2`:
  - round 1: converged, one minor finding (the same as reviewer F2), applied;
  - round 2: converged, no findings;
  - round 3, after the reviewer's round-2 fix: not converged, one finding, applied: two older statements in
    `module-boundary.md` (the installer-tests item of its decisions list, and the emptied-packages criterion) still said
    installer tests use synthetic modules only.
  - the owner extended the bound to 4 (digest preview, then extend);
  - round 4, on the final files: converged, no findings.
- Outcome: both reviewers saw the final files; nothing blocking is open.

Increment B:

- Reviewer: the `reviewer` agent (read-only). Round 1, no blocking findings: the premise of step 1 was wrong (recorded in the
  Result), and the new comment in `go` described the chain loosely (applied). Round 2, on the final file: no findings.
  2 rounds of 3, 2 exchanges of 6.
- Engine, `gpt-5.6-terra`, at head `89cd86c`: round 1 converged, no findings; round 2, on the final file, converged, no
  findings.

Increment C:

- Reviewer: the `reviewer` agent (read-only). Round 1, on the copy's five files: nothing blocking; the sibling cleanup test
  (confirmed by a run, then added by the owner), the throwaway check's description and the groundwork wording (both applied
  in the Result). Round 2, on the six final files in the tree: nothing blocking; the ask-codex interrupt tests (recorded
  for later), the unidentified groundwork failure and the per-call mechanism (both recorded in the Result). 2 rounds of 3,
  2 exchanges of 6.
- Engine, `gpt-5.6-terra`, at head `2c5dbea`: round 1 not converged, one finding, rejected: it asked for a control inside
  the submodule test that runs with the guard taken out; the plan asks for that as a throwaway check, which was run. Round
  2 converged, no findings.

Increment D:

- Reviewer: the `reviewer` agent (read-only). Round 1: one blocking finding, the Result not yet written (applied); the
  launch leftover worded as an installer cause beyond the evidence (applied); whether the macOS git shim forks, which
  would make the identity fix hide a product limit (checked: it does not fork); the identity test asserts the error, not
  that nothing is left (not acted on, outside the step).
  Round 2, on the same test file and the written Result: nothing blocking; the identity run counts, the names of the two
  hook-store tests and one long line in the Result (all applied, in the Result only). 2 rounds of 3, 2 exchanges of 6.
- Engine, `gpt-5.6-terra`, at head `43b3157`: round 1 not converged, one finding, the same as the reviewer's blocking one,
  applied. Round 2 converged, no findings.

## Deferred work

- Restoring the boundary rule for tests and moving the installer's two module words into declarations, if the owner wants it.
- A run of the installer's tests with `packages/` emptied.

## Result

Increment A, at head `40d4ba2`:

- Done: `tests/test_boundary.py` scans `workbench/` only, with three exact (path, word) pairs, each naming its decision; a
  pair outside the scanned tree is refused and a pair that matches nothing fails, unless no module is declared at all.
  The conformance exemptions and their tests are gone. `tests/test_run.py` has the same rule with the one pair for
  `reviewrecords.py`. The `agent_gate.py` docstring names no harness. `module-boundary.md` says the scan reads the
  installer only, and that synthetic modules in tests are advice (four places).
- Verification as run: `python3 -B -m unittest tests.test_boundary tests.test_run tests.test_agent_gate` ran 133 tests, OK
  (3 of them failed at `40d4ba2`, and each new test failed before its code); `wb check`: no problems.
- Not run: a run with `packages/` emptied (deferred work).
- Not done, recorded for later: two other documents that still cite the old rule, and the qualification of one
  emptied-packages criterion (review record).

Increment B, at head `89cd86c`:

- Step 1 found a different cause than the plan expected: no test read the owner's launcher. The launcher is the test's own
  store's `bin/wb`. `acknowledge`, `enroll` and `recover` write it for the default distribution, the real checkout, while every
  other command uses the distribution `cli.main` is given; the test's distribution has no `__main__.py`, so its launcher read
  as dead and was repointed at the checkout, and the next `preview` warned that it names another workbench.
- Done: `Base.go` in `tests/test_ack_recover_levels.py`, the support the two tests use, patches the default distribution to
  the test's own for the call. The installer is not changed (a non-goal); passing the given distribution through those
  three commands is recorded for later.
- Verification as run: `python3 -B -m unittest tests.test_ack_recover_ask` ran 42 tests, OK (2 failed at `89cd86c`);
  `tests.test_ack_recover_levels` with it 85 OK; `tests.test_release_ask`, which shares the base, 37 OK; `wb check`: no
  problems. Step 2's second check, run with HOME set to a scratch home holding a launcher that names another workbench:
  42 OK and that launcher unchanged. It shows only that HOME is not read, which the cause above already implies; it is
  not the evidence of the fix.

Increment C, at head `2c5dbea`:

- Made first in a scratch copy, where the four package runs passed: ask-claude 84, safe-git 739, groundwork 582,
  action-review 1136 (42 failures and 1 error at HEAD). Run with interrupts ignored, a second interrupt test, in
  `ask-claude/tests/test_askclaude_cleanup.py`, failed the same way at HEAD and in the copy. The owner added that file to the
  increment and approved the amended plan on 2026-12-28.
- Done, in six test files and no helper:
  - the dangerous cases leave `status_line` out of the installed `safe-git` declaration, as they do `provides`;
  - the rules test points HOME at a temporary home with an empty store, since the secret-level reader reads the owner's home;
  - the two ask-claude interrupt tests skip when the runner ignores SIGINT;
  - the safe-git submodule test adds a clean-filter recorder in the inner repository, on a file that must be read again;
  - the groundwork module test passes `-c maintenance.auto=false -c gc.auto=0` on every git call it makes, not as
    repository configuration: no automatic maintenance can start from the test's own commits. The cause was diagnosed from
    the failure's timing, not reproduced.
- Throwaway check, in the copy: with the `_tree_state` guard of the safe-git helper replaced by a false condition, the
  submodule test fails because the recorder fired; with the guard in place it passes; the helper was restored. Before, my
  check of plain `git status` showed only that git enters the submodule, not that the advisor's guard is what stops it.
- Applied to the tree in one pass, after a check that only these six files differed; then the owner's release, upgrade and
  rerender.
- Verification as run, in the tree: ask-claude 84 OK; safe-git 739 OK; action-review 1136 OK; groundwork first run 582
  with 1 failure whose test name the run did not keep, then 9 full runs OK, and `test_groundwork_module` alone 30 runs, 0
  failures. The failure is unidentified; the known two-drops race in this package is the likely cause, not shown.
  `wb check`: no problems. In the copy with the same files, ask-claude with interrupts ignored: 84 OK, 2 skipped.
- Not done, recorded for later: the same two interrupt tests in ask-codex, found by reading, not seen failing.

Increment D, at head `43b3157`:

- Step 1, the hook-store threaded writers tests, `test_writers_in_threads_do_not_interleave_their_rows` and
  `test_writers_that_make_the_same_new_file_at_the_same_moment_all_get_their_row_in`: in the scratch copy, 30 runs alone
  of each, no failure; in the tree, 5 runs of the whole action-review package, 1136 tests OK each time. No failure seen,
  so no cause found.
- Step 2, the todo two-drops test: in the scratch copy, 1 failure in 50 runs; in 600 more runs with each thread's result
  kept, 36 failures, each a drop refused because opening the drop log with create failed with "No such file or directory"
  while the log was being created by another drop. The cause is in the todo helper (`open_log`), a package file, not the
  test, so it is recorded for later.
- Step 3, each module run alone in the tree, listing the new processes reparented to PID 1, and their children, 2 and 12
  seconds after the run (macOS Spotlight workers, which appear there too, left out):
  - `tests/test_wbkit_identity.py`: 1 run before the fix, 45 tests OK and a `sleep 30` left behind. Cause: the timeout
    test's stand-in for git is a shell that runs `sleep 30` as its child; `identity` kills the program it started, the
    shell, and the sleep runs on. A real `git config` starts no such child, and the macOS `/usr/bin/git` shim replaces
    itself with the real git (a git started through it that waits on input had the same process ID and no child). Fixed
    in the test: the stand-in runs `exec sleep 30`, so it is itself the run that does not end. 1 run after the fix: 45
    OK, nothing left.
  - `tests/test_launch.py`: 101 tests OK in each of 2 runs, and a `sleep 60` left behind each time, from
    `CapturedTest.test_an_interrupt_while_reading_stops_the_helper`, which leaves it in each of 2 runs alone too. With `os.killpg`
    logged, the run sent SIGKILL once to the helper's group, and the surviving sleep was a member of that group. A plain
    subprocess reproduction of the same shell text, killed right after its first output or 0.2 seconds later, left no
    child in 40 runs. The cause is not established: a group kill should stop every member that exists, so the evidence
    points to a fork in flight or a kernel race, not to wrong logic in `workbench/launch.py`. Running the helper's
    sleep with `exec` would likely stop the leak but would remove the child whose stopping the test covers, so the test
    is left as it is, and the leftover is recorded for later.
- `wb check`: no problems.
- After the commit, looking for the processes that once ran for days (a `yes` loop and a shell): `tests/test_fetch.py` and
  `tests/test_approvalcmd.py`, whose fake programs run `yes`, each run alone, left nothing. The launch test whose helper
  ignores TERM, INT and HUP and loops forever left nothing when the test runner's whole group was killed with SIGKILL at
  1.7, 1.9, 2.1 and 2.3 seconds into it. Neither was reproduced; the item stays open for later.

Whole plan, at head `8bc32d2`:

- `python3 -B -W error tests/run_all.py` on macOS, Python 3.15.0, git 2.54.0 (Apple Git-157): 9803 tests in 15 roots, OK
  (2 skips in the installer tests and 2 in code-work; none in ask-claude, so its interrupt tests ran), exit 0.
- Each increment's recorded verification stands: only C changed package files, and D's one test edit is in a module the
  whole run covers.
- That macOS run had no terminal on its standard input. Run from a terminal, it does not finish: see the Linux run.
- The owner's run of the same command on Linux (ned), at `3e1330b`, Python 3.14.4, git 2.53.0, umask 0002, from a
  terminal: 9803 tests in 15 roots, FAILED in the installer tests (1 failure, 3 skips); every package root OK. Two
  defects, not fixed by this plan:
  - `test_a_submodule_is_not_entered`, changed in C, hung for 3 h 41 min: the `git add` its setup runs in the submodule
    starts the file system monitor recorder, whose `cat` reads the terminal it inherits. Seen with `pstree` and
    `/proc/<pid>/fd` over ssh; the run went on once the owner typed end of input, and safe-git then passed (739 tests,
    1 skip, 13399.6 s). C's verification ran with no terminal, so it did not show this.
  - `test_install.ProfileDefaultInstall.test_the_file_is_not_world_readable_beyond_the_stores_own_rules` failed: the
    profile file was written with mode 0o664. The test assumes a umask of 022; whether the installer should set the mode
    itself is not settled.
- The plan's outcome, a suite that passes on a clean HEAD, holds on macOS without a terminal only.
