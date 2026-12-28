# An increment that changes only the plan is committed like the close

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2026-12-27
Date: 2026-12-27

## Context

Decision `2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax` lets an approved plan run from one increment
to the next at `increment-verdict: delegated`. Its item 2 lets the agent commit an increment only when three things hold: the
`reviewer` agent found nothing blocking; the review engine's review of the increment converged; and `wb increment-check`
prints `ok:` for the committed list. Its item 3 defines the reviewed list as the files the increment changed, other than the
plan file and the engine's records.

Some increments change only the plan, for example a walk-through or a live observation recorded in the Result. Their reviewed
list is empty, and that case was never handled:

- the engine's `review-increment` takes one path or more, and refuses an empty list;
- `wb increment-check` reads the engine's report for the increment. With no round, there is no report and the check refuses;
- item 9 of that record makes every refusal of the check a stop, at every level.

The run therefore stops at every plan-only increment, and the owner must give the verdict by hand.

One plan-only commit is already allowed without an engine round or a check: the plan close of item 7. After the last
increment the agent commits the plan file alone, while `wb plan-status <plan>` says `approved`. `docs/specs/code-work.md` gives
the reason: "a commit with no reviewed path could not pass it". The approval covers the plan's hashed region, which leaves out
the `Status:` line, the review record and the Result. So a plan file committed while the approval holds can differ from the
approved text only in those parts, and the commit helper's expected head refuses a commit when the head has moved.

## Decision

1. **A plan-only increment.** An increment is plan-only when it changed no file other than its plan, and the review engine has
   no review of it: `wb run --provides peer-review review-engine record-paths '<plan>#<label>'` prints no path. Its reviewed list is empty and
   its committed list is the plan file alone. An increment with an engine review, or with any other changed file, takes the
   route of item 2 of the 2026-12-08 record unchanged.
2. **What `delegated` needs for it.** This replaces item 2 of the 2026-12-08 record for a plan-only increment only. At
   `delegated`, the agent commits it and goes on when both of these hold:
   - the `reviewer` agent's last round on what the increment wrote into the plan (its Result and review record) has no
     blocking finding, after `evaluate-findings`;
   - `wb plan-status <plan>` says `approved`, read just before the commit, with no file changed between the reading and the
     commit.

   No engine round runs and `wb increment-check` is not run. The commit goes through the commit helper with the current head
   as its expected head and the plan file as its only path.
3. **Item 3 of the 2026-12-08 record.** The plan file's rule (committed only while its approval holds) is unchanged. A
   plan-only increment is the case where that rule is the only one that applies.
4. **What stays the same.**
   - At `none`, the route is unchanged: the agent's own review, no engine round and no check.
   - The stops of item 9 still stop. A plan-status reading other than `approved` is a missing approval, which stops the run.
   - A plan that `wb run code-work delegable` does not report as delegable never goes on without the owner.
   - The plan close of item 7 is unchanged.
5. **Drafting.** The `draft-plan` skill says to put a step that only records an observation in the Result into the
   increment it observes or into the plan's close, where that fits.
6. **The records this one refines.** Their texts are not touched.
   - **`2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax`:** item 2, as item 2 above says. Item 9's
     stop on a refusal of the check does not arise for a plan-only increment, because the check is not run.
   - **`2026-10-19-mandatory-review-personal-delegation`:** review stays mandatory. For a plan-only increment the review is
     the `reviewer` agent's, and the engine has no files to review.

## Alternatives considered

- **Give `wb increment-check` a route for a list that is only the plan,** checking the head and the approval. Rejected:
  - it checks nothing that `wb plan-status` and the commit helper's expected head do not already check;
  - it adds a route through a gate, with code, tests and a security review of that route;
  - its one gain is a uniform rule that every delegated commit prints `ok:`, which the plan close already does without.
- **Have the engine review the plan file as the reviewed list.** Rejected:
  - item 3 of the 2026-12-08 record keeps the plan out of the reviewed list;
  - the engine would read the whole plan again for each such increment;
  - the engine cannot check a live observation any better than the reviewer agent can;
  - when the engine's bridge is out of service, as on 2026-12-23, the run would still stop.
- **A warning in `wb run code-work check` for a plan-only increment.** Rejected: an increment's affected areas are free text,
  so the warning would be a guess, and once such an increment no longer stops the run it would flag nothing that matters.
  The `draft-plan` guidance of item 5 takes its place.
- **Only change `draft-plan`, so that new plans have no plan-only increments.** Rejected as the whole answer:
  - it does nothing for plans already approved;
  - some observations need a commit of their own before the next step, for example a clean-tree reading that needs the
    increment before it committed.

  It is kept as item 5.
- **Leave it to the owner.** Rejected. That is the repeated by-hand verdict the 2026-12-08 record set out to remove.

## Consequences

- Good: a delegated run no longer stops at a plan-only increment.
- Good: no installer code changes, and no gate gains a route.
- Bad: no `ok:` line records the commit. The evidence is the plan-status reading and the reviewer's round, as at the close.
- Bad: no second model reads what a plan-only increment records, the same as at the plan close. A false observation in a
  Result could be committed if the reviewer agent misses it.
- Bad: as before, enforcement is in the skills. Whether the increment changed only the plan is the agent's reading of the
  tree and of `record-paths`; the commit helper still refuses any path the agent did not name.
- Neutral: the skills and the spec change in the `code-work` package. The owner releases its approvals, upgrades and
  rerenders each project that uses it.

## Evidence

Made on 2026-12-27 at commit `06fe794`. What was run:

- reads of `workbench/incrementcheck.py` (`check`, `_check_committed`, `_plan_approved`), of the `review-engine` usage text,
  of `run-increment` step 10 and of `docs/specs/code-work.md`, "The increment loop", step 6. The usage text gives
  `review-increment <plan>#<label> --head <40 hex digits> -- <path>...`, and the engine refused a call with no path;
- plan `2026-12-22-module-hook-rendering`, increment G. It changed only the plan at first. On 2026-12-23,
  `review-increment` with no path refused with its usage line, and `convergence` for `#G` refused with
  "there is no review ... (init makes one)". The owner gave the verdict by hand. The owner reports the same stop in two
  other plans.

Conclusion: a plan-only increment cannot pass the check today, and what such a commit needs, a current head and an approval
that holds, is already checked by the commit helper and `wb plan-status`, as at the plan close.

## Clarification note, 2026-12-27 (approved by the owner on 2026-12-27; the body above is unchanged)

Item 1 says the review engine has no review of the increment when `record-paths` "prints no path". The command does not
print an empty list for a review that is not there: it refuses with "there is no review of ... (init makes one)"
(`review-engine`, `record_paths`). Item 1 is read as: the engine has no review of the increment, which `record-paths` shows by
that refusal. Any other refusal of `record-paths` is not that reading, and stops the run. The decision is otherwise
unchanged. Found by the engine's second round on increment A of plan
`2026-12-27-commit-a-plan-only-increment-like-the-close`.
