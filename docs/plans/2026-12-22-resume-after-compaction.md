# After a compaction, the agent is pointed back to the plans under way

Status: Completed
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

### Increment C — The bound on plans counts every plan under way

**Outcome:** criterion 2 holds for every plan under way: more than 20 files whose one `Status:` line is `Proposed`,
`Approved` or `In Progress` are refused, whether or not each can be shown (a file not named like a plan, or a path over
the bound, counts as well).
**Dependencies:** B, the owner's upgrade, and the owner's new approval of this plan after it.
**Affected areas:** `packages/workbench/code-work/helper/code-work`, `packages/workbench/code-work/tests/test_codework_resume.py`,
the shipped approvals under `workbench/shipped_approvals/packages/` that the release writes and replaces, and the tracked
`.workbench/` files that the owner's upgrade changes.
**Steps:**
1. In the scratch clone, write the tests first and see them fail: 20 plans under way named like a plan, plus one under way
   not named like a plan, are refused; the same with one whose path is over the bound; 20 in all, shown or not, are not.
2. In `command_resume`, apply the bound of 20 to the count of every plan under way, shown or not.
3. Copy the helper and the tests into the tree with one archive call, then stop for the owner to release the shipped
   approvals and run `wb upgrade`.
4. Hold in the commit the tracked `.workbench/` files the upgrade changed, each checked byte for byte against the package
   source it was installed from; commit the shipped approvals the release wrote and replaced in a commit of their own after
   C's, as for A, if the increment check does not take them.
**Verification:** in the clone and then in the tree, `test_codework_resume.py`, `test_codework_helper.py`,
`test_codework_module.py`, `test_codework_active.py` and `test_codework_delegable.py`; after the owner's upgrade,
`wb run code-work resume`, `wb run code-work check` and `wb check` in the tree.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-resume-after-compaction#C`.

## Verification for the plan as a whole

A's tests stand for what C does not change, and C reruns them in the tree. After C, `wb check` and `wb run code-work
check` are rerun, and the owner's live check stands for criterion 5: C changes only when the command refuses, not what it
prints. No wider run is named: the subcommand is new and reads what `plans` reads.

## Risks and sensitive actions

- **New output that reaches the agent from repository content.** The hook puts plan paths, status words and increment
  labels into the agent's context after every compaction. A plan written by someone else could carry instruction-like text
  in an increment title or its file name; titles are never printed, a path is printed only when it is named like a plan, and
  a label only when it is one, so no free text of the plan reaches the output. This is untrusted input reaching the agent,
  so the owner is asked once whether to run a security review of A.
- **A package write.** Copying into `packages/` locks the agent's edits until the owner releases the shipped approvals.
- **A hook in the owner's settings.** The owner adds it by hand; the agent does not write the settings file. At the user
  level it runs after a compaction in every project; where the command refuses, it adds nothing.
- **The plan's own approval.** A's upgrade of the helper, and C's, makes the plan read `changed since approval` until the
  owner approves it again.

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
- **Increment A, built in a scratch clone.** `command_resume` beside `command_plans`, with bounds of 20 plans, 120 characters
  of labels a line and 11 characters a label; `resume` added to the declaration's arguments and to the two tests that list
  the subcommands. 26 tests in the new `test_codework_resume.py`, written first; the first 23 failed before the code existed.
- **Reviewer agent, exchange 1.** Blocking F1, applied: a fence or comment left open in the header of a plan over 40 lines
  was not refused, because the header reader stops early and the open state is set only at the end of the walk; the state
  is now read from the walk over the whole plan, with a test on a long plan for each opener (it failed before the fix). F2,
  applied: a plan with two `Status:` lines is refused rather than shown with a guessed status. F3, applied: a plan whose
  path is over the bound is counted as too long to show, not as misnamed. F4, a security point: a plan's file name is
  author-chosen text and reaches the agent. The owner accepted it: no free text of a plan reaches the output beyond its file
  name, which is limited to a date and lowercase letters, digits and hyphens, the same names any listing of the folder shows.
  The same open-fence gap in `active`, which is older and outside this plan, was put on the owner's list.
- **Verification in the clone, after the fixes:** `test_codework_resume.py` 26 OK, `test_codework_helper.py` 56 OK
  (2 skipped, filesystem-dependent, as before), `test_codework_module.py` 51 OK, `test_codework_active.py` 27 OK,
  `test_codework_delegable.py` 53 OK. Run against this repository, the helper printed three plan lines and the reminder.
- **In the tree.** Copied in with one archive call; the owner released the shipped approvals and ran `wb upgrade`, after
  acknowledging 26 review-engine record files committed earlier that day. The installed helper and declaration are
  byte-identical to the package. The five test files pass with the counts above; `wb run code-work resume` prints the three
  plan lines and the reminder; `wb run code-work check` finds no problems. The plan then read `changed since approval`
  (the declaration and the helper), as the plan said.
- **Engine, round 1:** converged, no findings.
- **Reviewer agent, exchange 2:** no blocking findings. F5, a security point: a refusal names the file, and a file not
  named like a plan can be refused (open fence, two `Status:` lines) before its name is checked. Proposed for rejection: a
  refusal writes nothing on standard output (checked: `wb run code-work resume` outside a project, with standard error
  discarded, printed nothing and exited 1), and `hooks.md` treats any exit but 0 and 2 as a non-blocking error and does not
  say that a hook's standard error reaches the agent. F6: one open fence in any file of the folder refuses the whole
  command, more than criterion 2 names; kept, because it errs to a refusal and `wb run code-work check` reports the same
  fence. F7: a fence that opens in the header and closes later hides the status without a refusal; kept, because a reader
  of the file sees no status either.
- **The owner's decisions:** F5 rejected for the reason above; the plan approved again at `ask`, region unchanged; the two
  shipped approvals of the previous release of `code-work` and of the package removed, and the two the release wrote
  added, in a commit of their own after A's, because the increment check takes only the paths the engine read. The
  installed `.workbench/` copies wait for B's commit.
- **Committed** under `delegated`, after `wb increment-check`.
- **Increment B, steps 1, 2 and 4.** `docs/specs/code-work.md`: the eighth subcommand in the helper's list and in the
  module's table, and the Claude bullet of "Context across increments" rewritten with the hook, the user-level file and
  the facts with their provenance; "None is built" is gone. `docs/development.md`: a section with the exact entry and why it
  goes in the user-level file. The installed helper and declaration are byte-identical to the package, and the manifest
  records the hashes the engine read. `wb check` and `wb run code-work check`: no problems.
- **Increment B, step 3, the owner's live check (2026-12-22, Claude Code 2.1.355).** The owner added the entry to the
  user-level settings file and ran `/compact`. The agent's next context began with the hook's output, marked as a
  `SessionStart:compact` hook success: the header line, the three plan lines (`2026-11-03-module-conformance-levels-and-hooks`,
  `2026-11-08-action-review-cutover-for-commit` and this plan, each `Proposed`, with their labels) and the reminder. The
  agent then ran `wb plan-status` on this plan, as the reminder says, and it read `approved`. Criterion 5 holds.
- **Increment B, engine round 1:** one major finding, R1-F1, verified against the helper: the bound of 20 counted only the
  plans shown, so 20 shown plans and any number of misnamed or too-long ones under way were printed, not refused; the
  output stays bounded, but criterion 2 is not met as written. Fixing it changes the helper, which B does not; the owner
  chose on 2026-12-22 to add increment C for it and to approve the plan again at `ask`. R1-F1 is decided in B as moved to C.
- **Increment B, reviewer agent, exchange 1:** no blocking findings. F1 (the spec still calls the hook deferred), F2 (an
  older "As built" entry reads as if no hook exists, and none records this plan), F4 (the setup page states Claude Code
  behaviour without pointing to its provenance) and F5 (the 9,000-character bound points to a section that does not hold
  it) applied in B; F1 and F2 touch the spec's "Decided points" and "As built" sections, beyond the two B names, only to
  bring them up to what is built. F3 rejected: the two facts the spec quotes beyond the plan's list come from the same page, with
  the same date and hash, and were collected for this plan. The reviewer's question whether the user-level hook can run an
  unpinned helper in another project was settled by reading `workbench/launch.py`: a helper runs only when its bytes match
  the owner's pin, so it is no finding.
- **Increment B, reviewer agent, exchange 2:** no blocking findings; F1, F2, F4 and F5 confirmed resolved. N1, not
  blocking: the spec states the refusal at more than 20 plans under way as built, and the helper holds it only once C
  lands. Not applied: C, approved and next, makes that sentence true without a change to the spec, and the gap lasts only
  from B's commit to C's.
- **Increment B, engine round 2:** converged, no findings. Verification after the fixes: `wb check` and
  `wb run code-work check`, no problems.
- **Committed** under `delegated`, after `wb increment-check`.
- **Increment C, built in the scratch clone.** In `command_resume` the bound of 20 is applied to the plans shown plus those
  counted as not named like a plan or too long to show. Three tests in `test_codework_resume.py`: 20 shown and one not named
  like a plan, and 20 shown and one with a path over the bound, are refused, and both failed against the old helper (it
  printed and exited 0); 19 shown and one not named like a plan, 20 in all, are printed. That third case passes against the
  old helper too, so step 1's "see them fail" cannot hold for it; it guards against an off-by-one in the new check.
- **Increment C, reviewer agent, exchange 1:** no blocking findings. It confirmed that every plan under way is either
  counted or refuses the whole command (an open fence, two `Status:` lines, a file not read in full), and that the spec's
  `resume` bullet now matches the helper, which closes B's N1 and R1-F1. Applied: the test file's docstring rewrapped. Noted:
  the third test cannot fail before the fix (above); the boundary case at exactly 20 covers only the kind not named like a
  plan, which the check adds in the same way as the other.
- **Verification in the clone, after the fix:** `test_codework_resume.py` 29 OK, `test_codework_helper.py` 56 OK
  (2 skipped, as before), `test_codework_module.py` 51 OK, `test_codework_active.py` 27 OK, `test_codework_delegable.py`
  53 OK, each run from the clone's root; `test_codework_resume.py` again after the rewrap, 29 OK. Then copied into the
  tree with one archive call.
- **In the tree.** The owner released the shipped approvals (two new records; the release warned of four stale ones: A's
  two, still tracked, and two empty directories left after A's records were removed) and ran `wb upgrade`. The installed
  helper and declaration are byte-identical to the package, and the manifest records the helper's new hash `2fe2ff51…`.
  The five test files pass with the counts above; `wb run code-work resume` prints the three plan lines, now with C, and
  the reminder; `wb run code-work check` and `wb check` find no problems. The plan, which then read `changed since
  approval` (the helper), was approved again at `ask`, region unchanged.
- **Increment C, engine round 1:** converged, no findings.
- **Committed** under `delegated`, after `wb increment-check`; the two shipped approvals the release wrote follow in a
  commit of their own, because the increment check takes only the paths the engine read.
- **Shipped approvals.** On the owner's approval of the `safe-git remove` preview, A's two replaced records and the two
  empty directories were removed, and the removal was committed with the two new records.
- **The plan as a whole.** A's tests stand, rerun in the tree under C; the owner's live check stands for criterion 5,
  because C changed only when the command refuses. Rerun after C: `wb check` and `wb run code-work check`, no problems.
  All five criteria hold. The deferred status-line advisor goes to the owner's list.
