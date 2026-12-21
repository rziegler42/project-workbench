# The drafting skills allow a knowledge module's owner-run commands at the level the owner set

Status: Completed
Created: 2026-12-21
Candidate: none (extends the sentence of plan `2026-12-21-drafting-skills-allow-knowledge-search` through an existing mechanism; no spec direction changes)
Specs: knowledge-tools.md (read, not changed), command-permissions.md (read, not changed), module-contract.md (read, not changed)

## Goal

An agent following `brainstorm`, `draft-plan`, `draft-decision` or `draft-roadmap` may run, besides a `knowledge-search` module's
agent-safe searches and reads, the owner-run commands that module's policy names, at the level the owner set for each in the personal
settings, which it reads with `wb settings`: directly at `none`, at `ask` after showing the owner its preview and running it with the
digest the owner confirms, and never at `block` or any other reading. Which of a knowledge module's commands the agent may
run is then the owner's choice per command, enforced by the launcher and the command gate, and the knowledge-tools spec's rule for
what a knowledge module may leave agent-run is unchanged.

## Scope

- The `knowledge-search` sentence of the four skills, extended by a second sentence, which also allows `wb settings` where such a
  module is installed (`draft-plan` and `draft-decision` already allow it always; `brainstorm` and `draft-roadmap` gain it only there).
  The wording avoids "never run", "do not run" and "don't run", which the drift test reads against the relaxed keys an item names.
- The tests that pin it.

## Non-goals

- `draft-spec`: it still gets no library step.
- Any change to the knowledge-tools spec's rule, to the declaration checks, to the launcher or to the command gate.
- The kb module's declaration of `levels`, its policy block and which of its commands it opens: the knowledge-base project's own plan.
- The owner's choice of a level for each command, which is the owner's setting.
- The kb module's name and capability in `knowledge-tools.md` and `groundwork.md`: deferred on the owner's list already.

## Assumptions and constraints

- **The mechanism exists.** A command's declaration may map an `owner` argument to `ask`, `none` or both in `levels`; the key
  `wb run <command> <argument>` then offers those levels beyond `block`, its default stays `block`, and an `ask` needs a declared
  `preview` argument (`docs/specs/module-contract.md`, `commands[].levels`; `docs/specs/command-permissions.md`, "The levels an
  owner-run argument of a module's command offers"; decision `2026-10-27-owner-run-arguments-take-a-level`). The review engine and
  `mempalace` use it.
- **A package other than the first-party one may declare it.** The declaration verifier's only first-party check is on unprefixed
  capabilities (`workbench/declarations.py`, `parse_module`), and `wb run` reads an installed module's commands, levels included, the
  same way for every package (`workbench/commands.py`, `installed_module`). The declaration hash covers `levels`, so a change to them
  needs a new approval; whether the approval request lists them, and not only the commands and their first arguments, is not
  established (`docs/specs/trust-and-approval.md`), so the owner reads the module's declaration before setting a level.
- The sentence stays text the agent reads: it names no package, module or command, and the installer matches nothing in it.
- **The package lock.** A write under `packages/` locks the editing tools and the shell until the owner releases the approvals. The
  change is prepared and tested in a scratch clone, with no `wb` command run there, copied into the tree in one step, and verified in
  the tree after the owner's release.

## Completion criteria

1. Each of `brainstorm`, `draft-plan`, `draft-decision` and `draft-roadmap` holds, once, after the `memory-recall` sentence and
   before "Run no other command.", the text: "Where a module provides a capability named `knowledge-search`, with or without a
   package's prefix, its searches and reads that change no stored content and send nothing off the machine are also allowed, as its
   policy gives them, and so is `wb settings`. So are the owner-run commands that module itself declares and its policy names, at the
   level `wb settings` prints for each: at `none`, run it; at `ask`, run its preview, show the owner the whole text it prints, then run the command with
   `--digest <digest>` as a command of its own, which the owner confirms; at `block` or any other reading, it is not allowed."
2. None of the five drafting skills holds the sentence of plan `2026-12-21-drafting-skills-allow-knowledge-search` unchanged, ending
   "as its policy gives them." with nothing after it; `draft-spec` does not hold `knowledge-search`; none holds `` `kb``, `wb run kb`, `mempalace`,
   `graphify` or `palace`.
3. The tests of the groundwork and code-work modules and `tests/test_permissions_drift.py` pass.

## Increments

### Increment A — The extended sentence in the four skills and its tests

**Outcome:** criteria 1 to 3 hold.
**Dependencies:** none.
**Affected areas:** `packages/workbench/groundwork/harness/neutral/skills/{brainstorm,draft-decision,draft-roadmap}/SKILL.md`,
`packages/workbench/code-work/harness/neutral/skills/draft-plan/SKILL.md`, `packages/workbench/groundwork/tests/test_groundwork_module.py`,
`packages/workbench/groundwork/tests/test_groundwork_brainstorm.py`, `packages/workbench/groundwork/tests/test_todo_guidance.py`,
`packages/workbench/code-work/tests/test_codework_skills.py`.
**Steps:**
1. In the scratch clone, change the tests first: the pinned sentence becomes the one of criterion 1 in every test that pins it, and a
   test checks that no drafting skill holds the earlier sentence unchanged. See them fail.
2. Replace the sentence in the four skills.
3. Run the three `unittest` commands of the verification in the scratch clone and see them pass. Run no `wb` command from the clone.
4. Copy the changed files into the tree in one step. After the owner has released the approvals, run the verification in the tree.
**Verification:** `python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests`,
`python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests`,
`python3 -m unittest discover -s tests -p 'test_permissions_drift.py'` and `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-knowledge-search-calls-the-owners-servers#A`.

## Verification for the plan as a whole

The plan has one increment; its recorded verification is the plan's.

## Risks and sensitive actions

- **What the owner opens.** A level holds for every task, not only drafting: a command the owner sets to `none` runs on any agent's
  call with no stop, and the harness renders no rule for it; one at `ask` runs after the preview the agent shows and the owner's
  confirmation of the command with its digest. What such a command sends or writes is the module's, as its spec states; the owner's
  setting per command is the bound, and a command left at `block` is refused by the launcher and denied by the harness. The sentence
  only lets the drafting skills use what the owner has opened.
- **A hostile retrieved text could lead the agent through the `ask` flow.** The owner's sight of the whole preview and the harness's
  prompt for the command are the stops; the sentence requires both. Without a harness that provides `permissions`, the prompt is
  not rendered and the stop is only the instruction (`docs/specs/harness-modules.md`).
- **The sentence relies on the module's policy to name which owner-run commands belong to drafting.** It allows only commands the
  providing module itself declares, so a policy cannot open another module's owner-run command; a command the policy does not name
  is not allowed by the sentence, whatever its level. The tests pin the words "that module itself declares".
- **Stale approvals.** After the copy, the first-party package's approvals are stale until the owner releases them and upgrades the
  projects.

## Review record

- **Reviewer agent** (Claude Code 2.1.354, model Opus 5.5, read and search only), 4 exchanges of 6, with the decision record that came
  before this plan.
  - Round 1, on the decision `2026-12-21-knowledge-modules-may-let-the-agent-write-their-records-and-ask-the-owners-servers` and the
    first plan: blocking. F1, the `levels` mechanism meets the goal without a spec change; F2, "a file the agent cannot write" cannot be
    applied; F3, a crawl request may lead to a fetch. The owner rejected the decision and chose the `levels` route; this plan was
    rewritten for it.
  - Round 2: blocking. Applied: `wb settings` allowed where the module is installed (P1); the `ask` flow stated in full (P2); "as its
    policy gives them" kept for the reads (P3); a level holds for every task (P4); the approval request's showing of `levels` stated as
    not established (P5); any other reading treated as `block` (P6).
  - Round 3: blocking. Applied: "do not run it" reworded to "it is not allowed", which the drift test would have read against
    `approve-plan` in `draft-plan` (R1); where `wb settings` is allowed (R2); the stop without a harness that provides `permissions` (R3).
    The fix of R1 is the wording the reviewer proposed and was not reviewed again.
- **Review engine** (model `gpt-5.6-terra`), 2 rounds of 3, converged.
  - Round 1: R1-F2 applied, the sentence allows only owner-run commands the providing module itself declares. R1-F1 rejected: the
    capability name came with the completed, owner-approved plan of the same day, this plan names no new capability, and aligning the
    spec is a change of direction already deferred to the owner.
  - Round 2: no meaningful findings.
- Left for the owner: the deferred spec alignment, and the levels to set once the kb module declares them.

## Deferred work

- A note to the knowledge-base project: declare `levels` for the kb commands it wants opened in drafting, with a `preview` argument
  for any at `ask`, and leave the crawl requests at `block` unless the owner chooses otherwise.

## Result

### Increment A — done, committed as `7d10379`

- **Built in a scratch clone** of `83f77d1`; eight paths changed: the four skills and the four test files.
- **Tests first:** 7 failed before the skill change (6 groundwork, 1 code-work).
- **Verification in the clone,** after a rewrap that keeps the code span `--digest <digest>` on one line and the reviewer's two test
  tightenings: groundwork `Ran 579 tests ... OK`; code-work `Ran 379 tests ... OK (skipped=2)`; `tests/test_permissions_drift.py` OK.
  No `wb` command was run in the clone.
- **Reviewer agent** (Claude Code 2.1.354, Opus 5.5), 1 exchange, no blocking findings. Applied both: the earlier sentence's ending
  "as its policy gives them." is now checked absent anywhere, and the never-run phrase check covers `draft-plan` too.
- **Copied into the tree** in one step; the owner released the approvals (15 written, 3 records of the earlier release left stale).
- **Verification in the tree,** as the plan names it: groundwork `Ran 579 tests ... OK`; code-work `Ran 379 tests ... OK
  (skipped=2)`; `tests/test_permissions_drift.py` `Ran 23 tests ... OK`; `wb run code-work check`: no problems (144 plans).
- **No engine round:** the plan is not delegable (markup in its Risks section), so the level reads `block` and the verdict is the
  owner's.
- **The owner's verdict** on 2026-12-21: commit. The three stale approval records were deleted on the owner's word, and the commit
  holds the eight paths, this plan, the three new approval records and the three deletions.

### The plan as a whole

- The plan has one increment; its verification, run in the tree before the commit, is the plan's and its inputs have not changed since.
- Deferred work added to the owner's todo list: the note to the knowledge-base project on declaring `levels`.
- Left for the owner: upgrade the projects that should have the new skill text, and set a level for each kb command once the kb
  module declares them.
