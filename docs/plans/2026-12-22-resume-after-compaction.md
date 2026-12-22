# After a compaction, the agent is pointed back to the plans under way

Status: Proposed
Created: 2026-12-22
Candidate: workbench-v1#compaction-support
Specs: code-work

## Goal

After a compaction in Claude Code the agent has only the summary the compaction wrote. The plan is the durable state, but
nothing hands the agent back to it. Done means a read-only subcommand of the `code-work` helper, `wb run code-work resume`,
prints the plans under way (path, `Status:` value and increment labels) and a fixed reminder of how to pick each one up:
confirm its approval with `wb plan-status <plan>` and read its Result for the next action. A Claude `SessionStart` hook with
the matcher `compact`, which the owner adds by hand to the user-level settings file, runs that command, and Claude passes its
plain output to the agent. Compacting stays the owner's act.

The status-line advisor that the candidate also named is moved to `workbench-v1#module-hook-rendering`, because a module has
no way yet to ship a file that is not one of its neutral items' overrides.

## Scope

- The `resume` subcommand in `packages/workbench/code-work/helper/code-work`, its declaration in
  `packages/workbench/code-work/module.json`, and its tests in `packages/workbench/code-work/tests/`.
- `docs/specs/code-work.md`: the subcommand, the hook entry and the Claude Code facts it rests on, with their provenance.
- `docs/development.md`: the exact entry the owner adds by hand.

## Non-goals

- The status-line advisor, and anything else that says when a compaction would be cheap.
- Reading approval records from the helper. The helper reads the project only; approvals are in the guarded store, which
  `wb plan-status` reads.
- Reading the text of a plan beyond its header and its `### Increment` headings.
- Anything that triggers or blocks a compaction, a change to the automatic compaction thresholds, a rendered "Compact
  Instructions" section, installer rendering of the hook entry, and opencode.

## Assumptions and constraints

- Claude Code facts, from `https://code.claude.com/docs/en/`, retrieved 2026-12-22 with `curl`, SHA-256 of each page as
  fetched (the pages carry no version and can change); Claude Code 2.1.355 is installed:

  | page | hash |
  |---|---|
  | `hooks.md` | `f6820567253f00461f5220ce718e20b1e4453e4df9e3682614441ad657dc6ab8` |
  | `statusline.md` | `4a7bfc654fd044780aeafca029090d70338ca6ef59ac9aa61e0174769dd95edc` |
  | `settings.md` | `2bcfa3922abd19838dec8831c74c210ea5de6efcb87bfa62c9a132efd97da9ce` |
  | `settings-reference.md` | `4f566b6ea6aadef65e8801afcfb2e6127142118e22a155267bac472fe6607f17` |

  - `hooks.md`: the `SessionStart` matcher `compact` is "Auto or manual compaction"; a `SessionStart` hook's plain stdout is
    added as context the agent sees, as is `hookSpecificOutput.additionalContext`; that text is "capped at 10,000
    characters", and over the cap it is replaced by a file path and a preview. Hooks merge across the settings files, and
    Claude Code "holds back hooks from every settings file ... until you accept the workspace trust dialog for the folder".
  - None of the four pages says that the model, a hook or a setting can start a compaction.
- The helper runs no program, reads only the project and follows no link, as its other subcommands do. It reuses the reader
  and bounds of `plans`. It prints only a plan's path, as the reader validated it, the recognised status word and the labels
  of its `### Increment` headings, never a title or any other text of the plan.
- The hook entry cannot go in this clone's `.claude/settings.local.json`: that is the rendered permissions file, and a
  rerender carries only `allow` rules into the new file (`harness-rerender.md`), so the entry would be listed as a removal and
  dropped; and while that file's hash differs from the rendering record, `rendering.effective_level` reads every relaxed key
  as `block`. The shared `.claude/settings.json` is hashed by the gate in the same way and is tracked. The entry therefore
  goes in the owner's user-level `~/.claude/settings.json`, which no rendering reads or writes; in a project without
  `code-work` the command refuses, and the hook adds nothing to the agent's context.
- A plan approval binds the process module's declaration and its helper as well as the region (`planapprovals.status`).
  Upgrading the `code-work` helper in A therefore makes this plan read `changed since approval`; the owner approves it again,
  unchanged, before B begins.
- Its output stays well under 10,000 characters: at most 20 plans, each line bounded, and a refusal past that.
- Today two old plans still read `Proposed` (`2026-11-03-module-conformance-levels-and-hooks`,
  `2026-11-08-action-review-cutover-for-commit`); they are listed like any other.
- A write under `packages/` locks the agent's edits until the owner releases the shipped approvals, and the installed
  helper is replaced only by the owner's `wb upgrade`. The change is prepared in a scratch clone and copied in with one
  archive call.

## Completion criteria

1. `wb run code-work resume` prints one line per plan whose `Status:` is `Proposed`, `Approved` or `In Progress`, with its
   path, status and increment labels, then the fixed reminder; with none, it says so. It exits 0, writes nothing and runs
   no program.
2. A plan that cannot be read in full, a header that ends inside a fence or comment, and more plans than the bound are
   refused with a reason, as `active` refuses them.
3. The subcommand is declared in the module's declaration and its tests pass.
4. `docs/specs/code-work.md` states the subcommand, the hook entry and the facts with their provenance, and the setup page
   gives the exact entry.
5. After the owner has added the entry and run `/compact` once, the agent's next context holds the command's output; the
   owner's live check is recorded in the Result.

## Increments

### Increment A — The `resume` subcommand

**Outcome:** criteria 1 to 3 hold.
**Dependencies:** none.
**Affected areas:** `packages/workbench/code-work/helper/code-work`, `packages/workbench/code-work/module.json`,
`packages/workbench/code-work/tests/` (a new `test_codework_resume.py`, and any test that lists the subcommands).
**Steps:**
1. In a scratch clone, write the tests first and see them fail: the line for each plan under way with its increment labels;
   the reminder; the empty case; a plan whose header ends in a fence; the bound on plans; an increment title that holds
   instruction-like text and control characters, of which nothing reaches the output; a label that is not one.
2. Add `command_resume` beside `command_plans`, with its own bound on plans and on one line, and add it to `COMMANDS`, the
   module docstring and the declaration.
3. Copy the helper, the declaration and the tests into the tree with one archive call, then stop for the owner to release
   the shipped approvals and run `wb upgrade`.
**Verification:** in the clone and then in the tree, the code-work tests that read the helper and its declaration
(`test_codework_resume.py`, `test_codework_helper.py`, `test_codework_module.py`, `test_codework_active.py`); after the
owner's upgrade, `wb run code-work resume` and `wb run code-work check` in the tree.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-resume-after-compaction#A`.

### Increment B — The hook entry and the spec

**Outcome:** criteria 4 and 5 hold.
**Dependencies:** A, the owner's upgrade, and the owner's new approval of this plan after it.
**Affected areas:** `docs/specs/code-work.md` ("Context across increments" and the helper's list of subcommands),
`docs/development.md`, and the tracked `.workbench/` files that the owner's upgrade changed.
**Steps:**
1. Rewrite the Claude bullet of "Context across increments": the hook is now specified, the facts and their provenance are
   those of this plan, and "None is built" goes.
2. Give the exact entry in `docs/development.md`: event `SessionStart`, matcher `compact`, command `wb run code-work resume`,
   in the user-level settings file, and why not the per-clone one.
3. Stop for the owner to add the entry and run `/compact` once; record what the agent received.
4. Hold in the commit the tracked `.workbench/` files the upgrade changed, each checked byte for byte against the committed
   package source it was installed from.
**Verification:** `wb check` and `wb run code-work check`; the owner's live check of step 3.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-resume-after-compaction#B`.

## Verification for the plan as a whole

A's tests stand unless B changes code, which it does not. After B, `wb check` and `wb run code-work check` are rerun, and
the owner's live check stands for criterion 5. No wider run is named: the subcommand is new and reads what `plans` reads.

## Risks and sensitive actions

- **New output that reaches the agent from repository content.** The hook puts plan paths, status words and increment
  labels into the agent's context after every compaction. A plan written by someone else could carry instruction-like text
  in an increment title or its file name; titles are never printed, a path is printed only when it is named like a plan, and
  a label only when it is one, so no free text of the plan reaches the output. This is untrusted input reaching the agent,
  so the owner is asked once whether to run a security review of A.
- **A package write.** Copying into `packages/` locks the agent's edits until the owner releases the shipped approvals.
- **A hook in the owner's settings.** The owner adds it by hand; the agent does not write the settings file. At the user
  level it runs after a compaction in every project; where the command refuses, it adds nothing.
- **The plan's own approval.** A's upgrade of the helper makes the plan read `changed since approval` until the owner
  approves it again.

## Review record

Empty until a review is asked for.

## Deferred work

- The status-line advisor, moved to `workbench-v1#module-hook-rendering`.

## Result

- **Before work (2026-12-22).** The owner chose this shape: a neutral `resume` command in `code-work`, the hook registered by
  hand, and the status-line advisor moved to `module-hook-rendering`; the roadmap candidates `compaction-support` and
  `module-hook-rendering` were reworded on the owner's word and committed with this plan. The owner declined a security
  review of A, because no free text of a plan reaches the output; if A must print more than the path, the status word and
  the labels, the run stops to ask again. Approved at `ask`, region `cf2220f0…`.
