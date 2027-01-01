# Resolve the todo items that the plan on the nine modules added

Status: Completed
Created: 2027-01-01
Candidate: none (corrections that follow from the findings of plan 2027-01-01-skills-of-the-nine-modules-work-together)
Specs: code-work, command-permissions, trust-and-approval

## Goal

The plan `2027-01-01-skills-of-the-nine-modules-work-together` put seven items on the owner's todo list. This plan resolves the five that
this project can resolve on its own:

- two specs that still state the old rules;
- a sentence in the plans README that pairs two caps;
- an item on the increment check that rested on a mistake, which the earlier plan's record now corrects;
- approval records that later releases replaced.

When the plan is done, those five are dropped from the list. The other two stay on it, with the reason this plan gives. It also fixes
the same old retry rule in the code-work spec, which the review of increment A found.

*Amended on 2027-01-01, before increment B began.* The first version of this plan prevented plan-only increments in `draft-plan`.
`run-increment` already has a route for one, from plan `2026-12-27-commit-a-plan-only-increment-like-the-close`, and the earlier plan's
increment D did not follow it. That part is dropped, and the earlier plan's record is corrected in its place.

## Scope

- **`command-permissions.md`, the approvals table's row for accepting a decision.** It says that the owner edits the record's `Status:`
  line "and the index". Since increment A of the earlier plan, a record's row is updated only where the project's decisions README keeps
  a table, and the shipped README keeps none.
- **`trust-and-approval.md`, section "Loop caps".** It says "A second identical failure stops and diagnoses instead of retrying". Since
  increment B of the earlier plan, the rule is that the same failure past the `same-failure-retries` cap stops.
- **The plans README of code-work, the template and this checkout's copy.** The sentence "The same failure past its cap stops and is
  diagnosed instead of retried, and reaching any cap stops the run with a report" joins two different stops. It is split so that each
  cap's stop is said on its own.
- **`code-work.md`, the list of what stops the loop.** It says that "a repeated identical failure" stops. The rule is the same failure past
  the `same-failure-retries` cap.
- **The earlier plan's record of its increment D.** D changed only its plan file, so it was a plan-only increment, and `run-increment`
  step 10 gives that route at `delegated`: the `reviewer` agent reviews what was written into the plan, with no engine round and no
  increment check. D ran the increment check instead, took its refusal for a gap, and put that gap on the todo list; the reviewer agent did
  not review D's Result. The earlier plan's `## Result` and `## Review record` say so. Those sections change without a new approval.
- **Approval records that later releases replaced.** Each tracked record under `workbench/shipped_approvals/packages/` whose subject also
  has the record of the current tree, and which approves an older tree, is deleted. An example is mempalace `87054f94…`. The deletion is
  listed through the commit helper's preview, and only the list the owner approves is deleted.

## Non-goals

- **The stale seeded plans README in knowledge-base and sc2bot.** Those are other repositories. The owner updates them, and this project
  does not write them.
- **The installer refreshing a consumer's seeded copy of a README on a later install.** A seeded file is the project's own once written.
  Replacing one that the project has not changed is a design choice for the installer, and it belongs in a spec and a plan of its own. It
  stays on the list.
- **Changing the increment check, the commit helper, `run-increment` or `draft-plan`.**
- **Any other item on the todo list.**

## Assumptions and constraints

- A write under `packages/` locks the tools until the owner releases it. The package change is prepared in a scratch copy and copied in
  one pass, after the Result is written. After the owner's release come the acknowledge, the `wb upgrade`, `wb verify`, `wb check` and the
  plan check.
- B changes no skill, so no rendered file under `.claude/` falls behind and the plan needs no rerender.
- An approval record is read as replaced only when a record of the same subject approves the tree that `wb verify` prints as the current
  one. A record of a subject with no current record, such as a module this package no longer ships, is kept and named in the Result.
- The increment verdict is at `delegated`, and each increment is reviewed by the `reviewer` agent and by the review engine.

## Completion criteria

1. Neither spec states the old rule: the `command-permissions.md` row says a decision's row is updated only where the project keeps a
   table, and "Loop caps" in `trust-and-approval.md` says the same failure past its cap stops.
2. The plans README, the template and this checkout's copy, states the retry cap's stop apart from the stop at the other caps, and the two
   copies are the same.
3. The code-work spec's list of what stops the loop says the same failure past its cap, and the earlier plan's Result and Review record
   say that its increment D was a plan-only increment whose reviewer review did not run.
4. No tracked approval record is left whose subject also has the record of the current tree.
5. The five items are dropped from the todo list, and the two left are named in the Result.

## Increments

### Increment A — The two specs

**Outcome:** the two specs state the rules as they now are.
**Dependencies:** none.
**Affected areas:** `docs/specs/command-permissions.md` and `docs/specs/trust-and-approval.md`.
**Steps:**
1. In the `command-permissions.md` approvals table, reword the row for accepting a decision so that the owner edits the `Status:` line,
   and the row in the index only where the project's decisions README keeps a table.
2. In `trust-and-approval.md`, section "Loop caps", replace "A second identical failure stops and diagnoses instead of retrying" with the
   rule of the plans README: the same failure past the `same-failure-retries` cap stops and is diagnosed instead of retried.
3. Search both specs for other sentences that state either old rule, and correct those found the same way.
**Verification:** `wb check`, and a read of both changed sentences against the plans README and `draft-decision`. Specs have no tests.
**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-resolve-the-todo-items-of-the-nine-modules-plan#A`.

### Increment B — The cap sentence, the code-work spec and the earlier plan's record

**Outcome:** the plans README says each cap's stop on its own, the code-work spec states the retry rule as it is, and the earlier plan's
record of its increment D is true.
**Dependencies:** A.
**Affected areas:**
- `packages/workbench/code-work/files/docs/plans/README.md` and this checkout's `docs/plans/README.md`;
- `docs/specs/code-work.md`;
- the `## Result` and `## Review record` of `docs/plans/2027-01-01-skills-of-the-nine-modules-work-together.md`;
- any test of code-work that pins the old cap sentence;
- after the release and the `wb upgrade`: the installed copy under `.workbench/`, the manifest and the new approval records.

**Steps:**
1. In the README template, split the cap sentence: reaching the cap on review rounds or on exchanges stops the run with a report, and the
   same failure past the `same-failure-retries` cap stops and is diagnosed instead of retried. Copy the template to this checkout's
   `docs/plans/README.md`, and update any test that pins the old sentence.
2. In `docs/specs/code-work.md`, reword "a repeated identical failure" in the list of what stops the loop to the same failure past the
   `same-failure-retries` cap.
3. In the earlier plan, add to D's Result and to its Review record that D was a plan-only increment under `run-increment` step 10, that
   the `reviewer` agent did not review D's Result, and that the todo item on the increment check rested on that mistake.
4. Write B's Result, copy the changed package files in one pass, and ask the owner to release. Then acknowledge, run `wb upgrade`, and run
   `wb verify packages/workbench`, `wb check` and `wb run code-work check`.
**Verification:** the code-work tests of the plans README, `test_codework_module.py`, on the scratch copy after the last change, and the
drift test `tests/test_permissions_drift.py`, because it reads the shipped texts.
**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-resolve-the-todo-items-of-the-nine-modules-plan#B`.

### Increment C — Approval records that later releases replaced

**Outcome:** no tracked approval record is left whose subject also has the record of the current tree.
**Dependencies:** B, whose release replaces the code-work records.
**Affected areas:** `workbench/shipped_approvals/packages/`.
**Steps:**
1. Read each `approval.json` under `workbench/shipped_approvals/packages/`, and the trees that `wb verify packages/workbench` prints. List
   each record whose subject has a record of the current tree and which approves another tree. List apart the records of a subject with no
   current record.
2. Run `wb run safe-git remove --recursive -- <directory>...` for the listed records, and show the owner the list it prints.
3. Only after the owner approves that list, run the same command with `--confirm`.
4. Run `wb verify packages/workbench` and `wb check`.
**Verification:** `wb verify packages/workbench` and `wb check` report no problem after the deletion, and a second read of the records
finds none left that step 1 would list.
**Evidence:** the one local commit of the deletions and the plan file, with the trailer
`Plan: 2027-01-01-resolve-the-todo-items-of-the-nine-modules-plan#C`.

## Verification for the plan as a whole

- **Confirmed:** each increment's recorded verification stands. A changes specs only, B reruns the code-work tests and the drift test after
  its last change, and C changes no text that a test reads.
- **At the close:** `wb check` and `wb run code-work check`.
- **The close commit** holds the plan file and the files of the plan's own review, if there is one.

## Risks and sensitive actions

- **Deleting tracked files (C).** A deleted approval record could be one a consumer still needs. Only records of a subject that also has
  the current tree's record are listed, the owner approves the exact list, and git history keeps every record.
- **Package edit (B).** It locks the tools until the owner's release, as in the earlier plan.
- **No security-sensitive surface.** The plan changes text and tests, and deletes approval records through the commit helper.

## Review record

### Increment A

- **Reviewer agent** (`reviewer`): 1 round of 3, no blocking finding.
  - F1, deferred to the todo list: `docs/specs/code-work.md` still says that "a repeated identical failure" stops. It is outside A's two
    specs and B's steps.
  - F2, left as is: "Loop caps" still gives every cap's stop in its first sentence, beside the new retry-cap sentence. The new sentence
    is the wording step 2 prescribes, and the two do not contradict each other.
- **Review engine** (ask-codex): converged in round 1 of 3, no finding.
- **Left for the owner:** nothing.

### Increment B

- **Reviewer agent** (`reviewer`): 2 rounds of 3, no blocking finding.
  - Applied from round 1:
    - F1: the retry cap's stop again says "with a report", as `run-increment`, `diagnose-failure` and both specs do.
    - F2: the correction in the earlier plan now says only what the record shows. It names the level, says that `record-paths` was not
      run for D, and says when the todo item was dropped.
  - Round 2, F3, a question: the items were dropped at the first approval. They were dropped under `draft-plan` step 4, which drops an
    item the plan takes in once `wb plan-status` says `approved`. The Result says so.
- **Review engine** (ask-codex): converged in round 1 of 3, no finding.
- **Left for the owner:** nothing.

### Increment C

- **Reviewer agent** (`reviewer`): 1 round of 3, no blocking finding. It showed by reading that no current record was deleted, and
  that each subject keeps exactly one record, the current one.
  - F1, answered in the Result: the list came from the release's stale records, which are chosen by key. The reviewer could not read
    the deleted files. Step 1 read each record's subject, and `git show` of all 11 after the deletion gives the same subjects.
  - F2, answered: C's Result was not yet written when the reviewer read the plan.
- **Review engine** (ask-codex): converged in round 1 of 3, no finding.
- **Left for the owner:** nothing.

## Deferred work

- The stale seeded plans README in knowledge-base and sc2bot, which the owner updates.
- The installer refreshing a consumer's unchanged seeded README, which needs a design of its own.

## Result

### Increment A (done on 2027-01-01)

- **Step 1:** the `command-permissions.md` row for accepting a decision now says that the owner edits the `Status:` line, and the row in
  the index only where the project's decisions README keeps a table.
- **Step 2:** "Loop caps" in `trust-and-approval.md` now says that the same failure past the `same-failure-retries` cap stops and is
  diagnosed instead of retried.
- **Step 3:** both specs were searched for "and the index", "second identical", "identical failure", "twice" and "retries". No other
  sentence states either old rule. Line 875 of `command-permissions.md`, on what accepting does not cover, is still true and unchanged.
- **Verification:** `wb check` reported no problems after both edits, on macOS at HEAD `655c22662ec1cd2ca7d69be3777b8b88762574bf`.
- **Not run:** tests. Specs have none.
- **Todo:** one item added for the same old rule in `docs/specs/code-work.md`, which the reviewer found. After the amendment B took it
  in, and it was dropped once the amended plan was approved.

### The todo items

- The five items this plan took in were dropped right after its first approval on 2027-01-01, as `draft-plan` step 4 says. One of them,
  on the increment check, rested on a mistake. B corrects the earlier plan's record in its place, as the amendment says.
- The code-work item that A's review added was dropped after the amended plan's approval, for the same reason.

### Increment B (done on 2027-01-01)

- **Step 1:** the README template's cap sentence is split. Reaching the cap on review rounds or on exchanges stops the run with a report.
  The same failure past the `same-failure-retries` cap stops and is diagnosed instead of retried, with a report. This checkout's
  `docs/plans/README.md` equals the template. No test pinned the old sentence.
- **Step 2:** `docs/specs/code-work.md` now lists "the same failure past the `same-failure-retries` cap" among the stops of the loop.
- **Step 3:** the earlier plan's D has a correction under its Result and a section in its Review record.
- **Tests on the scratch copy, after the last change** (macOS, one file per call): every code-work test file passed (415 tests), and
  `tests/test_permissions_drift.py` passed (23 tests).
- **Step 4:** the two README files were copied in. After the owner's release, which wrote 15 approvals and named 11 stale records, came:
  - `wb acknowledge` of this checkout's plans README and A's four review files;
  - `wb upgrade`, which replaced the installed plans README and the manifest.

  After them, `wb check` and `wb run code-work check` (169 plans) reported no problems, and `wb verify packages/workbench` printed
  code-work's new tree `472f85316bd5`.
- **Not run:** the tests of the other modules, which B does not touch.

### Increment C (done on 2027-01-01)

- **Step 1:** each `approval.json` was read against the trees `wb verify packages/workbench` printed and the package tree
  `87b069eb849c` that B's release printed. Eleven records approve an older tree of a subject that keeps its current record:

  | Subject | Records deleted |
  |---|---|
  | the package | `0af8c5d3`, `503c48ae`, `b718e5a8` |
  | code-work | `57a6ede8`, `ab2215fb` |
  | groundwork | `73ebe058` |
  | mempalace | `87054f94` |
  | review-engine | `764ab3ab` |
  | safe-git | `21d12706`, `ab3b9152` |
  | security-review | `3aaae200` |

  Each has the same declaration as the subject's current record, with an older tree. They are the same 11 that B's release named as
  stale. No record of a subject without a current record was found, so none was kept for that reason.
- **Steps 2 and 3:** the commit helper's removal preview listed the 11 directories, each holding one file. The owner approved that list,
  and the same command with `--confirm` removed them.
- **Step 4 and the verification:**
  - after the deletion, `wb verify packages/workbench` printed no refusal or error, and `wb check` reported no problems;
  - a second read of the records finds none that step 1 would list, and 15 remain: the package's and 14 modules', each the current one;
  - `git show HEAD:` of the 11 deleted files gave the subjects and trees above.
- **Not run:** tests. No text that a test reads changed.

### The plan as a whole (closed on 2027-01-01)

- **Confirmed:** each increment's recorded verification stands. A changed specs only. B reran the code-work tests and the drift test
  after its last change. C changed no text that a test reads.
- **At the close:** `wb check` reported no problems, and `wb run code-work check` (169 plans) reported none, at HEAD
  `e780dca5b66023798640e4ae611e5c770e40ed9d`.
- **The close commit** holds this plan file alone. `record-paths` for the plan refused with "there is no review of", because the plan
  had no review of its own.
- **Completion criteria:** 1 to 4 hold, as A, B and C record. For 5, the six items the plan took in are dropped. Two stay on the list: the
  stale seeded plans README in knowledge-base and sc2bot, and the installer refreshing an unchanged seeded README.
- **Not run:** the whole suite, and the tests on Linux.
