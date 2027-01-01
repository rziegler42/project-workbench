# The skills of the nine modules work as written and agree with each other

Status: Completed
Created: 2027-01-01
Candidate: none (wording corrections that follow from an audit the owner asked for; no new behaviour)
Specs: code-work, groundwork, mempalace, review-engine, safe-git, security-review, todo-list, command-permissions

## Goal

On 2027-01-01 the owner asked for an audit of the skills, instructions and files of the nine modules the knowledge-base project
installs: action-review, ask-codex, ask-ollama, code-work, groundwork, mempalace, review-engine, safe-git and security-review. It
found no misspelt command. It did find skills that do not work as written, rules that contradict each other, specs that have
drifted from the text, and long passages repeated in several places. When this plan is done:

- every command a skill gives is accepted by the helper it names;
- every skill's closing list of allowed commands covers what its steps and the skills it hands off to run;
- no two shipped texts give different rules for the same thing;
- each spec says what its module's text now says;
- the repeated passages and dead sentences listed in Increment C are cut.

## Scope

All paths below are under `packages/workbench/` unless they start with `docs/` or `tests/`. Line numbers are as read on 2027-01-01,
and a step says "near" because an earlier edit can move them.

- **review-engine:** `harness/neutral/skills/peer-review/SKILL.md`.
- **safe-git:** `harness/neutral/skills/commit-changes/SKILL.md` and `harness/neutral/skills/remove-worktree/SKILL.md`.
- **code-work:** the skills `run-increment`, `delegate-approval`, `draft-plan`, `evaluate-findings`, `push-changes` and
  `diagnose-failure`; `files/blocks/policy.md`; and `files/docs/plans/README.md`.
- **groundwork:**
  - the skills `brainstorm`, `draft-spec`, `draft-decision` and `draft-roadmap`;
  - `files/blocks/policy.md`;
  - `files/docs/decisions/README.md` and `files/docs/references/README.md`.
- **security-review:** `harness/neutral/skills/security-review/SKILL.md`.
- **mempalace:** `files/blocks/policy.md` and `harness/neutral/skills/recall-memory/SKILL.md`.
- **Tests that pin the text:** those under each touched module's `tests/`, and `tests/test_permissions_drift.py`. They change only
  where the text they pin changes.
- **Specs:** `docs/specs/code-work.md`, `groundwork.md`, `mempalace.md`, `review-engine.md`, `safe-git.md`, `security-review.md`,
  `todo-list.md` and `command-permissions.md`, where they state what the changed text says.
- **Decisions:** a new record in `docs/decisions/` that supersedes the close rule of
  `2026-12-27-an-increment-that-changes-only-the-plan-is-committed-like-the-close`, and that record's status line.
- **The project's `README.md`:** its Development section says to run the whole suite "before asking for a review or a commit".
  The test rule of the `AGENTS.md` policy ranks higher and says otherwise.
- **This checkout's seeded READMEs:** `docs/plans/README.md`, `docs/decisions/README.md` and `docs/references/README.md`,
  edited by hand as their templates are.
- **Installer output:** this project's `AGENTS.md` where the upgrade rewrites it, the installed copies
  under `.workbench/`, the manifest, the approval records the owner's release writes, and the review files.

## Non-goals

- **No code.** No helper, installer module, command, flag, level or cap changes. Where a finding could be fixed in code or in text,
  this plan fixes the text.
- **No other project.** knowledge-base and sc2bot are not touched. Their copy of `docs/plans/README.md` is written once at install
  and is now stale. Refreshing it is installer behaviour, so it goes on the todo list instead.
- **Modules with no defect found:** action-review, ask-codex and ask-ollama.
- **Capabilities no one uses:** the `text-embedding`, `action-review` and `references` capabilities stay.
- **`knowledge-search` in `draft-spec`.** It stays out: plan `2026-12-21-drafting-skills-allow-knowledge-search` left it out on
  purpose.
- **Other modules:** remote-runner, ask-claude, freecad, verilog and claude.

## Assumptions and constraints

- **The drift test** in `tests/test_permissions_drift.py` reads the shipped text against the settings registry:
  - a closed command list that names a relaxed key must hold `wb settings`;
  - a text that names a key the owner may set to `ask` must hold `wb settings`, `--digest` and that key's preview;
  - the skill the registry names for a checkpoint must state its rule.

  Where this plan would cut text that one of these checks needs, the text stays, and the Result says so.
- **Line limit:** `run-increment` is held to 85 lines by `code-work/tests/test_codework_skills.py` (`LINES`). It is at 85, so
  whatever Increment A adds is paid for by cuts in the same increment.
- **The accept-decision sentences:** `docs/specs/groundwork.md` (near line 257) says the policy block, the decisions README and
  `draft-decision` give the levels "in the same four sentences". Shortening two of those copies means changing that spec sentence
  in the same increment.
- **Release per increment:** an edit under `packages/` locks the tools until the owner releases. So each increment is prepared in
  a scratch copy, applied in one pass, released by the owner, acknowledged and installed with `wb upgrade`.
- **Rendering:** `wb upgrade` updates the installed copies under `.workbench/` but not the rendered skills and agents under
  `.claude/`. Only `wb rerender`, which the owner runs in a terminal, updates those. So the rendered text stays at the old wording
  until Increment D.
- **Seeded READMEs:** the upgrade skips a seeded file that already exists, so `docs/plans/README.md`, `docs/decisions/README.md`
  and `docs/references/README.md` in this checkout do not change with their shipped templates. Each increment that edits a
  template makes the same edit to this checkout's copy, keeping any text that belongs to this project only. It then checks that
  the copy equals the template, or differs only in that project text.
- **Check before editing:** each finding is read again against the current file and, for commands, the helper's source. A finding
  that does not hold is left alone and recorded in the Result.

## Completion criteria

1. Every command form named in `peer-review`, `commit-changes` and `push-changes` is one the helper accepts, checked by reading its
   argument parsing. That covers prune in `peer-review`, a folder removal in `commit-changes` and the remote in `push-changes`.
2. The closing allowed-command lists of `run-increment`, `delegate-approval`, `brainstorm`, `draft-spec`, `draft-decision`,
   `draft-roadmap` and `draft-plan` cover every command their steps and hand-offs run. None of them allows more than the
   steps need: `delegate-approval` allows no owner-level review action, and `remove-worktree` allows no `git worktree prune`.
3. `remove-worktree` leaves out the session's own worktree, and removes another only once the owner has confirmed no other session
   is using it. It stops on an unreadable shared-branches file, and it reports a
   worktree whose folder is gone.
4. No shipped text promises a decisions index that no file holds.
5. The contradictions listed in Increment B are resolved, one wording each, and the specs say the same.
6. The repeated and dead text listed in Increment C is cut, except where a test requires it. The Result names any such exception.
7. After the owner's rerender, each rendered skill under `.claude/skills/` matches its installed copy below the front matter.
8. The tests of each touched module and the drift test pass. `wb verify packages/workbench`, `wb check` and
   `wb run code-work check` report no problems.

## Increments

### Increment A — Skills that do not work as written

**Outcome:** each command these skills give is accepted, each allowed-command list covers its steps, `remove-worktree` cannot take
a worktree in use, and `draft-decision` has an index to update.
**Dependencies:** none.
**Affected areas:**
- skills: `peer-review`, `commit-changes`, `remove-worktree`, `push-changes`, `evaluate-findings`, `run-increment`,
  `delegate-approval`, `brainstorm`, `draft-spec`, `draft-decision`, `draft-roadmap` and `draft-plan`;
- the groundwork decisions README;
- the tests and specs that state them.

**Steps:**
1. **`peer-review`, the Rules bullet on owner actions (near line 40).** Say that `preview prune` takes no document, and that the
   action is `prune --apply --digest <digest>`. The helper's `fits_arguments` and `run` accept only those forms.
2. **`commit-changes`, "Deleting files" (near line 41).** Write the preview as `wb run safe-git remove --recursive -- <path>...` when
   a target is a folder, and without `--recursive` otherwise. The second run is the same command with `--confirm` added before
   `--`.
3. **`push-changes`, step 2.** Run `wb run safe-git push-check --remote <remote>` with the remote named in step 1.
4. **`evaluate-findings`, the step that runs `decide` (near line 27).** Limit that step to increment rounds, and say that a document
   review is recorded by `peer-review` step 5.
5. **`peer-review` step 5.** Judge findings as `evaluate-findings` steps 1 to 3 say, and add the gate warning about `--reason` that
   `evaluate-findings` already gives.
6. **`run-increment`'s allowed-command list.** Also allow:
   - the commands of the skills it follows (`request-review`, `evaluate-findings` and `commit-changes`);
   - `git status --short` over the paths `record-paths` prints.

   A code-work test forbids a raw git command in its skills, so the list may point to `peer-review` step 7, which runs it, in
   place of naming `git status --short`. Cut the opening paragraph's repeat of steps 7 and 10, keeping its rule of order: read
   the level and run the delegable check before starting. Cut the clause "The owner's live trial proved `delegated`". The file
   stays within 85 lines.
7. **`delegate-approval`'s allowed-command list.** Also allow the review-round and recording commands of `peer-review` (`init`,
   `status`, `review-plan`, `decide` and `record-paths`) and those of `evaluate-findings`. It does not allow the review
   engine's owner-level actions (`extend`, `reset`, `archive`, `prune` and `amend`), which could reopen or lengthen the review
   that the delegated approval rests on.
8. **The memory-recall clause of `brainstorm`, `draft-spec`, `draft-decision`, `draft-roadmap` and `draft-plan`.** Allow the
   memory searches and the `mempalace-notes` `list`, `read` and `save` steps that the mempalace policy gives, in place of "one
   search per task".
9. **`remove-worktree`, three gaps:**
   - Add to the leave-out list the worktree the session itself is working in.
   - Whether another session is in a worktree cannot be told from git. So before any removal, one worktree or several, list each
     one and ask the owner to confirm that no other session is using it. Leave out any the owner does not confirm.
   - Stop and report if `.workbench/shared-branches.json` cannot be read as `{"format": 1, "shared": [...]}`. Whether a path is a
     link cannot be told with the commands the skill allows, and a bad file can only make the skill leave more branches out.
   - Report a worktree whose folder is gone as one the owner clears with `git worktree prune` in a terminal. The agent never runs
     it, and the closing list of allowed commands says so: it clears git's records for every such worktree, not only the one
     reported.
10. **The decisions index.** No shipped decisions README has an index, this checkout has 94 records and none, and each record's
    `Status:` line already holds its status, which the document check reads. So `draft-decision` and the decisions README stop
    promising an index, and no table is added:
    - remove "update its row in the index" and the claim that the README lists every record;
    - keep the rule that a status change is followed by a search of the living documents for the old status.

    A project that keeps a table of its own, as knowledge-base does, is not affected: the skill says to update a row where the
    project's README keeps a table. `docs/specs/command-permissions.md` (near line 908), which says the skill tells the agent
    to update the row, says the same. The groundwork helper's accept preview still names "the index row"; it is code, so it
    goes on the todo list.
11. **Tests and specs.** Update each test that pins a changed phrase, and each spec sentence that states it. Those are the
    `peer-review`, `commit-changes`, `remove-worktree`, `push-changes` and recall allowance sections of the specs in scope.

**Verification:**
- the `tests/` of code-work, groundwork, mempalace, review-engine and safe-git, one file per call;
- `tests/test_permissions_drift.py`, because it reads the allowed-command lists this increment widens;
- `wb verify packages/workbench`, `wb check` and `wb run code-work check`.

**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-skills-of-the-nine-modules-work-together#A`.

### Increment B — Rules that contradict each other, and the specs

**Outcome:** each rule below has one wording, shared by every text that states it, and the specs say the same.
**Dependencies:** A, whose edits to `run-increment`, `evaluate-findings`, `push-changes` and `peer-review` this increment builds on.
**Affected areas:**
- the code-work policy block, plans README and the skills `draft-plan`, `delegate-approval`, `run-increment`, `evaluate-findings`,
  `push-changes` and `diagnose-failure`;
- the groundwork policy block and `brainstorm`;
- `security-review`;
- the project's `README.md`;
- the specs in scope and the tests that pin these phrases;
- a new decision record in `docs/decisions/` and the status line of the one it supersedes.

**Steps:**
1. **The code-work policy block.**
   - The approve-plan bullet routes `delegated` to `delegate-approval`, not to the terminal.
   - The checkpoint bullet says a key may offer `ask`, `delegated` or `none`, as `wb settings` shows.
2. **`draft-plan` step 8 and `delegate-approval`'s "Use this" line.** Both name one trigger for a delegated approval.
3. **`run-increment`'s close.** The commit that closes the plan also holds the changed files that `record-paths` prints for the
   plan's own review, as `peer-review` step 7 requires, and none when `record-paths` refuses with "there is no review of".
   The accepted decision `2026-12-27-an-increment-that-changes-only-the-plan-is-committed-like-the-close` says the close commits
   the plan file alone, so a new decision record supersedes that part of it. Write it with `draft-decision` as `Proposed`, and
   accept it at the owner's level of `accept-decision`. Update that decision's status line once the successor is accepted, and
   the sentence of `docs/specs/code-work.md` that gives the close's reason. Nothing of this step is committed before that acceptance.
4. **`evaluate-findings` step 4.** A finding outside the increment is recorded in the Review record as left for the owner. Adding it
   to `## Deferred work` or `## Increments` needs a new approval.
5. **`evaluate-findings` step 5.** Rerun the checks the fix affects, as `run-increment` and the policy say.
6. **`push-changes` step 3 and its Rules.** The harness asks before every push.
7. **The same-failure stop.** The plans README, `run-increment` and `diagnose-failure` stop when the same failure recurs past the
   `same-failure-retries` cap that `wb settings` prints.
8. **The plans README's cap sentence.** The owner may set a cap from 1 to its ceiling.
9. **The groundwork todo rules.**
   - The drop rule also names a roadmap candidate being written, so it no longer says "and no other".
   - The `add` form shows `--owner` as optional, written `[--owner]`.
10. **`security-review`, its description and "Use this" line.** It is for a review the owner has asked for of a change that
    touches those surfaces.
11. **`brainstorm` step 9.** The design starts with a `Status:` line from the `draft-spec` template, which the document check needs.
12. **The specs.**
    - `docs/specs/safe-git.md` lists `describe commit|remove|push`.
    - `docs/specs/groundwork.md` lists the change-direction policy bullet, and the knowledge-search allowance in three drafting
      skills. Its finished knowledge-base item leaves Deferred.
    - Each spec that states a rule changed above says it the new way.
13. **The project's `README.md`, Development section (near line 84).** It says the command runs the whole suite. It no longer
    says to run it before every review or commit; it points to the test rule of the policy in `AGENTS.md` for what a change
    needs.
14. **Tests.** Update each test that pins a changed phrase.

**Verification:**
- the `tests/` of code-work, groundwork and security-review, one file per call;
- `tests/test_permissions_drift.py`, because it checks that the checkpoint skills state their rules;
- `wb verify packages/workbench`, `wb check` and `wb run code-work check`.

**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-skills-of-the-nine-modules-work-together#B`.

### Increment C — Repeated and dead text

**Outcome:** each long rule below is stated in full once and pointed to elsewhere, except where a test requires a copy. The dead
and unclear sentences below are cut or corrected.
**Dependencies:** B, whose wordings are the ones kept.
**Affected areas:**
- the code-work policy block, plans README and `draft-plan`;
- the groundwork policy block, the decisions and references READMEs, and the skills `draft-decision` and `draft-roadmap`;
- the mempalace policy block and `recall-memory`;
- `docs/specs/groundwork.md`, `code-work.md` and `mempalace.md`, and the tests that pin these phrases.

**Steps:**
1. **The approve-plan route.** State it in full only in `draft-plan` step 8. The code-work policy block and the plans README state
   the rule and point to the skill, and the README's two paragraphs on it become one.
2. **The accept-decision levels.** State them in full only in `draft-decision`. The groundwork policy block and the decisions README
   point to it, and `docs/specs/groundwork.md` says so in place of "the same four sentences". If the drift test needs a copy in
   the policy block, that copy stays.
3. **`draft-roadmap` step 1.** Cut its restatement of the change-direction list, which the Rules bullet of the same skill holds.
4. **Repeated grants.** Remove the second grant of `wb settings` in `draft-plan` and in `draft-decision`.
5. **Increment labels.** Remove "then `AA`, `AB`" from `draft-plan` step 5 and the plans README, because the check refuses more than
   26 increments.
6. **Remote jobs.** In the plans README and the code-work policy checkpoint list, mark the remote-job checkpoints as applying where a
   module runs remote jobs.
7. **Small wording fixes.**
   - The code-work policy names the `draft-plan` skill.
   - `draft-decision` names `wb check` as the document check.
   - The references README says MiB.
   - `recall-memory` says what prints the other wing: `save`'s `note:` line. Its `mine` forms take `[--wing <name>]`, the same in
     the preview and the action.
   - The mempalace policy says "as a researcher, where that role is installed".
8. **Tests and specs.** Update each test that pins a changed phrase and each spec sentence that states it.

**Verification:**
- the `tests/` of code-work, groundwork and mempalace, one file per call;
- `tests/test_permissions_drift.py`, because it reads the policy blocks this increment shortens;
- `wb verify packages/workbench`, `wb check` and `wb run code-work check`.

**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-skills-of-the-nine-modules-work-together#C`.

### Increment D — The rendered skills

**Outcome:** the rendered skills and agents under `.claude/` carry the text that A to C installed.
**Dependencies:** C.
**Affected areas:** `.claude/skills/` and `.claude/agents/`. The owner's rerender writes them, and this clone does not track
them.
**Steps:**
1. Run `wb preview rerender --package packages/workbench` and show the owner what it prints.
2. Ask the owner to run `wb rerender --package packages/workbench` in a terminal, and wait for their word that it is done.
3. For each skill changed by A to C, compare `.claude/skills/<name>/SKILL.md` below the front matter with its installed copy under
   `.workbench/workbench/<module>/harness/neutral/skills/<name>/SKILL.md`.
**Verification:** the comparison of step 3 shows no difference below the front matter.
**Evidence:** one local commit of the plan file, with D's Result recording the comparison, and the trailer
`Plan: 2027-01-01-skills-of-the-nine-modules-work-together#D`. Nothing the rerender writes is tracked. After it come the
whole-plan verification and, in a separate commit, the plan's close.

## Verification for the plan as a whole

- **Confirmed:** each increment's recorded verification stands for the files it changed. C edits some files that A and B also
  edited, so the tests of those modules are already rerun by C.
- **Rerun at the close:** only the drift test, once, after the last upgrade, because it reads the whole set of shipped texts.
- **Whole-plan check:** `wb check` and `wb run code-work check`.

## Risks and sensitive actions

- **Wider allowed-command lists in six skills (A).** A list is what the skill lets an agent run, so a wider list is a wider
  permission given in text. The command gate and the levels are unchanged, so nothing the owner has set to `ask` or `block` can
  run without that level's route. The owner decides whether a security review of the new lists runs.
- **`remove-worktree`.** It deletes worktrees and branches. This plan only narrows what it takes.
- **Repeated text.** Cutting it can drop a sentence a test or a reader relies on. The tests pin the phrases that matter, and the drift
  test reads the policy blocks.
- **Owner steps in a terminal:** three releases, one after each of A to C, and one rerender in D.
- **Pushing:** only on the owner's word.

## Review record

### Plan review, codex through the review engine (asked for by the owner on 2027-01-01)

- **Reviewer and rounds:**
  - the ask-codex bridge, standard profile;
  - models as the engine reported them: `gpt-6.1-terra` in rounds 1 and 2, `gpt-6.2-sol` in round 3;
  - 3 rounds of 3, not converged at the bound. Round 3's findings are applied, and no round has read the text after them.
- **Applied:**
  - R1-F1: added Increment D, the owner's rerender and a comparison of the rendered skills with their installed copies.
  - R1-F3: `todo-list` added to the Specs line.
  - R2-F1: D has its own commit before the whole-plan check and the close.
  - R3-F1: this checkout's seeded READMEs are edited with their templates. The promise of a decisions index is dropped in place of
    adding a hand-kept table.
  - R3-F2: every worktree removal needs the owner to confirm that no other session is using it.
- **Rejected:**
  - R1-F2, the whole suite before each review or commit. The README says so, but the `AGENTS.md` policy ranks higher and asks for
    the minimum test that shows a change did not break what it touched, and the owner has confirmed targeted tests. On the owner's word,
    Increment B step 13 now corrects the README.
- **Left for the owner:**
  - whether to approve with round 3's fixes unreviewed, or to extend the review by a round;
  - whether a security review of the widened allowed-command lists in Increment A runs.

### Increment A

- **Reviewer agent** (`reviewer`): 3 rounds of 3. There were no blocking findings. The security findings of rounds 1 and 2
  stopped the run for the owner, and the Result gives each one and the owner's decision. Round 3, on the final files, found
  nothing blocking.
- **Review engine** (ask-codex, `gpt-6.1-terra`): 3 rounds of 3, converged.
- **Applied:** R1-F1, the preview forms of `reset`, `archive` and `amend` in `peer-review`, pinned by a new test.
- **Rejected:**
  - R2-F1, that `delegate-approval` should allow the status check over the review's files. That skill records an approval and
    makes no commit. The check belongs to the commit that holds the review, and `run-increment` already allows it.
  - R2-F2, that the approvals map in `command-permissions.md` still says the owner edits the decisions index. It is real, but the
    steps of this increment name only the sentence near line 908, so it is deferred to the todo list.
- **Left for the owner:** the reviewer's open question about the gate warning for `amend --reason`.

### Increment B

- **Reviewer agent** (`reviewer`): 2 rounds of 3.
  - Round 1 found two blocking findings, both applied: `code-work.md` and `todo-list.md` still stated the old rules. Also
    applied: the close with no review is now stated, and the `trust-and-approval.md` edit is reverted.
  - Its conflict with an accepted decision went to the owner, who had the plan amended and the new record written.
  - Round 2 found nothing blocking.
- **Review engine** (ask-codex): 3 rounds of 3, converged.
- **Rejected:**
  - Engine R1-F1, that the older record's status line be updated as step 3 says. The owner decided on 2027-01-01 to leave both
    older status lines unchanged; the Result gives the reason.
  - Engine R2-F1, that the plans README's cap sentence leaves unclear whether reaching the retry cap stops a run before the
    retry. The two clauses were paired the same way before this increment, so it goes to the todo list.
- **Left for the owner:** the reviewer's note that only `--owner` is bracketed as optional, for Increment C to weigh.

### Increment C

- **Reviewer agent** (`reviewer`): 2 rounds of 3, no blocking finding. A first attempt at round 1 was stopped before it reported.
  - Applied from round 1: the spec note states the current form, the always-loaded block keeps the stop at any other reading,
    the README's sentence on other plans is clearer, and one long line is reflowed.
  - Left as is: round 2's repeated note on README line lengths, which is layout only.
- **Review engine** (ask-codex): converged in round 1 of 3, no finding.
- **Left for the owner:** nothing new.

### Increment D

- **Reviewer agent:** not run. D was a plan-only increment, and `run-increment` step 10 asks the `reviewer` agent to review what was
  written into the plan. It was committed on the owner's word after the increment check refused. Recorded on 2027-01-01 by plan
  `2027-01-01-resolve-the-todo-items-of-the-nine-modules-plan`, increment B.
- **Review engine:** none, as the plan-only route says.

## Deferred work

- The stale copy of `docs/plans/README.md` in knowledge-base and sc2bot, which the installer writes only once. This is installer
  behaviour, outside this plan.

## Result

### Increment A (done on 2027-01-01)

- **Done:** steps 1 to 11. They were prepared in a scratch copy of the repository at HEAD
  `c48535053e2bf955c6ea1d289e6510d4cb3bca2b`, then applied to the real tree, as below.
- **Tests run on the scratch copy** (macOS; `python3 -B -W error -m unittest discover` per tests directory):

  | Module | Result |
  |---|---|
  | code-work | 415 tests OK (2 skipped), after updating four test files that pinned changed phrases |
  | groundwork | 606 tests; one pinned phrase failed, was updated, and the two files it touches then ran 78 OK |
  | mempalace | 503 OK |
  | review-engine | 507 OK |
  | safe-git | 779 OK |
  | `tests/test_permissions_drift.py` | 23 OK |

  Not yet run: `wb verify packages/workbench`, `wb check` and `wb run code-work check`, which read the real tree.
- **Reviewer agent, round 1 of 3:** no blocking finding. Two findings were security findings, so the run stopped for the owner:
  - naming `git worktree prune` in `remove-worktree` would let the agent run it;
  - allowing all of `peer-review`'s commands in `delegate-approval` would include the review engine's owner-level actions.

  With these, the reviewer found four more:
  - the link check on the shared-branches file cannot be done with the allowed commands;
  - the rewritten opening of `run-increment` lost its rule of order;
  - `draft-plan` still gives the old memory allowance;
  - `command-permissions.md` and the groundwork helper's preview still name the index row.

  On the owner's word the plan was amended to take these in, and it awaits a new approval. Accepted as written: `run-increment`
  points to `peer-review` step 7 in place of naming `git status --short`, because a code-work test forbids a raw git command in
  its skills.
- **After the new approval** (region `f092af1f…`, the same day): the fixes for the round-1 findings, a new test in
  `safe-git/tests/test_safegit_module.py` (the worktree in use and `git worktree prune` kept for the owner), and the
  `command-permissions.md` sentence. It had also claimed that the document check reports a row that disagrees with a status
  line; `groundwork/helper/doccheck` reads no such row, so the sentence now says it reads status lines.
  - **Rerun on the scratch copy:** code-work 415 OK (2 skipped), groundwork 606 OK, the safe-git module file 54 OK,
    `tests/test_permissions_drift.py` 23 OK.
  - **Not rerun, because their inputs did not change since round 1:** mempalace, review-engine and the other safe-git files.
- **Reviewer agent, round 2 of 3:** no blocking finding. Two findings:
  - `delegate-approval` forbade even the preview of an owner-level action, against `peer-review`'s rule of showing a preview
    when the owner asks. It now allows the preview when the owner asks (code-work 415 OK and drift 23 OK again).
  - A security finding, which stopped the run for the owner. The reason that plan step 9 and the spec gave for dropping the link
    check ("a bad file can only make the skill leave more branches out") is overstated. A replaced or linked shared-branches file
    that reads cleanly decides which branches are left out, so a shared local branch could be deleted. The risk was there before
    this plan, and a deleted branch comes back from the reported hash. **The owner accepted the risk on 2027-01-01.** The spec now
    says it as it is, step 9's reason is recorded here as overstated, and the stronger fix (reading the list through
    `wb run code-work shared`) is on the todo list.
- **Applied to the real tree**, then the owner's release, then `wb acknowledge` of the six plan-review files and
  `wb upgrade`, which replaced 12 installed skills and the manifest. After them, `wb verify packages/workbench`, `wb check` and
  `wb run code-work check` reported no problems.
- **Engine round 1** (ask-codex, `gpt-6.1-terra`) found R1-F1: `peer-review` still gave `reset`, `archive` and `amend` the
  preview form of `extend`, which the engine refuses. That line was part of step 1's edit. Applied:
  - each owner action now has its own form, as `fits_arguments` takes it;
  - a new test in `review-engine/tests/test_review_module.py` pins the forms. It failed before the fix and passes after.

  review-engine 508 OK and drift 23 OK on the scratch copy. This needs a second release.
- **Reviewer agent, round 3 of 3**, on the final files: no blocking finding.
  - It checked every `peer-review` preview form against `fits_arguments` and `run`.
  - It confirmed that the round-2 fixes and the installed copies carry the new wording.
  - Its open question: should the gate warning about a reason name also cover `amend --reason`? There is no evidence of a
    refusal, so it is left as is.
- **After the owner's second release:**
  - `wb acknowledge` of the four files of the engine's increment review;
  - `wb upgrade`, which replaced the installed `peer-review` and the manifest.

  After them, `wb check` and `wb run code-work check` (168 plans) reported no problems, and `wb verify packages/workbench`
  printed the new review-engine tree.
- **Engine rounds 2 and 3:** round 2 (`gpt-6.1-terra`) found R2-F1 and R2-F2, both rejected (see the review record). Round 3 found
  nothing meaningful, and `convergence` says converged. The model also wrote that it had not read every named file in full, so
  that clean round is weak evidence.
- **Not run:** the whole suite, and the mempalace and safe-git tests after round 1; their inputs did not change since then.
- **Left for the owner:** the todo item for the groundwork helper's preview line was not added. The command gate refused its
  text twice, because the text named a test file whose name holds a gated command word, and the project rule is to stop after a
  second refusal.

### Increment B (done on 2027-01-01)

- **Done:** steps 1 to 14, prepared in a scratch copy at HEAD `25464a8fcdde3e6439ac2fc60bead9d226ec4b58`. Step 2 needed no
  change to `draft-plan`, whose step 8 already names the owner's word to approve; `delegate-approval` now names the same.
- **Two tests changed beyond a pinned phrase:**
  - `code-work/tests/test_codework_module.py` forbade the word "delegate" in the policy block. It was added by plan
    `2026-10-22-checkpoint-settings-and-caps`, when `delegate` had no effect. It now checks for the delegated route that step 1
    adds.
  - `diagnose-failure` may not name `wb` (a practice test), so it names the `same-failure-retries` cap without saying that
    `wb settings` prints it.
- **Step 3 and an accepted decision.** The reviewer agent found that the 2026-12-27 record describes the close as the plan file
  alone. On the owner's word the plan was amended and approved again (region `bded6a17…`). The new record
  `2027-01-01-the-plan-close-also-commits-the-files-of-the-plan-review` was accepted at `ask` with the owner's confirmation.
  - The amended step said to update the older record's status line. On the owner's word that was not done, because a status line
    marks a whole record superseded and the 2026-12-27 record's rule for a plan-only increment still stands. The new record
    refines item 7 of the 2026-12-08 record and the 2026-12-27 record's account of the close, and edits neither.
  - `docs/specs/code-work.md` cites the new record.
- **Outside the plan:** the same-failure sentence in `docs/specs/trust-and-approval.md`, which the plan's specs do not list. It
  was edited, then reverted, and it is on the todo list.
- **Tests on the scratch copy** (macOS, one file per call):

  | Tests | Result |
  |---|---|
  | code-work | 415 OK, after the last change |
  | groundwork | 606 OK |
  | security-review | 29 OK |
  | `tests/test_permissions_drift.py` | 23 OK, after the last change |

- **Reviewer agent, round 1 of 3:** two blocking findings, both applied. `code-work.md` and `todo-list.md` still stated the old
  rules. The reviewer also found:
  - the conflict with the decision, above;
  - what the close does with no review, now stated;
  - the `trust-and-approval.md` edit, reverted.

  Not changed: `[--owner]` is the only optional flag shown in brackets, as step 9 says. This is for Increment C to weigh.
- **Reviewer agent, round 2 of 3:** no blocking finding. It asked that the departure from step 3 be recorded here, which it is.
- **Applied to the real tree**, then the owner's release, `wb acknowledge` of five changed review and README files, and
  `wb upgrade`, which replaced:
  - 10 installed files;
  - the code-work and groundwork policy blocks in `AGENTS.md`;
  - the manifest.

  After them, `wb check` and `wb run code-work check` (168 plans) reported no problems, and `wb verify packages/workbench`
  printed the new trees of code-work, groundwork and security-review.
- **Engine review** (ask-codex): 3 rounds of 3, converged. Round 1's R1-F1 and round 2's R2-F1 were both rejected; the review
  record gives the reasons. Round 3 found nothing.
- **Not run:** the whole suite. mempalace, review-engine and safe-git are not touched by B.

### Increment C (done on 2027-01-01)

- **Done:** steps 1 to 8, prepared in a scratch copy at HEAD `d73a664367f8fc6ca65859428e782b6491b67204`. This checkout's seeded
  plans, decisions and references READMEs equal their templates.
- **Exceptions under completion criterion 6:**
  - **Step 1, the code-work policy block.** The block keeps the whole route at `ask` and gains no pointer to the skill.
    `code-work/tests/test_codework_module.py`, class `AskIsOneStep`, from plan
    `2026-12-11-approve-the-plan-at-ask-without-a-second-word`, requires the whole route in the always-loaded block, the plans
    README and `draft-plan` step 8: who may go on without a word, the plan check, quoting the hashed region, the preview and
    stopping when unsure. The README's two paragraphs became one that keeps that route and points to `draft-plan` step 8.
  - **Step 4, the second grant of `wb settings`.** It stays in `draft-plan` and `draft-decision`. It is part of the
    `knowledge-search` sentence, which the groundwork tests and `test_todo_guidance.py` pin word for word in every drafting skill.
- **Step 2:** the four level sentences are given in full only in `draft-decision`.
  - The groundwork policy block keeps three of them: the stop at `block` and at any other reading, the `ask` route (which the
    drift test reads), and `delegated` reads `block`.
  - The block and the decisions README point to the skill.
  - Two groundwork tests were rewritten to pin this, and the spec note says the same.
- **Step 6:** the code-work policy block has no list of the remote-job checkpoints, so only the plans README changed.
- **`[--owner]`, left from B:** left as it is. The sentence after the form says that only the title is required.
- **Tests on the scratch copy** (macOS, one file per call):

  | Tests | Result |
  |---|---|
  | code-work | 415 OK, after the last change |
  | groundwork | 606 OK, after the last change |
  | mempalace | 503 OK |
  | `tests/test_permissions_drift.py` | 23 OK, after the last change |

- **Reviewer agent, round 1 of 3** (a first attempt was stopped before it reported): no blocking finding. Applied:
  - the spec note now states the current form, in place of "the same four sentences";
  - the always-loaded groundwork block keeps the stop at any other reading;
  - the README's sentence on other plans is clearer;
  - one long line is reflowed.
- **Reviewer agent, round 2 of 3:** no blocking finding. It repeated that two README lines are long or short after the reflow.
  That is layout only and is left as it is, rather than spend the last round on it.
- **Applied to the real tree**, then the owner's release, `wb acknowledge` of the three seeded READMEs and B's six review files,
  and `wb upgrade`, which replaced:
  - 10 installed files;
  - the three policy blocks in `AGENTS.md`;
  - the manifest.

  After them, `wb check` and `wb run code-work check` (168 plans) reported no problems, and `wb verify packages/workbench`
  printed the new trees of code-work, groundwork and mempalace.
- **Engine review** (ask-codex): converged in round 1 of 3 with no meaningful finding.
- **Not run:** the whole suite. review-engine, safe-git and security-review are not touched by C.

### Increment D (done on 2027-01-01)

- **Step 1:** `wb preview rerender --package packages/workbench` first refused, because C's four review files were not yet
  acknowledged. They were acknowledged at `ask`, and the preview then listed 15 stale skills and `.workbench/local/harness.json`.
  It left the agents, the templates and the other skills as they were.
- **Step 2:** the owner ran `wb rerender --package packages/workbench` in a terminal, with the digest of the preview. It wrote the
  15 skills and `.workbench/local/harness.json`.
- **Step 3:** each of the 15 rendered skills (brainstorm, commit-changes, delegate-approval, diagnose-failure, draft-decision,
  draft-plan, draft-roadmap, draft-spec, evaluate-findings, peer-review, push-changes, recall-memory, remove-worktree,
  run-increment and security-review) was compared below its front matter with its installed copy under `.workbench/`. All 15 are the same.
- **Review:** none. The increment changed no tracked file but this plan, and the reviewed list, the changed files less the plan
  file, is empty.
- **Not run:** the tests. Nothing under `packages/` changed.
- **Commit:** the increment check refused, because D has no engine review; the reviewed list is empty. On the owner's word the
  plan file was committed through the commit helper, with the `#D` trailer.
- **Corrected on 2027-01-01, by plan `2027-01-01-resolve-the-todo-items-of-the-nine-modules-plan`, increment B.** D ran at
  `increment-verdict: delegated`, and it changed no file but its plan. `record-paths` was not run for D. The increment check's refusal,
  "there is no review of", is the refusal `record-paths` gives when no engine review exists. So D was a plan-only increment, and
  `run-increment` step 10 gives that case its own route: the `reviewer` agent reviews what was written into the plan, then the plan file is
  committed with no engine round and no increment check. D ran the increment check instead, and took its refusal for a gap. The `reviewer`
  agent did not review D's Result. The todo item on the increment check that this plan's close added rested on that mistake. It was dropped
  when that plan was first approved.

### The plan as a whole (closed on 2027-01-01)

- **Confirmed:** each increment's recorded verification stands. C reran the tests of code-work, groundwork and mempalace after
  the last change to them, and D changed no module file.
- **Rerun at the close:** `tests/test_permissions_drift.py`, 23 tests OK, on macOS at HEAD
  `43b370d76045243a20bc4974bf95bf5abd264155`.
- **Whole-plan check:** `wb check` and `wb run code-work check` (168 plans) reported no problems.
- **The close commit** holds this plan file and the files of the plan's own review, as the decision
  `2027-01-01-the-plan-close-also-commits-the-files-of-the-plan-review` says.
- **Not run:** the whole suite, and the tests on Linux.
