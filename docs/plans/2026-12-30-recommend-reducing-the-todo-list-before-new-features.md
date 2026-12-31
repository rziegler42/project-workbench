# Recommend reducing the todo list before new features

Status: Completed
Created: 2026-12-30
Candidate: none (a one-sentence rule the owner gave for the policy block of the module that holds the todo list)
Specs: todo-list

## Goal

When the owner asks for a recommendation on what to do next, an agent in any workbench project puts reducing the todo list ahead of new
features. The rule is in the policy block of `groundwork`, which provides `todo`, so every project with that module gets it on upgrade,
and `docs/specs/todo-list.md` states it.

## Scope

- One sentence added to the todo paragraph of `packages/workbench/groundwork/files/blocks/policy.md`, after the sentence that says
  when to read the list.
- A guidance test in `packages/workbench/groundwork/tests/test_todo_guidance.py` that holds the sentence.
- `docs/specs/todo-list.md`: the rule in "Scope", and the non-goal on priority made clear that it is about the items among themselves.
- The rendered `AGENTS.md` of this project, as the owner's upgrade writes it.

## Non-goals

- Any priority, order or ranking among the items, or a change to `list`, `review` or any other command.
- Starting an item because it is listed: a recommendation is not a start, and the owner still chooses.
- Changing the roadmap or any roadmap candidate.

## Assumptions and constraints

- The owner gave the rule on 2026-12-30: "When owner asks for a recommendation on what to do next, priority should be reducing the todo
  list before adding new features", and said it belongs in the module that includes the todo list.
- A write under `packages/` locks Bash, Edit and Write until the owner runs `wb release-approvals` from its preview and then the upgrade,
  so the package files are prepared in a scratch copy and applied in one pass.
- The policy block stays under the 5120-byte bound its test holds (4089 bytes now).

## Completion criteria

1. The policy block says that a recommendation of what to do next puts reducing the list ahead of new features, unless the owner asks
   for a feature, and a guidance test holds that sentence.
2. `docs/specs/todo-list.md` states the rule, marked as the owner's, and its priority non-goal no longer reads as contradicting it.
3. This project's `AGENTS.md` carries the new sentence after the owner's upgrade.

## Increments

### Increment A — The rule in the policy block and the spec

**Outcome:** the `groundwork` policy block and `docs/specs/todo-list.md` state the rule, and this project renders it.
**Dependencies:** none.
**Affected areas:** `packages/workbench/groundwork/files/blocks/policy.md`, `packages/workbench/groundwork/tests/test_todo_guidance.py`,
`docs/specs/todo-list.md`, `AGENTS.md`, `.workbench/manifest.json` and the shipped approval files the release writes.
**Steps:**
1. In a scratch copy, add a test to `test_todo_guidance.py` that the block says to put reducing the list ahead of new features when
   recommending what to do next, and see it fail.
2. Add the sentence to the policy block in the scratch copy, and see the guidance tests pass there, the size bound included.
3. Apply both package files to the tree in one pass; the owner runs the release of the approvals from its preview, then the upgrade.
4. Edit `docs/specs/todo-list.md`: the rule in "Scope" marked `[agreed]` with the date, and the non-goal on priority made to read as
   about the items among themselves.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`;
`python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_groundwork_module.py'`;
`wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-30-recommend-reducing-the-todo-list-before-new-features#A`.

## Verification for the plan as a whole

The plan has one increment; its recorded verification is the plan's. Nothing is rerun. No wider run is named: the change is one sentence
of guidance and one test, read by no code.

## Risks and sensitive actions

- The package edit locks the tools until the owner releases the approvals and upgrades; the owner runs those commands.
- Other projects with `groundwork` get the sentence only when their owner upgrades them.

## Review record

### Increment A

- Reviewer agent (`reviewer`, read only), 2 exchanges of 6. Round 1: no blocking findings. Applied: F1, the spec marked the
  assistant's wording as the owner's (the exception, the clause that a recommendation starts nothing and the non-goal qualifier are now
  `[call]`); F3, the "As built" list of the policy block did not name the rule. Rejected: F4, "unless the owner asks for one" read as
  ambiguous; the sentence is about the owner asking for a recommendation, so "one" can only be a feature, and a rewording needs another
  release of the package. Deferred: F2, the two shipped approval records the release reported stale, removed in their own commit on the
  owner's approval of the list, as for the earlier release. Round 2, on the final spec: no blocking findings. Rejected: F5, whether the
  plan is approved; `wb plan-status` reports `approved`. F6, the "As built" line leaves out the exception; the Scope paragraph states it,
  and the line is a summary.
- Review engine (`gpt-6.1-terra`), 2 rounds of the bound 3: no findings in either, converged; round 2 ran on the final files.
- Left for the owner: the removal of the two stale approval records.

## Deferred work

None.

## Result

### Increment A (done)

- Built in a scratch copy and copied in: the sentence "When you recommend what to do next, put reducing the list ahead of new
  features, unless the owner asks for one." at the end of the todo paragraph of the policy block, and a guidance test that holds it. The
  block's 39-line bound in `test_groundwork_module.py` would have been passed by one line, so the paragraph was rewrapped within the
  block's widest existing line and the sentence was shortened; the earlier text is unchanged word for word. The block is 4201 bytes.
- The new test failed before the sentence was added (the scratch copy at `3c76bc4`).
- `docs/specs/todo-list.md`: the rule in "Scope", the priority non-goal qualified, and the "As built" list of the policy block.
- The owner released the shipped approvals (preview digest `8f700309aff4da9e40a3e0bd7f58ccce`, 15 approvals, 2 stale records reported);
  the upgrade at `ask` (digest `c26d9d2f9e2c8a3121220e3bf296a34b`) replaced the installed block, the `AGENTS.md` block and the manifest.
  Its `README.md` conflict (the manifest does not record the file) was there before and was left.
- Verification as run in the tree on macOS, Python 3, at `3c76bc4` plus the change: `python3 -B -W error -m unittest discover -s
  packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`: `Ran 310 tests`, `OK`;
  `python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p
  'test_groundwork_module.py'`: `Ran 54 tests`, `OK`; `wb verify packages/workbench`: the 14 modules; `wb check`: no problems;
  `wb run code-work check`: no problems (155 plans). `AGENTS.md` carries the sentence.
- Not run: Linux; the change is text and a string test, with nothing that differs by platform.
- Committed as `356b610`.

### The plan as a whole

The plan has one increment, and its recorded verification stands: nothing changed after it. Completion criteria 1 to 3 hold (the policy
block and its test, the spec, `AGENTS.md`).
