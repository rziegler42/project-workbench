# Make the shadow report count recent verdicts by day and failed check

Status: Completed
Created: 2026-12-19
Candidate: none (a correction that follows from a finding: commits stall for the owner's prompt, and the report cannot say why)
Specs: action-review

## Goal

The owner sees, for the last few days, what the action-review engine did with each prompted command: how many it approved and the hook allowed, how many it approved and the hook did not allow, how many it declined and by which failed check, and how many it did not review and for which reason. After this plan `python3 -B report.py --recent <days>` prints that, so the owner can say why recent commits waited for the prompt instead of guessing.

The reason is a finding of 2026-12-19. In the sc2bot project 16 of 110 commits since 15 December waited two minutes or more for the owner (3 to 55 minutes), while the hook has allowed 355 commits since 9 November, 110 of them from 16 to 19 December. The report counts "false declines by check" only on commands the owner has labelled (1,021 are unlabelled), and it has no view by day except the allowed count, so it cannot show why a recent commit was not allowed.

## Scope

- `packages/workbench/action-review/tools/report.py`: the option `--recent <days>`, given alone, and the function that builds its section.
- `packages/workbench/action-review/tests/test_tools_report.py`: tests of the option and of the section.
- `docs/specs/action-review.md`: the "As built" paragraph of "Labelling and the report" (near line 872, which says the report takes no argument but `--fold-handles`) and the paragraph on `--fold-handles` near line 823, so both name `--recent`.
- `docs/development.md`: the row that describes the owner-run report (near line 68), so it names `--recent`.
- The module docstring of `report.py`, which lists the report's output and its option.

## Non-goals

- Any change to what the hook collects or answers, to the engine, its rules or its rubric, to the store's format, and to why a commit is declined or not allowed. This plan measures; a fix is a plan of its own once the numbers name the cause.
- The cutover line, the bound, the labels and every existing line of the report, which keep their exact text. With `--recent` the report prints the new section and nothing else, so no existing line changes.
- A reason or a command in the output. The report never prints a command, fact, reason or note.
- The label tool, the test-set runner and the copy of the report in the owner's own directory, which the owner replaces.

## Assumptions and constraints

- A verdict row already holds what is needed: `ts`, `outcome`, `reviewed`, `verdict`, `failed_checks`, the optional `rule` and the optional `answer` (`shadow_store.py`). A reviewed row with `verdict: approve` and no `answer` is an approve that the hook did not answer `allow` to; the row does not say why (a key at another level, a missing state digest, a failed write), and the section says so in its title line.
- A reviewed row has a `rule` when the store was written with one; otherwise the action is read from the collected row with the same command hash, else it is `unknown` (the same reading `allowed_lines` uses). A row that was not reviewed carries no rule, so those counts are not split by action; the line says so.
- The days are UTC days taken from the rows' `ts`, counted back from the day of the newest verdict row (not from the clock), so a test is deterministic and an old store still reports.
- The `<days>` value: ASCII digits only, with no sign, space or underscore, from 1 to 90; a leading zero (`07`) is accepted as 7, and a test pins that. The accepted forms are exactly `[]`, `["--fold-handles"]` and `["--recent", "<days>"]`; every other list exits 2 with the usage line, as the report does today (the existing tests pass `--fold-handles=1` and the like). The usage line becomes `usage: report.py [--fold-handles] [--recent <days>]`, which keeps the substring `usage: report.py [--fold-handles]` that the existing test at `test_the_option_is_the_only_argument_and_stands_alone` asserts, so that test is not edited.
- Source-pinning tests of the same file constrain the new code: the report text must hold no `open(` and no `append(` (the existing code uses `+=`), and no function but `is_preview` and `is_handle` may hold the string constants `facts`, `command`, `reason`, `diff`, `paths`, `confirm` or `handle`. The new code reads `command_sha256` and `rule` and stays inside both.
- "The last N days" means the N calendar days that end on the day of the newest verdict row, so a gap in the data shows as days with no line.
- The report prints counts, rule names, action names and check names only, and only printable ASCII, as before.
- The module is a package file: a tree under `packages/` changes, so the edit is prepared and tested in a scratch clone and copied in one pass, the release approvals are the owner's, and the report in the owner's own directory changes only when the owner copies the new file there.

## Completion criteria

1. `report.py --recent N` prints, for each of the N calendar days ending on the newest verdict row's day that have a verdict row (newest first), one line per action with the counts: reviewed, allowed (`answer: allow`), approved and not allowed, declined; a line `declined by check:` with the failed checks of the declines, ranked like the other `by check` lines, when there is a decline; and, for the day, the rows not reviewed with their reasons, in the order of the existing list. The section's title line says that an approve with no allow has no recorded reason, and the not-reviewed line says it is not split by action; tests check both texts.
2. A day with no verdict row is not printed. A day with only rows that were not reviewed is printed with its not-reviewed line and no per-action line. A store with no verdict row prints a line that says so and exits 0.
3. The action of a reviewed row is read from its rule, else from the collected row with the same command hash, else it is `unknown`.
4. Every other form of the arguments gives the usage line and exit 2: `--recent` with no value, `--recent=7`, a value that is not 1 to 90 in ASCII digits (`0`, `91`, `-1`, `+7`, ` 7`, `1_0`, a non-ASCII digit, an empty string), a second value, and `--recent` with `--fold-handles`.
5. With no argument and with `--fold-handles` the output is byte for byte what it was before, and the tests that pin the existing lines still pass.
6. The output holds no command, fact, reason, note or hash of the store, and only printable ASCII; a test plants a marker in a reason and in a command and finds it nowhere in the output.
7. The spec, `docs/development.md` and the module docstring name the option and what it prints, and `wb run code-work check` passes.

## Increments

### Increment A — The `--recent` section of the report

**Outcome:** completion criteria 1 to 7 are true.
**Dependencies:** none.
**Affected areas:** `packages/workbench/action-review/tools/report.py`, `packages/workbench/action-review/tests/test_tools_report.py`, `docs/specs/action-review.md`, `docs/development.md`.
**Steps:**
1. In a scratch clone, write the tests first in `test_tools_report.py`: rows over three days with approves that carry `answer: allow`, an approve with none, declines with one and with two failed checks, and rows that were not reviewed, and check each count and the order of the days; a row whose rule is absent takes its action from the collected row with the same hash, and else `unknown`; a day with no row is absent; an empty store prints the one line and exits 0; the days count back from the newest row's day and the value of N limits them; every argument form of criterion 4 gives the usage line and exit 2; no argument and `--fold-handles` give the output they gave before (the existing tests); a planted marker in a reason and in a command is not printed. See them fail.
2. Add the option and the function to `report.py`, reading only `ts`, `outcome`, `reviewed`, `verdict`, `failed_checks`, `rule`, `answer` and `command_sha256` of the verdict rows and `command_sha256` and `rule` of the collected rows. Change the usage line and `main` so that `--recent <days>` is accepted alone and nothing else changes.
3. Edit the two passages of the spec, the row of `docs/development.md` and the module docstring of `report.py`. The source-pinning tests scan the whole text of `report.py`, docstrings included, so the new prose must not hold `open(` or `append(`.
4. Apply the edit to `packages/` in one pass, run the verification below, and ask the `reviewer` agent for a read.
**Verification:** from the repository root, `PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests -p 'test_tools_report.py'` (the existing tests of the report plus the new ones; the form is the one `docs/development.md` gives for the module's tests); a search of the module's tests found no other test that reads `report.py`; `wb run code-work check`. Not run: the whole module suite (a few minutes; no hook or engine code changes), the whole repository suite, and the test-set runner. After the owner's release, `wb verify packages/workbench` shows the new tree hash for `action-review`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-19-report-counts-recent-commit-verdicts-by-day#A`.

## Verification for the plan as a whole

The recorded verification of increment A stands. Whether the section answers the owner's question on the real store is for the owner to see after replacing the report in the dedicated directory and running `python3 -B ~/action-review-shadow/report.py --recent 7`; the plan does not claim the cause of the stalls.

## Risks and sensitive actions

- A package file changes: the release approvals, the upgrade and the rerender are the owner's. Nothing is pushed without the owner's word.
- The report prints derived data from the owner's store. It adds one section of counts, action names and check names, and the test that nothing else is printed covers it. A security review is not suggested; if the owner wants one, the surface is the report's reading of the store.
- The section can show that most recent stalls are approves that the hook did not allow, or declines for one check, or neither. A cause outside both is possible (a prompt that the hook never saw); the plan does not claim to find it.

## Review record

Reviewed by the `reviewer` agent (three reads, 3 of the 6 exchanges) and the review engine (bridge `ask-codex`, model `gpt-5.6-terra`, 2 rounds of the bound 3; both rounds read `no_meaningful_changes` with no finding, so nothing was recorded with `decide`).

- Reviewer agent, read 1: one blocking finding, applied: the verification command did not run as written (`tests.test_tools_report` is not at the repository root); it now uses the module's discover form from `docs/development.md` with `-p 'test_tools_report.py'`, and the open-ended "other tests that read the report" clause was replaced by the result of a search (none).
- Reviewer agent, read 1, not blocking, all applied: the usage line must keep the substring an existing test asserts (now `usage: report.py [--fold-handles] [--recent <days>]`); the source-pinning tests that bind the new code are named in the Assumptions; "the last N days" is fixed as N calendar days ending on the newest row's day; the argument forms are listed exactly, with the value rejected forms; `docs/development.md` and the module docstring were added to the scope; the two explanatory texts were made part of criterion 1.
- Reviewer agent, read 2: no blocking finding; applied: a day with only not-reviewed rows, a leading zero in the value, and the source-pinning of docstring prose (step 3).
- Reviewer agent, read 3: no blocking finding. Two wording notes not applied: step 3 names `open(` and `append(` and not the other words that test lists (`subprocess`, `os.system`, `os.popen`, `eval(`, `exec(`); the test fails on the first run if prose trips one, so the cost is one run and not a defect. A leading-zero value such as `0000007` is accepted by the stated rule and the tests pin `07` and the rejected forms.
- Engine rounds 1 and 2 read the plan after the first fixes and after the second ones; both converged with no finding.
- Left for the owner: nothing from the reviews.

Increment A (the `--recent` section), reviewed by the `reviewer` agent (two reads, 5 of the 6 exchanges used in all) and the review engine (bridge `ask-codex`, model `gpt-5.6-terra`, 2 rounds of the bound 3; converged on round 2).

- Reviewer agent, read 1: no blocking finding; six notes. Applied: a long all-digit value crashed `int()` (now refused by length first, with tests); a newest row with an impossible date crashed the section (now one line, with tests); the paragraph on `--fold-handles` was left out of the spec (now names the option); the lists of what the code reads were short in the docstring and the spec (now complete); `isinstance(rule, str)` as `allowed_lines` has it; the edge cases without a test (not-reviewed row before the window, a reviewed row with no hash and no rule) got tests. Not applied: the collected row whose rule is not a string (the store requires a string, so it cannot occur through the reader).
- Reviewer agent, read 2: no blocking finding. One note, not applied: a newest row with an impossible date replaces the section with the one line even when valid rows exist; this follows from the design of the fix and the spec states it. Another, applied here: the Result records the new date line and the digit-length rule, which the approved plan text does not mention.
- Engine round 1: R1-F1 (major), rejected: only the newest row's date is parsed, so a correctly shaped impossible date on another row is printed as a day heading. Reason: only a hand-written verdict row can hold one, since the hook writes real times; the fix would need a third release for input nobody writes; the limit is now stated in the spec. Round 2, read after the spec sentence: converged, no finding.
- Left for the owner: whether to have the other-row date case fixed (a third release); the plan does not require it.

## Deferred work

- A fix for whatever the section shows as the largest cause of a stalled commit, written as its own plan once the owner has read the numbers.
- A per-reason split of the commands the engine did not review, which the rows do not carry by action.

## Result

**Increment A.** Built in a scratch clone of the repository, tests first, and copied into `packages/` in one pass, twice (the second pass after the reviewer agent's first read; the owner released the package tree after each, 2026-12-19).

- `packages/workbench/action-review/tools/report.py`: the option `--recent <days>` (`recent_days`, `recent_lines`, `new_recent_action`, `RECENT_OPTION`, `MOST_DAYS`), the usage line `usage: report.py [--fold-handles] [--recent <days>]`, and `main` taking exactly `[]`, `["--fold-handles"]` and `["--recent", "<days>"]`. The module docstring names the option. Beyond the plan's wording, a value is refused when it has more than two digits after its leading zeros (a run of thousands of digits would make `int()` raise, reviewer finding 1), and a newest verdict row whose date is not a calendar date gives the one line `recent verdicts: the newest verdict row has a date that cannot be read` (reviewer finding 2).
- `packages/workbench/action-review/tests/test_tools_report.py`: class `Recent`, 25 tests; against the report as it was before the code, the first 20 failed with exit 2 on the option (34 failing subtests and tests), and the existing 108 passed. The five added after the reviewer's first read (a long run of leading zeros, two bad-date cases, a not-reviewed row before the window, a reviewed row with no hash and no rule) and four more bad argument forms were not run against the code as it was before the fixes, so they were not seen failing.
- `docs/specs/action-review.md`: the paragraph on `--fold-handles` (near line 823), the As built paragraph of the report (near line 872) and a new paragraph `As built: --recent <days>` after the report's limits; `docs/development.md`: the report row.
- Verification run: from the repository root, `PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests -p 'test_tools_report.py'`: 133 tests OK after the last code change; `wb check` and `wb run code-work check`: no problems; `wb verify packages/workbench` after the second release: the module tree `dbae4892632d` matches. Not run: the whole `action-review` module suite, the whole repository suite and the test-set runner, as the plan says; the report on the owner's real store (the store is the owner's); `wb preview release-approvals` and the release by the agent (the owner ran both, twice).
- Known limits, accepted: a verdict row whose date is correctly shaped but impossible (`2026-02-30`) and is not the newest is placed in the window by its text and printed as a day heading (engine finding R1-F1, rejected; the spec states it; only a hand-written row can hold one, since the hook writes real times). A bad date that sorts newest hides every other row behind the one line. The counts of a day include every project that shares the store.
- Not done, the owner's: copying the new `report.py` and `shadow_store.py` into `~/action-review-shadow` and running `python3 -B ~/action-review-shadow/report.py --recent 7`, which is what answers why recent commits waited; reading its numbers; removing the nine stale shipped approval records by hand (the release lists them); the upgrade and the rerender, if the owner wants the module's installed copy to match. Nothing is pushed.
- **Whole plan.** One increment, so its recorded verification is the plan's: criteria 1 to 7 are met as the tests, the docs and the two checks show (criteria 1 to 6 by the `Recent` tests and the existing ones, 7 by the spec, `docs/development.md`, the docstring and `wb run code-work check`); nothing was invalidated by a later change, so nothing was rerun. Commit `14ddc6f`. Whether the section answers why recent commits waited is for the owner's run on the real store.
- The two records of the first release (`1b4789a3…`, `7356384e…`) are stale and are not committed; the pair of the second release (`303785d1…`, `fdc7e3c6…`) is committed with the increment.
