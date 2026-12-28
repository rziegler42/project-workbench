# Commit a delegated increment that changes only the plan like the close

Status: Completed
Created: 2026-12-27
Candidate: none (a correction to the delegated increment loop, which stops at every increment that changes only the plan)
Specs: code-work

## Goal

At `increment-verdict: delegated`, an increment that changes only its plan is committed and the run goes on, as decision
`2026-12-27-an-increment-that-changes-only-the-plan-is-committed-like-the-close` says. When the plan is done, these hold:

- `run-increment` gives the plan-only route: the reviewer agent's review of what the increment wrote, no engine round, no
  increment check, and a commit of the plan file alone while `wb plan-status <plan>` says `approved`;
- `draft-plan` says to fold a step that only records an observation into the increment it observes or into the close, where
  that fits;
- `docs/specs/code-work.md` says what is built.

## Scope

- The `code-work` package:
  - the `run-increment` skill;
  - the `draft-plan` skill;
  - their tests;
  - the shipped approvals the owner's release writes.
- `docs/specs/code-work.md`: "The increment loop", step 5.

## Non-goals

- Any change to `wb increment-check` or other installer code.
- The route at `none` and at `block`, and the plan close.
- A warning in `wb run code-work check` about a plan-only increment; the decision says why.
- Upgrading other projects that use the `code-work` package.

## Assumptions and constraints

- The decision record is accepted before increment A starts. If the owner declines it or changes it, this plan is revised.
- A write under `packages/` locks the edit tools until the owner releases the approvals and upgrades. So the package change
  is built and tested in a scratch copy and applied in one pass.
- `run-increment` is held to 80 lines by `test_codework_skills.py` and is at 80. A keeps it within that bound or raises the
  bound in that test, with the reason in the test.
- The change is to skill text only. `code-work`'s module declaration and helper do not change, so plan approvals that bind
  them, this plan's included, still hold after the upgrade.

## Completion criteria

1. `run-increment` says that at `delegated`, for an increment that changed no file other than its plan and that
   `record-paths` shows no engine review of:
   - the `reviewer` agent reviews what the increment wrote into the plan;
   - no engine round and no increment check run;
   - the agent reads `wb plan-status <plan>` just before the commit and commits the plan file alone only while it says
     `approved`, then goes on.
2. Every other increment at `delegated` takes the existing route, and the routes at `none` and `block` are unchanged.
3. `draft-plan` carries the guidance of the decision's item 5.
4. `code-work.md` says what is built.
5. After the owner's release, upgrade and rerender, the rendered `run-increment` and `draft-plan` in `.claude/skills/` hold
   the new text.

## Increments

### Increment A — run-increment and draft-plan give the plan-only route

**Outcome:** completion criteria 1 to 5 hold.
**Dependencies:** the decision record is accepted.
**Affected areas:** in `packages/workbench/code-work/`:
- `harness/neutral/skills/run-increment/SKILL.md`;
- `harness/neutral/skills/draft-plan/SKILL.md`;
- `tests/test_codework_skills.py`.

Outside the package:
- the shipped approvals the owner's release writes;
- the tracked `.workbench/` files of this clone;
- `docs/specs/code-work.md`.
**Steps:**
1. In a scratch copy of the package, write the tests first and see them fail:
   - `run-increment` names the plan-only route: the condition (no other changed file, no engine review of the increment),
     no engine round and no increment check, and the plan-status reading before the commit;
   - the plan-only route names neither the engine round's command nor the increment check's command;
   - `draft-plan` carries the folding guidance;
   - `run-increment` stays within its line bound.
2. Edit the two skills in the copy until the package's tests pass. Then apply the copy to the tree in one pass.
3. Update `code-work.md`, "The increment loop", step 5, with the plan-only route and the decision's name.
4. The owner's steps: `wb release-approvals`, then `wb upgrade`, then `wb rerender`, in this clone.
**Verification:** `python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests`
in the copy and again after the owner's steps, and `wb check`.
**Evidence:** the local commits, with the trailer `Plan: 2026-12-27-commit-a-plan-only-increment-like-the-close#A`. The
shipped approvals and the tracked `.workbench/` files go in a commit of their own, if the increment's commit does not take
them.

## Verification for the plan as a whole

- A is the only increment, so its recorded verification is the plan's.
- At the end, the confirmations are:
  - `wb check` is clean;
  - the rendered `run-increment` in `.claude/skills/` holds the plan-only route.

## Risks and sensitive actions

- The route commits with no engine review and no `ok:` line. What still guards it:
  - the increment changed only the plan, and the engine has no review of it;
  - the plan's approval holds, which shows that only its status, review record and Result changed;
  - the commit helper names the expected head and the plan file as the only path.

  No code or gate changes, so there is no new input to a privileged use and no security review is asked for.
- A writes under `packages/`, which locks the edit tools until the owner releases the approvals and upgrades.
- No push.

## Review record

Increment A:

- Reviewer: the `reviewer` agent (read-only), on the scratch copy of the three package files and on the tree's
  `docs/specs/code-work.md`. 4 rounds (3 within the cap, a fourth on the owner's word), 4 exchanges of 6. Outcome: no
  blocking findings in any round.
- Round 1, applied:
  - the plan-only bullet now requires the reviewer's last round to have no blocking finding (decision item 2);
  - no file changes between the plan-status reading and the commit (decision item 2);
  - a reading other than `approved` is named as a missing approval that stops the run (decision item 4);
  - the normal delegated bullet opens with "for any other increment", so the two routes cannot both be read as applying;
  - `code-work.md`'s Built entry gave the old 80-line bound.
- Round 1, recorded for later rather than applied: `trust-and-approval.md` says every delegated increment needs both reviews
  converged, which no longer holds for a plan-only increment. That spec is outside this plan's Scope and Specs line.
- Round 2, applied: the Result said that two `code-work.md` edits went beyond step 5. Both were later reverted (engine R1-F2).
- Round 2, rejected: a separate Built entry for this plan. Step 5 describes the built route and names the decision; an entry
  would repeat it.
- Engine, `gpt-5.6-terra`, round 1 of 3 at head `06fe794`: changes needed, two findings, both applied.
  - R1-F1: the plan-only route required a reviewer round on the Result that nothing scheduled, since step 6 runs before step 9
    writes it. The bullet now has the reviewer review what was written into the plan after step 9.
  - R1-F2: the edits to the Checkpoints paragraph and the Built entry of `code-work.md` were outside step 3, which names step 5
    only. Both were reverted and recorded for later, with the `trust-and-approval.md` statement.
- Reviewer round 3, after those fixes: no blocking findings. It notes the deferred spec statements again (not applied, as
  above), and that the review record written after the last round is not itself reviewed (no change: it is outside the
  approval's region, as on the normal delegated route).
- Engine, round 2 of 3, at head `06fe794`, after the second pass: changes needed, one finding, R2-F1, confirmed and not yet
  decided. The plan-only condition says `record-paths` prints no path, but with no review the command refuses with "there is
  no review of ... (init makes one)" (`review-engine`, `record_paths`). The condition can never hold as written. The accepted
  decision's item 1 has the same wording. The run stopped here for the owner: the fix needs the last engine round, and the
  wording of an accepted decision needs the owner's clarification.
  - The owner said to fix it, to add a dated clarification note to the decision, and to run a reviewer round beyond the cap.
    R2-F1 applied: the condition is that `record-paths` refuses with "there is no review of", and any other refusal stops the
    run, in the skill, the test and spec step 5. The skill is 85 lines and the bound is 85.
- Reviewer round 4 (beyond the cap of 3, on the owner's word): no blocking findings. It confirms the reading against
  `record_paths` and that the route fails closed. It notes that the `none` bullet has the same assumption about `record-paths`
  (recorded for later: the route at `none` is a non-goal) and the deferred Built bound again.
- Engine round 3 of 3, at head `06fe794`, on the final files: converged, no findings ("no meaningful changes").
- Left for the owner: the three deferred spec statements and the `none` bullet's reading of `record-paths`, all on the todo
  list.

## Deferred work

- Upgrading the other projects that use the `code-work` package, so that the new route reaches them.

## Result

Increment A, in progress:

- Tests first, in a scratch copy of the tree at `06fe794`: two new tests in `test_codework_skills.py` (the plan-only route in
  `run-increment`, the folding sentence in `draft-plan`) failed before the skill edits.
- `run-increment`: step 7 excepts a plan-only increment from the engine round; step 10 gives the plan-only route at
  `delegated`; the commit paragraph names the current head for it. The skill is 84 lines, and the bound in the test was raised
  from 80 to 84 with the reason.
- `draft-plan`: step 6 says to fold a step that only records an observation into the increment it observes, or into the close.
- `docs/specs/code-work.md`: step 5 of "The increment loop" gives the route. Not done, as outside step 3: the "Checkpoints"
  paragraph still describes the delegated route without the plan-only exception, and the Built entry of plan
  `2026-12-08-continue-increments-without-the-owner` still gives the 80-line bound. `trust-and-approval.md` likewise still
  says every delegated increment needs both reviews converged. All three are recorded for later.
- First pass: applied to the tree; the owner ran release-approvals, upgrade and rerender. The two replaced shipped approval
  records and four empty leftover folders were removed with the owner's approval. Then the verification as written: the
  package tests, 412 run, OK (2 skipped); `wb check`, no problems; the rendered skills held the new text.
- Second pass, after the engine's round 1: the fix rebuilt in the copy, where the package tests ran 412, OK (2 skipped),
  and `tests/test_permissions_drift.py` (it scans the `draft-plan` skill) 23, OK.
- Second pass applied; after the owner's release, upgrade and rerender: the package tests, 412 run, OK (2 skipped);
  `wb check`, no problems; the rendered skills held the fix. The two shipped records the second release replaced were removed
  with the owner's approval.
- Third pass, after the engine's round 2: the condition reads the refusal of `record-paths`; in the copy the package tests ran
  412, OK (2 skipped), and `tests/test_permissions_drift.py` 23, OK. The decision has a dated clarification note, approved by
  the owner.
- Third pass applied; after the owner's release, upgrade and rerender: the verification as written, the package tests, 412
  run, OK (2 skipped); `wb check`, no problems; the rendered `run-increment` and `draft-plan` hold the final text. Completion
  criteria 1, 2, 3 and 5 hold; 4 holds for step 5 only, with the rest of `code-work.md` deferred as above.
- No security review was asked for: no code or gate changed (the plan's Risks).
- Not run: the whole suite, which the plan does not name.
- The shipped approvals and the tracked `.workbench/` files of the owner's release go in a commit of their own.
- Committed as `fee07fb`, after `wb increment-check` printed `ok:` for its 12 paths at head `06fe794`.

Plan close: A is the only increment, and its recorded verification is the whole-plan verification; nothing changed after it
ran, so nothing was rerun.
