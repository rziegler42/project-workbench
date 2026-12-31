# Skill and spec wording that matches the tools

Status: Completed
Created: 2026-12-31
Candidate: none (wording corrections that follow from findings; no new behaviour)
Specs: safe-git, module-boundary, groundwork

## Goal

Four places where a document or a skill no longer says what the tools do are brought in line, with no change to any code. When the plan
is done, the safe-git Non-goals name the reads that the overview lists for `advise`; the module-boundary kit list says the groundwork
helper uses `Root.replace_file`; each skill that has the agent run `wb settings` to read one level or cap says to run it alone, as one
command, and read the line from its whole output; and the todo rule in the groundwork policy block states the 120-character title limit
that the helper enforces.

## Scope

- `docs/specs/safe-git.md`, the first Non-goals bullet (near line 22): the reads of `advise` are named as the overview names them (near
  line 17): the repository's root, its configuration and index as a commit reads them, the listing of every configuration scope, and one
  `git status`.
- `docs/specs/module-boundary.md`, the `Root.replace_file` entry of the kit list (near line 92): "no helper uses it yet" becomes that the
  `groundwork` helper uses it when it records a decision as taken (`packages/workbench/groundwork/helper/groundwork`, near line 245).
- The six shipped skills whose steps have the agent run `wb settings` and read one line: `code-work` `delegate-approval` (step 1),
  `draft-plan` (step 8) and `request-review` (step 5); `groundwork` `draft-decision` (the first bullet of "What each level of
  accept-decision allows"); `mempalace` `recall-memory` (the paragraph on `keep` and the two bullets on `mine` and `sync`); `review-engine`
  `peer-review` (the first Rules bullet). Each gets the words that `run-increment` step 7 uses: run it alone, as one command, and read
  the line from its whole output.
- `packages/workbench/groundwork/files/blocks/policy.md`, the todo rule: after "Only the title is required", that a title is at most
  120 characters. The `AGENTS.md` block it fills changes with it through the upgrade.
- The approval records the owner's release writes, the installed files and the manifest that the upgrade writes, and the review files.

## Non-goals

- Any code, test logic or limit. No helper, no installer module and no bound changes.
- A key argument for `wb settings`; the item that offers it is answered here by the wording, the other option it names.
- `brainstorm` and `draft-roadmap`, which name `wb settings` only in their list of allowed commands and read no level in a step;
  `run-increment`, whose step 7 already says it; and the vendored `freecad` and `verilog` skills.
- Other wording in these specs and skills.

## Assumptions and constraints

- The skill and block edits are under `packages/`, so writing them locks the tools until the owner releases the approvals
  (`wb preview release-approvals`, then `wb release-approvals --digest <digest>`, both run by the owner). The edits are prepared in a
  scratch copy and copied in one pass.
- After the release, the acknowledge and the upgrade run at `ask`, from their previews. The upgrade replaces the policy slot block in
  `AGENTS.md` only if the block still has its installed hash.
- The rendered skills under `.claude/` are untracked and reach the harness only through `wb rerender`, which is at `block` here: the
  owner runs it in a terminal. Nothing in this plan commits them.
- Package tests that pin the text of a skill or a policy block are updated with it only where they quote a changed sentence.

## Completion criteria

1. The safe-git Non-goals bullet and the module-boundary kit entry say what the overview and the groundwork helper show.
2. Each of the six skills says, at each place it has the agent run `wb settings` to read a level or a cap, to run it alone, as one
   command, and read the line from its whole output.
3. The groundwork policy block, and the `AGENTS.md` block after the upgrade, state that a todo title is at most 120 characters.
4. The module tests of `code-work`, `groundwork`, `mempalace` and `review-engine` pass; `wb verify packages/workbench`, `wb check` and
   `wb run code-work check` report no problems.

## Increments

### Increment A — Two specs

**Outcome:** the safe-git Non-goals and the module-boundary kit list match the code.
**Dependencies:** none.
**Affected areas:** `docs/specs/safe-git.md`, `docs/specs/module-boundary.md`.
**Steps:**
1. In `docs/specs/safe-git.md`, make the first Non-goals bullet name the reads of `advise` as the overview (near line 17) lists them.
2. In `docs/specs/module-boundary.md`, make the `Root.replace_file` entry say the `groundwork` helper uses it when it records a decision
   as taken, and that the installer still does not call it.
**Verification:** `wb check` and `wb run code-work check`, both with no problems; a read of each changed sentence against its source
(the safe-git overview; `packages/workbench/groundwork/helper/groundwork` near line 245).
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-skill-and-spec-wording-that-matches-the-tools#A`.

### Increment B — Six skills and the todo rule

**Outcome:** the six skills say how to run `wb settings`, and the todo rule states the title limit, in the packages and in the project.
**Dependencies:** A.
**Affected areas:** the six `SKILL.md` files under `packages/workbench/{code-work,groundwork,mempalace,review-engine}/harness/neutral/skills/`,
`packages/workbench/groundwork/files/blocks/policy.md`, any package test that quotes a changed sentence, the new approval records, the
installed copies under `.workbench/`, `.workbench/manifest.json` and `AGENTS.md`.
**Steps:**
1. In a scratch copy, add to each place the Scope names in the six skills the words: run it alone, as one command, and read the line
   from its whole output.
2. In the same copy, add the 120-character title limit to the todo rule of the groundwork policy block.
3. Search the four modules' tests for the changed sentences, and update a test only where it quotes one.
4. Run the four modules' tests in the scratch copy where they can run there, then copy the changed package files into the tree in one
   pass. The owner releases the approvals; the acknowledge and the upgrade run at `ask` from their previews.
5. Tell the owner that `wb rerender` carries the skills into `.claude/`, and that it is theirs to run.
**Verification:** on the real tree after the upgrade: `python3 -B -m unittest discover -s packages/workbench/<m>/tests -t packages/workbench/<m>/tests`
for `code-work`, `groundwork`, `mempalace` and `review-engine`, each OK; `wb verify packages/workbench`; `wb check`; `wb run code-work check`;
`grep -c '120 characters' AGENTS.md` at least 2 (the notes rule and the todo rule).
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-skill-and-spec-wording-that-matches-the-tools#B`.

## Verification for the plan as a whole

Each increment's recorded verification stands: B changes no file A changed, so nothing of A is rerun. No wider run: the plan changes no
code.

## Risks and sensitive actions

- The package edit locks the tools until the owner releases, as in earlier plans. The release, the acknowledge and the upgrade write the
  guarded store.
- If the `AGENTS.md` policy block was edited by hand since it was installed, the upgrade leaves it and reports it; then B stops and the
  owner decides.

## Review record

Increment A, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-0e372d95903edc58`), 1 round of the bound 3: no findings, converged.
- Reviewer agent (`reviewer`, read only), 1 exchange of 6: no blocking findings. It traced each read of `advise` in the safe-git helper
  (`git_root`, `repo_program_findings`, the unscoped configuration listing, the one status run) and found every `replace_file` call in
  `workbench/` goes to the installer's own writer, and the groundwork helper's `accept` is the only helper call to the kit's.
- Rejected: the note that line 92 of the module-boundary spec is wrapped long. That line was long before the change, and its layout is
  outside the plan.
- Left for the owner: nothing.

Increment B, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-6ad97d2e6e93cf52`), 1 round of the bound 3: no findings, converged.
- Reviewer agent (`reviewer`, read only), 1 exchange of 6: no blocking findings. It found all eight places changed and no other step
  missed, the title limit equal to the helper's, the quoting tests still whole, and the installed copies and approval records consistent.
- Deferred: that `run-increment`, which the Non-goals leave out as already saying it, has only part of the wording in step 7 and none in
  step 8. It is on the owner's list; the plan's text is not changed after approval.
- Rejected: rewrapping the lengthened lines. No test enforces a width, some lines there were already long, and a rewrap costs another
  release.
- Left for the owner: `wb rerender`, and removing the approval records this release superseded.

## Deferred work

None.

## Result

### Increment A (done)

- `docs/specs/safe-git.md`: the first Non-goals bullet names the reads of `advise` in the overview's words.
- `docs/specs/module-boundary.md`: the `Root.replace_file` entry says the installer keeps its own and the groundwork helper uses the
  kit's when `accept` records a decision as accepted.
- Verification as run at `9c4dfc2` plus the change: `wb check`: no problems; `wb run code-work check`: 160 plans, no problems; each
  sentence read against its source (the safe-git overview, lines 16 to 18; the groundwork helper near line 245).
- Committed as `dbc2cd7`.

### Increment B (done)

- Edited in a scratch copy: the six skills at the eight places the Scope names (`recall-memory` has three), and the todo rule of the
  groundwork policy block.
- Tests that quote the changed sentences: `test_codework_module.py` line 323 and `test_groundwork_module.py` line 464 quote "The level
  is read each time", which is unchanged; `test_mempalace_guidance.py` lines 240 and 242 and `test_mempalace_notes_guidance.py` line 125
  quote text that is still whole in the new sentences; `tests/test_permissions_drift.py` line 448 is a made-up skill text, not a read of
  the file. No test was changed. The scratch copy holds only the seven files, so the module tests run on the real tree after the upgrade.
- The seven files were copied in one pass, and the owner released the approvals (5 records: the package and the four modules). The
  acknowledge ran at `ask` (8 review record paths, digest `565a650884b189f330dfe9480873dfd8`), then the upgrade at `ask` (digest
  `b3053feebd1566c3b2b505c7991ea154`): the seven installed copies, the manifest, and the groundwork policy block in `AGENTS.md`, which
  still had its installed hash.
- Verification as run on macOS at `dbc2cd7` plus the change, on the real tree after the upgrade: the module tests of `code-work`
  (`Ran 413 tests`, `OK (skipped=2)`), `groundwork` (`Ran 606 tests`, `OK`), `mempalace` (`Ran 503 tests`, `OK`) and `review-engine`
  (`Ran 507 tests`, `OK`); `wb verify packages/workbench`: the 14 modules; `wb check`: no problems; `wb run code-work check`: 160 plans,
  no problems; `grep -c '120 characters' AGENTS.md`: 2.
- Not run: Linux. The rendered skills under `.claude/` are the owner's to refresh with `wb rerender`.

### The plan as a whole

Each increment's recorded verification stands: B changed no file A changed, so nothing was rerun. Completed in `dbc2cd7` (A) and
`dcaa088` (B).
