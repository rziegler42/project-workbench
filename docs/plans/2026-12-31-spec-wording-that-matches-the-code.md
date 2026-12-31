# Spec wording that matches the code

Status: Completed
Created: 2026-12-31
Candidate: none (corrections of spec and test text that no longer match what is built)
Specs: code-work, command-permissions, clone-enrollment, module-boundary, trust-and-approval, review-profiles, safe-git, harness-rerender, harness-modules

## Goal

Specs and one test docstring say what the code and the accepted decisions say now, in the places where a review or a triage found
that they do not. No behaviour changes, and nothing under `packages/` changes.

## Scope

All in one increment, files outside `packages/`:

- `docs/specs/code-work.md`:
  - the paragraph on the checkpoints `delegate` takes effect for (near lines 300 to 306): a plan-only increment is committed at
    `delegated` like the plan close, with no engine round and no increment check (step 5 of "The increment loop" already says so);
  - the Built entry for increment F of `2026-12-08-continue-increments-without-the-owner` (near line 676): the line bound of
    `run-increment` is the one `test_codework_skills.py` holds now, not 80.
- `docs/specs/trust-and-approval.md`, the paragraph on what `delegate` needs for `increment-verdict` (near line 194): a plan-only
  increment needs only the `reviewer` agent's review of what the agent wrote into the plan, as decided on 2026-12-27.
- `docs/specs/command-permissions.md`:
  - the Limits bullet near line 1298: say what the gate does with the compound example for a single-word key, as the gate code
    reads it;
  - the list of `wb doctor` areas near lines 514 to 524: add the module-entries and status-line areas that `workbench/doctor.py`
    reports.
- `docs/specs/clone-enrollment.md`, the scope sentence near line 16: the first run is step 2 of `INSTALL.md`, after the clone.
- `docs/specs/module-boundary.md`:
  - the kit list entries for `identity` (near line 78) and `confirmcode` (near line 98): the `groundwork` helper uses both;
  - the emptied-packages criterion near line 474: qualified by decision
    `2026-12-27-the-boundary-scan-covers-the-installer-with-exact-exceptions`, as the criterion near line 507 is.
- `docs/specs/review-profiles.md`, the note near line 173: the installer may name a module only by a pair the boundary test
  lists, not "allows no exemption".
- `tests/test_gate_corpus.py`, the docstring near line 200: drop the claim that the boundary test scans this file.
- `docs/specs/safe-git.md`, the overview near line 17: the reads `advise` makes, as the "Advise" section and the helper give them,
  not one `git status`.
- `docs/specs/harness-rerender.md`: one sentence saying what the note "the harness module differs from the one recorded at
  attach" means (`workbench/rerender.py`, `harness_differs`) and that the re-render still goes ahead.
- `docs/specs/harness-modules.md`, the acceptance criterion near line 979: it is about a module's hook, and the gate hooks the
  installer renders itself are outside it.

## Non-goals

- Any change to behaviour, a limit, an error message or a command.
- Any file under `packages/`; the package text found stale (the `none` bullet of `run-increment`, a comment in the `todo` helper)
  waits for a release of its own.
- Rewording beyond the sentence each change names.
- A change of direction in any spec: each edit states what is built or decided.

## Assumptions and constraints

- Each statement is written from the code, the test or the decision it describes, read at the time of the edit, not from the note
  that found it. If the code says something other than this Scope expects, write what the code says; if that is unclear, stop and ask.
- `tests/test_gate_corpus.py` is a test file: the edit is one whole docstring, and the file's tests are run.

## Completion criteria

1. Each statement in Scope is in its file, and no other text changed.
2. The tests named in the increment pass, and the document checks find no problem.

## Increments

### Increment A — Specs and a test docstring outside the packages

**Outcome:** the statements of Scope are in their files.
**Dependencies:** none.
**Affected areas:** `docs/specs/code-work.md`, `docs/specs/trust-and-approval.md`, `docs/specs/command-permissions.md`,
`docs/specs/clone-enrollment.md`, `docs/specs/module-boundary.md`, `docs/specs/review-profiles.md`, `docs/specs/safe-git.md`,
`docs/specs/harness-rerender.md`, `docs/specs/harness-modules.md`, `tests/test_gate_corpus.py`.
**Steps:**
1. For each statement, read the code, test or decision it describes and write the statement from it.
2. For the Limits bullet, read how `workbench/command_gate.py` treats a compound command that holds a single-word key's word, and
   check the reading against the gate's existing tests; write what the gate does.
3. Make each edit with the edit tools.
**Verification:** `python3 -B -m unittest tests.test_gate_corpus tests.test_boundary`; `git diff --check`; `wb check`;
`wb run code-work check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-31-spec-wording-that-matches-the-code#A`.

## Verification for the plan as a whole

The increment's recorded verification is the plan's. No wider run is named: the changes are spec text and one docstring, and no
code reads them.

## Risks and sensitive actions

None identified. Nothing is released, installed or pushed.

## Review record

Increment A, at `increment-verdict: delegated`:

- Review engine (`gpt-6.1-terra`, key `increment-efe27395e17a5936`), 3 rounds of the bound 3. Round 1: one finding, applied: the
  Limits bullet read every single-word key as a launcher and its word, while `approve-plan` is read as the word alone. Round 2: one
  finding, applied: the passing case ignored the gap rule, which a pattern character brings in; the bullet now says a literal
  command. Round 3, on the final files: no findings, converged.
- Reviewer agent (`reviewer`, read only), 3 exchanges of 6. Round 1, no blocking findings; applied: the launcher and the word count
  in either order, and a launcher's letters count inside a longer word; the new docstring reason was untrue, now removed. Not
  applied: the safe-git Non-goals bullet and the `replace_file` kit entry are stale beside the edits but outside this Scope, and are
  on the owner's list; the re-render note is three sentences, not one, kept as its content matches the code. Rounds 2 and 3: no
  blocking findings.
- Left for the owner: nothing.

## Deferred work

None.

## Result

### Increment A (done)

- The statements of Scope are in their files, each written from the code, test or decision it describes. Two read otherwise than
  the notes that found them: the `run-increment` bound is 85 (`test_codework_skills.py`), not 84; and the Limits example passes, as
  the gate's tests show, but only as a literal command with no launcher's letters in it.
- Verification as run on macOS at `6775b02` plus the change: `python3 -B -m unittest tests.test_gate_corpus tests.test_boundary`:
  `Ran 41 tests`, `OK`, before and after the review fixes (the last fix changed spec text only); `git diff --check`: clean; `wb check`:
  no problems; `wb run code-work check`: no problems (158 plans).
- Not run: Linux; the change is text and one docstring.

### The plan as a whole

The increment's recorded verification is the plan's; nothing was rerun. Completed in `69fc247`.
