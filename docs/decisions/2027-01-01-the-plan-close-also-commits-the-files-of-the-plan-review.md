# The plan close also commits the files of the plan's own review

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2027-01-01
Date: 2027-01-01

## Context

Item 7 of `2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax` lets the agent close a plan at `delegated` or
`none`: after the last increment it runs the whole-plan verification, sets the status to `Completed`, and commits "under the
same conditions". `2026-12-27-an-increment-that-changes-only-the-plan-is-committed-like-the-close` describes that close as a
commit of the plan file alone, and its item 4 keeps the close unchanged. The `run-increment` skill and
`docs/specs/code-work.md` say the same.

The `peer-review` skill, step 7, says the commit that completes or closes a plan holds the files of the plan's own review: its
`state.json`, `ledger.md` and rounds, as `wb run --provides peer-review review-engine record-paths <plan>` prints them. A plan
reviewed by the engine before approval has such files, and nothing before the close commits them. The two rules disagree, and
the close leaves the review's files untracked. The plan `2027-01-01-skills-of-the-nine-modules-work-together` found this with
its own review folder.

## Decision

1. **The close's paths.** The commit that closes a plan holds the plan file and, as `peer-review` step 7 says, each file that
   `record-paths` prints for the plan's own review and that `git status --short` lists as changed. When `record-paths` refuses
   with "there is no review of", the plan has no review and the commit holds the plan file alone.
2. **Its conditions.** Unchanged: the close runs only while `wb plan-status <plan>` says `approved`, with no engine round and no
   `wb increment-check`, through the commit helper with the current head as its expected head.
3. **The records this one refines.** Their texts are not touched, and neither is superseded as a whole:
   - item 7 of `2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax`, which this reads as "under the same
     conditions" with the review's files added;
   - the description of the close in `2026-12-27-an-increment-that-changes-only-the-plan-is-committed-like-the-close`, whose
     plan-only route is unchanged.

## Alternatives considered

- **Commit the review's files with the first increment.** The first increment's committed list may hold only the files of its
  own review (`record-paths '<plan>#<label>'`); the plan's review files are outside it, and `wb increment-check` would refuse them.
- **A separate commit after the close.** It would need its own route: after the close, nothing allows another commit of the plan
  without the owner, so the files stay untracked until the owner commits them by hand.
- **Leave the review's files untracked.** The plan's review, which a delegated approval rests on, would not be kept with the plan
  it reviewed, against `peer-review` step 7.

## Consequences

- The close commits the record of the plan's review with the plan, so a delegated approval's review is kept in the history.
- The close commits paths that no review of an increment covered. They are the engine's own records, which the agent does not
  edit (`peer-review`, Rules), and the commit helper takes only the exact paths named.
- The justification in `docs/specs/code-work.md` ("a commit with no reviewed path could not pass it") still holds: the close
  runs no check.

## Evidence

Read at commit `25464a8fcdde3e6439ac2fc60bead9d226ec4b58` on 2027-01-01: `peer-review` step 7 and `run-increment` step 10 as
installed, items 7 of the 2026-12-08 record and 4 of the 2026-12-27 record, and `git status --short`, which listed the untracked
review folder of the plan `2027-01-01-skills-of-the-nine-modules-work-together`. Conclusion: the two rules disagree, and the
close left that folder untracked.
