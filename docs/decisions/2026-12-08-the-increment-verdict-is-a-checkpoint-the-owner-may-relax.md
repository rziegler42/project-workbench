# The verdict on an increment's review is a checkpoint the owner may relax

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2026-12-08
Date: 2026-12-08

## Context

The increment loop of `code-work.md` says that starting the next increment, and a local commit after a passing review, are
not checkpoints. Yet the loop stops after every increment. The reason is the verdict on the increment's review: it stays
the owner's "until `delegated-approval`", and that plan delegated the approval of a plan only. So `run-increment` ends with
"Report and wait", whatever the owner's settings say.

Session logs of the knowledge-base project, read on 2026-12-08, show the cost:

- the owner typed "review with agent, then codex; once converged, commit, approve, implement", or a close variant, about
  211 times;
- 214 owner replies were a bare "yes";
- in December, 12 % of the owner's messages were a bare "yes", against 5 % in November.

A third finding of the same logs is outside this record: `describe`'s large output led to about 97 refused commit calls.
The plan fixes that in the commit skill (its increment B), and nothing here depends on it.

The owner wants approved plans to run without that input. The plan `2026-12-08-continue-increments-without-the-owner`
builds it.

The constraints are these accepted records:

- **`2026-10-19-mandatory-review-personal-delegation`.** Review is mandatory. A delegate gives a verdict only when three
  things hold: the owner's personal setting delegates that checkpoint, a `peer-review` provider is installed and approved,
  and the review converged within the round cap.
- **`2026-10-26-a-level-for-every-command`, decision 3.** Every key offers `block` and `none`. `delegated` is offered only
  where a command declares a gate.
- **`2026-10-28-every-key-offers-the-approve-plan-levels`.**
  - Decision 5: a key that runs no command offers `block`, `delegated` and `none`, but not `ask`.
  - Decision 3: `delegate` takes effect for no other checkpoint "until a record says so".
- **`2026-11-04-delegated-approval-checks-the-profile-of-the-last-round`.** A delegated approval checks the request that
  the last review round recorded against each allowed profile's current definition, and fails closed.

Unlike `fetch-remote-output` and `change-direction`, whose `none` has "nothing to change" (`command-permissions.md`), this
key's level is read by a skill. The skill goes on or stops on it, so `none` changes what happens.

## Decision

1. **A new checkpoint, `increment-verdict`.** It offers `block`, `delegated` and `none`, and not `ask`, because no command
   carries it and so no preview carries a digest. `block` is the default. It is a key of the `governs` class. No named profile
   relaxes it today, because the only profile that asks for a `governs` key asks for `ask` (`trusting`), which this key does
   not offer. A later record that adds `ask` here must also keep the profiles from relaxing it. Only the owner's personal settings set it: the `levels` table, or a version-1 `checkpoints` entry of
   `delegate`, read as `delegated` as it is for `approve-plan`.

   Offering `block` and `none` follows decision 3 of 2026-10-26. Offering `delegated` follows decision 5 of 2026-10-28 and
   refines decision 3 of 2026-10-26 (item 11).
2. **What `delegated` needs.** At `delegated`, the agent writes the Result, commits the increment and starts the next one
   only when all of these hold:
   - the `reviewer` agent's last round on the files being committed has no blocking finding, after `evaluate-findings`;
   - the review engine's review of the increment has converged on those files. The review runs on the profile the owner's
     `review-profiles.json` names, and this record names no vendor;
   - `wb increment-check` prints `ok:` for the final committed list. It applies items 4 and 5 of 2026-11-04 unchanged, and
     checks the head (item 4 below) and the paths and their hashes (item 3 below).

   If a fix follows a finding from either reviewer, both reviewers review again, within their caps.
3. **Two lists of paths.**
   - The **reviewed list** is the files the increment changed, other than the plan file and the review engine's state.
     Both reviewers review it, and the engine round names it.
   - The **committed list** is the reviewed list, plus the plan file, plus the files that
     `wb run review-engine record-paths` lists for this increment's review.

   Every committed path must be one of three things:
   - a path the last engine round read, with the same SHA-256 the round recorded, so its bytes are the bytes reviewed. A
     path the round read as absent from the tree, a deletion, matches only while it is still absent;
   - the plan file, only while its approval still holds, which shows that only its Status, Review record and Result
     changed;
   - a record file of this increment's review.

   Every path the round read must be committed. A change made after the round to a reviewed file fails the check and
   needs a new round. `wb increment-check` checks the final committed list against these rules just before the commit.
4. **One head.** The head named to the engine round, the head given to `wb increment-check` and the commit's expected head
   are the same commit: the project's HEAD when the round ran. `wb increment-check` refuses otherwise.
5. **What `none` means.** At `none`, the agent goes on once its own review has converged on the final files. There is no
   engine round and no check. Review stays mandatory. The owner removes only the second reviewer, by their own edit
   (2026-10-26, decisions 3 and 4).
6. **Plans that are not delegable.** A plan that `wb run code-work delegable <plan>` does not report as delegable never goes
   on without the owner, at any level. This covers a plan whose Risks name a hard stop.
7. **The end of a plan.** After the last increment, at `delegated` or `none`, the agent runs the whole-plan verification.
   It then sets the status to `Completed`, adds the deferred items to the todo list, commits under the same conditions, and
   reports.
8. **Caps** are counted per increment and per reviewer:
   - the review-round cap for the agent's rounds;
   - the engine's bound for the engine's rounds;
   - the reviewer-exchange cap for the agent's exchanges.
9. **What always stops.** No level removes these stops:
   - a cap is reached;
   - the same finding comes back twice;
   - a reviewer gives no reply;
   - a verification fails;
   - `wb increment-check` refuses;
   - any security finding, including one the agent would reject;
   - any recommendation of a wider run or a security review;
   - a hard stop;
   - a plan change that needs a new approval;
   - a push.
10. **`delegated` starts unproven.** Until the owner's live trial (increment G of the plan) shows that the engine's
    reviewer reads an uncommitted change, the specs and the skill call `delegated` unproven, and recommend that the owner
    keep `block`.
11. **The records this one refines.** Their texts are not touched:
    - **2026-10-26, decision 3:** a command-declared gate is not needed here. The basis is decision 5 of 2026-10-28, and the
      gate is a converged review that the agent names and `wb increment-check` checks.
    - **2026-10-28, decision 3:** this is the record that lets `delegate` take effect for one more checkpoint.
    - **2026-11-04, item 3:** `delegate-profiles` takes effect for `increment-verdict` as well as for `approve-plan`. For
      `increment-verdict` it applies while `increment-verdict` reads `delegated`, whatever `approve-plan` reads. Item 3's
      condition on `approve-plan` stays for plan approval.
    - **2026-10-19:** at `none`, the sentence on a delegate's verdict does not apply, because the owner, not a delegate,
      removed the checkpoint.

## Alternatives considered

- **The `reviewer` agent alone at `delegated`.** Rejected: 2026-10-19 asks for an installed `peer-review` provider. The
  agent runs in the same harness and reads the same text as the implementer.
- **An installer-recorded verdict that the commit helper requires.** Not chosen now. The owner chose enforcement by the
  skills on 2026-12-08. A recorded verdict would close the "skills are advice" limit, at the cost of a further plan. It is
  deferred.
- **Comparing profile names in the skill.** Rejected by 2026-11-04: a renamed or edited profile would pass or fail by
  accident.
- **No profile check for increments.** Rejected by the owner on 2026-12-08: the second model could converge on a cheaper
  model or effort than the owner allows for plans.
- **Naming a vendor for the second review.** Rejected: the owner's profile chooses the model (`review-profiles.md`).
- **`ask`.** Not offered: no command carries the checkpoint, so no preview carries a digest. An `ask` entry reads as
  `block`.

## Consequences

- Good: at `delegated` or `none`, an approved plan runs from one increment to the next without the owner. That removes
  most of the repeated owner input seen in the logs.
- Good: the default stays `block`, the key is personal and of the `governs` class, and every stop in item 9 still stops.
- Bad: enforcement is in the skills. `wb increment-check` is read-only and records nothing, so a mistaken agent could
  commit without running it. The installer would not notice.
- Bad: at `none`, the only review is the same-harness agent's. That is the owner's choice of level.
- Bad: the engine's reviewer reads the files itself. A hash shows what was named, not what was read. If the reviewer
  cannot see an uncommitted change, a round could converge without reading it. The live trial is what shows this.
- Bad: the engine's reviewer, an outside vendor's model under today's profile, reads the increment's files, as it already
  reads plans.
- Neutral: the commit itself has its own key, `wb run safe-git commit`, whose level is separate from this one. When that
  key is at `delegated`, it still renders the owner's prompt as a fall-back. The action-review hook decides it. When the
  hook's engine declines, fails or times out, the prompt stays open and the run stops there. The owner's trial of that hook (increment F of
  `2026-11-08-action-review-cutover-for-commit`) is not yet recorded as finished.

## Evidence

Made on 2026-12-08 at commit `a43ac6c`. What was run:

- reads of the files below;
- the document checks, `wb run code-work check` (129 plans, no problems) and `wb check` (no problems), with the workbench
  installed in this repository at that commit;
- two untracked scratch scripts over the logs.

- **The knowledge-base logs.**
  - **Source:** the Claude Code session transcripts of the knowledge-base project, read on 2026-12-08. They are untracked
    and one of them was still growing, so they are cited by description, with the hashes of what was counted.
  - **Tool:** run with Python 3.15.0 and `-I`:
    - the extraction script, SHA-256 `2feb5a3ff3b3ed13d096e2413340a13de9db7b191ba61778f397b93ffc098ade`;
    - the counting script, SHA-256 `68cd52139ec36aaf36a0ccf77111c16c38e8d655fe9a708cb6669acb6625788f`.
  - **What was counted:**
    - the extract of the owner's messages, SHA-256 `ee2389211fe16bdfd5dafc9e22dde91bb068178f488a5201e734429817d30e44`;
    - the extract of the tool errors, SHA-256 `fdb5b31562608ac73d7fd7e8ba9a47281d6454d15a6607b17ba3529d8564b0d7`. The bare "yes" counts were 75 of 624 owner messages in December and 122 of 2,314 in November.
  - **Conclusion:** the counts are approximate. One large session holds most of them, and about 279 error records carried
    no timestamp.
- **The code that constrains this record:**
  - `workbench/delegation.py`, `_profile_gate`, which compares the recorded request with each listed profile's
    definition, and also refuses unless `approve-plan` reads `delegate`;
  - `workbench/settingscmd.py`, which prints only the names in `delegate-profiles`. So the agent cannot make the
    comparison itself, and increment E adds `wb increment-check`;
  - the review engine's `convergence`, today limited to plans.
- **The plan's reviews.** It was reviewed in three rounds by the `reviewer` agent and in four by the review engine. The
  engine converged in round 4. The review record is in the plan.
