# Resolve the todo items that the plan on the nine modules added

Status: Proposed
Created: 2027-01-01
Candidate: none (corrections that follow from the findings of plan 2027-01-01-skills-of-the-nine-modules-work-together)
Specs: code-work, command-permissions, trust-and-approval

## Goal

The plan `2027-01-01-skills-of-the-nine-modules-work-together` put seven items on the owner's todo list. This plan resolves the five that
this project can resolve on its own:

- two specs that still state the old rules;
- a sentence in the plans README that pairs two caps;
- a plan that ends with an increment the increment check cannot pass;
- approval records that later releases replaced.

When the plan is done, those five are dropped from the list. The other two stay on it, with the reason this plan gives.

## Scope

- **`command-permissions.md`, the approvals table's row for accepting a decision.** It says that the owner edits the record's `Status:`
  line "and the index". Since increment A of the earlier plan, a record's row is updated only where the project's decisions README keeps
  a table, and the shipped README keeps none.
- **`trust-and-approval.md`, section "Loop caps".** It says "A second identical failure stops and diagnoses instead of retrying". Since
  increment B of the earlier plan, the rule is that the same failure past the `same-failure-retries` cap stops.
- **The plans README of code-work, the template and this checkout's copy.** The sentence "The same failure past its cap stops and is
  diagnosed instead of retried, and reaching any cap stops the run with a report" joins two different stops. It is split so that each
  cap's stop is said on its own.
- **An increment that changes only its plan file.** Increment D of the earlier plan changed only the plan file: the owner's rerender wrote
  untracked files, and D recorded the comparison. At `delegated`, the increment check refuses such an increment, because it has no engine
  review. This plan prevents the case where it starts, in `draft-plan`: every increment changes a file other than its plan. A step that the
  owner runs, such as a rerender, and the check of what that step wrote go into the plan's close, which already commits the plan file alone.
  The code-work spec says the same. The increment check and `run-increment` do not change.
- **Approval records that later releases replaced.** Each tracked record under `workbench/shipped_approvals/packages/` whose subject also
  has the record of the current tree, and which approves an older tree, is deleted. An example is mempalace `87054f94…`. The deletion is
  listed through the commit helper's preview, and only the list the owner approves is deleted.

## Non-goals

- **The stale seeded plans README in knowledge-base and sc2bot.** Those are other repositories. The owner updates them, and this project
  does not write them.
- **The installer refreshing a consumer's seeded copy of a README on a later install.** A seeded file is the project's own once written.
  Replacing one that the project has not changed is a design choice for the installer, and it belongs in a spec and a plan of its own. It
  stays on the list.
- **Changing the increment check or the commit helper.**
- **Any other item on the todo list.**

## Assumptions and constraints

- A write under `packages/` locks the tools until the owner releases it. The package change is prepared in a scratch copy and copied in
  one pass, after the Result is written. After the owner's release come the acknowledge, the `wb upgrade`, `wb verify`, `wb check` and the
  plan check.
- The rendered `draft-plan` under `.claude/` is behind until the owner runs `wb rerender`. That run, and the check of the skill it
  writes, are in the plan's close, not in an increment of their own, as this plan's own rule asks.
- The `draft-plan` sentence "Put a step that only records an observation in the Result into the increment it observes, or into the plan's
  close, where that fits" is kept word for word, because `test_codework_skills.py` pins it. The new sentence follows it.
- An approval record is read as replaced only when a record of the same subject approves the tree that `wb verify` prints as the current
  one. A record of a subject with no current record, such as a module this package no longer ships, is kept and named in the Result.
- The increment verdict is at `delegated`, and each increment is reviewed by the `reviewer` agent and by the review engine.

## Completion criteria

1. Neither spec states the old rule: the `command-permissions.md` row says a decision's row is updated only where the project keeps a
   table, and "Loop caps" in `trust-and-approval.md` says the same failure past its cap stops.
2. The plans README, the template and this checkout's copy, states the retry cap's stop apart from the stop at the other caps, and the two
   copies are the same.
3. `draft-plan` and the code-work spec say that every increment changes a file other than its plan, and that a step the owner runs goes
   into the close with the check of what it wrote.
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

### Increment B — The cap sentence and increments that change only the plan

**Outcome:** the plans README says each cap's stop on its own, and `draft-plan` keeps a plan from ending in an increment with nothing to
review.
**Dependencies:** A.
**Affected areas:**
- `packages/workbench/code-work/files/docs/plans/README.md` and this checkout's `docs/plans/README.md`;
- `packages/workbench/code-work/harness/neutral/skills/draft-plan/SKILL.md`;
- `docs/specs/code-work.md`;
- the tests of code-work that pin these texts;
- after the release and the `wb upgrade`: `AGENTS.md` if its block changes, the installed copies under `.workbench/`, the manifest and
  the new approval records.

**Steps:**
1. In the README template, split the cap sentence: reaching the cap on review rounds or on exchanges stops the run with a report, and the
   same failure past the `same-failure-retries` cap stops and is diagnosed instead of retried. Copy the template to this checkout's
   `docs/plans/README.md`.
2. In `draft-plan` step 6, after the pinned sentence, add that every increment changes a file other than its plan, and that a step the
   owner runs, such as a rerender, goes into the plan's close with the check of what it wrote.
3. Say the same in the code-work spec, where it describes the shape of an increment, with a dated note that names this plan.
4. Add a test in the code-work tests that pins the new `draft-plan` sentence, see it fail before step 2, and update any test that pins the
   old cap sentence.
5. Write B's Result, copy the changed package files in one pass, and ask the owner to release. Then acknowledge, run `wb upgrade`, and run
   `wb verify packages/workbench`, `wb check` and `wb run code-work check`.
**Verification:** the code-work tests, one file per call, on the scratch copy after the last change, and the drift test
`tests/test_permissions_drift.py`, because it reads the shipped texts.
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
- **At the close:**
  1. `wb preview rerender --package packages/workbench`, shown to the owner.
  2. The owner runs `wb rerender --package packages/workbench` in a terminal.
  3. Compare `.claude/skills/draft-plan/SKILL.md` below its front matter with its installed copy.
  4. Run `wb check` and `wb run code-work check`.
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
- **Todo:** one item added for the same old rule in `docs/specs/code-work.md`, which the reviewer found.
