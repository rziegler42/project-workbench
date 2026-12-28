# The boundary scan covers the installer, with exact exceptions, and no longer the tests

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2026-12-27
Date: 2026-12-27

## Context

`tests/test_boundary.py` scans the installer (`workbench/`) and its tests (`tests/`) for the words of the first-party modules: their
names, helpers, commands, harness names and harness paths, read from the `module.json` files under `packages/`. A hit fails the
test. `tests/test_run.py` has a narrower scan of the same kind: no installer source names a module command. The rule comes from the
harness-path records of 2026-10-21: the installer stays generic, and its tests use made-up modules while each real module is tested
in its own folder. Item 1 of decision `2026-11-03-conformance-tests-name-modules-and-module-pins-follow-the-levels` set the
exemptions: two conformance tests by exact path, no file under `workbench/`, and every other test reworded to made-up names.

The rule no longer holds at HEAD, and three tests fail on a clean checkout. A run on 2026-12-27 at commit `40d4ba2` found 217 hits:

- **9 in four installer files, put there by accepted decisions:**
  - `harnessplan.py` and `doctor.py` hold the rendered command's prefix `env -u CLAUDE_ENV_FILE`, which item 4 of decision
    `2026-12-22-modules-declare-advisory-hooks-and-a-status-line` requires;
  - `reviewrecords.py` holds the review engine's record folder, `.workbench/workbench/review-engine`, which decision
    `2026-11-16-acknowledge-counts-added-review-engine-records` requires the installer to recognise;
  - `agent_gate.py` names the Claude layout once, in a docstring.
- **208 in about 20 test files**, mostly tests of features that work on the real first-party modules: the command gate (56),
  doctor (31), the harness plan (24), review records (20) and others.

Rewording the 208 test hits to made-up names, and moving the installer's two names into module declarations, would restore the
rule. It is a refactor across the installer and about 20 test files, for tests that in most cases mean to exercise the real modules.

## Decision

This record supersedes item 1 of `2026-11-03-conformance-tests-name-modules-and-module-pins-follow-the-levels`. Its items 2 and 3
stand.

1. **The scan covers the installer only.** `tests/test_boundary.py` scans `workbench/`, less `workbench/shipped_approvals` as now. It
   no longer scans `tests/`, so the two conformance exemptions by path have nothing left to exempt, and they are removed.
2. **An installer file names a module word only through an exact exception.** The exceptions are a list in `tests/test_boundary.py`
   of (path, word) pairs, each with the accepted decision that needs it. A hit that no pair covers fails the test. The first list:
   - `workbench/harnessplan.py`, `claude`: the `CLAUDE_ENV_FILE` prefix (`2026-12-22-modules-declare-advisory-hooks-and-a-status-line`,
     item 4);
   - `workbench/doctor.py`, `claude`: the same prefix, which doctor reads back (same decision);
   - `workbench/reviewrecords.py`, `review-engine`: the engine's record folder
     (`2026-11-16-acknowledge-counts-added-review-engine-records`).
3. **Every exception must still be needed.** A pair that matches nothing fails the test, as the two path exemptions did, so a
   pair cannot outlive its reason.
4. **The command scan of `tests/test_run.py` takes the same rule.** Its exception is `workbench/reviewrecords.py` for the
   `review-engine` command name, for the same decision.
5. **The `agent_gate.py` docstring is reworded,** not excepted: it names no harness where it needs none.
6. **A new pair is the owner's decision,** as a new exemption was. The author proposes it with the decision that needs it; it is not
   an edit made to get a test to pass.
7. **Tests may name first-party modules.** Writing an installer test with a made-up module, where the test does not need the real
   package, stays the advice of `docs/specs/module-boundary.md`. Nothing enforces it.

## Alternatives considered

- **Restore the rule.** Reword the 208 test hits to made-up names, and move `CLAUDE_ENV_FILE` into the harness module's layout and
  the record folder into the review engine's declaration. Rejected for now: it is a refactor of the installer and about 20 test files,
  most of which test the real modules on purpose. Moving the two installer names into declarations stays open as later work.
- **Keep tests in the scan, with an exception for each file.** Rejected: about 20 entries today, and every feature that tests a real
  module adds one. The list would record which tests name modules, not keep them from doing it.
- **Exempt the four installer files whole.** Rejected: an exemption by path would let any later name in those files through. A
  (path, word) pair lets through only the word the decision needs.

## Consequences

- Good: the boundary test passes on a clean checkout again and guards the installer, where the rule matters most.
- Good: each installer name the rule allows is listed with the decision that put it there.
- Bad: nothing stops a test of the installer from depending on a real module. A test that should use a made-up module can name a
  real one, and nothing catches it.
- Bad: a (path, word) pair allows that word anywhere in that file, not only on the line the decision needs.
- Bad: `module-boundary.md` says the installer's own tests pass with `packages/` emptied. The scan no longer helps to keep that true:
  a test that reads a real module may fail or skip without the package, and only a run with `packages/` emptied shows it.
- Neutral: `docs/specs/module-boundary.md` and `docs/specs/repository-boundary.md` change to say what the scan covers.

## Evidence

Made on 2026-12-27 at commit `40d4ba2`. What was run:

- `python3 -B -m unittest tests.test_boundary tests.test_run`, with the system Python 3: 3 failures. The two boundary tests report
  217 hits and two exemptions that are no longer needed, and the command scan reports `reviewrecords.py`.
- A count of the hits by file and by word, read from the test's own `scan` with the words of `tests/support_words.py`.
- Reads of `workbench/harnessplan.py` (`LAUNCH`), `workbench/doctor.py` (`_WB_FORMS`), `workbench/reviewrecords.py` (`FOLDER`) and
  `workbench/agent_gate.py` (the module docstring).

Conclusion: the installer names two module words on purpose, by accepted decisions, and the tests name modules on purpose in most of
the 208 places. The rule as item 1 of the 2026-11-03 record states it cannot pass without a large refactor.
