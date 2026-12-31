# Todo helper fixes from the triage reviews

Status: Completed
Created: 2026-12-31
Candidate: none (corrections in the todo helper that follow from the reviews of the plan `2026-12-21-todo-triage`)
Specs: todo-list, todo-triage

## Goal

The todo helper does what the reviews of `2026-12-21-todo-triage` found it should: it never offers an ID that a command would read
as an option; the note on a file an interrupted batch drop left says, for each file, whether it was dropped or must be moved back; an
interruption during a put-back reports what is actually back; and `review` gives a true reason when git cannot place a commit, with
comments, a docstring and a test that match the code.

## Scope

- **Increment A, the drop side, in one release:**
  - `shown` offers an ID only when it starts with a letter or a digit (`SAFE_ID`), so a hand-made file named `-x.md` is listed as a
    file whose name is not shown, never as an ID that `drop` reads as an option.
  - A batch stages an item under `.dropping-<32 hex>.<id>`, so the hidden name carries the item's ID. `hidden_leftovers` accepts that
    form and the old form `.dropping-<32 hex>`.
  - `leftovers_note` judges each hidden file itself. A log line does not prove that a batch finished (an interrupted write, or one not
    cut back, leaves lines for items that were kept), so the note never advises removal on the log alone:
    - a file that is a second link to `<id>.md` is to be removed (the item is back); a file with another link elsewhere is to be copied
      to `<id>.md` and then removed, so that the item stays in the list, or, when `<id>.md` exists as another file, compared with it;
    - a file whose ID has any line in the drop log: the note says the log shows it dropped on the latest such day, to remove it only if
      that drop reported it dropped, and otherwise to move it back to `<id>.md` (no staging day is read from the file, whose change time
      a later change of its metadata moves);
    - when the drop log cannot be read whole (a link, not a regular file, a failed read, more than `MAX_LOG` bytes, no newline at its end,
      or a line that is not a record of a 10-character date, an ID and a title), the note says so and to check the log for the ID before
      moving the file back;
    - any other file of the new form is to be moved back to `<id>.md`, or, when that name exists again, compared with it;
    - a file of the old form keeps the present advice. At most five files are named, as now.
  - An interruption during the put-back: what is back is read from the folder, so an item already back is not named as left, a later
    put-back passes over it, and an item in neither place is reported.
  - A known limit, stated in `todo-triage.md`: when something else removes a staged file and puts another file under `<id>.md` during
    one batch, the put-back counts the item as back.
  - The put-back links with `follow_symlinks=False`, so a name swapped for a symbolic link before staging is never turned into a hard
    link to the link's target (a finding of the review of this increment, in code older than this plan).
  - Tests in `test_todo_shell_safe.py` and `test_todo_drop.py`; the sentences of `todo-list.md` ("As built", the offered IDs) and
    `todo-triage.md` ("The batch staging") that state these.
- **Increment B, the review side, in one release:**
  - `find_start`: when git could not say where the anchor or the confirmed commit lies (`place` is `unknown`), the reason says that git
    could not place it, not that it is outside the history of HEAD.
  - The docstrings and comments that still say "outside the walk" for a commit that is not placed (`state`, the comment on its
    `unknown` return, `find_start`) say what the code reads: a commit not in the history of HEAD, or one git could not place.
  - The `review_touched` docstring names the separate part for the items whose start is unknown.
  - A `TouchedByCap` test in which commit dates out of order make an item's start unknown, so that it is listed in that part and not as
    touched.
  - Tests in `test_todo_review.py`; `todo-triage.md` only where it states a changed reason.
- Each increment also holds the rendered copies the owner's upgrade writes (`.workbench/`, the manifest) and the shipped approval files
  the release writes.

## Non-goals

- One batched git call for the anchors older than a cut walk. Each such anchor costs one `git merge-base --is-ancestor`, which matters
  only on a large list with a cut walk; it is left as deferred work.
- Renaming the hidden files an earlier batch left, or changing the drop log's format.
- Any change to `add`'s IDs (a slug of the title already starts with a letter or a digit), to the policy block or to a skill.
- The two other parts of the follow-up item, done since: an item taken into a plan is dropped at the plan's approval (`draft-plan` step
  4) or by the close (`run-increment`, the `--touched-by` review), and the status line of `todo-list.md` names the triage plan.

## Assumptions and constraints

- A write under `packages/` locks the tools until the owner releases the approvals: each increment is prepared in a scratch copy, its
  tests are seen to fail there first, and the package files are applied in one pass. The owner runs the release; the upgrade (at
  `ask`) is run from its preview.
- The helper's other guarantees stay as they are: a batch is all or nothing, a put-back never replaces a name that came back, the log
  is cut back only when nothing else was appended, and no output prints a name that `shown` refuses.
- The ID in a hidden name is one `shown` already accepted, at most 64 characters (`ID_LENGTH` plus 4), so the name stays within the file system's
  limits and prints safely.

## Completion criteria

1. A file named with a leading dash is never offered as an ID by `list`, `review` or `drop --preview`.
2. After an interrupted batch, `list` gives for each hidden file one of: remove it (a second link to `<id>.md`); copy it to `<id>.md`
   and remove it, or compare it with `<id>.md` when that name exists (another link elsewhere); remove it only if the drop the log
   shows reported it dropped, else move it back; check the unreadable log first; move it back to `<id>.md`, or compare it with an item
   back under that name. It never advises removing an item's only copy on a log line alone, and an old-form file keeps the present advice.
3. A put-back stopped by a second interruption names as left only the items that are not back.
4. A commit git cannot place gives a reason that says so; the touched-by test with dates out of order passes.
5. The tests named in each increment pass, and each new test failed before its change was written.

## Increments

### Increment A — The drop side: offered IDs, the hidden names and the leftover note

**Outcome:** the four changes of Scope's increment A are in the package, released, and installed in this project.
**Dependencies:** none.
**Affected areas:** `packages/workbench/groundwork/helper/todo` (`SAFE_ID`, `shown`, `hidden_leftovers`, `leftovers_note` and the
functions they use, `stage_item`, `restore_items`, `restore_state`, `drop_batch`), `packages/workbench/groundwork/tests/test_todo_shell_safe.py`,
`packages/workbench/groundwork/tests/test_todo_drop.py`, `docs/specs/todo-list.md`, `docs/specs/todo-triage.md`, `.workbench/`,
`workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, write the tests: a `-x.md` file is not offered as an ID by `list`, `review` or `drop --preview`; a staged name
   carries the ID; the note's advice for each case of Scope; a put-back stopped part-way names only the items not back; a name swapped
   for a symbolic link is not hard-linked to its target. See each fail.
2. Write the code in the scratch copy and see `test_todo_*.py` pass there.
3. Write the spec sentences.
4. Apply the package files in one pass; the owner releases the approvals from the preview; run the upgrade from its preview at `ask`.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`;
`wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-todo-helper-fixes-from-the-triage-reviews#A`.

### Increment B — The review side: the reason, the comments and the touched-by test

**Outcome:** the four changes of Scope's increment B are in the package, released, and installed in this project.
**Dependencies:** A.
**Affected areas:** `packages/workbench/groundwork/helper/todo` (`find_start`, `state`, `review_touched`),
`packages/workbench/groundwork/tests/test_todo_review.py`, `docs/specs/todo-triage.md` if it states the changed reason, `.workbench/`,
`workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, write the tests: the reason for a commit git could not place; the touched-by part for a start made unknown by
   commit dates out of order. See the reason test fail; the touched-by test guards code that exists, so record whether it failed.
2. Write the reason, the comments and the docstring in the scratch copy and see `test_todo_*.py` pass there.
3. Apply the package files in one pass; the owner releases the approvals from the preview; run the upgrade from its preview at `ask`.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`;
`wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-todo-helper-fixes-from-the-triage-reviews#B`.

## Verification for the plan as a whole

B runs the same todo tests as A on the code A left, so A's recorded verification is confirmed by B's run and nothing else is rerun.
No wider run is named: only the todo helper and its tests change, and no other module reads its output.

## Risks and sensitive actions

- The helper writes and renames files in the owner's list folder, and its output (IDs, hidden names) is pasted into the agent's next
  command. The hidden name now carries an ID; only an ID `shown` accepts is used, and the note prints nothing `shown` refuses.
- Each package edit locks the tools until the owner releases the approvals; the owner runs that command, once per increment.

## Review record

Increment A, at `increment-verdict: delegated` (the plan reported delegable):

- Reviewers: the `reviewer` agent, and the review engine (`gpt-6.1-terra`, key `increment-341e134635ec15a9`), both on the final files
  of each round.
- Rounds: 5 of each. The review-round cap is 3; the owner allowed a fourth and a fifth round, and the engine's bound was extended from 3
  to 5 (its ceiling) by preview and digest, each extension confirmed by the owner. Outcome: the engine converged in round 5 with no
  meaningful findings; the reviewer agent reported no blocking findings in every round.
- Findings applied:
  - a log line does not prove a batch finished, so the note never advises removal on the log alone (engine R1-F1, agent F1);
  - a log that cannot be read whole, then also one with no final newline or a malformed line, is checked first (R1-F2, R2-F1);
  - the link rule: only a second link to `<id>.md` is removed outright (R1-F3), and a file with another link elsewhere is copied back,
    or compared when `<id>.md` exists (agent R2-1, R3-F1);
  - no staging day is read from the change time (R2-F2, agent R2-2);
  - every branch compares instead of moving back when `<id>.md` exists, the log not read whole included (R4-F1);
  - an item in neither place is reported as such (agent F2);
  - the offered-ID sentences of `todo-list.md` (agent F4), and a `drop --preview` test for dash-led names (agent F6);
  - security: the put-back hard link followed a symbolic link (agent F7); it now passes `follow_symlinks=False`, with a test that
    showed the target getting a second link before the fix. The run stopped for the owner on it, and the owner approved the amendment.
- Findings not applied: a double interruption on the write-failure path can lose a refusal's reason (agent F3); the code predates the
  plan and the item is under Deferred work. A staged file swapped for another under `<id>.md` during one batch counts as back (agent
  R2-4); stated as a known limit in `todo-triage.md`.
- Plan amendments: Scope A and Completion criterion 2 were amended three times after review findings, each approved by the owner and
  recorded at ask.
- Left for the owner: the stale approval records the releases of this increment left untracked, and two committed ones from before it.

Increment B, at `increment-verdict: delegated`:

- Reviewers: the `reviewer` agent, and the review engine (`gpt-6.1-terra`, key `increment-b2f70c645aba2444`), both on the final files.
- Rounds: 2 of 3. The engine converged in both rounds with no meaningful findings. The reviewer agent's round 1 raised two findings, and
  its round 2 found no blocking findings.
- Findings applied: the new `state` docstring wrongly counted an anchor older than a cut walk as unused, and the comment on its unknown
  return said "not in the walk" (blocking); both now name an anchor off HEAD or not placed by git. A `todo-triage.md` sentence still said a
  start "outside the walk" makes the count unknown; it now names the start that cannot be placed.
- Findings not applied: an older inline comment on the placed anchors of a group names only an anchor off HEAD (not blocking, outside
  the plan's scope); it is on the owner's list.

## Deferred work

- One batched git call for the anchors older than a cut walk, if a large list makes `review` slow.
- After a double interruption, a refusal's reason can be lost and the stop note can say the log was not cut back when it was (code older
  than this plan, found by the review of increment A).

## Result

Increment A, done:

- `todo` helper: an ID starts with a letter or a digit, so a dash-led name is listed as unreadable and never offered by `list`,
  `review` or `drop --preview`. A batch stages each item as `.dropping-<32 hex>.<id>`. The put-back links without following a
  symbolic link, reads what is back from the folder after a second interruption, and reports an item in neither place. `list` and
  `review` give per-file advice for a hidden file: remove a second link to `<id>.md`; copy back a file with another link elsewhere;
  for a logged ID, remove it only if that drop reported it dropped; check a log that cannot be read whole first; otherwise move it
  back. Every case compares instead when `<id>.md` exists. An old-form file keeps the old advice.
- Tests: new cases in `test_todo_drop.py` and `test_todo_shell_safe.py`. Each failed before its code and passed after, the symbolic
  link test showing the target get a second link before the fix.
- Specs: `todo-triage.md` (the characters, the batch staging, the known limits) and `todo-list.md` (the first character, the drop log,
  the open question).
- Verification, as run in this tree after the owner's last release and `wb upgrade`: `python3 -B -W error -m unittest discover -s
  packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`: Ran 328 tests, OK.
  `wb verify packages/workbench`: 14 modules listed. `wb check`: no problems. `wb run code-work check`: 157 plans, no problems.
- Not run: the suite on Linux, and the whole repository suite, which the plan does not name.
- Known flake: `TheLog.test_two_drops_at_once_leave_two_whole_lines` failed once in a scratch run on macOS (a log line lost in a
  concurrent first create). It is older than this plan, already on the owner's list, and passed in every real-tree run.
- Not done here: increment B.

Increment B, done:

- `todo` helper: when the ancestor check of a commit fails, the reason now reads "git could not place its anchor or confirmed commit";
  "its anchor or confirmed commit is not in the history of HEAD" is kept for a commit off HEAD. The `find_start`, `state` and
  `review_touched` docstrings and comments name what makes a start unknown: a commit off HEAD, one git could not place, or commit
  dates out of order.
- Tests in `test_todo_review.py`: the reason when the ancestor check fails, which failed before the code with the old reason; and an
  item whose start is unknown from commit dates out of order, listed apart from the touched items, which passed before any change, as
  it guards code that exists.
- Spec: `todo-triage.md`, the count's unknown cases and "Placing a hash".
- Verification, as run in this tree after the owner's last release and `wb upgrade`: the same todo tests, Ran 330 tests, OK;
  `wb verify packages/workbench`: 14 modules listed; `wb check`: no problems; `wb run code-work check`: 157 plans, no problems. This run
  of the todo tests on the code A left also confirms A's verification, as the plan says; nothing else was rerun.
- Not run: the suite on Linux.

The plan as a whole: B's run of the todo tests, on the code A left, confirms A's recorded verification, as the plan's verification says;
nothing else was rerun and no wider run was named. Completed in `c67edf0` (A) and `a2cef5a` (B).
