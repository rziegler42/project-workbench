# Let the labelling tool show the newest declines first, for one failed check

Status: Completed
Created: 2026-12-19
Candidate: none (a correction that follows from a finding: the recent commit declines cannot be judged because the labelling tool shows 1,021 unlabelled commands oldest first)
Specs: action-review

## Goal

The owner can label a handful of the newest commands that the engine declined for one check, and read what the engine said about each. After this plan `python3 -B label.py --newest --check no_secret_lines` shows the unlabelled commands whose failed checks include `no_secret_lines`, newest first, and `--check no_reviewer_directed_text` does the same for that check, so that about ten labels say whether the recent declines were right and which files caused them.

The reason is the report of 2026-12-19 (`report.py --recent 7`): 103 of 241 reviewed commits were declined in seven days, 97 of the 108 failed checks being `no_secret_lines` (54) and `no_reviewer_directed_text` (43), and every approved commit was allowed. Whether those declines were right is unlabelled (1,021 commands wait), and the tool shows the oldest first with no filter, so the recent ones are out of reach.

## Scope

- `packages/workbench/action-review/tools/label.py`: the options `--newest` and `--check <name>`, the usage line, and the count line.
- `packages/workbench/action-review/tests/test_tools_label.py`: tests of the options.
- `docs/specs/action-review.md`: the "As built" paragraph of the labelling tool (near line 830, whose sentence that the tool shows the commands "oldest first" is reworded for `--newest`, and which gains the sentence on the skew below) and the runbook step that tells the owner to label at a terminal (near line 1450), which names the two options, and the runbook paragraph that says the allowed commands are shown "oldest first" (near lines 1141 to 1147), which is reworded the same way.
- `docs/development.md`: the row that describes the labelling tool.
- The module docstring of `label.py`.

## Non-goals

- What the engine declines, the checks, the rubric, the secret scan and the hook. This plan only lets the owner look; a fix is a plan of its own once the labels name the cause.
- The labels' meaning, the cutover bound, the report, and how a label is recorded.
- Labelling for the owner: the tool still runs only at a terminal and each label is the owner's own act.
- Showing a command's text or a diff in a new place. A handle still shows paths only.

## Assumptions and constraints

- A collected row holds `failed_checks` (a list of check names that match `[a-z][a-z0-9_]{0,63}`, `shadow_store.py`), also for a handle, whose header already prints them; a row's position in `collected.jsonl` is its age order, oldest first.
- `--check <name>` is given once, with a name of that shape. The tool keeps no list of check names, because the standalone copy cannot read the engine's rules and the store itself accepts every name of that shape: any name of that shape is accepted, and a name that no row carries finds an empty queue and the empty-queue line below. A repeated option, a missing value, a name of another shape, tested with a whole-string match so that a trailing newline is refused as the store refuses it (`Bad`, `1x`, `a-b`, `a` followed by a newline, an empty string, more than 64 characters, or an option word such as `--allowed`) and an option word the tool does not know give the usage line and exit 2. Each other option is still given once, in any order, and the new ones combine with `--allowed` and `--skipped`.
- The usage line becomes `usage: label.py [--allowed] [--skipped] [--newest] [--check <name>]`, which keeps the substring that the existing test `test_only_the_known_options_each_once_are_accepted` asserts, so that test is not edited.
- `--newest` reverses the queue after every filter; the numbering `n of N` follows the order shown, and the id on each header line is unchanged.
- The module is a package file: a tree under `packages/` changes, so the edit is prepared and tested in a scratch clone and copied in one pass, the release approvals are the owner's, and the tool in the owner's own directory changes only when the owner copies the new file there. The tool is never run by the agent: it needs a terminal and reads the owner's store.
- The source-pinning tests of the label tests (no `subprocess`, `os.system`, `os.popen`, `eval(`, `exec(` or `open(` in the tool's text, docstrings included) bind the new code and prose.

## Completion criteria

1. With `--newest` the queue is shown in the reverse of the order it has without it, after the filters of `--allowed`, `--skipped` and `--check`, and numbered in the order shown.
2. With `--check <name>` only the commands whose failed checks include `<name>` are shown (handles included, since they carry their failed checks). The count line is `N command(s) to label` followed by one parenthetical, each preceded by a space, and then the full stop (`N commands to label (the hook allowed each one) (failed check x) (newest first).`; with `--allowed` alone it stays as it is today) for each of the options `--allowed`, `--check` and `--newest` that is given (`--skipped` has none, as today, and does not change the others), in this order: `(the hook allowed each one)` for `--allowed`, `(failed check <name>)` for `--check`, `(newest first)` for `--newest`; with none of the new options it is unchanged. With none waiting the line is `Nothing to label.`, or with `--allowed` `Nothing the hook allowed is waiting to be labelled.`, and with `--check` the full stop is replaced by ` with the failed check <name>.`; it exits 0. The name is printed through the tool's cleaner.
3. The options combine, each once; every other form (a repeat, `--check` with no value or a value of another shape, `--check=name`, an unknown word) gives the usage line and exit 2 before the store is read, and the argument check still comes before the terminal check, as it does now. The refusal tests patch the store's reader to raise, as the existing test of the options does, so a read would fail them.
4. With none of the new options the output is byte for byte what it was before, except the usage line that a refused argument prints, and the existing tests pass unedited.
5. The tool still refuses to run without a terminal, shows only printable ASCII, starts no program and opens no file but the store's.
6. The spec, `docs/development.md` and the module docstring name the options; the spec paragraph says that labelling only one check skews the false-decline rate toward that check, and no longer says the tool shows the commands oldest first without saying that `--newest` reverses it; and `wb run code-work check` passes.

## Increments

### Increment A — `--newest` and `--check <name>` for the labelling tool

**Outcome:** completion criteria 1 to 6 are true.
**Dependencies:** none.
**Affected areas:** `packages/workbench/action-review/tools/label.py`, `packages/workbench/action-review/tests/test_tools_label.py`, `docs/specs/action-review.md`, `docs/development.md`.
**Steps:**
1. In a scratch clone, write the tests first in `test_tools_label.py`: rows of three ages and two failed-check sets, run through the tool as the existing tests run it, to check the order with `--newest`, the filter with `--check`, the two together and with `--allowed` and `--skipped`, the count line, the empty case, handles under a check, and every refused form of criterion 3 (exit 2, the usage line, and nothing read), a name of the right shape that no row carries (the empty-queue line, exit 0), and `--skipped` with each new option. See them fail.
2. Add the options to `label.py`: parse `--check` with its value, keep `OPTIONS` for the flags, filter the queue by the failed checks, reverse it for `--newest`, and name the check in the count and empty lines. Change nothing when none is given.
3. Edit the paragraph and the runbook step of the spec (the "oldest first" sentence, the skew sentence, the two options), the row of `docs/development.md` (its usage and its `--allowed` sentence) and the module docstring of `label.py`; keep the prose free of the words the source-pinning tests list (`subprocess`, `os.system`, `os.popen`, `eval(`, `exec(`, `open(`).
4. Apply the edit to `packages/` in one pass, run the verification below, and ask the `reviewer` agent for a read.
**Verification:** from the repository root, `PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests -p 'test_tools_label.py'` (the existing tests of the tool plus the new ones); `wb run code-work check`; after the owner's release, `wb verify packages/workbench`. A search of the module's tests for other readers of `label.py` is part of step 1. Not run: the whole module suite, the whole repository suite, the test-set runner and the tool on the real store (it needs a terminal and is the owner's).
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-19-label-the-newest-declines-first#A`.

## Verification for the plan as a whole

The recorded verification of increment A stands. Whether the labels answer why the recent commits were declined is for the owner to see after replacing the tool in the dedicated directory and labelling about ten commands with `python3 -B ~/action-review-shadow/label.py --newest --check no_secret_lines`; the plan does not claim a cause.

## Risks and sensitive actions

- A package file changes: the release approvals, the upgrade and the rerender are the owner's. Nothing is pushed without the owner's word.
- The tool reads the owner's store and writes labels. It gains a filter and an order and nothing else: no new file, program, field or text from a row, and the tests that bound those stay. A security review is not suggested; if the owner wants one, the surface is the tool's reading of the store and its argument parsing.
- A label is the owner's judgment and the cutover rests on the counts of labels: the new options make it easier to label only one kind of decline, which skews the false-decline rate toward that check. The tool does not change a count; the report's rate is read with that in mind, and the plan says so in the spec.

## Review record

- Reviewer agent, two reads of the plan, no blocking finding either time. Applied: the skew sentence and the rewording of "oldest first" made criteria (criterion 6, step 3); the exact count and empty-queue wording for every combination (criterion 2); the argument-before-terminal order and the store-reader patch in the refusal tests (criterion 3); the runbook step near line 1450 and the runbook paragraph near lines 1141 to 1147 added to the scope; the usage line named as the one byte that differs without the new options (criterion 4); a whole-string match for the name, with a trailing newline among the refused forms; the position of the full stop after several parentheticals.
- Review engine (`ask-codex`), 3 rounds of the bound of 3, converged in round 3 with no findings. Round 1 (`gpt-5.6-terra`): R1-F1 (major, the plan never said where the set of known check names comes from) applied: the tool keeps no list and accepts any name of the stored shape, an unknown name giving the empty-queue line; R1-F2 (minor, the count line for `--skipped` was unspecified) applied: it has no parenthetical, as today. Round 2 (`gpt-5.6-terra`) converged. Round 3 ran on the final text after the reviewer agent's wording fixes and converged; the engine named the model of that round `gpt-6.1-sol`, so the profile for the round differed from rounds 1 and 2.
- Rejected: none. Left for the owner: nothing.
- Increment A, reviewer agent, one read of the code and tests in the scratch clone and of the docs in the real tree, before anything was copied to `packages/`: no blocking finding. Applied: the two blank lines before the new constants of the tests, and a test of `--skipped`, `--allowed`, `--check` and `--newest` together (the reviewer found that combination untested). Not applied: the older sentence about the options in the spec at line 832 needs no change, as the reviewer said.
- Increment A, review engine (`ask-codex`, `gpt-5.6-terra`, medium), at head `e82eb31`: 1 round of the bound of 3, converged with no findings (review `increment-0f273b9d56c9029f`). Rejected: none.

## Deferred work

- A way to label a decline without looking at each, and a per-reason view of the commands the engine did not review.
- A fix for whatever cause the labels show for the recent declines, as its own plan.

## Result

### Increment A

- Done: `label.py` takes `--newest` and `--check <name>`. A new `read_arguments` reads the words (each flag once; `--check` once, its value matched whole against `[a-z][a-z0-9_]{0,63}`, so an option word, a trailing line break, an empty string and 65 characters are refused); a refused form prints the usage line and exits 2 before the terminal check and before the store is read. The queue is filtered by `--skipped`, `--allowed` and `--check`, then reversed for `--newest`. The count line adds `(the hook allowed each one)`, `(failed check <name>)` and `(newest first)` in that order, and the empty line gains ` with the failed check <name>`; the name goes through the cleaner. The tool keeps no list of check names. The module docstring, the spec (the usage and the "oldest first" wording at three places, runbook step 7, and a new paragraph "As built: `--newest` and `--check <name>`" with the skew limit) and the `docs/development.md` row are updated. Test class `NewestAndCheck` has 16 tests.
- Order of work: the tests were written first in a fresh scratch clone and failed (the options were refused) before the code; the code and the docs were then written, the reviewer agent read the clone's files, its two points were applied, and the two package files were copied into `packages/` in one pass, so one release covered everything. The owner ran `wb preview release-approvals` and `wb release-approvals --digest ca73214951fc7428e49ef72523a78352` (module tree `0395950579db`).
- Verification run: from the repository root, `PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests -p 'test_tools_label.py'`: 92 tests OK (the 76 existing tests unedited and 16 new; the same command in the clone before the code showed the new tests failing); `wb run code-work check`: no problems (139 plans); `wb verify packages/workbench` after the release: matches. Not run: the whole module suite, the whole repository suite, the test-set runner, and the tool on the real store or in a pseudo-terminal with the new options (it needs a terminal and is the owner's). A `ResourceWarning` that the existing pseudo-terminal test code prints at line 546 under `-W error` is not from this change and does not fail the run.
- Known limits, accepted: the tool does not know the real check names, so a misspelt name shows an empty queue and says so rather than refusing. Labelling one check at a time skews the sample behind the false-decline rate; the spec says so.
- Not done, the owner's: copying the new `label.py` into `~/action-review-shadow` (the directory's copy is read-only, as the report's was) and labelling about ten commands with `python3 -B ~/action-review-shadow/label.py --newest --check no_secret_lines`, then the same for `no_reviewer_directed_text`; reading what the engine said and which files the handles name; removing the stale shipped approval records by hand (the release lists 11, two of them the untracked records of the first release of the report plan). Nothing is pushed.
- **Whole plan.** One increment, so its recorded verification is the plan's: criteria 1 to 5 are met as the new and existing tests show, and criterion 6 as the spec, `docs/development.md`, the docstring and `wb run code-work check` show; nothing was invalidated by a later change, so nothing was rerun. Commit `07ec7fc`. Whether the labels explain the recent declines is for the owner to see; the plan claims no cause.
- The two records of this release (`481cec42…`, `6a8cdceb…`) are committed with the increment; the untracked `1b4789a3…` and `7356384e…` are stale and are not.
