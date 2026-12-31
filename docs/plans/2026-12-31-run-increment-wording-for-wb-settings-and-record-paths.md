# run-increment wording for wb settings and for record-paths at none

Status: Completed
Created: 2026-12-31
Candidate: none (two wording gaps in one skill, found by earlier reviews)
Specs: code-work

## Goal

The `run-increment` skill says what the other skills now say about reading `wb settings`, and says how to read a refusal of
`record-paths` at `none`:

- step 7 says to read the line `level increment-verdict:` from the whole output of `wb settings`, run alone, as one command;
- step 8 says to run `wb settings` alone, as one command, and to read the cap lines from its whole output;
- the `none` bullet of step 10 says that a refusal of `record-paths` with "there is no review of" means there are no record files
  to commit, and that any other refusal stops the run.

## Scope

- **Increment A, the package, in one release:**
  - `packages/workbench/code-work/harness/neutral/skills/run-increment/SKILL.md`, steps 7, 8 and the `none` bullet of step 10, as
    the Goal says. The clause "Run `wb settings` and read the line `level increment-verdict:`" that a test pins is kept.
  - `packages/workbench/code-work/tests/test_codework_module.py`: a test that the skill says the three things of the Goal.
  - The installed copies and the manifest the owner's upgrade writes, and the shipped approval files the release writes.

## Non-goals

- Any other change to `run-increment` or to another skill.
- A change to `docs/specs/code-work.md`: it says that at `none` no engine round and no check run, and nothing of `record-paths`.
- Rendering the skill into `.claude/`: that is `wb rerender`, which the owner runs.

## Assumptions and constraints

- A write under `packages/` locks the tools until the owner releases the approvals: the increment is prepared in a scratch copy
  and applied in one pass; the owner runs the release, and the upgrade runs from its preview at `ask`.
- At `none` no engine round runs, so for an increment the engine never reviewed, `record-paths` refuses with "there is no review
  of" instead of printing an empty list.

## Completion criteria

1. The skill's steps 7, 8 and 10 say what the Goal lists, and the new test checks it.
2. The tests named in the increment pass.

## Increments

### Increment A — The wb settings wording in steps 7 and 8, and the record-paths refusal at none

**Outcome:** the three passages say what the Goal lists, in the package and in this project's installed copy.
**Dependencies:** none.
**Affected areas:** `packages/workbench/code-work/harness/neutral/skills/run-increment/SKILL.md`,
`packages/workbench/code-work/tests/test_codework_module.py`, `.workbench/`, `workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, write the test and see it fail.
2. Change the three passages, and see the test and the existing skill tests pass.
3. Apply the package files in one pass; the owner releases the approvals from the preview; run the upgrade from its preview at
   `ask`.
**Verification:** `python3 -B -m unittest discover -s packages/workbench/code-work/tests -t packages/workbench/code-work/tests -p 'test_codework_*.py'`;
`python3 -B -m unittest tests.test_permissions_drift`; `wb verify packages/workbench`; `wb check`; `wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-run-increment-wording-for-wb-settings-and-record-paths#A`.

## Verification for the plan as a whole

The increment's recorded verification is the plan's. `tests.test_permissions_drift` is named because it matches the skill's text
from `level increment-verdict:` to "report and wait" within a bound, and step 7 grows.

## Risks and sensitive actions

- The package edit locks the tools until the owner releases the approvals; the owner runs that command.

## Review record

Increment A, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-4ac8c91fa657fa79`), 1 round of the bound 3: no findings, converged.
- Reviewer agent (`reviewer`, read only), 1 exchange of 6: no blocking findings. It found the refusal that `record-paths` itself
  raises (the same text as the one the skill quotes), and that its one other refusal does not hold that text and so stops the run;
  that only the three passages changed in meaning; and that the installed copy matches the package copy line by line. A wrong
  match would need a plan path that holds the quoted phrase, which it noted as a question, not a shown risk.
- Left for the owner: `wb rerender`, so the rendered skill in `.claude/` carries the new wording; and removing the approval
  records this release replaced, in a commit of its own.

## Deferred work

None.

## Result

### Increment A

- Done: in `run-increment`, step 7 reads the line `level increment-verdict:` from the whole output of `wb settings`, run alone as
  one command; step 8 says to run it alone and read the cap lines from its whole output; the `none` bullet of step 10 says that a
  refusal of `record-paths` with "there is no review of" means there are no record files, and that any other refusal stops the
  run. The pinned clause of step 7 is kept. A test in `test_codework_module.py` checks the three passages. The skill stays at the
  85-line cap the skill tests check: a first edit took it to 86, and the `none` bullet was rewrapped into two longer lines. The
  owner released the approvals; the upgrade, run from its preview at `ask` after an acknowledgement of increment C's review
  records of the previous plan, replaced the installed skill and the manifest.
- Verification as run: in a scratch copy, the new test failed first and then passed. On the real tree after the upgrade, the
  code-work suite: 414 tests, OK (2 skipped). `python3 -B -m unittest tests.test_permissions_drift`: OK. `wb verify packages/workbench`:
  14 modules. `wb check`: no problems. `wb run code-work check`: 162 plans, no problems.
- Not run: `wb rerender`, which the owner runs.

### The plan as a whole

The increment's recorded verification is the plan's, and nothing changed after it. Nothing in the plan is left undone.
