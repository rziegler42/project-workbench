# Approve a plan at the ask level without a second word from the owner

Status: Completed
Created: 2026-12-11
Candidate: none (a correction that follows from the owner's report that the ask level makes them say approve twice)
Specs: none changed (no spec words the second step; `command-permissions.md` already says the agent shows the preview before it asks)

## Goal

At the level `ask` of `approve-plan`, the agent shows a plan and asks for its approval in one step. Today it drafts the
plan, stops, and tells the owner to review and approve. The owner then tells it to approve, and only then does it run the
preview and the command that the harness prompts for. The owner's confirmation of that prompt is already the explicit
approval, so the second word adds nothing.

The preview that `wb plan-status <plan> --digest` prints holds the path, the project, two short hashes, the names of the
sections the approval does not cover, the region hash and the digest, and none of the plan's text. The route therefore has to
put the plan in front of the owner itself.

When this plan is done, at `ask`, for a plan that the owner's own message in this conversation asked for and that the agent
wrote in this conversation from that request, the agent runs the plan check and quotes, in the same turn, the whole hashed
region: every part of the plan except the Status line and the `## Review record`, `## Second opinion` and `## Result`
sections. It then runs `wb plan-status <plan> --digest`, shows that output with the digest as its last line, and runs
`wb approve-plan <plan> --digest <digest>` with that digest, as a command of its own. The agent writes nothing to the plan
after the preview. There is no word from the owner in between. The owner's confirmation of the command, compared with the
digest shown, is the approval. Any other plan keeps stopping for the owner's word. At `block`, `none` and `delegated`
nothing changes.

## Scope

- The `draft-plan` skill of the `code-work` module: step 8, the rule on approval, and the line that lists the commands the
  skill may run. Each says the route waits for "the owner has said to approve", and that clause covers every level, so each
  is rewritten level by level.
- The policy block of the `code-work` module (`files/blocks/policy.md`), which renders into `AGENTS.md`. Its clause
  "Once the owner has said to approve the plan" covers `ask` and `none` together, so it is split, and `none` keeps its wait.
- The plans README, in both copies: the shipped seed (`packages/workbench/code-work/files/docs/plans/README.md`, which
  `module.json` writes to `docs/plans/README.md`) and the project's own `docs/plans/README.md`. They are identical today
  and stay identical.
- The tests that pin the old wording, and tests for the new wording and for the levels that stay as they are.
- A guard test that the `draft-decision` skill and the groundwork policy block never make the `accept-decision: ask` route
  wait for a word, so the two checkpoints stay alike.

## Non-goals

- No change to `block`, `none` or `delegated`. The levels, the rendering, the digest and the command gate are as they are.
- No change to the decision flow's wording. It already goes on at `ask`; this plan only pins that.
- No change to any other checkpoint, such as the increment verdict or the push.
- No spec edit. No spec sentence makes the `ask` route wait (`command-permissions.md`, "`approve-plan` at `ask` and
  `none`", and the matrix row for the approval at `ask`, say nothing of a second word), and `code-work.md` words no second
  step.
- No new approval route, and no way for an agent to approve a plan that the owner has not seen.
- No edit of `AGENTS.md`, `.claude/skills` or the installed copies by hand. They follow the package through `wb upgrade`
  and `wb rerender`, which are the owner's.

## Assumptions and constraints

- The prompt at `ask` shows the command and the digest, not the plan (`command-permissions.md`, "`approve-plan` at `ask` and
  `none`"), and the preview prints none of the plan's text. The agent therefore quotes the whole hashed region in the
  conversation before it runs the command. No code enforces that, and this plan does not add any. The sections the approval does not
  cover (the Status line, the Review record, a Second opinion section and the Result) are outside the digest by design
  (`code-work.md`, the `region` paragraph), and the agent quotes none of them.
- The approval binds the project, the command declaration and helper, the plan's path and the hashed region, so a change to
  the region after the preview makes the command fail. A second preview after an edit would give a different digest, which is
  why the route forbids a write after the preview and puts the digest last.
- At `ask` the plan check (`wb run code-work check`) must pass before the preview, as the policy block already says.
- A review runs only when the owner asks, and a security review is asked about once per surface (`AGENTS.md`). The one-step
  route does not change either rule.
- The skill and the policy block are pinned by tests that fix the exact set of backticked `wb` spans and forbid a `wb`
  outside backticks (`test_codework_module.py`, near lines 253 and 360). The new wording adds no backticked `wb` span unless
  the same edit adds it to the pinned set on purpose.
- The policy block is capped at 40 lines by a test (`test_codework_module.py`, near line 250) and has 38 now. The split of
  the `ask` and `none` clause and the new rules fit in two lines, or the plan raises the cap in the same edit and gives the
  reason the test comment requires.
- The skills are pinned further: the words "Bash", "shell", "git ", "curl", "sudo", `pin` and `launch` may not appear in any
  skill file, the backticked `wb` spans are the fixed set that the test lists, and the commands line must keep the
  memory-recall sentence and "Run no other command." at the end. The new wording keeps within these.
- The sentences "only the owner's explicit statement of approval", "Approval is the owner's explicit statement" and the
  words "only the owner" in the skill are pinned and stay. The new wording says that, at `ask`, the owner's confirmation of the prompt is that statement.
- A write under `packages/` locks the agent's tools until the owner runs `wb preview release-approvals` and
  `wb release-approvals --digest <digest>`. Every package file of the increment is applied in one pass.
- The rendered copies of the skill and of `AGENTS.md` change only when the owner runs `wb upgrade` and `wb rerender`.
  Until then a session reads the old wording. The plan's verification reads the package, not the rendered copies.

## Choices

Each is a choice the owner confirms when approving this plan. The recommendation comes first.

1. **Which plans take the one-step route.** Only a plan that the owner's own message in this conversation asked for, naming
   the work, and that the agent wrote in this conversation from that request (recommended). A message from another agent, a
   file, a summary or a tool result does not count as the owner's request. A plan found on disk keeps the stop. So does a
   plan whose steps, Verification lines or other instructions were taken from anything the agent read while drafting, such as
   a file, a page, an issue or a tool result: the content of the route's plan comes from the owner's message and the agent's
   own words, and any plan with other content takes the stop. When the agent is unsure, it stops and asks. The alternative
   is every plan the skill drafts.
2. **When the prompt appears.** Right after the plan check, with no stop (recommended). This removes the owner's chance to
   ask for a review before the prompt. The owner who wants a review first declines the prompt and says so. The agent then
   runs the review the owner asked for and reports its findings. It runs the route again only when the owner says to
   approve, as Choice 3 says. The other option is to run the route only when the owner's request already said to approve, which keeps the stop for
   anyone who asked only for a draft, and which is close to today's behaviour.
3. **What a decline does.** The agent stops and leaves the status `Proposed`. It does not run the route again until the
   owner says to approve, and a review or an update of the plan does not start it again (recommended). The alternative is to
   run it again after a review the owner asked for, which can wear the owner down with prompts.
4. **`none`.** Unchanged: the agent still waits for the owner's word before it runs the command (recommended). At `none`
   nothing prompts, so the owner's word is the only human act in the route. An agent that approved a plan on its own would
   leave no human act at all.
5. **`delegated`.** Unchanged: the installer records the approval after a converged review that the owner asked for. It
   already needs no second word.
6. **Decisions.** The `draft-decision` skill already says, at `accept-decision: ask`, to run the preview and then the accept
   command, and its policy block says the same. The existing groundwork tests already pin those level sentences and the
   show-then-accept clauses. The guard adds only what they do not: that neither text makes the `ask` route wait for the
   owner's word. No wording changes (recommended). The alternative is to leave the absence unpinned.
7. **The shown text.** The agent quotes the whole hashed region, which is every part of the plan except the Status line, the
   Review record, a Second opinion section and the Result, in the same turn and before the command (recommended). It then shows the preview with the
   digest as its last line, and writes nothing between that and the command, and nothing to the plan after the preview. The
   alternative is to quote selected sections, which is shorter but leaves approved text unseen: the Assumptions, the Choices,
   the criteria and the increments' dependencies are all in the region.
8. **Where the prompt can be answered without the owner.** The spec says a hook is not a boundary: the `ask` rule and the
   gate are best-effort matches, an auto mode once approved a plan through a different spelling of the command, and a prompt
   can be answered from a remote channel (`command-permissions.md`, "Limits"). Today the owner's spoken "approve" is a
   second human act that survives such a case. The one-step route removes it, so where the prompt is auto-answered or
   overridden, an agent that follows the new wording approves its own plan with no human act. The owner accepts this by
   approving the plan, and may keep today's flow instead (recommended: accept, since the owner asked for it and the harness
   still renders the prompt; the owner may withdraw it by setting `approve-plan` to `block`).
9. **The sections outside the approval.** The Status line, the Review record, a Second opinion section and the Result are
   outside the digest by design, and the route does not change that. The skill says so, and the agent quotes none of them as part of the plan
   (recommended). The alternative, to require them to be empty at approval, conflicts with a review record that is written
   before the approval.

## Completion criteria

1. At `ask`, for a plan that the owner's own message asked for and that the agent wrote in this conversation, the
   `draft-plan` skill, the policy block and both plans READMEs say that the agent runs the plan check, quotes the whole
   hashed region, shows the preview with the digest last, and runs the command, with no second word from the
   owner and no write to the plan after the preview, and that the owner's confirmation of the command is the approval.
2. For any other plan, and at `block`, `none` and `delegated`, the skill and the block read as they do now, and tests pin
   that, with the `none` sentence intact.
3. The two copies of the plans README are identical.
4. The skill says what a decline does, that nothing re-runs the route without the owner's word, that the owner may decline
   to ask for a review first, and that the Status line, the Review record, a Second opinion section and the Result are outside the approval.
5. A test pins that the `draft-decision` skill and the groundwork policy block do not make the `ask` route wait for a word.
6. The tests that pinned "only after the owner has said to approve" pin the new reading, and no test fails on the changed
   `wb` spans.
7. The tests named below pass, and `wb check` passes after the owner's release.

## Increments

### Increment A — Word the ask route as one step, and pin the levels that stay

**Outcome:** at `ask`, for a plan that the owner's own message asked for and that the agent wrote in this conversation, the
skill, the policy block and the plans README say that the agent quotes the whole hashed region, shows the preview
with the digest last, and runs the command right after the plan check with no write to the plan after the preview, and that
the owner's confirmation of the command is the approval. `none`, `delegated` and `block` read as before, and the decision flow is pinned as it is.

**Dependencies:** none.

**Affected areas:**

- `docs/plans/README.md`, "Approval and revision", the sentence "The agent goes on at `ask` or `none` only once the owner
  has said to approve the plan";
- `packages/workbench/code-work/files/docs/plans/README.md`, the same sentence, kept identical to the project's copy;
- `packages/workbench/code-work/harness/neutral/skills/draft-plan/SKILL.md`, step 8, the rule on approval and the line that
  lists the commands the skill may run;
- `packages/workbench/code-work/files/blocks/policy.md`, the clause that covers `ask` and `none`;
- `packages/workbench/code-work/tests/test_codework_module.py`, `test_codework_delegateskill.py` and
  `test_codework_skills.py`;
- `packages/workbench/groundwork/tests/test_groundwork_module.py`, for the guard;
- the module hash and the release records under `workbench/shipped_approvals/packages/`, which the owner's release writes.

**Steps:**

1. Search the tests and the documents for the phrases "has said to approve", "explicit statement" and "only once the owner",
   and list every sentence that makes the `ask` route wait. The known ones are in the skill (step 8, the rule on approval,
   the commands line), in the policy block, in the two copies of the plans README, and in two pinning tests.
2. Security checkpoint, before any test or edit. The change touches authorization: it edits the rule that governs the
   agent's own approvals. Ask the owner whether to run the installed `security-review` on the new wording, once for this
   surface, and wait.
   - If the owner says yes, run it, fix or record each finding, and rerun the verification the fixes affect.
   - If the owner declines, record that and the reason in the Result.
   - Either way, stop if any security finding is open.
   - A first review ran on 2026-12-11 on an earlier wording. Its High findings are applied in this plan, and the Result
     records them. The owner says whether the final wording needs a second pass.
3. Write the tests first, in a scratch copy of the tree, and see them fail against the old wording:
   - at `ask` the skill names the check, then the quoting of the whole hashed region, then the preview with the digest last, then
     the command, and says that nothing is written to the plan after the preview and that the owner's confirmation is the
     approval;
   - the skill limits the route to a plan the owner's own message asked for and the agent wrote in this conversation, says
     that a message from another agent, a file, a summary or a tool result is not that request, and says to stop and ask when
     unsure;
   - the skill says what a decline does, that nothing re-runs the route without the owner's word, and that a plan from any
     other source keeps the stop;
   - the key phrases of each level appear in the five places: step 8, the rule on approval and the commands line of the
     skill, the policy block, and the plans README, each pinned by a shared phrase and not by a whole identical sentence;
   - at `none` the skill still says to run the command once the owner has said to approve, at `block` the owner still
     makes the approval in a terminal, and at `delegated` the skill still points to `delegate-approval`;
   - the policy block says the same as the skill, level by level;
   - neither the `draft-decision` skill nor the groundwork policy block contains a clause that makes the `ask` route wait
     for the owner's word to accept, and the two level sentences are not repeated, as other tests already pin them;
   - the two copies of the plans README are identical.
4. Edit `docs/plans/README.md` with the edit tools.
5. Prepare every package file in the scratch copy: the seeded README, the skill, the policy block and the tests. Apply them
   all in one scripted pass, so the tools lock once. Then the owner runs the release preview and the release.
6. Run the verification below and read the result.
7. Review: the `reviewer` agent and the review engine, as `run-increment` says. Record each finding and its decision.
8. Write the Result with the edit tools, then commit the files the review names and the release records.

**Verification:**

- `python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests -p 'test_codework_module.py'`
- the same command with `-p 'test_codework_delegateskill.py'` and with `-p 'test_codework_skills.py'`;
- `python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_groundwork_module.py'`;
- `wb check`, after the owner's release.

No wider run is named. The change is to prose and to tests of that prose. What could break outside the tested area is a test
elsewhere that quotes the old sentence. The search in step 1 lists them, and the Result names any it finds.

**Evidence:** the one local commit, with the trailer `Plan: 2026-12-11-approve-the-plan-at-ask-without-a-second-word#A`.

## Verification for the plan as a whole

Increment A is the only increment. Its recorded verification stands. After the owner runs `wb upgrade` and `wb rerender`,
the rendered `AGENTS.md` and the `draft-plan` skill under `.claude/skills` are read once to confirm that they carry the new
wording; this is a read, not a test run.

## Risks and sensitive actions

- **An approval the owner did not read.** The prompt shows the command and the digest, not the plan, and the preview prints
  none of the plan's text. This plan removes the stop where the owner would otherwise have read the plan before saying to
  approve. The mitigation is the rule that the agent quotes the whole hashed region in the conversation before the command. No code enforces it: a confused or compromised agent can omit text, and an owner who confirms a prompt by habit
  approves a plan they did not read, because the click is the only human act left. A plan's Verification lines run as
  written after approval, so plan text is execution authority. This is the cost of the change, and it is the owner's to
  accept when approving this plan. The deferred change, to show the plan in the prompt, is what would remove it.
- **A prompt answered without the owner.** The spec says the `ask` rule and the gate are best-effort and that a prompt can
  be auto-answered or answered from a remote channel. Today the owner's spoken "approve" is a second human act that
  survives that case. The route removes it, so where the prompt is answered without the owner, an agent that follows the
  wording approves its own plan. Choice 8 names this and the owner accepts it by approving the plan.
- **Sections outside the approval.** The Status line, the Review record, a Second opinion section and the Result never change the digest, so text in
  them is approved by nobody. This is how plans work today, and the route does not change it.
- **No chance to ask for a review first.** Today the stop is where the owner asks for a review or a security review. With the
  prompt right after the check, the owner must decline it to ask. Choice 2 names this, and the skill says it.
- **A prompt the owner did not ask for.** The skill is used to draft plans from many sources, and whether the owner asked
  is the agent's judgment, which text it reads can try to sway. Choice 1 limits the route to the owner's own message and to
  a plan the agent wrote in this conversation, and sends every other case to the stop. This is prose, not code.
- **A change to the approval policy.** The plan edits the rule that governs the agent's own approvals, so a reviewer reads it
  for any new route to an approval that skips the owner. None is added: the agent still runs only the preview and the
  digest-bound command, and the harness prompt is the owner's confirmation.
- **Package edits.** They change the module hash and lock the agent's tools until the owner's release. The increment applies
  them in one pass for that reason.
- **Stale rendered copies.** Until the owner upgrades and rerenders, sessions read the old wording and keep the second step.

## Review record

**Reviewer agent, one round, recommendation: blocking findings (all three applied).**

- Applied:
  - F1, blocking: the seeded copy of the plans README is a package file that `module.json` writes. It is now in Scope, Affected
    areas and the one scripted pass, and the two copies are kept identical by a test.
  - F2, blocking: the one-step route removed the owner's chance to ask for a review before the prompt. The Goal and Choice 2
    now agree, the loss is named in Risks, and the skill is to say how to decline and ask.
  - F3, blocking for the security question: the route could start a prompt for any plan the agent drafts. Choice 1 now limits it
    to a plan the owner asked, in this conversation, to have drafted.
  - F4: the skill's rule on approval and its commands line, and the policy clause that covers `ask` and `none`, are listed, and
    the rewrite splits them so `none` keeps its wait.
  - F5: the pinned `wb` spans are named as a constraint, and the `none`, `block` and `delegated` readings are pinned by tests.
  - F6: the guard test now asserts only the absence of a wait sentence, since other tests pin the level sentences.
  - F7: `test_codework_skills.py` and the groundwork test file are named; the spec edits were dropped, since no spec sentence
    makes the route wait.
  - F8: Choice 3 says what the agent does in a later turn after a decline.
- Rejected: none.

**Review engine (codex), 3 rounds of 3, converged in round 3 (`gpt-6.1-sol`, no meaningful finding).**

- Applied:
  - R1-F1: a step now asks the owner once about a security review of the approval-policy surface and records the answer.
  - R2-F1: that checkpoint moved to step 2, before any test or edit.
- Rejected: none.

**Security review of the first wording (2026-12-11), after the first approval.** Two High findings, a quote of the plan was
not in the preview and the eligibility test was the agent's judgment, and four lower ones. The plan was revised and
approved again; the Result records them.

**Review engine, rounds 4 and 5 of the extended bound of 5, converged in round 5 (`gpt-6.1-sol`).**

- Applied:
  - R4-F1: Choice 2 now matches Choice 3, so the route runs again only on the owner's word.
  - R4-F2: the route quotes the whole hashed region, not selected sections.
- Rejected: none.

**Reviewer agent on the revised plan, one round, recommendation: blocking findings (all applied).**

- Applied:
  - F1: the same as R4-F2, applied before the report was read.
  - F2: Choice 1 no longer lets content from the agent's own reading reach the one-step route.
  - F3: a new Choice 8 and a Risk name that a prompt can be answered without the owner, where today the spoken word survives.
  - F4: the 40-line cap on the policy block is named in the constraints.
  - F5: the pin is on key phrases in five places, not one sentence in four.
  - F6: the pinned words and spans of the skill tests are named in the constraints.
  - F7: this record.
- Not changed: F8, step 2's wording, which leaves to the owner whether the final wording needs a second security pass.
- The edits after round 5 (F2 to F6) were not seen by the review engine, whose bound of 5 is used up.

**Owner, 2026-12-13:** accepted Choice 8 and asked for one more engine round. An extension by 1 was refused, because the
bound of 5 is the ceiling, so the review window was reset.

**Review engine, round 6, one round of the new window (`gpt-5.6-terra`), not converged: one finding, applied.**

- Applied: R6-F1: the list of sections outside the approval left out `## Second opinion`. It is now named wherever the plan
  lists them.
- Rejected: none. No round has seen the text with this fix.

**Left for the owner:** the other eight choices, whether the final wording needs a second security pass, and whether another
engine round reads the fix.

## Deferred work

- Whether the prompt could show the plan text, or a hash the owner can check, instead of the command and the digest. That
  would make the confirmation prove that the plan was read, and it changes the harness's rendering, so it is a plan of its
  own. It is on the owner's todo list.

## Result

### Security checkpoint (step 2 of increment A), 2026-12-11: stopped on two High findings; no file changed

The owner approved the plan at `ask` (region `8343adb8d4ac`) and asked for the security review. The `security-reviewer` agent
reviewed the proposed wording against the code, with one run on a copy of the plan helper and the rest read only. The tree is
unchanged and no test or edit of increment A has started.

- **High 1, confirmed by running the preview:** the preview that `wb plan-status <plan> --digest` prints holds the path, the
  project, two short hashes, the names of the unhashed sections, the region hash and the digest, and none of the plan's text.
  The skill's phrase "show the owner the whole text it prints" therefore shows no plan. The one-step route would leave the
  owner nothing to read unless the agent quotes the plan.
- **High 2:** "the owner asked in this conversation for this plan to be drafted" is a judgment of the agent, and text it reads
  can talk it into that belief. The code ties no approval to a plan the agent drafted.
- **Medium 3:** the digest binds the hashed region and the path, so a change after the preview fails the check; but the agent
  can preview, edit and preview again, and the Status, Review record and Result sections never change the digest.
- **Medium 4:** the re-run after "a review the owner asked for is decided" can wear down the owner with prompts.
- **Medium 5:** nothing keeps a human act that cannot be a reflex, beyond the click. The plan names this as its cost.
- **Low 6:** tests must pin each level's sentence in all four places: step 8, the rules, the commands line and the policy block.
- **Found sound:** the digest check and the double resolve in the command, path handling, the reading of the level inside the
  command, and `delegated`. At `none` no path runs the command without the owner's word.

The run stops here. A change of the plan's wording needs the owner's new approval, so none is made.

### Increment A, 2026-12-13

- **Security checkpoint on the final wording:** the agent recommended no second pass. The owner then said to commit, approve
  and implement, and did not ask for one when the agent said it read that as agreement. None was run.
- **Changed:** the `draft-plan` skill, the `code-work` policy block, both plans READMEs, the two `code-work` test files that
  pinned the old sentence (with a new class for the route), the guard test in `groundwork`, and the release records.
- **Verification:** the new route tests failed against the old wording in a scratch copy. With the first new wording, the four
  named test files passed on the tree after the owner's release (51, 12, 16 and 52 tests) and `wb check` found no problems.
  The guard and the identical-README test assert what was already true.
- **After the review fixes and the owner's second release:** the four files passed on the tree (51, 12, 16 and 52 tests) and
  `wb check` found no problems.
- **Review, reviewer agent, one round, one blocking finding:**
  - F1, blocking, applied (the same as the engine's R1-F1): the policy block and the READMEs did not say the digest is last,
    and the policy route did not name the plan check.
  - F2, applied: they now say what is not the owner's message, and to stop when unsure.
  - F3, applied: the skill says to quote the region as written, in a code block.
  - F4, applied: recorded above.
  - F5, partly applied: the order, the digest-last and the unsure clauses are now pinned. Not applied: pinning every level
    in all five places, which the shared phrases cover for the two readings that differ, and more wording in the guard.
  - F6, applied: at `delegated` the skill again waits for the owner's word, as before.
- **Review engine (`gpt-5.6-terra`):** round 1, one finding, R1-F1, applied; round 2 on the released tree, no findings,
  converged.
- **Review, reviewer agent, second pass on the final files: no blocking finding.** Left open: N3, a plan that holds a code
  fence can close the quoting block early (on the owner's todo list); N4, the policy block and READMEs name fewer of the
  exclusions than the skill, left because they defer to the unsure-then-stop clause.
- **Pins:** the `safe-git` helper on this machine no longer matched its pin, so the plan was not committed before the
  increment. The owner accepted the changed files and the two moved pins with `wb acknowledge`, and the plan is committed
  with the increment.
- **Not done:** `wb upgrade` and `wb rerender`, which are the owner's; five release records that this release no longer
  uses, which are removed only on the owner's approval.

### Whole plan

- The owner ran `wb upgrade` and `wb rerender`. The rendered `AGENTS.md` and `.claude/skills/draft-plan/SKILL.md` were read
  once and carry the new wording. `wb check` found no problems. Increment A's recorded verification stands.
- The owner approved removing the two untracked release records, and they are gone. Three older tracked ones remain.
