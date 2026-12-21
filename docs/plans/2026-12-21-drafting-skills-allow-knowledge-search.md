# The drafting skills allow searches through a knowledge-search module

Status: Proposed
Created: 2026-12-21
Candidate: none (a wording change in four skills that lets a module from another package be used; the direction is the knowledge-base project's own candidate)
Specs: knowledge-tools.md (read, not changed)

## Goal

An agent following `brainstorm`, `draft-plan`, `draft-decision` or `draft-roadmap` may search and read through a module that
provides a `knowledge-search` capability, as it may already make one search through a module that provides `memory-recall`. The
skills name the capability only: no package, no module and no command of it. When, how often and how a search is made is the
providing module's policy, not the skill's.

## Scope

- One sentence added to the closing rule of each of the four skills, after the `memory-recall` sentence.
- Tests that pin the sentence in those four skills, its absence from `draft-spec`, and that none of the five names a knowledge module.

## Non-goals

- The knowledge base's policy block, its counts and the four points at which the library is asked. They belong to the kb module and
  its own plan in the knowledge-base project.
- `draft-spec`: a spec states what is true of the project, so it gets no library step.
- Any command that writes to the library, such as recording what a book changed, and any request that sends something off the machine,
  such as a request to the crawl. The sentence allows only reads that change no stored content and send nothing out; anything else from a
  drafting skill needs its own wording later.
- Any change to the installer, the declaration checks or the command gate.
- `docs/specs/knowledge-tools.md`. It still proposes `knowledge-base` as the knowledge base's capability and calls its name open.
  Recording the kb module's name and capability there changes what the spec says about direction, which needs a roadmap candidate
  and the owner's word, so it is deferred.

## Assumptions and constraints

- **How the capability is named.** An unprefixed capability is reserved for the first-party package (`workbench/declarations.py`,
  `provides` checks), so a module of another package declares `<package>:knowledge-search`; the knowledge-base project's kb module
  declares `kb:knowledge-search` (its brief of 2026-12-21; not checkable from this repository). The skills' sentence is text the agent
  reads, not a name the installer matches, so it names `knowledge-search` with or without a package's prefix and names no package.
  `wb run --provides` matches the full name exactly (`workbench/commands.py`), so the commands the agent runs come from the providing
  module's policy, which knows its own name.
- **A module of another package may fill `slot:policy`.** `fills` has no first-party restriction (`workbench/declarations.py`,
  `fills`; `docs/specs/module-contract.md`, "Slots"), and each filling module's block has its own `<package>/<module>` markers
  (`workbench/blocks.py`). The kb module can ship its policy block as `mempalace` does.
- **The counts belong in the kb policy block only.** `docs/specs/knowledge-tools.md` says each knowledge module's block states
  what its own tool answers and names no other tool. A count in the workbench skills would fix kb's numbers in another package's
  text, and the counts are not yet the owner's.
- **The package lock.** A write under `packages/` locks the editing tools and the shell until the owner releases the approvals. The
  change is prepared and tested in a scratch clone, copied into the tree in one step, and verified in the tree after the owner's
  release. Until the owner releases and upgrades, the package's approvals are stale.

## Completion criteria

1. Each of `brainstorm`, `draft-plan`, `draft-decision` and `draft-roadmap` holds, once, the sentence "Where a module provides a
   capability named `knowledge-search`, with or without a package's prefix, its searches and reads that change no stored content and
   send nothing off the machine are also allowed, as its policy gives them.", after the `memory-recall` sentence and before
   "Run no other command."
2. `draft-spec` does not hold `knowledge-search`.
3. None of the five skills holds `` `kb``, `wb run kb`, `mempalace`, `graphify` or `palace`, and the `memory-recall` sentence is
   unchanged in each.
4. The tests of the groundwork and code-work modules and `tests/test_permissions_drift.py` pass.

## Increments

### Increment A — The allowance in four skills, its tests and the spec

**Outcome:** criteria 1 to 4 hold.
**Dependencies:** none.
**Affected areas:** `packages/workbench/groundwork/harness/neutral/skills/{brainstorm,draft-decision,draft-roadmap}/SKILL.md`,
`packages/workbench/code-work/harness/neutral/skills/draft-plan/SKILL.md`, `packages/workbench/groundwork/tests/test_groundwork_module.py`,
`packages/workbench/groundwork/tests/test_groundwork_brainstorm.py`, `packages/workbench/groundwork/tests/test_todo_guidance.py`,
`packages/workbench/code-work/tests/test_codework_skills.py`.
**Steps:**
1. In the scratch clone, write the tests first: each of the four skills holds the sentence of criterion 1 once, after the
   `memory-recall` sentence and before "Run no other command."; `draft-spec` does not hold `knowledge-search`; none of the five holds
   the words of criterion 3. Change the tests that pin the exact end of a skill's closing rule (`test_groundwork_module.py`,
   `test_groundwork_brainstorm.py`, `test_todo_guidance.py`, `test_codework_skills.py`) to the new end. See them fail.
2. Add the sentence to the four skills, after the `memory-recall` sentence.
3. Run the three `unittest` commands of the verification in the scratch clone and see them pass. Run no `wb` command from the clone:
   a copy's command line rewrites the shared launcher.
4. Copy the changed files into the tree in one step. After the owner has released the approvals, run the verification in the tree.
**Verification:** `python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests`,
`python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests` and
`python3 -m unittest discover -s tests -p 'test_permissions_drift.py'`, which hold every test found that reads these skills;
`wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-21-drafting-skills-allow-knowledge-search#A`.

## Verification for the plan as a whole

The plan has one increment; its recorded verification is the plan's.

## Risks and sensitive actions

- **A wider allowance in the drafting skills.** The sentence lets an agent run a provider's agent-safe searches and reads as its policy
  gives them, with no count in the skill. Any approved package may declare `<package>:knowledge-search` and fill `slot:policy`, so the
  bound on which commands count is that module's policy, the owner's approval of the module, the sentence's own limit (no stored content
  changed, nothing sent off the machine), the module's `owner`-listed commands and the command gate's levels.
- **Stale approvals.** After the copy, the first-party package's approvals are stale until the owner releases them and upgrades the
  projects.

## Review record

- **Reviewer agent** (Claude Code 2.1.354, model Opus 5.5, read and search only), 2 exchanges of 6.
  - Round 1, blocking findings. Applied: the verification's `-t` form (F1); the spec edit's incomplete passages (F2), later removed;
    `tests/test_permissions_drift.py` added to the verification (F3); the forbidden words listed and "with or without a package's
    prefix" (F4); the sentence limited to reads that change nothing and send nothing out, and the bound stated in Risks (F5); the order
    of scratch clone, copy, release and in-tree verification (F6).
  - Round 2, no blocking findings. Applied: no `wb` command from the scratch clone (Q1); the deferred spec item names
    `groundwork.md` too (N1). Moot after the spec edit was removed: the owner's word for step 4 (Q2).
- **Review engine** (model `gpt-5.6-terra`), 2 rounds of 3, converged.
  - Round 1: R1-F1 applied. The spec edit changed direction with no roadmap candidate, so it was removed and deferred.
  - Round 2: no meaningful findings.
- Rejected: none. Left for the owner: the deferred spec change.

## Deferred work

- The kb module's policy block, with the four points, the counts and the citation rules: the knowledge-base project's own plan.
- Bringing `docs/specs/knowledge-tools.md`, and the deferred knowledge-base entry of `docs/specs/groundwork.md`, in line with the kb
  module's name and capability: a change of direction, for the owner.

## Result

Empty until work starts.
