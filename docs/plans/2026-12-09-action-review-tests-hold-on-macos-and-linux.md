# Make the action-review tests hold on macOS and on Linux

Status: Completed
Created: 2026-12-09
Candidate: none (corrections to completed work, found by the full suite on this machine)
Specs: action-review.md

## Goal

The owner develops on macOS and on Linux, and the tests must pass on both. The full suite ran on a clean copy of HEAD
`f6047b9` on this macOS machine (Python 3.14, Darwin 25.6.0) over 9,165 tests in 15 roots and had four failures. One of them is
a macOS difference in the action-review tests. Three come from the installer boundary rule and are not about a platform.
Earlier, one thread test in the same root failed once and passed alone.

When this plan is done:

- the action-review launcher environment test passes on this machine, with the same exact assertion, and is written to be
  neutral to the platform; that it holds on Linux is not verified by this plan;
- the thread test `test_writers_in_threads_do_not_interleave_their_rows` is either explained and fixed with a test that fails
  without the fix, or recorded as not reproduced after a stated bounded attempt;
- the Linux runs that this plan does not make are listed as deferred work and are not claimed as verified.

## Scope

- Increment A: `packages/workbench/action-review/tests/test_hook_shadow_hook.py`, its fake program's recorder
  (line 52) and the one test `Launcher.test_the_environment_holds_exactly_path_home_and_lang`.
- Increment B: an investigation of the intermittent failure of `test_writers_in_threads_do_not_interleave_their_rows` in
  `packages/workbench/action-review/tests/test_hook_store.py`, with a fix only if a cause is found.

## Non-goals

- The three installer boundary failures (`test_run.TheInstallerNamesNoModuleCommand.test_no_installer_source_names_a_module_command`
  and the two `test_boundary.Repository` tests). They come from newer installer files that name modules, they fail on Linux
  too, and they need the owner's decision first: move the names out of the installer, or widen the exempt list by a new
  decision record. They are on the todo list.
- Any change to the shadow hook's program and store (`packages/workbench/action-review/hook/` and `helper/`), except as increment B allows. The program passes the right
  environment; the test is what assumes a platform.
- Running any test on Linux. The owner has deferred it.
- A skip on one platform, a retry or a longer timeout added to make a test pass. A test is made correct on both platforms;
  a failure is explained or left recorded.

## Assumptions and constraints

- Python standard library only; tests with `unittest`. The documented per-root command is
  `python3 -B -m unittest discover -s <root>/tests -t <root>/tests`; the action-review tests import
  `from tests import support_helpers`, so the plan's runs use the form the earlier full run used and name it in each increment.
- Observed on 2026-12-08 (macOS, Darwin 25.6.0): the system gives every process the variable `__CF_USER_TEXT_ENCODING`, so the
  fake `wb` records it although the hook did not pass it. The earlier plan `2026-10-24-green-the-full-suite` found the same
  for `mempalace` and dropped the key by exact name in the recorder.
- A write under `packages/` locks the edit tools until the owner runs the release approvals. The edit is prepared in the
  scratch directory and applied in one scripted pass; the release records are committed with the change.
- Discovery tooling: graphify: skipped — not installed in this project; the scope was found by reading the failing test and
  its fake program.

### Choices (made by me; the owner may change any)

1. **Drop the platform's variable in the fake's recorder, not in the expected set.** The fake records `dict(os.environ)`. It
   would record that dict without the one key `__CF_USER_TEXT_ENCODING`, removed by exact name, with a comment. The test keeps
   asserting exactly `{"PATH", "HOME", "LANG"}` on every platform, and any other key still fails it. On Linux the key is
   absent, so the filter changes nothing there. The alternative, adding the key to the expected set on macOS only, puts a
   platform branch in the test. Cost: the recorder alone could not see the hook pass that exact variable; the added
   assertion on the hook's fixed `ENVIRONMENT` (increment A, step 5) covers that.
2. **The thread test gets a bounded investigation, not a promised fix.** It failed once in a full run and passed alone and in
   the following full run. Increment B states the attempt in advance. If no cause is found within it, the plan records that and
   the failure stays open under Deferred work.

## Completion criteria

1. The action-review root's tests pass on this machine, with the one test changed and no other.
2. `test_the_environment_holds_exactly_path_home_and_lang` still asserts the exact set of three variables, and a fourth
   variable other than the one named in choice 1 would still fail it (shown by a run with the filter widened or the
   program's list extended in the scratch copy).
3. The recorder's filter is a no-op where the key is absent, shown by running the filter expression, in the scratch copy,
   on a controlled mapping that lacks the key and on one that holds it. This shows the filter's logic; it is not a
   measurement of Linux.
4. For the thread test: a cause is found and a test that failed before the fix passes after it, or the attempt in increment B
   is recorded with its outcome and the failure is listed under Deferred work.
5. `release-approvals` reports no stale record for `action-review`; `doccheck`, `refcheck` and `git diff --check` print
   nothing.

## Increments

### Increment A — Make the launcher environment test independent of macOS

**Outcome:** `test_the_environment_holds_exactly_path_home_and_lang` passes on macOS with the same assertion; on Linux it is expected to hold, which is
not measured until a Linux run is made.
**Dependencies:** none.
**Affected areas:** `packages/workbench/action-review/tests/test_hook_shadow_hook.py` (the fake program's recorder only);
the shipped approval records for `action-review` under `workbench/shipped_approvals/packages/`.
**Steps:**
1. Run the Launcher class on this machine and see the one failure: the set holds `__CF_USER_TEXT_ENCODING` besides the three.
2. Prepare the edit in the scratch directory: the recorder builds `env` from `os.environ` without that key, removed by exact
   name, with a comment that the system adds it to every process on macOS and that the filter is a no-op elsewhere.
3. Apply it in one scripted pass once the owner has run the release approvals for the write; then run the Launcher class and
   see it pass.
4. Show that the filter does not hide a real leak: in the scratch copy, add a fourth variable to the hook's environment and
   see the test fail; run the filter expression on a controlled mapping with and without the key and see the mapping come back unchanged
   when the key is absent (removing the key from the parent's environment would show nothing, because the system adds it
   to the fake's own process).
5. In the same test, add one assertion that the hook's own fixed environment, `self.mod.ENVIRONMENT`, holds exactly `PATH` and
   `LANG`, so that the one key the recorder drops cannot be added by the hook unseen. Check by hand that the original
   assertion line is unchanged in the diff.
6. Ask the owner for the release approvals; commit the records with the change.
**Verification:** the `Launcher` class of `tests.test_hook_shadow_hook` passes; the whole `test_hook_shadow_hook` module passes;
`git diff --check` prints nothing; `release-approvals` reports nothing stale for `action-review`. No wider run: the change is to
one test file's fake, read only by that module's tests.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-09-action-review-tests-hold-on-macos-and-linux#A`.

### Increment B — Find the cause of the intermittent thread test failure, or record the limit

**Outcome:** the failure is explained and fixed with a regression test, or the attempt below is recorded with its result.
**Dependencies:** A (so the runs below are not obscured by the known failure).
**Affected areas:** this plan's Result and Deferred work; `packages/workbench/action-review/tests/test_hook_store.py` and, only
if the cause is in the code, the store the test exercises (`packages/workbench/action-review/hook/shadow_store.py`). No package file is
expected to change.
**The bounded attempt (in this order, stopping at the first reproduction):**
1. Read the test and the store's `append` and `read`, and list every way 240 rows from six threads could read back as fewer or
   as skipped: a short or interrupted write, a lock not held across the write, a cut-back after a failed write, a row longer
   than the line cap, a read that meets a partly written last line, a thread that has not finished before the read, and a lock timeout: `shadow_store.py` sets `LOCK_SECONDS = 5.0`, `_lock`
   polls without fairness, and a `StoreError` raised in a writer thread ends that thread with only a traceback, so the
   assertion sees fewer rows with `skipped` at 0. Record the list.
2. Run the test 200 times in a row, with a `threading.excepthook` that records any exception raised in a writer thread so a
   failure is classified (lock timeout, write error or other) and not only counted, on this machine, once idle and once while two copies of the module run beside it as load.
3. If still not reproduced, run the whole action-review root twice more in the background, one after the other.
**If the cause is a lock timeout:** that is starvation in the store or a test that ignores thread errors. Whether the fix
is in the test (record thread errors, reduce contention) or in the store is decided from what the runs show and put to the
owner before any change; a longer timeout or a retry added to pass is excluded by the non-goals.
**Steps if reproduced:** write a test that fails the same way, with the cause fixed in the smallest place, and run the module,
then the root.
**Steps if not reproduced:** record the list from step 1, the number of runs and the load applied in the plan's Result, and
add the failure to Deferred work. Make no change to a test or a source file for it.
**Verification:** if reproduced, the new test failed before the fix and passes after it, and the module passes; otherwise the
Result holds the record above and `doccheck`, `refcheck` and `git diff --check` print nothing.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-09-action-review-tests-hold-on-macos-and-linux#B`. It holds
the fix and its test if the cause was found, and otherwise only the plan's Result and Deferred work.

## Verification for the plan as a whole

- Confirmed: each increment's recorded verification still stands unless a later increment changed its inputs.
- Rerun: the action-review root once, with nothing edited while it runs, to show the one failure is gone and no other appears.
  The full suite is not rerun; the plan touches one root, and the three installer boundary failures are known and left open.
- Not run: any test on Linux. It is deferred, not verified.

## Risks and sensitive actions

- **A test change can hide a real defect.** Choice 1 removes one variable by exact name from what the fake records, so a program
  that passed any other variable still fails the exact-set assertion. Step 4 of increment A shows it.
- **Linux is unverified.** The outcome of this plan is a macOS correction written to be platform-neutral. Until a Linux run
  is made, "holds on Linux" means only that the filter is a no-op where the key is absent; it is not a measurement. Other tests in this project also allow `LC_CTYPE` in a fake's environment
  (ask-claude, ask-codex, remote-runner); whether Python adds it here on Linux is unknown, and the first Linux run answers it.
- **The thread failure may not reproduce.** Then the plan ends with a record and an open item, which the owner has to accept.
- Sensitive actions: the release approvals are the owner's; I run them only on the owner's word. Nothing is committed or pushed
  without the owner's word. Reviews run only when the owner asks.

## Review record

**Reviewer agent** (one round, 2026-12-09, not blocking): applied the wrong directory for the store (it is `hook/shadow_store.py`),
the missing lock-timeout cause and thread-exception capture in increment B, and the softened Linux claim with the `LC_CTYPE`
note. Noted as sound: the precedent match and the unchanged spec line.

**Codex** (`review-engine review-plan`, 3 of 3 rounds, models `gpt-5.6-terra` and `gpt-6.1-sol`): converged at round 3 with no
findings. Three findings, all applied:

- R1-F1: removing the key from the parent's environment cannot show the filter is a no-op, because the system adds it to the
  fake's own process. Replaced by running the filter on a controlled mapping.
- R1-F2: the plan claimed Linux support with Linux runs deferred. The goal, outcome and risks now claim a macOS correction written
  to be platform-neutral, with Linux unverified.
- R2-F1: the recorder filter left a blind spot for that one key. Increment A now also asserts the hook's fixed `ENVIRONMENT`
  holds exactly `PATH` and `LANG`.

Left for the owner: approval of the plan.

## Deferred work

- Run the action-review root, and the changed test in particular, on Linux. The owner deferred Linux testing; the claim for
  Linux stays unmeasured until then.
- The three installer boundary failures, which need the owner's decision (see Non-goals); they are on the todo list.
- The thread test failure, if increment B does not reproduce it.

## Result

**Increment A:** in `test_hook_shadow_hook.py` the fake `wb` recorder now drops `__CF_USER_TEXT_ENCODING` by exact name, and
`test_the_environment_holds_exactly_path_home_and_lang` gains one assertion that `self.mod.ENVIRONMENT` holds exactly `PATH`
and `LANG`. The original assertion line is unchanged.

- Before: the `Launcher` class failed on this machine (Darwin 25.6.0, Python 3.15) with `__CF_USER_TEXT_ENCODING` as the extra key.
- After: the whole `test_hook_shadow_hook` module passes (73 tests); `git diff --check` prints nothing.
- Scratch copy: adding `EXTRA` to the hook's `ENVIRONMENT` failed the original assertion; adding the dropped key to it failed the
  new assertion (the recorder hid it from the first). The filter expression returned an unchanged mapping when the key was
  absent and the three-key mapping when it was present. This is the filter's logic and not a measurement of Linux.
- Release approvals: the owner ran them; two records made stale by the edit were removed on the owner's word, and four older stale
  records (`5d8a3711`, `788093e0`, `dcae7e37`, `e61d84cd`) that were stale before this plan were left, so completion criterion 5's
  "nothing stale" is not met for them.
- Review: reviewer agent, no findings; codex through the engine, round 1 of 3, no findings, converged.
- Not run: any test on Linux; `doccheck`, `refcheck`; the rest of the action-review root (that is the whole-plan verification).

**Whole plan.** Increment A is committed as `4f72c8a` and increment B as `9c4b7c6`. The owner gave the verdict for B on
2026-12-09 although the engine's review stood at its cap with one finding about the plan text. The whole action-review root
passed once after both increments, 1,059 tests (recorded under B), with nothing edited while it ran; nothing in it was rerun
since. The full suite was not rerun. The three installer boundary failures remain open, as the non-goals say, and no test was
run on Linux. The thread test is explained and fixed, so it is no longer deferred. Completion criterion 5's "nothing stale" is
met for the records this plan made stale; four older stale records were left.

**Increment A** is committed as `4f72c8a`.

**Increment B:** reproduced on the first try; the cause is not the lock timeout. Done with the store fix the owner chose.

- Verification as run, after the last edit and the last release: `test_actionreview_pins` passes (17 tests); the 49-test store
  module passes; the thread test failed 0 of 200 runs; the whole action-review root passes, 1,059 tests, run with
  `python3 -B -W error -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests`
  (the only output besides dots was a `ResourceWarning` on standard error from `test_tools_label.py`, not a failure, not touched
  here); `wb check` and `git diff --check` print no problems.
- Review: reviewer agent, no findings that block (one cosmetic note on the spec sentence, since taken back); codex through the
  engine, 3 of 3 rounds. Round 1 raised two (the retry without the owner's decision: rejected, the decision is recorded; the
  spec edit: applied, taken back), round 2 found nothing, round 3 raised one (the helper pin is not in the plan's affected
  areas: rejected, the owner approved it by name and the Result records it). The engine is at its cap; the last round's finding
  is about the plan text, not the files.
- Release records: the owner ran four releases for this increment. The records made stale by them and by increment A were
  removed on the owner's word (six directories). Four older stale records (`5d8a3711`, `788093e0`, `dcae7e37`, `e61d84cd`)
  that were stale before this plan remain.

- The test run 200 times in one process on this machine (idle, with a `threading.excepthook` recording writer exceptions) failed
  92 times; the documented per-root run of the single test failed on its first run. Every classified failure was
  `StoreError: cannot make labels.jsonl`, raised by `_open_file` in `shadow_store.py` when `os.open` with `O_CREAT` returns
  `ENOENT`, so a writer thread died and the file held 200 or 40 rows instead of 240.
- A probe outside the project (6 threads opening the same new file in a fresh directory, 300 trials per variant) got `ENOENT`
  (errno 2) from `open(O_CREAT)` on darwin in every variant, including plain `O_RDWR | O_CREAT` with none of the store's flags
  (635 to 811 failures per 300 trials). So this is how macOS behaves when several writers create one file at the same moment,
  not a property of the store's flags, the lock or the test. It was not seen on Linux, which has not been run.
- It reaches the product: two hook processes that first write a data file at the same moment can lose a row, which the hook
  notes as a failed write.
- The earlier "failed once, passed alone" was this race at a low rate in a full run.
- Owner's decision, 2026-12-09: "option 1", the fix in the store, chosen from three options put to the owner (fix the store,
  fix the test only, record only). The plan's non-goal against "a retry added to make a test pass" was written for a retry that
  hides a failure; this retry is a fix for a defect in the store that the probe above shows, and the owner chose it knowing
  that. The plan text itself was not revised, so the non-goal and the affected areas of increment B still read as before.
- The fix: `_open_file` in `shadow_store.py` tries a write-create again when `os.open` answers `FileNotFoundError`, up to
  `CREATE_TRIES = 20` times, `CREATE_PAUSE = 0.005` seconds apart (about 95 ms at most), then refuses as before with
  `cannot make <name>`. A read still tries once and answers `None` for a missing file. The flags and the checks after the open
  are unchanged. Three new tests in `test_hook_store.py` (class `Appending`): six threads creating one new file behind a
  barrier, 30 trials; a create that never succeeds is refused after exactly `CREATE_TRIES` tries and writes nothing; a create
  that fails once then works adds the row. All three failed before the fix and pass after it.
- Result on this machine: the 49-test store module passes; the thread test failed 0 of 200 runs on the real tree (92 of 200
  before), and 0 of 200 on a scratch copy beside two load copies.
- A consequence the plan did not list: `hook/shadow_store.py` is pinned by hash in the `PINS` table of
  `packages/workbench/action-review/helper/action-review`, and `test_actionreview_pins` failed four times (once per class) after
  the store change. The owner said "yes" on 2026-12-09 to updating that one entry to the new hash
  (`7292a93516ea785844cb6d02cd504d551a31f9a8b4bb663944aae1c72d62c68a`), and it was updated. The helper is therefore a changed
  file of this increment although the plan's affected areas do not name it.
- A spec sentence was written and then taken back: the plan does not list `docs/specs/action-review.md` as an affected area, so
  the sentence is a todo item instead (`state-the-create-retry-in-the-action-review-spec`).
- Not run: Linux; the race test passes trivially there, so it is a regression guard on macOS only, and the two mock tests are
  platform-independent.
