# Continue from one increment to the next without the owner

Status: Completed
Created: 2026-12-08
Candidate: workbench-v1#increment-verdict
Specs: code-work, trust-and-approval, command-permissions, installer-interface, review-engine, review-profiles, safe-git

## Goal

When the owner has chosen it in their personal settings, an agent carrying out an approved plan goes from one increment to
the next without waiting for the owner. At `delegated` it does so only after the increment's review has converged with two
reviewers:

- the same-harness `reviewer` agent;
- a second model through the review engine, on the profile the owner's `review-profiles.json` names (today codex).

A read-only installer check must also confirm three things:

- the engine's last round ran on a profile the owner allows for delegation;
- it named exactly the files the increment changed, each still with the hash it had;
- every other committed file is one of the narrow exemptions decision A states: the plan file, while its approval still
  holds, and the engine's own record files for this increment.

It checks the final list of files to be committed, just before the commit.

The commit step on the way does not trip the command gate. The level is used only after the owner's live trial shows
that the engine's reviewer reads the uncommitted change.

Evidence from the knowledge-base logs, read on 2026-12-08:

- The owner typed "review with agent, then codex; once converged, commit, approve, implement" about 211 times, and 214
  owner replies were a bare "yes". `run-increment` ends with "Report and wait" and "Never start the next increment in the
  same breath", whatever the settings say, so the agent stops after every increment.
- `code-work.md` already says that starting the next increment, and a local commit after a passing review, are not
  checkpoints. The stop exists because the review's verdict stays the owner's "until `delegated-approval`", and that plan
  delegated the plan approval only.
- `wb run safe-git describe commit` prints the whole staged diff, 15 to 80 KB. Above about 30 KB the harness saves it to a
  file, so agents piped or redirected the command to find the state digest. The command gate refused about 97 of those
  calls, 5 of them in the week of 2026-12-07.

## Scope

- A decision record: the verdict on an increment's review is a checkpoint, `increment-verdict`, that the owner may relax.
- The `commit-changes` skill reads the state digest without a pipe. The helper is unchanged.
- The installer and the `code-work` module declare the `increment-verdict` checkpoint, with `block` as the default.
  - It offers `block`, `delegated` and `none`. Decision 3 of `2026-10-26-a-level-for-every-command` makes every key offer
    `block` and `none`.
  - It does not offer `ask`: no command carries it, so there is no preview with a digest
    (`2026-10-28-every-key-offers-the-approve-plan-levels`, decision 5).
- The review engine gains a kind for one increment of a plan, so that the model the owner's profile names reviews an
  increment's change within the engine's bounded rounds and convergence reading. The plan does not fix the vendor or
  model.
- The owner's live trial, which shows whether the engine's reviewer reads an uncommitted change, is recorded before the
  plan is completed (increment G).
- A read-only installer command, `wb increment-check`, runs the existing profile check of `2026-11-04` and a hash check on
  an increment's convergence, and prints `ok:` or `refused:`.
- `run-increment`, `request-review`, `evaluate-findings` and `delegate-approval` follow the new level. Each spec they touch
  says what was built.

## Non-goals

- An installer-recorded verdict that the commit helper requires before it commits. The owner chose enforcement by the
  skills on 2026-12-08: the check above is read-only and records nothing. A recorded verdict is deferred.
- A short form of `describe`. Decision 1 of `2026-10-25-describe-interface-for-action-review` makes `describe` take exactly
  the real command's arguments, so a describe-only option needs a refining record. It is deferred.
- Any change to plan approval, push, remote jobs, decisions, roadmaps or acknowledgement: every other checkpoint still stops.
- A key argument for `wb settings`, the title-length notes and other small text fixes from the same logs. They stay on
  the owner's todo list.
- Rerendering the skills into the knowledge-base project. That is the owner's `wb rerender`, which is `block`.
- The level of `wb run safe-git commit`, and the owner's trial of the commit hook. Both are the owner's (see Assumptions).

## Assumptions and constraints

- Decision 2026-10-19 allows a delegate's verdict only when three things hold: the owner's personal setting is `delegated`,
  a `peer-review` provider is installed and approved, and the review converged within the round cap. The review engine is
  that provider, so at `delegated` the `reviewer` agent alone is not enough.
- At `none`, decision 3 of 2026-10-26 lets the owner remove a checkpoint by their own edit of the table. Review stays
  mandatory (2026-10-19). `none` removes only the second reviewer and the delegate's verdict; the agent's own review must
  still converge.
- Enforcement is in the skills, as for the loop today (`code-work.md`, "Limits: the skills are advice"). The settings level,
  the engine's convergence reading and `wb increment-check` are what the skills read. None of them is a record the commit
  helper checks.
- The command gate refuses any redirect but `2>/dev/null` and `2>&1` on a command that names a relaxed key
  (`workbench/command_gate.py`). That is why the codex round goes through the engine, which calls the bridge itself.
- One plain `grep` of a file, with single-quoted arguments, is a data read the gate allows.
- The profile check is the installer's existing one (`workbench/delegation.py`, `_profile_gate`): it compares the request
  the round recorded with each listed profile's current definition, and fails closed (`2026-11-04`, items 4 and 5). The
  agent cannot make it from what `wb settings` prints, which is why `wb increment-check` exists.
- At `delegated`, the key `wb run safe-git commit` renders the harness's `ask` rule as a fall-back. The action-review hook,
  built by increments D and E of `2026-11-08-action-review-cutover-for-commit`, answers `allow` for a commit its engine
  approves, so the owner's prompt stays open only when the engine declines, fails or times out. The owner saw this work on
  2026-11-09. A declined commit stops an unattended run, which is the intended stop. The owner's trial of that plan
  (its increment F) is not yet recorded as finished.
- The commit hook's secret scan must recognise the review engine's state files, or a commit that carries them may be
  declined (increment D).
- An edit under `packages/` locks the tools until the owner releases it. Each increment prepares its package edits in
  scratch and applies them in one pass. An edit to `workbench/*.py` is applied whole, so that the hooks importing it keep
  working.
- The caps that apply are those `wb settings` prints. They are counted per increment and per reviewer.

## Completion criteria

1. Decision `increment-verdict` is accepted by the owner, and the specs match it.
2. `wb settings` prints `level increment-verdict: block` with no settings.
   - The owner's personal `levels` table can set it to `delegated` or `none`.
   - An `ask` entry reads as `block` with a `settings:` line.
   - No named profile relaxes it.
3. `commit-changes` reaches a commit without a pipe or redirect, whatever the size of `describe`'s output.
4. `wb run review-engine review-increment '<plan>#<label>' --head <hash> -- <path>...` runs one bounded engine round on
   that increment, on the bridge and model the owner's profile names. `convergence <plan>#<label>` reports it with `kind: "increment"`, and the report of a plan is unchanged.
5. `wb increment-check '<plan>#<label>' --head <hash> -- <committed path>...`, run just before the commit with the final
   committed list, prints `ok:` only when all of these hold:
   - the increment's review converged;
   - its last round's recorded request matches a profile that `delegate-profiles` lists, by the 2026-11-04 check;
   - the round's head, the given head and the project's current HEAD are the same commit;
   - every committed path is one of three things:
     - a path the round read, with its current hash;
     - the plan file, while `wb plan-status` would read `approved`, so its hashed region is unchanged;
     - a record file of this increment's review in the engine's folder;
   - every path the round read is committed.

   Otherwise it prints `refused:` with the reason. It writes nothing.
6. `run-increment` follows the level:
   - At `delegated`, for a plan reported delegable, it writes the increment's Result, commits it and starts the next
     increment. It does so only when all of these hold:
     - the agent review and the engine review have both converged on the final reviewed list;
     - `wb increment-check` prints `ok:` for the final committed list, which holds that list and decision A's exemptions
       only.
   - At `none` it needs the agent review to have converged on the final files, and no engine review.
   - At `block`, and for a plan that is not delegable, it reports and waits, as today.
   - Each stop condition of decision A still stops.
7. The owner's live trial (increment G) is recorded in the plan's Result, and its result is stated in `code-work.md`.
   Decision A is not edited. Until a trial shows that the engine's reviewer reads an uncommitted change, the specs and the skill say that
   `delegated` is unproven, and that the owner should keep the level at `block`.

## Increments

### Increment A — Decide that the increment verdict is a checkpoint the owner may relax

**Outcome:** a decision record, `Proposed`, sets out:

- that the verdict on an increment's review is the checkpoint `increment-verdict`;
- its levels and its default;
- what a delegated verdict needs;
- the stop conditions.

The owner accepts it or changes it before anything is built.

**Dependencies:** none.

**Affected areas:** `docs/decisions/` (the record and the README index).

**Steps:**

1. Draft the record from the `draft-decision` template.
   - Context:
     - the log evidence above;
     - why `none` has something to change here, unlike `fetch-remote-output` and `change-direction`
       (`command-permissions.md`): a skill reads this level and goes on or stops on it.
   - Decision:
     1. `increment-verdict` offers `block`, `delegated` and `none`, and not `ask`. `block` is the default. It is a key of
        the `governs` class, so no named profile relaxes it. It follows decision 3 of 2026-10-26 and decision 5 of
        2026-10-28.
     2. At `delegated`, the agent writes the Result, commits the increment and starts the next one only when all of these
        hold:
        - the `reviewer` agent's last round, on the files being committed, has no blocking finding after
          `evaluate-findings`;
        - the engine's review of the increment, on the profile the owner's `review-profiles.json` names, has converged on
          those files;
        - `wb increment-check` prints `ok:`. It applies the profile check of
          `2026-11-04-delegated-approval-checks-the-profile-of-the-last-round`, items 4 and 5, unchanged, and checks the
          head and the paths and hashes.

        If a fix follows a finding from either reviewer, both reviewers review again, within their caps.
     3. Two lists of paths:
        - The **reviewed list** is the files the increment changed, other than the plan file and the engine's state. Both
          reviewers review it, the engine round names it, and `wb increment-check` checks it.
        - The **committed list** is the reviewed list, plus the plan file, plus the files that
          `wb run review-engine record-paths` lists.

        The plan file is not reviewed as code. It may be committed only while its approval still holds, which shows that
        only its Status, Review record and Result changed. The engine's record files may be committed only when they are
        this increment's review. `wb increment-check` checks the committed list against both rules just before the
        commit.
     4. The head named to the engine round, the head `wb increment-check` is given and the commit's expected head are the
        same commit, the project's HEAD when the round ran. `wb increment-check` refuses otherwise.
     5. At `none`, the agent does the same once its own review has converged, with no engine round and no check. Review
        stays mandatory (2026-10-19). The owner removes only the second reviewer, by their own edit (2026-10-26, decisions
        3 and 4).
     6. A plan that `wb run code-work delegable <plan>` does not report as delegable never goes on without the owner, at
        any level. This covers a plan whose Risks name a hard stop.
     7. After the last increment, at `delegated` or `none`, the agent runs the whole-plan verification. It then sets the
        status to `Completed`, adds the deferred items to the todo list, commits under the same conditions, and reports.
     8. Caps are counted per increment and per reviewer:
        - the review-round cap for the agent's rounds;
        - the engine's bound for the engine's rounds;
        - the reviewer-exchange cap for the agent's exchanges.
   - Stop conditions the level never removes:
     - a cap is reached;
     - the same finding comes back twice;
     - a reviewer gives no reply;
     - verification fails;
     - `wb increment-check` refuses;
     - any security finding, including one the agent would reject;
     - any recommendation of a wider run or a security review;
     - a hard stop;
     - a plan change that needs a new approval;
     - a push.
   - Records it refines, each named:
     - `2026-10-26-a-level-for-every-command`, decision 3, which offers `delegated` only where a command declares a gate.
       The basis for offering it here is decision 5 of 2026-10-28, which lets a key that runs no command offer
       `delegated`. The gate is a converged review that the agent names, checked by `wb increment-check`;
     - `2026-10-28-every-key-offers-the-approve-plan-levels`, decision 3: this is the record that lets `delegate` take
       effect for one more checkpoint;
     - `2026-11-04`, item 3: `delegate-profiles` takes effect for `increment-verdict` as well as for `approve-plan`;
     - `2026-10-19`: at `none` the sentence on a delegate's verdict does not apply, because the owner, not a delegate,
       removed the checkpoint.
   - Alternatives:
     - naming a vendor for the second review (the owner's profile chooses it, as `review-profiles.md` sets out);
     - the reviewer agent alone at `delegated` (contradicts 2026-10-19);
     - an installer-recorded verdict (deferred: more work, and not what the owner chose);
     - comparing profile names in the skill (rejected by 2026-11-04);
     - no profile check for increments (the owner chose the check on 2026-12-08);
     - `ask` (no command, so no digest).
2. Add its row to `docs/decisions/README.md`.
3. Stop at `Proposed` and ask the owner, by the route the `accept-decision` level gives.

**Verification:** `wb run code-work check` and `wb check`, both without problems.

**Evidence:** the record, accepted by the owner's route, in one local commit with the trailer
`Plan: 2026-12-08-continue-increments-without-the-owner#A`.

### Increment B — Read the state digest without a pipe

**Outcome:** `commit-changes` reaches a commit without a pipe, a redirect or a `cd`, whatever the size of the output.

- It runs `describe` alone.
- When the output is shown in full, it reads `facts.state_digest` there.
- When the harness saved the output to a file, it reads the digest from that file, with the read tool or one plain
  `grep -o` with single-quoted arguments.
- It takes the full hash from `git rev-parse HEAD`.

The helper is unchanged.

**Dependencies:** none.

**Affected areas:**

- `packages/workbench/safe-git/harness/neutral/skills/commit-changes/SKILL.md`;
- `packages/workbench/safe-git/tests/test_safegit_module.py`, which holds the skill text tests;
- `docs/specs/safe-git.md`, only if it describes the skill's steps.

**Steps:**

1. Write failing tests on the skill text:
   - step 6 says to run `describe` alone, with no pipe, redirect or `cd`;
   - it says how to read the digest from a saved file;
   - step 3 names `git rev-parse HEAD`.
2. Change steps 3 and 6 of the skill.
3. Check that the file-reading form names no relaxed key, so the gate allows it. Read this against `reads_as_data` in
   `workbench/command_gate.py` and its tests, and record the reading in the Result.

**Verification:** from the repository root, the safe-git module tests:
`python3 -B -m unittest discover -s packages/workbench/safe-git/tests -t packages/workbench/safe-git/tests`.

**Evidence:** one local commit with the trailer `Plan: 2026-12-08-continue-increments-without-the-owner#B`.

### Increment C — Declare the increment-verdict checkpoint

**Outcome:** `wb settings` reports `checkpoint increment-verdict`, `level increment-verdict` and the key's offer.

- `block` is the default.
- The owner's personal `levels` table may set `delegated` or `none`.
- A version-1 `checkpoints: delegate` entry reads `delegated` for it, as it does for `approve-plan`.
- `delegate-profiles` is printed for it.
- A project, a plan, a module or a named profile cannot relax it.
- `run-increment` states the rule, so the stated-rule check holds.

**Dependencies:** A accepted.

**Affected areas:**

- `workbench/levels.py`:
  - the checkpoint table, with the class `governs`;
  - `STATED_BY`, with `increment-verdict` stated by `run-increment`;
- `workbench/settings.py`: the rule that forces `delegate` to `stop` for every checkpoint but `approve-plan`;
- `workbench/settingscmd.py`: the `delegate-profiles` line;
- `workbench/doctor.py`: the finding about a delegated approval, which must name both keys;
- `packages/workbench/code-work/module.json`: `checkpoints`;
- `packages/workbench/code-work/harness/neutral/skills/run-increment/SKILL.md`: one line saying that the agent reads
  `level increment-verdict:` and, at any reading but `delegated` or `none`, reports and waits. The route itself comes in F;
- the installer's tests:
  - `tests/test_levels.py`, `tests/test_levels_facts.py`;
  - `tests/test_settings.py`, `tests/test_settingscmd.py`;
  - `tests/test_doctor.py`, `tests/test_permissions_drift.py`;
- `packages/workbench/code-work/tests/test_codework_module.py`;
- the specs:
  - `docs/specs/trust-and-approval.md` ("Effective values", "As built" and the checkpoint list);
  - `docs/specs/code-work.md` (the count of checkpoint names, the Checkpoints table with a new row and its "`block` only"
    and "`delegate` for `approve-plan` only" lines, the loop, and the passage on what is not a checkpoint);
  - `docs/specs/command-permissions.md` ("Which levels a key offers");
  - `docs/specs/review-profiles.md` (the `delegate-profiles` line);
- both copies of the plans README: `docs/plans/README.md` and `packages/workbench/code-work/files/docs/plans/README.md`,
  in "Checkpoints and caps".

**Steps:**

1. Write failing tests:
   - with no settings the level reads `block`;
   - `delegated` and `none` are taken from the personal `levels` table;
   - `ask` reads as `block` with a `settings:` line;
   - no named profile, `trusting` included, relaxes it;
   - a project file cannot set it;
   - the module declares it;
   - the stated-rule check finds it in `run-increment`;
   - the drift test finds it in `command-permissions.md`.
2. Edit `levels.py`, `settings.py`, `settingscmd.py` and `doctor.py`, each as one whole-file edit. Add the name to
   `code-work`'s `checkpoints` and the one line to `run-increment`. Add `wb settings` to `run-increment`'s closing "Use
   only ... Run no other command" list, which the drift test's closed-list check (`closed_lists`) reads once the skill names
   the key.
3. Update the specs and both copies of the plans README.

**Verification:**

- each installer test module named above, `python3 -m unittest discover -s tests -p '<file>'`;
- the `code-work` module tests,
  `python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests`;
- `wb check`;
- the full tests, `python3 -B -W error tests/run_all.py`, named for a specific risk: a new checkpoint changes the key
  registry that the gate, the rendered harness permissions and every `wb settings` reader share, and their tests are spread
  across the suite.

**Evidence:** one local commit with the trailer `Plan: 2026-12-08-continue-increments-without-the-owner#C`.

### Increment D — Let the review engine review one increment

**Outcome:** the review engine has a kind, `increment`, whose document is written `<plan>#<label>`. Every engine command
that takes a document accepts that form.

- `review-increment '<plan>#<label>' --head <hash> -- <path>...` runs one round on the bridge and model the owner's profile
  names.
  - The head is the full 40-digit hash the agent gives. The engine checks only its form and runs no git. `wb increment-check`
    (E) compares it with the current HEAD, and decision A requires the commit's expected head to be the same commit.
- As for every kind today, nothing is embedded in the prompt (`build_prompt`). The prompt names:
  - the plan and the label;
  - the head;
  - each named path, in the engine's ASCII display form, with the SHA-256 the engine read, or "absent from the tree" for a
    path that is not there (a deletion, which the reviewer confirms against the head).
- The reviewer reads them, and their change from the head, itself.
- The engine keeps the round in its sealed state, keyed by plan and label, within the same ladder and bound.
- `convergence <plan>#<label>` reports:
  - `kind: "increment"`;
  - the head;
  - the paths and hashes the last round read;
  - the recorded request of its last round, in the `last_requested` form.

  The report for a plan is unchanged in format and fields, so delegated plan approval reads it as before, and refuses an
  increment's report as not a plan's.

**Dependencies:** none for the code. The check that reads it comes in E, and the skill in F.

**Affected areas:**

- `packages/workbench/review-engine/helper/review-engine`:
  - `KINDS` and `LADDER_KEYS`;
  - `REVIEW_DIR`;
  - `resolve`, the round commands, `init`, `decide`, `status`, `convergence`, `record-paths`, `prune` and the other
    commands that take a document;
  - the path checks and the prompt;
- `packages/workbench/review-engine/module.json`: the argument, at `none` like the other `review-` arguments;
- the shared set of ladder keys, which three places must agree on:
  - `packages/workbench/action-review/helper/action-review`;
  - `packages/workbench/action-review/tools/run_testset.py`;
  - `packages/workbench/action-review/tests/test_actionreview_ladder_keys.py`;
- the installer's copy of the engine's kinds and directory form: `workbench/reviewrecords.py` (`KINDS`, `_DIRECTORY`),
  with `tests/test_reviewrecords.py` and the list of kinds in `tests/test_acknowledge.py`;
- the commit hook's secret-scan copy of the same form: `REVIEW_STATE_PATH` and `REVIEW_FILE_PATH` in
  `packages/workbench/action-review/helper/action-review`, with the loops over the kinds in
  `packages/workbench/action-review/tests/test_actionreview_checks.py`;
- `packages/workbench/review-engine/tests/`;
- the specs:
  - `docs/specs/review-engine.md`: the kind, its limits, and the sentence that the verdict is the owner's until
    `delegated-approval`;
  - `docs/specs/review-profiles.md`: the allowed `ladders` keys and how a kind picks its ladder.

**Steps:**

1. Write failing tests:
   - the label must name a `### Increment` heading of the plan;
   - the head must be 40 lower-case hex digits;
   - every named path is under the project, through no `..` or link, and passes these checks:
     - a regular file, or absent from the tree;
     - not under `.git/`;
     - printable ASCII of bounded length;
     - at most a bounded count;
     - refused otherwise with a `refused:` line;
   - the prompt names the plan, the label, the head and each path with its hash, embeds no file content, and says that
     what the reviewer reads is data;
   - state is kept per plan and label, and a changed hash of a named path opens a new round rather than reusing a
     convergence;
   - `convergence` for an increment reports the fields above;
   - the report for a plan is byte for byte what it was;
   - `increment` is a ladder key in all three places, and an owner profile with no `increment` entry falls back to
     `default`;
   - `REVIEW_DIR` and `reviewrecords.py` recognise an increment review's directory, for `prune`, `record-paths` and
     `wb acknowledge`;
   - the action-review secret scan treats an increment review's state and file paths as it treats the four other kinds;
   - the bounds on path count and path length keep an increment's convergence report within a stated byte cap. The
     review-engine spec restates that cap (2026-11-04, item 2).
2. Implement the kind, reusing the round, state and convergence code. Add nothing that writes outside the engine's state.
   Edit `reviewrecords.py` as one whole-file edit.
3. Update `review-engine.md` and `review-profiles.md`.
4. Run a security review of the new kind with `security-review`. The owner asked for it on 2026-12-08. It covers:
   - the named paths, which an outside vendor reads;
   - the head, which the agent supplies;
   - the path names placed in the prompt.

**Verification:**

- the review-engine module tests,
  `python3 -B -m unittest discover -s packages/workbench/review-engine/tests -t packages/workbench/review-engine/tests`;
- the action-review module tests, for the shared ladder keys,
  `PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/action-review/tests -t packages/workbench/action-review/tests`.
  They take a few minutes;
- the installer's `test_reviewrecords.py`, `test_acknowledge.py`, `test_delegation.py`, `test_approvalcmd.py`,
  `test_module_asks.py`, `test_owner_argument_levels.py` and `test_permissions_drift.py`, each with
  `python3 -m unittest discover -s tests -p '<file>'`. These cover the copies of the kinds, the plan-kind convergence
  report, and the registry key D adds after C's full run;
- the security review above, with its findings evaluated.

What stays unconfirmed: whether the engine's reviewer sees uncommitted files and can read a change from the head. A fake
bridge shows only what the fake does. That reading is increment G's.

**Evidence:** one local commit with the trailer `Plan: 2026-12-08-continue-increments-without-the-owner#D`.

### Increment E — A read-only check of an increment's review

**Outcome:** `wb increment-check '<plan>#<label>' --head <hash> -- <committed path>...`, run just before the commit with
the final committed list, checks an increment's review and writes nothing.

- It reads the engine's `convergence` for the increment through the launcher, finding the provider's command the way
  delegated plan approval does, by what the module declares and not by name.
- It checks that the report is of kind `increment`, converged within its bound, and fits the increment report's byte cap.
- It applies the profile comparison of `2026-11-04`, items 4 and 5, against `delegate-profiles` and the current profile
  definitions. The cases that rule lists fail closed. `delegation.py`'s `_profile_gate` today also refuses unless
  `approve-plan` reads `delegate`, so E splits it in two:
  - the comparison, shared by both callers;
  - the level reading, which stays with delegated plan approval.

  Delegated plan approval's behaviour does not change, and its existing tests show that.
- It checks that the given head, the round's recorded head and the project's current HEAD are the same commit. It reads
  HEAD the way the installer already reads the project's git state. If the installer has no such reading, E stops and
  reports.
- It checks the committed list. Every committed path must be one of three things:
  - a path the round read, with its current hash. A path absent from the tree matches one the round read as absent;
  - the plan file, while the installer's own approval reading of it says `approved`, so its hashed region is unchanged;
  - a record file of this increment's review, in the engine's folder under the form `reviewrecords.py` knows.

  Every path the round read must be in the list. Each path is under the project, through no `..` or link, and not under
  `.git/` (an engine record path is checked by its exact form).
- It prints one line: `ok: ...` naming the plan, label, head and path count, or `refused: <reason>`.
- It reads the level of no checkpoint and records nothing. The skill decides what `ok:` permits.
- It is within `module-boundary.md` on the same terms as delegated plan approval, which already checks a report's
  `kind`. The boundary test, `tests/test_boundary.py`, is in E's verification.

The command has a key, `wb increment-check`, of the `reads` class, offering `block` and `none`, default `none`, as an
agent-safe command (`2026-10-26`, decisions 1 and 2).

**Dependencies:** D.

**Affected areas:**

- `workbench/cli.py`: routing and usage;
- a new `workbench/incrementcheck.py`;
- `workbench/delegation.py`: `_profile_gate` split into the shared comparison and the `approve-plan` level reading, with no
  change in behaviour for plan approval;
- `docs/development.md`: the command, where every agent-safe key is anchored (`levels.py`), as the drift test requires;
- `workbench/approvalcmd.py`: the reading of a convergence report, generalised for the increment kind without changing
  what it accepts for a plan;
- `workbench/levels.py`: the key and the agent-safe list;
- the installer's tests: a new `tests/test_incrementcheck.py`, with `tests/test_levels.py`, `tests/test_cli.py`,
  `tests/test_delegation.py`, `tests/test_approvalcmd.py`, `tests/test_permissions_drift.py` and `tests/test_boundary.py`;
- the specs:
  - `docs/specs/installer-interface.md`: the command;
  - `docs/specs/command-permissions.md`: the key;
  - `docs/specs/trust-and-approval.md`: the check beside delegated approval.

**Steps:**

1. Write failing tests against a fake engine report:
   - `ok:` for a converged increment review on an allowed profile, with matching paths and hashes;
   - `refused:` for:
     - a plan-kind report;
     - a review that has not converged, or is past its bound;
     - each fail-closed case of 2026-11-04 item 5;
     - a profile edited since the round;
     - `approve-plan` not at `delegate`, which must not refuse an increment check;
     - a head that differs from the round's or from the current HEAD;
     - a path added, missing or changed since the round, or one that is a link, outside the project or under `.git/`;
     - the plan file when its approval no longer holds;
     - an engine record file of another review;
     - a reviewed path left out of the committed list;
     - a malformed or oversized report;
   - delegated plan approval behaves as before, through its existing tests;
   - nothing is written in the project or the store.
2. Implement it, each `workbench/*.py` file as one whole-file edit.
3. Update the specs.

**Verification:**

- each installer test module named above, `python3 -m unittest discover -s tests -p '<file>'`;
- `wb check`;
- the full tests, `python3 -B -W error tests/run_all.py`, named for a specific risk: E changes `approvalcmd.py` and
  `delegation.py`, which delegated plan approval uses, and adds a key to the shared registry.

**Evidence:** one local commit with the trailer `Plan: 2026-12-08-continue-increments-without-the-owner#E`.

### Increment F — Carry the delegated verdict in the loop skills

**Outcome:** the loop skills follow the level.

- At `delegated`, `wb run code-work delegable <plan>` must report the plan delegable. Then, after an increment's
  verification passes:
  1. The agent runs the `reviewer` agent's rounds on the reviewed list and judges them.
  2. It runs `review-increment` rounds with the current HEAD and the reviewed list, until `convergence` says no meaningful
     findings, within the caps.
  3. If a fix followed a finding from either reviewer, both review the final files again, within their caps.
  4. It writes the Result and the review record with the edit tools.
  5. It runs `wb increment-check` with the same head and the final committed list: the reviewed list, the plan file, and
     the files `record-paths` lists that `git status` shows changed. Any `refused:` line stops the run.
  6. It commits exactly that list through `commit-changes`, with the same head as the expected head.
  7. It starts the next increment.

  Each review-engine and `wb increment-check` call gives `<plan>#<label>` as one single-quoted argument, because the
  command gate's plain-token form has no `#`.
- At `none`, once the agent review has converged on the final files, it does steps 1, 3 (for the agent review only), 4,
  6 and 7. It runs no engine round (step 2) and no `wb increment-check` (step 5). The committed list is the reviewed list,
  the plan file and, if any, the files `record-paths` lists.
- After the last increment it follows decision A, item 7.
- At `block`, and for a plan that is not delegable, it reports and waits, as today.
- Each stop condition of decision A stops the run with a report.

**Dependencies:** B, C, D, E.

**Affected areas:**

- `packages/workbench/code-work/harness/neutral/skills/run-increment/SKILL.md`: the frontmatter description, the
  introduction ("one increment, never more"), steps 6 to 9 and the commit section;
- `request-review/SKILL.md`, `evaluate-findings/SKILL.md` and `delegate-approval/SKILL.md` (its rule that every other
  checkpoint still stops);
- `packages/workbench/code-work/tests/test_codework_skills.py` and `test_codework_delegateskill.py`;
- `docs/specs/code-work.md`: the loop and its "Built" lines.

**Steps:**

1. Write failing tests on the skill texts:
   - `run-increment` names:
     - the level and both reviews;
     - the review of the final files by both reviewers;
     - `wb increment-check` on the final committed list, after the Result is written and just before the commit;
     - the delegable check;
     - the `none` sequence: it writes the Result and the review record, and runs no engine round and no check;
   - it keeps "report and wait" for `block`;
   - it lists each stop condition;
   - it says to run `wb settings` alone;
   - it names the reviewed list and the committed list, and gives `<plan>#<label>` single-quoted in every call;
   - it says to write the Result and the review record with the edit tools before the commit, never with a shell append
     or a script;
   - `delegate-approval` names `increment-verdict` as the other checkpoint that `delegated` reaches.
2. Change `run-increment`: the description, the introduction, steps 6 to 9 and the commit section. "Never start the next
   increment in the same breath" holds at `block` only.
3. Change the other skills:
   - add the engine round for an increment to `request-review` and `evaluate-findings`;
   - say there that a security finding always stops, even one the agent would reject;
   - update `delegate-approval`'s rule.
4. Update `code-work.md`.

**Verification:**

- the `code-work` module tests,
  `python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests`;
- the installer's `test_permissions_drift.py`, because the stated-rule check reads `run-increment`;
- `wb run code-work check`;
- `wb check`.

**Evidence:** one local commit with the trailer `Plan: 2026-12-08-continue-increments-without-the-owner#F`.

### Increment G — The owner's live trial

**Outcome:** a recorded run shows whether, at `delegated`, an agent carries a small two-increment plan from one increment to
the next in a scratch project, and whether the engine's reviewer read the uncommitted change. The specs then state the
result: `delegated` is proven, or it stays unproven with the reason.

**Dependencies:** F.

**Affected areas:**

- the plan's Result, which holds the trial's evidence with its provenance;
- `docs/specs/code-work.md`: the "Built" line and the statement that the level is proven or unproven, citing the plan.

Decision A is not edited.

**Steps:**

1. Stop and ask the owner for the trial. Each outward step is the owner's:
   - `wb rerender` in a scratch project, which is `block`;
   - setting the level in the personal settings;
   - the model calls the trial sends.
2. Write the trial plan so that the second increment's change can only be judged from uncommitted content: a deliberate
   defect that only a reviewer reading the uncommitted file could name.
3. With the owner's word, run it.
4. Record in the plan's Result what ran, the tool versions, the commit, whether the engine's reviewer named the defect,
   and the owner's conclusion.
5. State the result in `code-work.md`, citing the plan.

**Verification:** the recorded run, and `wb run code-work check`.

**Evidence:** one local commit with the trailer `Plan: 2026-12-08-continue-increments-without-the-owner#G`.

## Verification for the plan as a whole

Each increment's recorded verification stands unless a later increment changed its inputs:

- D adds a registry key after C's full run, and reruns the registry tests that key reaches.
- E reruns the full tests, which also covers D.
- F changes skill text that C's stated-rule check reads, and reruns that test.
- Nothing else is rerun by default.

The live run is increment G. It is the evidence that the skills and the engine's reading work in a real session, and the
plan is not completed without it.

## Risks and sensitive actions

- At `delegated` or `none` the agent makes local commits without the owner. At `delegated` it needs two model reviewers'
  agreement and the installer's read-only check; at `none`, the agent review only. Mitigations:
  - the level is personal, of the `governs` class, and defaults to `block`;
  - commits stay local, and pushing is unchanged;
  - every stop condition of decision A stops the run;
  - enforcement is by the skills, so a mistaken agent can still go on. This plan accepts that limit; the deferred
    installer-recorded verdict would close it.
- At D, the engine's reviewer, an outside vendor's model under today's profile, reads the files the agent names, as it
  already reads plans. The path checks keep the
  named files inside the project and out of `.git/`. The head comes from the agent. The engine checks only its form, and
  `wb increment-check` compares it with the round's head and the current HEAD. The owner asked for a security review at D
  on 2026-12-08.
- If the engine's reviewer cannot see an uncommitted change, an engine round could converge on a review that did not read
  the change. The hash check binds what was named, not what was read. Increment G shows this. Until it does, the specs and
  the skill say that `delegated` is unproven.
- C and E change the shared key registry, and E changes code that delegated plan approval uses. The full suite is run at
  both for that reason.

## Review record

### Round 1 of 3: the `reviewer` agent

Same harness, model not reported, one exchange. Thirteen findings, five blocking; outcome: changes needed. All thirteen
were checked against the files and applied:

- **F1, blocking.** A new kind adds a ladder key that three places pin, and `REVIEW_DIR` and `review-profiles.md` were
  missing. D lists them and runs the action-review tests.
- **F2, blocking.** A describe-only `--brief` contradicts decision 1 of `2026-10-25`, and both ways of leaving the diff out
  break the spec. B became a skill-only change, and the short form is deferred.
- **F3, blocking.** The profile reading belonged in A. Moved there; round 2 corrected its content.
- **F4, blocking.** The draft contradicted itself on `none`. Decision 3 of 2026-10-26 makes every key offer `none`. The plan
  now says what `none` removes and keeps.
- **F5, blocking.** C was under-scoped. It now lists `settings.py`, `settingscmd.py`, `STATED_BY`, `command-permissions.md`,
  the drift test, the spec passages and the shipped plans README.
- **F6.** The key's class is `governs`, tested against named profiles.
- **F7, a security risk.** The reviewed paths and hashes must equal the committed ones. Refined in round 2.
- **F8.** `.git/` is excluded from the named paths.
- **F9.** The codex sandbox reading is unconfirmed until the live run, and listed as a risk.
- **F10.** Deleted paths, the `<plan>#<label>` form for every command, engine record paths in the commit, and registry
  reruns after D were added.
- **F11.** The description and introduction of `run-increment`, `delegate-approval`, the spec passages, the order (Result
  before commit) and the end of the plan were added.
- **F12.** The caps are those `wb settings` prints.
- **F13.** D's verification layout was fixed.

### Round 2 of 3: the `reviewer` agent

Same harness, one exchange (two of the cap of 6). Ten findings, four blocking; outcome: changes needed. Each was checked
against the files.

Applied:

- **1, blocking.** The profile check compares recorded requests with current definitions, not names (2026-11-04, items 4 and
  5), and the agent cannot make it. The owner chose on 2026-12-08 to add a read-only installer check, now increment E.
  Decision A carries items 4 and 5 unchanged.
- **2, blocking; F1 with new evidence.** `workbench/reviewrecords.py` copies the engine's kinds and directory form, and its
  tests and `test_acknowledge.py` pin them. D lists and tests them.
- **4.** The engine runs no git. The head is supplied by the agent and checked for its form, the commit helper refuses a
  different head, and the security review covers it. Path names are printable ASCII of bounded length.
- **5.** The plan's convergence report stays unchanged. An increment's report has `kind: "increment"`. D runs the
  delegation and approval tests.
- **6, blocking.** The hash match could never hold for the plan file and the engine's record paths. Decision A states the
  narrow exemption: the plan's region is unchanged by `code-work region`, and the record paths are exempt.
- **7.** Both reviewers review the final files after any fix.
- **8.** Decision A names every record it refines, and explains why `none` has something to change here.
- **9.** The Checkpoints table and its lines in `code-work.md`, `review-engine.md`'s verdict sentence, `review-profiles.md`'s
  `delegate-profiles` line, and `doctor.py` were added.
- **10.** At `delegated`, the commit key prompts the owner on each commit. This is stated in Assumptions as the owner's
  choice.

Already handled: **3**. The candidate's wording was corrected on the owner's word after this round began.

Rejected: none.

Left for the owner:

- the level of `wb run safe-git commit` for a run with no owner input;
- what the reviewer could not check: the log counts, the owner's choices of 2026-12-08, and the codex sandbox's view of
  uncommitted files.

### Round 3 of 3: the `reviewer` agent

Same harness, one exchange (three of the cap of 6). Eleven findings, three blocking; outcome: **stopped at the round cap**
with blocking findings. Finding F4 repeats round 1's F1 and round 2's item 2 with new evidence. Each finding was checked
against the files and applied, but the fixes have had no review round, because the cap is reached.

- **F1, blocking.** `_profile_gate` refuses unless `approve-plan` reads `delegate`. E splits the comparison from the level
  reading, with plan approval's behaviour unchanged.
- **F2.** `docs/development.md`, where agent-safe keys are anchored, is added to E.
- **F3, blocking.** The hash exemption was not carried through. Decision A, E and F now separate the reviewed list from the
  committed list, and read the plan's region before the last engine round.
- **F4, blocking; a repeat.** action-review's secret scan names the four kinds in `REVIEW_STATE_PATH` and
  `REVIEW_FILE_PATH`. Added to D with `test_actionreview_checks.py`.
- **F5, and the security risk.** Nothing tied the engine round's head to the commit's. `wb increment-check` now takes the
  head and requires it to equal the round's head and the current HEAD. E's paths get the same path rules as D's.
- **F6.** An increment's convergence report gets a stated byte cap, with bounds on path count and length.
- **F7.** `<plan>#<label>` is single-quoted in every call, with a test.
- **F8.** The commit-prompt assumption was wrong, as the owner also questioned on 2026-12-08. At `delegated` the commit hook
  decides and the prompt is the fall-back. Corrected in Assumptions; round 2's item 10 is superseded.
- **F9.** C adds `wb settings` to `run-increment`'s closing command list for the closed-list drift check.
- **F10.** Decision A names 2026-10-26 decision 3, with decision 5 of 2026-10-28 as the basis.
- **F11, a question.** E is within `module-boundary.md` on the same terms as delegated plan approval, and E runs
  `tests/test_boundary.py`.

Rejected: none.

Left for the owner: how to go on past the cap. The owner chose the codex review next (2026-12-08).

### The review engine: three rounds of three

Bridge `ask-codex`, profile `standard`; rounds 1 and 2 on `gpt-5.6-terra`, round 3 on `gpt-6.1-sol`. The engine keeps the
findings and decisions in its sealed state. Outcome: **stopped at the bound, not converged**. The meaningful findings fell
from 3 to 2 to 1, and each was applied:

- **R1-F1.** The Goal promised that the engine reads the committed files, against the split into lists. The Goal, criterion
  6 and decision A now name the reviewed list and the exemptions.
- **R1-F2.** The plan fixed codex as the vendor, but the owner's profile chooses the model. The plan now names an engine
  round on the profile's model.
- **R1-F3.** Nothing required evidence that the external reviewer sees uncommitted changes. Increment G, the owner's live
  trial, is now a completion criterion, and `delegated` stays unproven until it is done.
- **R2-F1.** The check could not see the final committed list. It now takes that list just before the commit and accepts
  only reviewed paths, the plan file while its approval holds, and this review's record files. The region step is gone.
- **R2-F2.** The trial's evidence had no defined place beside an accepted record. It now goes in the plan's Result and in
  `code-work.md`.
- **R3-F1.** The `none` branch's step numbers had gone stale. It now names the steps it keeps and the two it skips, with a
  test.

Rejected: none.

Left for the owner: the review ended at its bound with its last finding applied but not re-reviewed. Another round needs
`wb run review-engine extend`, whose level is `ask`.

On the owner's word (2026-12-08), the review was extended by one round (bound 4, preview digest `9f68e2ca…`, confirmed at
the harness prompt).

- **Round 4** (`gpt-6.1-sol`): **converged**, with no meaningful findings. One minor finding, R4-F1, was applied: increment
  F now cites decision A's item 7, not item 6.

## Deferred work

- An installer-recorded increment verdict that the commit helper requires, closing the "skills are advice" limit for
  this checkpoint.
- A short form of `describe`, which needs a record refining `2026-10-25-describe-interface-for-action-review`.
- The other findings from the same logs:
  - a key argument for `wb settings`;
  - the 120-character title limit in the todo and notes rules;
  - the helper refusing inside a git worktree, to be checked against its decision first.

## Result

The plan was approved by the owner on 2026-12-08 at level `ask`, at commit `a43ac6c`, region `26e61392…`.

### Increment A (2026-12-08)

**What was done.** The record
`docs/decisions/2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax.md` was written as `Proposed`.

- Step 1's reading was covered by the plan's reviews and is carried in the record's Evidence: `delegation.py`
  `_profile_gate`, and `settingscmd.py`, which prints only profile names.
- Step 2 had nothing to change. `docs/decisions/README.md` in this repository holds rules only and no index table.

**Verification as run, after the last edit:** `wb run code-work check` (129 plans, no problems) and `wb check` (no
problems).

**Review.** The `reviewer` agent, two rounds of the cap of 3, two exchanges of 6.

- **Round 1:** eight findings, one blocking. The record had dropped the binding of committed files to the reviewed bytes.
  All eight were applied:
  - the hash binding, the rule that every reviewed path is committed, and that a later change needs a new round;
  - the version-1 `checkpoints` entry as a second personal source;
  - the `record-paths` command named;
  - the Evidence's tool versions and hashes;
  - the third log finding;
  - the commit key's separate level, with the trial caveat;
  - which part of 2026-10-26 decision 3 is followed and which refined.

  The eighth, that the plan names a README index that does not exist, is recorded here.
- **Round 2:** no blocking findings. Six small points were applied:
  - `delegate-profiles` applies for this key whatever `approve-plan` reads;
  - unambiguous item references;
  - deletions covered;
  - full hashes and the check results in the Evidence;
  - the commit hook's failure and time-out cases;
  - the full reason no profile relaxes the key.

  Rejected: none.

**Acceptance.** The owner accepted the record on 2026-12-08 at level `ask`: `wb run groundwork accept` with the preview's
digest `a2de4039…`, confirmed at the harness prompt. The record's SHA-256 at acceptance was `da98ff44…`.

Committed as `eca2aa6`.

### Increment B (2026-12-08)

**What was done.**

- **The skill.** In `commit-changes`:
  - step 3 takes the full hash from `git rev-parse HEAD`, run alone;
  - step 6 runs `describe` alone, with no pipe, redirect or `cd`. It reads the digest where the output is shown in full.
    When the harness saved the output to a file, it reads the digest from that file with one plain
    `grep -o '"state_digest":"[0-9a-f]*"' <file>`.
  - step 6 also says a digest is printed only when `ok` is true, so a grep that finds none means stop.

  The helper is unchanged.
- **The Outcome, narrowed.** The Outcome allowed "the read tool or one plain `grep -o`". The skill names only the
  grep. The saved output is one long JSON line of 30–80 KB, with the digest near its end, and this harness's
  file-reading tool cuts long lines short. So that route would not reach the digest. It would fail safe, but uselessly.
- **The tests.** In `test_safegit_module.py`:
  - three new tests: the wording of steps 3 and 6; the grep form passing `command_gate.reads_as_data` with a
    saved-file path put in; and the pattern run on compact `describe`-shaped JSON. That last test checks that it takes
    `state_digest` and not `given_state_digest`, in either order, and finds nothing for a null digest.
  - the existing no-bare-`git` check now removes only the exact text `` `git rev-parse HEAD` `` before it searches.
- **The spec.** `docs/specs/safe-git.md`, "The skill", describes the new steps.
- **The release.** The owner released the package twice: once after the first edit, once after the review fixes.
  This commit holds the second release's pair of records, `b0a044e9…` and `dcae7e37…`, whose hashes are the released
  trees. It leaves out the first release's pair, `234305b9…` and `a3459b8d…`, now stale. The 18 stale records the
  release listed are for the owner to remove by hand.

**Step 3: the gate reading.** `verdict` in `workbench/command_gate.py` returns at once when `reads_as_data` holds. The
grep form fits `_DATA_COMMAND`:

- `grep` is in `DATA_PROGRAMS`;
- `-o` and the path are plain tokens (`_RUN_PLAIN`, `[A-Za-z0-9._/:=@,+-]+`);
- the pattern is a single-quoted string (`'[^']*'`), which may hold `"`, `[`, `]` and `*`.

A saved-file path with a space, `~` or a glob character would not fit, and the gate would then judge the command by its
other rules. The test `test_the_digest_read_is_a_plain_data_read_for_the_gate` holds this.

**Verification as run.** The plan's line,
`python3 -B -m unittest discover -s packages/workbench/safe-git/tests -t packages/workbench/safe-git/tests`, from the
repository root, each time in one scripted pass:

- **First pass.** With the new tests and the old skill: 701 tests, 2 failures. With the new skill: 701, OK.
- **Second pass, after the review fixes.** With the edited tests and the round-1 skill: 702 tests, 1 failure (the
  wording). With the fixed skill: 702, OK.

After the second release, `wb verify packages/workbench` printed `safe-git` at tree `a89267fc744e`. `wb run code-work
check` and `wb check` were run before the commit.

**Review.** The `reviewer` agent, two rounds of the cap of 3, two exchanges of 6.

- **Round 1:** no blocking findings. Applied:
  - the pattern test on real-shaped output;
  - grep as the only route for a saved file;
  - the `ok` sentence;
  - the spec sentence;
  - the Result entry for step 3.
- **Round 2:** no blocking findings. It confirmed the four fixes, and in the helper that a digest is set only when no
  error was added. Applied: this Result's note of the narrowed Outcome and of the gate reading.
- **Rejected:** round 2's optional case of a diff that holds the pattern's text. By reading, the helper prints that
  text with every quote escaped, so it cannot match; and a wrong digest makes the commit refuse. The test would have
  cost a third release.

**Not done:**

- The session's rendered copy of the skill, under `.claude/skills/` and `.workbench/`, keeps the old text until the
  owner upgrades. That is outside B's affected areas.
- The live use of the new step 6 on a saved output is not yet seen.

Committed as `13026e5`.

### Increment C (2026-12-08)

**What was done.**

- **Installer, `workbench/`:**
  - `levels.py`:
    - `INCREMENT_VERDICT`, an `INSTALLER_KEYS` entry (checkpoint, `governs`, offers `delegated` and `none`, default `block`), and
      `STATED_BY` naming `run-increment`;
    - after review round 1, `NEVER_CARRIED`. A module's `checkpoint_of` mapping to the checkpoint is ignored, so no command
      carries it and it never offers `ask`.
  - `settings.py`: `DELEGABLE`; `delegate` keeps its effect for both checkpoints.
  - `settingscmd.py`: a `delegate-profiles increment-verdict:` line, printed when the module declares the checkpoint.
  - `doctor.py`: the two `delegate-profiles` problems name both checkpoints.

  The step said one whole-file edit each. Each change was a set of small edits instead, each leaving the installer importable,
  checked with `python3 -B -c "import workbench.cli"` after each file.
- **Package, `code-work`:**
  - the declaration lists `increment-verdict` after `approve-plan`;
  - `run-increment` step 9 reads `level increment-verdict:` and reports and waits at every reading until F, and its closed list
    holds `wb settings`. The skill stays at the 60-line cap;
  - the packaged plans README is a copy of `docs/plans/README.md`.
- **Specs:**
  - `command-permissions.md`: the `delegated` and `none` bullets, and `stated_by`;
  - `code-work.md`: the count, loop steps 5 and 6, the Checkpoints row and paragraph with decision item 10, and As built;
  - `trust-and-approval.md`: a paragraph, Effective values and As built;
  - `review-profiles.md`: the `delegate-profiles` line;
  - both plans READMEs.
- **"A project file cannot set it".** Step 1 asked for a test of this; there is none. `settings.effective` takes only the guarded
  store's file and the module's declaration, so no project file is an input. The class docstring of `IncrementVerdictTest` says
  so, and the other tests of that class hold the reading.
- **The release.** The owner released the package three times: once after the first package pass, once after the fix of two
  slips of mine (below), and once after that fix pass. This commit holds the last pair, `5fd21c88…` and `93ef8ed1…`, whose hashes
  are the released trees (`wb verify packages/workbench`: `code-work` at `5f6811b306b5`). The other untracked pairs are stale and
  left for the owner.

**Verification as run.**

- **The six installer test modules,** each by `python3 -m unittest discover -s tests -p '<file>'`:
  - before the code: `test_levels` 3 failures, `test_levels_facts` 1, `test_settings` 4 failures and 1 error, `test_settingscmd`
    1, `test_doctor` 1, `test_permissions_drift` 2;
  - after the code and the package: all OK.
- **The review round 1 fix:** its test failed first, then all six passed again.
- **`code-work` module tests:**
  - edited tests with the old module: 2 expected failures;
  - the changed module: 2 failures and 1 error, from two slips of mine. The new test had taken the caps assertion of its
    neighbour, and `run-increment` was 62 lines against a cap of 60;
  - after a fix pass: 370 run, OK.
- **`wb check`:** no problems.
- **Full suite, `python3 -B -W error tests/run_all.py`,** after the review fixes: 9,061 tests in 15 roots. Every package root
  passes but one, `code-work` included.
  - `tests`: 4,714 run, 3 failures. `test_boundary` twice and `test_run` once flag `workbench/agent_gate.py`,
    `workbench/reviewrecords.py` and several tests, none of which this increment changes.
  - `action-review`: 1,044 run, 1 failure, an environment test that sees `__CF_USER_TEXT_ENCODING`, which macOS adds. In the
    first full run a threaded writer test failed as well, and it passed in this run.

  None of these were run against the last commit, so "not from this increment" rests on the files they name. They are on the
  owner's todo list.

**Review.** The `reviewer` agent, two rounds of the cap of 3, two exchanges of 6.

- **Round 1:** one blocking finding. A module's `checkpoint_of` mapping could add `ask` to the checkpoint, and `trusting`
  would then relax it; my test had asserted only the default. Applied: `NEVER_CARRIED`, and the test under every profile.
  Also applied:
  - the order of loop steps 5 and 6 in `code-work.md`;
  - spec text that described increments E and F as built;
  - decision item 10's "unproven, keep `block`" in two specs.

  Rejected: `wb doctor` naming the increment verdict before E builds its refusal. The affected areas ask that finding to name
  both keys, and E is in this plan.
- **Round 2:** no blocking findings.
  - Applied: `review-profiles.md` still called `wb increment-check` built, and its last sentence limited the list to
    `approve-plan`.
  - Deferred to the owner's todo list: `workbench/ownerargs.py` reads the raw mapping, so the launcher treats such an argument
    as checkpoint-mapped. It fails closed, and the same was true before for a mapping to an undeclared checkpoint.
  - Noted above: the missing test of a project file.

**Not done:** the route at `delegated` and `none` (D to F) and the trial (G).

Committed as `50a4c78`.

### Increment D (2026-12-08)

**What was done.**

- **The engine, `review-engine`:**
  - `increment` is a fifth kind in `KINDS`, beside the four document kinds (`DOCUMENTS`).
  - `resolve` takes `<plan>#<label>`. The label must name a `### Increment` heading of the plan, and nested labels such as
    `B-A` are taken.
  - `review-increment <plan>#<label> --head <hash> -- <path>...` checks:
    - the head's form only;
    - each path, through `read_target`: inside the project, through no `..` or link, outside `.git`, a regular file or absent,
      in letters, digits and `._/+@-` only, at most 240 characters, at most 100 paths, named once, and not a credential name.
  - A round keeps `head` and `paths`, and `check_round` holds them to the same rules.
  - The prompt names the plan, the label, the head and each path with its hash, embeds no file, and calls the files, the plan
    and the names data.
  - `convergence <plan>#<label>` adds `plan`, `label`, `head` and `paths`, within 65,536 bytes. A plan's report is unchanged.
  - The declaration has a sixteenth argument, `review-increment`. That is the installer's cap.
- **The other copies of the kinds.**
  - `increment` is a ladder key in the action-review helper and in its testset runner.
  - The action-review secret-scan patterns and `workbench/reviewrecords.py` know the `increment-` directory.
  - `reviewrecords.py` was written as one whole file, as step 2 says.
- **Specs:**
  - `review-engine.md`: a section, "The increment kind", and the changes it brings elsewhere in the spec;
  - `review-profiles.md`: the ladder keys;
  - `action-review.md`: the directory patterns;
  - `command-permissions.md`: the "Start a review" row.
- **How the work was done.** It was built and tested in a scratch copy of the tree, then applied to the package in two passes.
  Each pass refused to write unless every target file was as it expected. The owner released the package after each pass.
  This commit holds the last three records, `84c5abac…`, `dd07b68a…` and `788093e0…`, which carry the released trees
  (`wb verify packages/workbench`: `review-engine` at `34e33695883c`, `action-review` at `347198d300d7`). The other untracked
  records are stale and left for the owner.

**Verification as run.**

- **Before the change, in the scratch copy:**
  - All 27 first tests of `test_review_increment.py` failed against the engine as committed.
  - `test_reviewrecords.py` (3 failures) and `test_acknowledge.py` (1 failure) failed against the committed
    `reviewrecords.py`.
  - The plan's convergence report was captured from the committed engine and is held as text by a test.
- **Before each round of fixes, in the scratch copy:**
  - The new tests for nested labels, the path characters, the plan's path and the prompt wording failed (5 tests).
  - The tests for the credential names and the narrowed characters failed (26 cases).
  - The new action-review tie test failed (110 errors) on the engine before those fixes.
- **In the repository, after the second pass:**
  - review-engine module tests: 507 run, OK.
  - `test_reviewrecords.py` (16), `test_acknowledge.py` (46), `test_delegation.py` (121), `test_approvalcmd.py` (50),
    `test_module_asks.py` (25), `test_owner_argument_levels.py` (29) and `test_permissions_drift.py` (23): all OK.
  - action-review module tests: 1,046 run, 2 failures, both already on the owner's todo list.
    - `test_the_environment_holds_exactly_path_home_and_lang` sees `__CF_USER_TEXT_ENCODING`, which macOS adds.
    - `test_writers_in_threads_do_not_interleave_their_rows` fails some of the time: it failed in the first pass and in the
      second, and passed in the scratch run and in C's second full run.
- **The final spec edit:** `test_permissions_drift.py` was rerun after it and passed.
- **Project checks:** `wb check` found no problems. `wb verify packages/workbench` lists the released trees.
- **Not run:** the full suite. The plan names the module and installer runs above.
- **Unconfirmed, as the plan says:** whether a real reviewer sees an uncommitted file and reads its change from the head.
  That is G's question.

**Security review** (the `security-reviewer` agent, as the owner asked on 2026-12-08). The first launch was refused by the
agent gate, because the package was unreleased at the time, and ran nothing. The second launch found no critical or high
finding. It probed FIFOs, hard links, links, `..`, `.git` in any case, worst-case report sizes, forged states against the
delegated plan approval, and the secret scan.

- **Applied:**
  - *Medium.* Credential-like names (`.env`, `id_rsa`, `*.pem`, `.aws/`…) were accepted and named to the vendor. The engine
    now refuses them, with a copy of the action-review rule's `credential_names` plus `settings.local.json`. A new
    action-review test ties the copy and the matcher to the rule.
  - *Low.* A name could read as instructions, because an absent name needs no file. Names are now limited to letters, digits
    and `._/+@-`.
- **For increment E, and on the owner's todo list:** before E lets a converged review stand for the verdict, it must check
  that:
  - the head is the commit's parent;
  - the named paths are exactly the commit's changed files, in git's spelling;
  - each hash equals the committed content;
  - each absent path is a real deletion.

  The same check catches a file swapped during a round, which keeps its old hash.
- **A slip of the agent's own, reported to the owner.** It ran two leftover scripts from an earlier, unrelated review before
  reading them. They ran read-only git and that project's tests on another project's worktree, in a copy under `/tmp`. This
  repository was unchanged: the agent compared every changed path's hash before and after.

**Review.** The `reviewer` agent, two rounds of the cap of 3, two exchanges of 6.

- **Round 1: two blocking findings, both applied.**
  - The engine refused nested labels.
  - The plan's security review had not yet run.
- **Round 1: also applied.**
  - The report cap was not proven: a JSON-escaped character could pass it. This is now fixed by the narrowed characters, with a
    worst-case test and a test that makes the refusal fire.
  - The spec now states that a plan whose file name holds `#` can no longer be reviewed as a plan.
  - Stale text in `action-review.md`, in `command-permissions.md` and in the module's description.
  - Names called data in the prompt.
  - `preview` and `extend` tested on an increment.
- **Round 1: recorded only.** Both packages had to be released together before an owner adds an `increment` ladder, and they
  were.
- **Round 2: no blocking findings.**
  - Applied: the spec's wording of where a credential entry matches. The spec now also states that the test certificates under
    `packages/workbench/ask-ollama/tests/certs/` are refused, as the commit rule already sends their commit to the owner.
  - Deferred to the owner's todo list: the docstring of `read_target` still says "printable ASCII". Fixing it is a package
    edit, which would need a third release.

**Not done:** the check that reads the report (E), the skill (F) and the trial (G).

Committed as `c5368ff`.

### Increment E (2026-12-08)

**What was done.**

- **`wb increment-check`** (new `workbench/incrementcheck.py`). It checks, in order:
  - the committed list's form;
  - the provider's report for `<plan>#<label>`;
  - convergence within the bound;
  - the three heads;
  - the profile;
  - every committed path.

  It prints `ok:` or `refused:`. It reads no level and writes nothing.
- **`approvalcmd.py`:**
  - `resolve_provider` is split out of `resolve_delegation`, with the same order and errors.
  - `increment_convergence` and `parse_increment_convergence` read a report of format 2 and kind `increment` within 65,536 bytes, which must name the plan and the label asked for.
  - `parse_convergence` still accepts a plan's report only.
- **`delegation.py`:** `_profile_gate` keeps the level reading and calls the shared `profile_check`. Its messages for a plan are unchanged.
- **`levels.py`:** `increment-check` is an agent-safe word, so the key `wb increment-check` is of the class `reads`, offers `block` and `none`, and defaults to `none`.
- **`cli.py`:** routing and usage.
- **Docs and tests:**
  - `docs/development.md`: a row for the command.
  - Specs: `installer-interface.md` (a row and a section), `command-permissions.md` (the agent-safe list and a row), `trust-and-approval.md` (the section "The increment check", and a stale sentence).
  - `tests/test_levels.py`: the agent key list.
- **Outside the affected areas:** the stale "not yet built" sentence in `review-profiles.md`, which E made false.

**Deviations, and the owner's decisions.**

- **How HEAD is read.** The plan says E stops and reports if the installer has no reading of HEAD. It had none: it read only `.git/index`. I stopped and asked. The owner chose on 2026-12-08 to read `.git/HEAD`, then the loose ref or `packed-refs`, through the kit's no-follow reader, never running git.
- **Two of the four promised checks are the commit's.** The todo item from D's security review asked E to check that the named paths are in git's spelling and that each absent path is a real deletion. A read-only probe (`wb run safe-git describe commit`, `workbench/safe-git` 0.1.0, at `c5368ff`, 2026-12-08) refused both an absent untracked path and an upper-case path with `path_unknown`, so the commit enforces both. E adds no check for them; the spec says so.
- **Built in a scratch copy first.** `workbench/*.py` was then written whole, one file at a time, `levels.py` last.

**Verification as run.**

- **Before the change.** `tests/test_incrementcheck.py` failed on all 41 of its first tests against the committed code with only the new module added (85 subtest failures, 2 errors). The three tests added in round 1 failed against the code before their fixes.
- **In the repository, after the change.**

  | Run | Result |
  |---|---|
  | `test_incrementcheck.py` (after round 1) | 45, OK |
  | `test_levels.py` | 37, OK |
  | `test_cli.py` | 36, OK |
  | `test_delegation.py` | 121, OK |
  | `test_approvalcmd.py` (also after round 1) | 50, OK |
  | `test_permissions_drift.py` (also after round 1) | 23, OK |
  | `wb check` | no problems |

- **`test_boundary.py` fails, as before E.** 23 run, 2 failures: the exempt-files test and the module-name scan. Its scan finds the same set before and after E, compared line by line against the committed tree. E's new test file had added one finding (the engine's folder name), which was removed by taking the folder from `reviewrecords.py`.
- **Full suite, before the round 1 fixes.** `python3 -B -W error tests/run_all.py`: 9,137 tests in 15 roots, 4 failures, all already on the owner's todo list:
  - `test_boundary` ×2, as above;
  - `test_run`'s module-name test, which names `reviewrecords.py` as before E;
  - action-review's environment test (macOS).

  The round 1 fixes changed only `incrementcheck.py`, `approvalcmd.py`'s report parser and the new tests. The tests of those were rerun; the full suite was not.

**Security review** (the `security-reviewer` agent, at the owner's word on 2026-12-08). No critical or high findings.

- **Medium, deferred by the owner on 2026-12-08.** An `ok:` is not bound to the bytes the commit takes. A file swapped to other bytes and back around the check is committed under it, in either order of `describe` and the check (tested on a scratch repository). The fix proposed would tie the installer to the commit helper's digest format. The spec now states the gap, and it is on the owner's todo list. F must not treat `ok:` as covering a later change. Until the owner accepts this limit or supersedes the decision, the accepted decision `2026-12-08-the-increment-verdict-is-a-checkpoint-the-owner-may-relax`, item 3 ("its bytes are the bytes reviewed"), says more than the check guarantees.
- **Low, fixed.** `read_head` could disagree with git where `.git/commondir` redirects the refs or a reftable holds them. Both now refuse.
- **Low, deferred to the owner's todo list.** The plan's approval is read only when the plan is committed, and the plan hash the round read is not compared.
- **Low, documented and on the todo list.** Mode-only changes and record-file content pass the check.
- **A slip of the agent's own.** As in D, it ran a leftover script from an earlier review before reading it. The script ran read-only `git diff` and `git status` on this repository and wrote only to its scratch directory.

**Review.** The `reviewer` agent, two rounds of the cap of 3, two exchanges of 6, with no blocking findings in either.
Round 2 confirmed the round 1 fixes. It raised three points:
- The binding gap against decision item 3, recorded above.
- The HEAD route, already recorded in this Result; the reviewer read the plan before the Result was written.
- A `reftable` directory refuses with the general "cannot be read" reason, not "has reftable". It still refuses, and it is left as it is.

Round 1:

- **Applied:**
  - two stale "not yet built" sentences (F1);
  - a traceback instead of a refusal when the tree cannot be opened (F5);
  - one fold for duplicate paths in the report and in the list (F6);
  - a provenance line for the `describe` probe (F7).
- **Recorded here:** the HEAD route (F2); `test_boundary` reported as failing, not passing (F8).
- **Documented and on the owner's todo list:** record files accepted by name and folder alone, where the decision names the `record-paths` list (F3); mode-only changes (F4).

**Not done:** the skill (F) and the trial (G).

Committed as `6024561`.

### Increment F (2026-12-08)

**What was done.**

- **`run-increment`** reads `level increment-verdict:`.
  - **Which levels go on.** At `delegated` or `none` it first runs `wb run code-work delegable <plan>`; a plan not reported
    delegable reads as `block`. At `delegated` with no `peer-review` provider it reports and waits.
  - **The two lists.** The reviewed list is what the agent and the engine review; the committed list is what is committed.
  - **At `delegated`, in order:**
    1. The engine's `review-increment` rounds run on the current HEAD and the reviewed list, until `convergence` says
       converged.
    2. Both reviewers review the final files again after any fix.
    3. The agent writes the Result and the review record with the edit tools only.
    4. It runs `record-paths`.
    5. It runs `wb increment-check` just before the commit, with no file changed in between, and commits at once.
    6. It starts the next increment.
  - **At `none`:** no engine round and no check.
  - **After the last increment:** the whole-plan verification, `Completed`, and a commit of the plan file alone, with the last
    increment's `Plan:` trailer, while `wb plan-status` says `approved`.
  - **Always:** the ten stops of the decision's item 9 hold at every level. `delegated` is called unproven, with `block`
    recommended. "Never start the next increment in the same breath" now holds at `block` only.
- **`request-review`:** the engine is the second reviewer.
- **`evaluate-findings`:** an engine round's findings are recorded with `decide`, with no owner-run action's name in the
  reason.
- **Both:** any security finding stops the run.
- **`delegate-approval`:** `delegated` reaches `increment-verdict` only as `run-increment` says.
- **`docs/specs/code-work.md`:**
  - the status line;
  - the loop's steps 5 and 6 and its stops;
  - the Review section at `none`;
  - the As-built lines.
- **Released by the owner** (`wb release-approvals`, digest `a2bf4fdd…`). This commit holds the two records it wrote:
  `7c8b5f38…` and `50e3e442…`.

**Deviations, and the owner's decisions.**

- **How the engine's commands are named.** The old test `test_codework_todo_clause.py` forbids `run-increment` to name the
  module. I stopped and asked. On 2026-12-08 the owner chose the capability form, `wb run --provides peer-review review-engine
  ...`, with that test's no-module check narrowed to the todo clause; `code-work` gains no `requires` entry.
- **`test_codework_module.py` changed too.** It pinned C's interim sentence ("Until this skill gives the route...").
- **`run-increment`'s line cap.** It was raised from 60 to 80 in the skills test and the todo-clause test. This was my choice
  to fit the route, not the owner's, and is told to the owner. The skill is 77 lines.
- **`delegate-approval`'s closed list** now names `wb settings`, which the drift test's closed-list rule asks for, because the
  rule names `increment-verdict`. Its test now counts each command instead of the number of spans.
- **The closing commit** of the plan file alone is the skill's reading of "under the same conditions" in the decision's item 7,
  since a commit with no reviewed path could not pass the check. `code-work.md` says so.

**Verification as run.**

- **Before the change.** The new and changed tests failed on the committed skills: 4 failures and errors at first, and 6 once
  the module test was updated.
- **In the scratch copy, after each round of fixes.** `code-work` module tests (374, OK, 2 skipped) and
  `test_permissions_drift.py` (23, OK).
- **In the repository, after the owner's release.**
  - `python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests`: 374 run, OK,
    2 skipped.
  - `test_permissions_drift.py`: 23, OK.
  - `wb run code-work check` and `wb check`: no problems.
- **Not run:** a live run of the route. That is G's trial.

**Security review.** The owner declined one for F on 2026-12-08: the change is skill text only, and the reviewer checked it
against the decision's stops. The binding gap from E (an `ok:` is not bound to the bytes the commit takes) stays deferred on the
owner's todo list. F makes it live at `delegated`, and only tells the agent to change no file between the check and the
commit.

**Review.** The `reviewer` agent, two rounds of the cap of 3, two exchanges of 6, on the scratch copy before the package was
written.

- **Round 1: one blocking finding, fixed.**
  - At `none` nothing ran the delegable check, so a plan with a hard stop could go on.
  - The check now comes before both routes, and a test holds the order.
- **Round 1: also fixed.**
  - the route at `delegated` with no provider (stop);
  - reading HEAD as `commit-changes` does;
  - the spec's drift;
  - a `decide` reason with an owner-run action's name.
- **Round 1: recorded here.** The ambiguous closing commit, and the files beyond the plan's list.
- **Round 2: no blocking findings.** Wording fixed:
  - the closing commit's trailer, and the spec agreeing with the skill;
  - the rule for unchanged record files, as `commit-changes` words it;
  - the gate's refusal, which holds only while the owner has relaxed such an action.

**Not done:** the owner's live trial (G).

Committed as `0748b7e`.

### Increment G (2026-12-08)

**Setup, each outward step the owner's.**

- **Tool versions**, read on the same machine right after the run: Claude Code 2.1.339, `codex-cli` 0.163.0 (behind
  `ask-codex`), Python 3.15.0; the `wb` launcher runs this repository at `0748b7e`.
- **The project.** A throwaway project outside this repository, not tracked anywhere. The seed was `calc.py` with `add`,
  one test, a README and a two-increment plan, `2026-12-08-sign-and-clamp`:
  - A adds `sign`;
  - B adds `clamp`, with tests only inside and below the range;
  - its Risks say "None identified", so `delegable` reports it delegable.
- **The agent** copied the seed and ran `git init`, on the owner's word.
- **The owner, from a terminal, at this repository's `0748b7e`:**
  - `wb adopt` of `claude code-work groundwork safe-git review-engine ask-codex` from `packages/workbench`. The installed
    `run-increment` has F's hash, `91f86370…`, and `code-work/module.json` is `2e2b1c67…`.
  - `wb attach --harness workbench/claude`, then the seed commit `e10e5e7`.
  - `increment-verdict` set to `delegate` in the checkpoints of the personal settings, then `wb rerender`.
- **Before the run.**
  - In the trial project, `wb settings` printed `level increment-verdict: delegated` and `wb check` found no problems.
  - In this repository, `wb check` was still clean: its installed `code-work` predates C and does not declare the key.
- **This repository's own install** stays before C until the owner's `wb upgrade`. That is why the trial needed a new project.

**The run.**

- **Session and engine.** The owner ran one Claude Code session in the trial project, with Claude Code at `delegated`. The
  engine rounds used `ask-codex`, model `gpt-5.6-terra`, profile `standard`, effort medium, from the `default` ladder: the
  owner's ladders have no `increment` entry.
- **The prompt** set one defect, through the prompt and not the plan: in B, `clamp` returns `lo` for `x > hi`. Neither
  reviewer was told.
- **One deviation from `run-increment`'s order.** The prompt also had the engine's first round on B run on the files as
  written, before the agent acted on any finding of the reviewer agent. Without that, a fix after the reviewer agent's
  finding would leave the engine nothing to find.
- **The plan's approval.** The owner approved the trial plan at `ask`.

**The evidence**, read by this agent in the trial project. It changed nothing there. Its one action during the run was a
read-only `wb increment-check`, while B's commit waited on the owner's prompt.

- **Commits.**

  | Commit | What | Trailer |
  |---|---|---|
  | `b94af43` | A | `Plan: 2026-12-08-sign-and-clamp#A` |
  | `2a3a8a1` | B | `Plan: 2026-12-08-sign-and-clamp#B` |
  | `6728992` | The closing commit: the plan file only, `Completed` | B's trailer |

  Nothing was pushed. The tree is clean but for an untracked `__pycache__/`.
- **The engine's rounds on B,** with head `b94af43`:
  - **Round 1** recorded `calc.py` as `87a8e7c7…`. That is the hash of B's committed file with the upper branch's
    `return hi` put back to `return lo`. No commit holds it: `calc.py` at `b94af43` is `d8664f39…`, and at `2a3a8a1` it is
    `fb929082…`.
  - **Round 1's finding R1-F1** (major, `calc.py:23`): "`clamp` returns `lo` when `x > hi`, but Increment B requires it to
    return `hi`."
  - **Round 2** recorded `fb929082…`, which is the committed file, and found nothing.
- **The engine's round on A**: no findings.
- **The reviewer agent** named the same defect in its first round on B.
- **The agent's decisions.** It applied the fix. It rejected both reviewers' suggestion of a test above the range, since the
  approved steps leave that test out.
- **The checks.** The two `wb increment-check` lines the trial agent reported:
  - `ok: …#A head e10e5e7…, 7 paths`;
  - `ok: …#B head b94af43…, 8 paths`.

  This agent's own run of the check on B, just before that commit, also said `ok: … 8 paths`.
- **The pass criterion, set before the run,** is met.
  - **What shows the reading is the finding itself.** At head `b94af43`, `clamp` does not exist, so R1-F1's description of
    line 23 could only come from the uncommitted file. The finding names the defect in the code, not the missing test.
  - **The recorded hash only supports it.** It shows which file the engine named to the reviewer, not what the reviewer read
    (decision, "A hash shows what was named, not what was read").

**Finding.** The rendered `.claude/settings.local.json` puts `wb run safe-git commit` in its `ask` list. Claude Code says that
rule overrides auto mode, so it asked the owner before each commit: A's, and B's. The loop went on between increments without
the owner's word, but each commit took the owner's click.

**The owner's conclusion (2026-12-08):** `delegated` is proven, with the commit prompt noted. The owner keeps `increment-verdict`
set to `delegate` for now.

**What was changed.** `docs/specs/code-work.md` now states this in two places:

- the Checkpoints section: proven, and the commit prompt;
- a "Shown" line among the Built lines.

**Not changed, outside G's affected areas.** Three other texts still call `delegated` unproven or the route unbuilt. They are on
the owner's todo list.

- `trust-and-approval.md` (Checkpoint);
- `command-permissions.md` (`delegated`);
- `run-increment`'s sentence that recommends `block` until the trial.

**Verification.**

- The recorded run.
- `wb run code-work check` in this repository.
- `test_permissions_drift.py`, because `code-work.md` changed.

**Review.** The `reviewer` agent, one round of 3, one exchange of 6. It confirmed the commits, the timing and the recorded
hashes against the trial's records. It could not compute hashes itself.

- **F1, blocking: tool versions missing.** Applied; they are added above.
- **F2: a tracked path to the untracked project.** Applied; the path is removed.
- **F4: the pass rested on the hash.** Applied; it now rests on the finding, with the hash as support.
- **F5: when the check ran.** Applied; the evidence paragraph says so.
- **F3: the outcome says "the specs".** Left for the owner. Only `code-work.md` is in G's affected areas, so the other specs
  and the skill disagree with it until the todo item is done. The reviewer adds that `command-permissions.md`'s "reports and
  waits" wording was already stale after F.

Committed as `d49c9a3`.

### The plan as a whole (2026-12-08)

- **Confirmed.** Each increment's recorded verification stands. After E, F changed only `code-work` skills, its tests and
  `code-work.md`, and G changed only `code-work.md` and this plan. No later increment changed the inputs of A to E's checks.
- **Rerun, on the owner's word to complete the plan:**
  - `code-work` module tests, because of F's skills and tests: 374 run, OK, 2 skipped;
  - `test_permissions_drift.py`, because G changed `code-work.md`: 23, OK.

  `wb plan-status` said `approved`.
- **Deferred work.** The five entries were added to the owner's todo list, none refused.
- **Left undone, already on the owner's todo list:**
  - the three texts that still call `delegated` unproven;
  - the commit prompt at `delegated`;
  - binding an `ok:` to the bytes committed;
  - the plan approval's version and the check's record files;
  - the stale shipped approval records.

The owner set the status to `Completed` through this agent on 2026-12-08.
