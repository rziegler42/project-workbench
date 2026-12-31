# Wording that matches the code

Status: Completed
Created: 2026-12-31
Candidate: none (corrections of comments, docstrings, documents and skill text that no longer match what is built)
Specs: trust-and-approval, action-review, security-review, command-permissions

## Goal

Comments, docstrings, documents, specs and shipped skill and policy text say what the code does now, in the places where a review
or a session found that they do not. No behaviour changes.

## Scope

- **Increment A, files outside `packages/`:**
  - `tests/test_ack_recover_levels.py`, the comment near line 77 that says every run rewrites the launcher.
  - `workbench/cli.py`, the `_open_store` docstring near line 333 that says every command first makes sure the store exists.
  - `workbench/doctor.py`, the `entry_findings` docstring: a record without `module_hooks` gives only the notes on held entries that
    are gone, no longer chosen or no longer declared.
  - `INSTALL.md`, the `wb` launcher row of the table near line 78: any command that checks the launcher writes a missing, damaged or
    dead one, not only the first run.
  - `docs/development.md`, the status-line paragraph near lines 275 to 285: a clean or process filter in the global git config
    (such as git-lfs) makes the line read "tree not checked".
  - `docs/specs/trust-and-approval.md`, the earlier-form sentence of the `wb` entry: an ordinary command brings an earlier-form
    launcher under another spelling of the same live directory to the current text and keeps its spelling.
  - `docs/specs/action-review.md`, "The data files": the store tries a create again up to 20 times, 5 ms apart, when macOS answers
    "no such file" to a concurrent create of one new file (`shadow_store.py`, `CREATE_TRIES`, `CREATE_PAUSE`).
  - `docs/specs/security-review.md`, "Limits": a path part missing at check time can become a link before the harness writes; only
    a process of the same user with access to the 0700 scratch can do it.
  - `docs/specs/command-permissions.md`, the passage on the reason a refusal prints (near line 351): for a single-word key or
    `approve-plan`, a refused command with `wb run` in command position gets the advice that a literal call passes
    (`command_gate.py`, `_holds_run_call`, `_RUN_PASSES`).
- **Increment B, files under `packages/`, in one release:**
  - `review-engine/helper/review-engine`, the `read_target` docstring: a name is letters, digits and `._/+@-` only, and a
    credential name is refused, not "printable ASCII".
  - `code-work/harness/neutral/skills/draft-plan/SKILL.md`, step 8: the fence that quotes the hashed region is longer than any
    fence inside the plan.
  - `code-work/harness/neutral/skills/evaluate-findings/SKILL.md`, step 6: the review record is written with the edit tools, never by
    appending through a command or a script.
  - `groundwork/files/blocks/policy.md` and `mempalace/files/blocks/policy.md`: a todo title and a note title are at most 120
    characters.
  - A guidance test for each changed skill or block sentence where the package's tests already hold that text.
  - The rendered copies the owner's upgrade writes (`AGENTS.md`, `.workbench/`, the manifest) and the shipped approval files the release
    writes.

## Non-goals

- Any change to behaviour, a limit, an error message or a command.
- Raising the line bound of a policy block.
- Rewording beyond the sentence each change names.

## Assumptions and constraints

- A write under `packages/` locks the tools until the owner releases the approvals; increment B is prepared in a scratch copy and
  applied in one pass, and the owner runs the release, then the upgrade (at `ask`) is run from its preview.
- The groundwork block is at its 39-line bound and the mempalace block at its 24-line bound. The title limit goes into the existing
  lines, rewrapped within the widest line each block already has. If it cannot fit, stop and ask; do not raise a bound.
- `workbench/*.py` is imported by the hooks: each docstring edit is one edit of a whole string, so the module stays importable.
- The rendered skills under `.claude/skills/` change only through the owner's `wb rerender` (at `block`), if the upgrade says it is due.

## Completion criteria

1. Each statement in Scope is in its file, and no other text changed.
2. The tests named in each increment pass, and the new guidance tests failed before their text was written.
3. This project's rendered `AGENTS.md` carries the two policy-block changes after the owner's upgrade.

## Increments

### Increment A — Comments, docstrings, documents and specs outside the packages

**Outcome:** the nine statements of Scope's increment A are in their files.
**Dependencies:** none.
**Affected areas:** `tests/test_ack_recover_levels.py`, `workbench/cli.py`, `workbench/doctor.py`, `INSTALL.md`, `docs/development.md`,
`docs/specs/trust-and-approval.md`, `docs/specs/action-review.md`, `docs/specs/security-review.md`, `docs/specs/command-permissions.md`.
**Steps:**
1. Read the code each statement describes and write the statement from it, not from the note that found it.
2. Make each edit with the edit tools, one whole comment or docstring at a time.
**Verification:** `python3 -B -m unittest tests.test_doctor tests.test_ack_recover_levels`; `wb check`; `git diff --check`;
`wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-wording-that-matches-the-code#A`.

### Increment B — Skill and policy text and a docstring in the packages

**Outcome:** the four statements of Scope's increment B are in the package, released, and rendered in this project.
**Dependencies:** A.
**Affected areas:** `packages/workbench/review-engine/helper/review-engine`, `packages/workbench/code-work/harness/neutral/skills/draft-plan/SKILL.md`,
`packages/workbench/code-work/harness/neutral/skills/evaluate-findings/SKILL.md`, `packages/workbench/groundwork/files/blocks/policy.md`,
`packages/workbench/mempalace/files/blocks/policy.md`, the guidance tests of those modules, `AGENTS.md`, `.workbench/` and
`workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, add a guidance test for each changed sentence the module's tests hold, and see it fail.
2. Write the text in the scratch copy, and see the module tests pass there, the block bounds included.
3. Apply the package files in one pass; the owner releases the approvals from the preview; run the upgrade from its preview at `ask`.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_*.py'`;
`python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_groundwork_module.py'`;
`python3 -B -m unittest discover -s packages/workbench/mempalace/tests -t packages/workbench/mempalace/tests -p 'test_mempalace_*guidance.py'`;
`python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests -p 'test_codework_skills.py'`;
`python3 -B -m unittest discover -s packages/workbench/review-engine/tests -t packages/workbench/review-engine/tests -p 'test_review_increment.py'`;
`wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-wording-that-matches-the-code#B`.

## Verification for the plan as a whole

Each increment's recorded verification stands: B changes no file A changed. Nothing is rerun. No wider run is named: the changes are
text, docstrings and string tests, and no code reads them.

## Risks and sensitive actions

- The package edit locks the tools until the owner releases the approvals; the owner runs that command.
- A docstring edit in `workbench/*.py` that left the module unimportable would stop every hook; each is one edit of a whole string.

## Review record

### Increment A

- Review engine (`gpt-6.1-terra`), 2 rounds of the bound 3. Round 1: three findings, all applied: the status-line sentence said
  "every time" where the tree is checked only above 60%; the scratch-race limit named the agent's `python3` as the only process
  that can make the swap; the create retry counted retries where the code counts 20 attempts in all. Round 2, on the final files:
  no findings, converged.
- Reviewer agent (`reviewer`, read only), 2 exchanges of 6. Round 1: one blocking finding, applied: the `_open_store` docstring said
  the store is made "before any check", while arguments, terminal tests and `_refuse_without_store` come first. Applied, not
  blocking: the scratch-race limit is rated Low in its source; the `-c "` form and the store's `bin/wb` in the refusal passage; the
  earlier-form case in the `INSTALL.md` row. The status-line point was the engine's first finding. Round 2: no blocking findings;
  two small points (the docstring's examples are not exhaustive; two spec lines are longer than their neighbours) left as they are.
- Left for the owner: nothing.

### Increment B

- Review engine (`gpt-6.1-terra`), 2 rounds of the bound 3. Round 1: one finding, rejected: the groundwork title limit is missing;
  the owner chose on 2026-12-31 to leave it out, as the Result records. Round 2, on unchanged files: no findings, converged.
- Reviewer agent (`reviewer`, read only), 1 exchange of 6: no blocking findings; the three new sentences match the code. Noted: the
  groundwork deviation (recorded in the Result); the rendered skills are behind until the owner's rerender (recorded); rejected: the
  uneven wrap of two edited lines, which changes no meaning and would need another release.
- Left for the owner: `wb rerender`, and removing the 4 stale approval records.

## Deferred work

None.

## Result

### Increment A (done)

- The nine statements are in their files, each written from the code it describes: `tests/test_ack_recover_levels.py`,
  `workbench/cli.py`, `workbench/doctor.py`, `INSTALL.md`, `docs/development.md`, and the specs `trust-and-approval`, `action-review`,
  `security-review` and `command-permissions`. Each docstring was one edit of a whole string.
- Verification as run on macOS at `35893a9` plus the change, after the review fixes: `python3 -B -m unittest tests.test_doctor
  tests.test_ack_recover_levels`: `Ran 161 tests`, `OK`; `git diff --check`: clean; `wb check`: no problems; `wb run code-work check`:
  no problems (156 plans).
- Not run: Linux; the change is text only.
- Committed as `6847e72`.

### Increment B

- Not done: the 120-character title limit in the groundwork policy block. The block is at its 39-line bound, and the sentence did
  not fit even with the whole todo bullet rewrapped within the block's widest line (40 lines: the `wb run todo add` form cannot be
  broken). As the plan's assumptions say, I stopped and asked; on 2026-12-31 the owner chose to leave it out of this plan, so it
  stays deferred, with the bound unchanged. The todo command's refusal already names the field and the bound.
- Done, built in a scratch copy and copied in: the `read_target` docstring; the quoting fence in `draft-plan` step 8; the edit-tools
  sentence in `evaluate-findings` step 6; "a title is at most 120 characters" in the mempalace block (still 24 lines). The two new
  code-work skill tests and the new mempalace test failed before the text was written.
- The owner released the approvals (digest `5fadae26311b428abcb15461463051a4`, 15 approvals, 4 stale records reported). The upgrade
  stopped on the ten review-engine records of this plan's A and the earlier plan; they were acknowledged at `ask` (digest
  `d5001ca6d7fbcc73e2cc6f0c20558f3e`), and the upgrade then ran at `ask` (digest `f12130a34f204f346170db0b1d205ff0`): the four installed
  files, the mempalace block of `AGENTS.md`, the manifest and the review-engine pin.
- The upgrade said the rendered skills may be behind; `wb preview rerender` shows `draft-plan` and `evaluate-findings` stale. Their
  untracked copies under `.claude/skills/` change when the owner runs `wb rerender` (level `block`).
- Verification as run on macOS at `6847e72` plus the change: groundwork `test_todo_*.py` with `-W error`: the first run reported one
  failure, its name not captured; two reruns `Ran 310 tests`, `OK` (no groundwork file changed); groundwork `test_groundwork_module.py`,
  mempalace `test_mempalace_*guidance.py`, code-work `test_codework_skills.py`, review-engine `test_review_increment.py`: `OK`;
  `wb verify packages/workbench`: the 14 modules; `wb check`: no problems; `wb run code-work check`: no problems (156 plans).
- Committed as `9c3c90b`.

### The plan as a whole

Each increment's recorded verification stands: B changed no file A changed, so nothing was rerun. Completion criteria: 2 and 3 hold
(the tests, and the mempalace sentence in `AGENTS.md`); 1 holds for every statement but the groundwork title limit, which the owner
chose to leave out (Increment B above).
