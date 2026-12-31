# Three small fixes from the triage

Status: Completed
Created: 2026-12-31
Candidate: none (defects found by earlier reviews and confirmed by the triage of 2026-12-31)
Specs: todo-list

## Goal

Three defects that the triage of 2026-12-31 found still present are fixed, each with a test that shows it:

- three installer commands write the store's launcher for the given distribution, as every other command does;
- a drop that races another drop to create the drop log is no longer refused on macOS;
- the two ask-codex interrupt tests are skipped, not failed, when the runner ignores interrupts, as the ask-claude ones are.

## Scope

- **Increment A, the installer (outside `packages/`):**
  - `workbench/cli.py`, `_acknowledge`, `_enroll` and `_recover`: take the `distribution` that `main` was given, and pass
    `distribution or firstparty.default_distribution()` to `launch.install_wrapper`, as the other commands in the file do.
  - `tests/test_ack_recover_levels.py`, `go`: drop the patch of `firstparty.default_distribution` and the comment that explains it;
    and a test each for `acknowledge` and `recover` that the launcher names the distribution the command was given.
- **Increment B, the packages, in one release:**
  - `packages/workbench/groundwork/helper/todo`, `open_log`: when the creating open fails with "no such file", try it again, a
    bounded number of times with a short pause, as `shadow_store.py` does (`CREATE_TRIES`, `CREATE_PAUSE`); any other failure, and
    the last failed try, refuse as today.
  - A test of that retry in the groundwork todo tests, with the open made to fail first, and one that the bound holds.
  - `docs/specs/todo-list.md`, "The drop log": one sentence on the retry.
  - `packages/workbench/ask-codex/tests/test_askcodex_guards.py` and `test_askcodex_cleanup.py`: the interrupt tests skip when
    `SIGINT` is ignored, with the same check and comment as the ask-claude tests.
  - The installed copies and the manifest the owner's upgrade writes, and the shipped approval files the release writes.

## Non-goals

- Any other change to the launcher, to `open_log` or to the bridges.
- The other open items on the bridges' signals and on the launch interrupt path.
- A retry for any other file the todo helper creates.

## Assumptions and constraints

- `workbench/*.py` is imported by the hooks: the `cli.py` change is made as one edit per function, and each leaves the module
  importable.
- A write under `packages/` locks the tools until the owner releases the approvals: increment B is prepared in a scratch copy and
  applied in one pass; the owner runs the release, and the upgrade runs from its preview at `ask`.
- The drop-log race is a macOS behaviour that a test cannot make happen on demand; the test makes the open fail as macOS does, and
  the existing two-drops test stays as the check on the real file system.

## Completion criteria

1. `acknowledge`, `enroll` and `recover` write the launcher for the given distribution, and the levels test passes without the patch.
2. A drop whose first open of the drop log fails with "no such file" succeeds, and one that keeps failing is refused as today.
3. Under a runner that ignores `SIGINT`, the two ask-codex interrupt tests are skipped.
4. The tests named in each increment pass.

## Increments

### Increment A — The launcher for the given distribution

**Outcome:** the three commands pass the given distribution to the launcher check, and the test no longer patches around it.
**Dependencies:** none.
**Affected areas:** `workbench/cli.py`, `tests/test_ack_recover_levels.py`.
**Steps:**
1. Remove the patch from `go` in the levels test, and see the test fail as its comment says (a warning about another live
   workbench, or another failure that shows the cause).
2. Pass `distribution` from `main` into the three functions and on to `launch.install_wrapper`.
3. See the levels test pass.
**Verification:** `python3 -B -m unittest tests.test_ack_recover_levels tests.test_ack_recover_ask tests.test_enroll tests.test_recover`;
`python3 -B -m unittest discover -s tests -t tests -p 'test_cli.py'`; `python3 -B -m unittest discover -s tests -t tests -p 'test_launch.py'`;
`wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-three-small-fixes-from-the-triage#A`.

### Increment B — The drop log retry and the ask-codex interrupt skips

**Outcome:** the two package fixes are in the package, released and installed in this project.
**Dependencies:** A.
**Affected areas:** `packages/workbench/groundwork/helper/todo`, the groundwork todo tests, `docs/specs/todo-list.md`,
`packages/workbench/ask-codex/tests/test_askcodex_guards.py`, `packages/workbench/ask-codex/tests/test_askcodex_cleanup.py`,
`.workbench/`, `workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, write the retry tests and see them fail; then write the retry and see them pass.
2. In the scratch copy, run the two ask-codex test files under a runner that ignores `SIGINT` and see the interrupt tests fail;
   add the skip and see them skipped there, and pass under an ordinary runner.
3. Apply the package files in one pass and the spec sentence; the owner releases the approvals from the preview; run the upgrade
   from its preview at `ask`.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`;
`python3 -B -m unittest discover -s packages/workbench/ask-codex/tests -t packages/workbench/ask-codex/tests -p 'test_askcodex_*.py'`;
`wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-three-small-fixes-from-the-triage#B`.

## Verification for the plan as a whole

Each increment's recorded verification stands: B changes no file A changed, so nothing is rerun. No wider run is named: A changes
three call sites that only the commands they serve reach, and B changes one function of the todo helper and two test files.

## Risks and sensitive actions

- The `cli.py` edit is in a module the hooks import; a half-made edit would stop every tool. Each function is one edit.
- The package edit locks the tools until the owner releases the approvals; the owner runs that command.

## Review record

Increment A, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-02e9d9bbd10e997d`), 2 rounds of the bound 3. Round 1: one minor finding,
  applied: the new `recover` test had been inserted inside an existing test and taken its scratch-removal assertion. Round 2, on
  the final files: no findings, converged.
- Reviewer agent (`reviewer`, read only), 2 exchanges of 6. Round 1: no blocking findings; the Result was out of date after the
  amendment (now updated), and the same misplaced assertion. It found no way for a caller to point the launcher anywhere it could
  not before: `distribution` is set only by an in-process caller of `cli.main`, and a real run passes none. Round 2: no findings.
- Left for the owner: nothing.

Increment B, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-a57fa97bb9777b76`), 1 round of the bound 3: no findings, converged.
- Reviewer agent (`reviewer`, read only), 1 exchange of 6: no blocking findings. The retry opens the same fixed name with the same
  flags and folder; a link still fails with `ELOOP`, which is not retried, and the one-link check still runs on the descriptor;
  the skips are word for word the ask-claude ones. Noted, outside the plan's scope: `open_log` checks neither the owner nor the
  mode and sets no `O_CLOEXEC`, unlike the action-review store; it is on the owner's list.
- Left for the owner: removing the 3 stale approval records the release reported.

## Deferred work

None.

## Result

### Increment A

- Done in the tree: `_acknowledge`, `_enroll` and `_recover` in `workbench/cli.py` take the distribution `main` was given and pass
  `distribution or firstparty.default_distribution()` to the launcher check; the patch and its comment are gone from `go` in
  `tests/test_ack_recover_levels.py`.
- Step 1 did not fail as expected: with the patch removed the levels test still passed (`Ran 43 tests`, `OK`), because no test
  looks at the launcher or the warning. To show the defect, two tests were added in the same file, one for `acknowledge` and one
  for `recover`, that the launcher names the distribution the command was given. Both failed before the fix (the launcher named
  the real checkout) and pass after it. `enroll` needs a terminal and has no such test; its change is the same line.
- Verification as written, on macOS at `0eabe7b` plus the change: `tests.test_ack_recover_levels`, `test_ack_recover_ask`,
  `test_enroll` and `test_recover` ran 170 tests, OK; `tests.test_cli` and `tests.test_launch` did not load (`No module named
  'support'`): they import the test support by its bare name and load only with `tests` as the top-level directory. Run that
  way (`python3 -B -m unittest discover -s tests -t tests -p 'test_cli.py'`, and the same for `test_launch.py`): 36 and 101 tests,
  OK. `wb check`: no problems; `wb run code-work check`: no problems (159 plans).
- Stopped there: the verification line as first written failed on those two loads. On the owner's word the plan was amended (the
  two loads in the `discover -s tests -t tests` form, and the two new tests named in Scope) and approved again at `ask` (region
  `ac12302f1b3b…`). The amended lines had all passed on the same files, so they were not rerun.
- After the engine's round 1: the new `recover` test had been inserted inside an existing one and taken its scratch-removal
  assertion; the assertion is back where it was. The four level, ask, enroll and recover modules then ran 170 tests, OK.
- Committed as `6eb0fc2`.

### Increment B (done)

- Built in a scratch copy: `open_log` tries a create that fails with "no such file" again, up to `CREATE_TRIES` (20) opens
  `CREATE_PAUSE` (5 ms) apart; three tests in `test_todo_drop.py` (`TheLog`): a create answered twice with "no such file"
  succeeds on the third open; a log that keeps failing is refused after exactly `CREATE_TRIES` opens and keeps the item; another
  failure is not tried again. The first two failed before the retry (one open, then refused), the third passed (it guards the
  behaviour that exists). The groundwork todo tests with `-W error` then ran 333, OK, in the scratch copy.
- The real race: the existing two-drops test, run 300 times in one process, failed 22 times on the code before the change and 0
  times on the changed code.
- The two ask-codex interrupt tests, run under a runner that ignores `SIGINT`, failed before the skip and were skipped after it
  (19 tests, OK, 2 skipped). The whole ask-codex suite cannot run in the scratch copy, which lacks the other packages; on the real
  tree before the change it ran 122, OK.
- `docs/specs/todo-list.md`, "The drop log": the retry sentence.
- The four package files were copied in one pass. The owner released the approvals (digest `ff4cac3a793e30b1ef027bfbd92169bc`,
  15 approvals, 3 stale records reported); 14 review-engine record paths were acknowledged at `ask` (digest
  `bc54d6ecc1acbab3019920b18c082e65`); the upgrade ran at `ask` (digest `a7aefbdd41c6c429b391aa7d21adc7cb`): the installed todo
  helper, the manifest and the `todo` pin.
- Verification as run on macOS at `6eb0fc2` plus the change, on the real tree after the upgrade: groundwork `test_todo_*.py` with
  `-W error`: `Ran 333 tests`, `OK`; ask-codex `test_askcodex_*.py`: `Ran 122 tests`, `OK`; `wb verify packages/workbench`: the 14
  modules; `wb check`: no problems; `wb run code-work check`: no problems (159 plans).
- Not run: Linux.

### The plan as a whole

Each increment's recorded verification stands: B changed no file A changed, so nothing was rerun. Completed in `6eb0fc2` (A) and
`98840f9` (B).
