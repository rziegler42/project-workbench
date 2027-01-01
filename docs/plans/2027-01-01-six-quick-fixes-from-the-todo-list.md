# Six quick fixes from the todo list

Status: Completed
Created: 2027-01-01
Candidate: none (small defects and cleanups that earlier reviews found and the triage of 2026-12-31 confirmed)
Specs: command-permissions, ask-claude

## Goal

Six small items found by earlier reviews are fixed, each with a test where a test can show it:

- the `gate` and `gate-command` argument checks use the shared name pattern instead of their own copies;
- a refusal of `--digest` says whether the command saw a terminal, so the two refusals no longer read as a loop;
- the confirmation-code test support catches the old prompt in any case, and the helper test loader knows the `confirmcode` kit
  module;
- a test pins that a module outside the first-party package cannot declare a hook or a status line, which is why `wb doctor` may
  read every installed module as first-party, and doctor says so where it reads them;
- the ask-claude "no such model" pattern no longer matches `not access` inside `cannot access`, and its 200-character gap is
  pinned at the edge in both orders;
- the comment on the placed anchors of a todo group says that an anchor git could not place is left out too.

## Scope

- **Increment A, the installer (outside `packages/`):**
  - `workbench/cli.py`, `_gate` and `_gate_command`: check the harness name with `NAME_PATTERN.match`, which `cli.py` already
    imports, in place of the two literal patterns.
  - `workbench/levelrun.py`, `digest_refusal`: each refusal first says what the command saw, either "a terminal was seen" or
    "no terminal was seen", then the form that works there. With no terminal at `ask`, the refusal also names the terminal route.
  - `tests/test_levelrun.py`, `DigestRefusal`: each refusal names what it saw.
  - `docs/specs/command-permissions.md`, the table of the installer commands at `ask`: one sentence saying that the refusals
    name what the command saw.
- **Increment B, the test support and the doctor:**
  - `tests/support_confirm.py`, `check_shown`: the old-prompt check ignores case.
  - `tests/support_helpers.py`, `load`: `confirmcode` joins the kit modules it registers.
  - `tests/test_declarations.py`: a module outside the first-party package that declares `hooks` is refused. So is one that
    declares `status_line`.
  - `workbench/doctor.py`, `entry_findings`: its docstring says why the modules are read as first-party. Verify refuses such a
    declaration from any other package, and the declaration hash is compared before it is read.
- **Increment C, the packages, in one release:**
  - `packages/workbench/ask-claude/helper/ask-claude`, `_NO_MODEL`: a word boundary before `not exist` and `not access`.
  - `packages/workbench/ask-claude/tests/test_askclaude_errors.py`: gaps of exactly 200 and 201 characters in both orders, and
    `cannot access` is not taken for the model row.
  - `docs/specs/ask-claude.md`, the paragraph before the error table: the sentence saying that "not access" matches inside
    "cannot access" is replaced by one saying that each phrase of the model row starts at a word boundary. Added on the owner's
    word on 2027-01-01, because the spec stated the defect as current behaviour.
  - `packages/workbench/groundwork/helper/todo`, the comment on the placed set in the group's init: an anchor off HEAD or not
    placed by git is not used.
  - The installed copies and the manifest that the upgrade writes, and the approval files that the release writes.

## Non-goals

- **The item on the command gate and the decision helper test.**
  - The gate refuses every call that names that file's path, a commit included, because the path spells a governed command.
  - Renaming the file needs a commit that names the old path, which the gate refuses the same way. So the fix needs the owner
    in a terminal, or a gate that reads a path as data. Neither is quick.
  - It stays on the list.
- Any other change to the gate, to the refusals' levels or routes, to doctor's findings or to the bridges' error table.

## Assumptions and constraints

- **The installer stays importable.** The hooks import `workbench/*.py`, so each change to `cli.py`, `levelrun.py` and
  `doctor.py` is one edit per function, and each edit leaves the module importable.
- **Increment C is applied in one pass.** A write under `packages/` locks the tools until the owner releases the approvals. So
  C is prepared in a scratch copy and applied at once. The owner runs the release, and the upgrade runs from its preview at
  `ask`. The rendered skills do not change, so no rerender is needed.
- **Commit subjects avoid command words.** The gate reads a commit subject for the words of a governed command, so no subject
  names the installer command that upgrades a project.
- **The doctor item needs no new check.** The reviewer of plan `2026-12-22-module-hook-rendering` found it looked
  unreachable. The test in B is what shows that; if it does not hold, the run stops and reports.

## Completion criteria

1. `gate` and `gate-command` refuse a harness name outside `NAME_PATTERN` as before, and `cli.py` holds no copy of the pattern.
2. Each `--digest` refusal names what the command saw, and the one at `ask` with no terminal also names the terminal route.
3. `check_shown` fails on the old prompt in either case, and `load` registers `confirmcode`.
4. A module outside the first-party package that declares a hook or a status line is refused when it is parsed.
5. `cannot access` does not match the model row; gaps of 200 match and gaps of 201 do not, in both orders.
6. The tests named in each increment pass.

## Increments

### Increment A — The gate name pattern and the digest refusals

**Outcome:** the gate's argument checks use the shared pattern, and the digest refusals say what the command saw.
**Dependencies:** none.
**Affected areas:** `workbench/cli.py`, `workbench/levelrun.py`, `tests/test_levelrun.py`, `docs/specs/command-permissions.md`.
**Steps:**
1. Add to `DigestRefusal` the assertions that each refusal names what it saw, and see them fail.
2. Change the refusal texts in `digest_refusal` and see the tests pass.
3. Replace the two literal patterns in `_gate` and `_gate_command` with `NAME_PATTERN.match`, one edit per function.
4. Add the spec sentence.
**Verification:**
- `python3 -B -m unittest tests.test_levelrun`;
- `python3 -B -m unittest discover -s tests -t tests -p 'test_command_gate.py'`;
- `python3 -B -m unittest discover -s tests -t tests -p 'test_gate_hook.py'`;
- `wb check`;
- `wb run code-work check`.

**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-six-quick-fixes-from-the-todo-list#A`.

### Increment B — The confirmation-code test support and the first-party read of doctor

**Outcome:** the test support catches the old prompt in either case and loads `confirmcode`; a test pins the first-party rule
that doctor relies on.
**Dependencies:** none.
**Affected areas:** `tests/support_confirm.py`, `tests/support_helpers.py`, `tests/test_declarations.py`, `workbench/doctor.py`.
**Steps:**
1. Make the old-prompt check in `check_shown` ignore case, and add `confirmcode` to the modules `load` registers.
2. Add the two declaration tests. They pass at once if the rule holds; a failure stops the run.
3. Add the docstring sentence in `entry_findings`, one edit.
**Verification:**
- `python3 -B -m unittest tests.test_declarations tests.test_confirm tests.test_wbkit_confirmcode`;
- `python3 -B -m unittest discover -s tests -t tests -p 'test_doctor.py'`;
- `wb check`;
- `wb run code-work check`.

**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-six-quick-fixes-from-the-todo-list#B`.

### Increment C — The ask-claude model pattern and the todo comment

**Outcome:** the two package changes are in the package, released and installed in this project.
**Dependencies:** none.
**Affected areas:** `packages/workbench/ask-claude/helper/ask-claude`, `packages/workbench/ask-claude/tests/test_askclaude_errors.py`,
`packages/workbench/groundwork/helper/todo`, `docs/specs/ask-claude.md`, `.workbench/`, `workbench/shipped_approvals/packages/`.
**Steps:**
1. In a scratch copy, add the `cannot access` test and the 200 and 201 gap tests in both orders, and see the `cannot access`
   test fail.
2. Add the word boundary and see the tests pass.
3. Change the todo comment, and the sentence in the ask-claude spec.
4. Apply the package files in one pass. The owner releases the approvals from the preview, and the upgrade runs from its
   preview at `ask`.
**Verification:**
- `python3 -B -m unittest discover -s packages/workbench/ask-claude/tests -t packages/workbench/ask-claude/tests -p 'test_askclaude_errors.py'`;
- `python3 -B -W error -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p 'test_todo_review.py'`;
- `wb verify packages/workbench`;
- `wb check`;
- `wb run code-work check`.

**Evidence:** the one local commit, with the trailer `Plan: 2027-01-01-six-quick-fixes-from-the-todo-list#C`.

## Verification for the plan as a whole

Each increment's recorded verification stands, because no increment changes a file another one changed. So nothing is rerun,
and no wider run is named:

- A changes one text function and two argument checks, and only the commands they serve reach them.
- B changes test support, adds tests and changes a docstring.
- C changes one pattern and one comment.

## Risks and sensitive actions

- The edits to `cli.py`, `levelrun.py` and `doctor.py` are in modules the hooks import. A half-made edit would stop every tool,
  so each function is changed in one edit.
- The package edit locks the tools until the owner releases the approvals. The owner runs that command.

## Review record

Increment A, at `increment-verdict: delegated`:

- **Review engine** (`gpt-6.1-terra`, key `increment-866f6756b0766e9f`), 2 rounds of the bound 3.
  - Round 1, two findings, both applied:
    - R1-F1 (major): the terminal route named a confirmation code, which `attach` does not ask for.
    - R1-F2 (minor): the spec sentence claimed every digest refusal, including `attach`'s own terminal text and the stale-digest
      checks.
  - Round 2, on the final files: no findings, converged.
- **Reviewer agent** (`reviewer`, read only), 2 exchanges of 6.
  - Round 1: two blocking findings, the same two, both applied.
  - Round 2: no blocking findings. Two notes, both deferred to the owner's list:
    - the docstring of `digest_refusal` still says the owner types the code at a terminal;
    - `attach`'s own terminal refusal keeps the old text, which the spec now names as an exception.
  - It found `NAME_PATTERN.match` equal to the old `re.fullmatch`, because the pattern ends in `\Z`, and no security exposure.
- Left for the owner: nothing.

Increment B, at `increment-verdict: delegated`:

- **Review engine** (`gpt-6.1-terra`, key `increment-d131cd5ab2855578`), 1 round of the bound 3: no findings, converged.
- **Reviewer agent** (`reviewer`, read only), 1 exchange of 6: no blocking findings.
  - It traced the doctor docstring's claim through every install route, which passes the first-party flag to the package load.
    An installed declaration's hash is compared before it is read as first-party. It found the claim true.
  - It found that the new test fails if the rule is removed, and that neither support change alters another test's result.
  - Its three notes:
    - the Result should say how step 2 was met (done below);
    - the blank lines before `with_command` were there before this change;
    - the same case-sensitive old-prompt check is repeated in three test files. That went to the owner's list.
- Left for the owner: nothing.

Increment C, at `increment-verdict: delegated`:

- **Review engine** (`gpt-6.1-terra`, key `increment-481d7bec25e1e05e`), 2 rounds of the bound 3.
  - Round 1: one minor finding, R1-F1, applied. The spec said each phrase of the model row starts at a word boundary, but only
    the two "not" phrases do.
  - Round 2: no findings, converged.
- **Reviewer agent** (`reviewer`, read only), 2 exchanges of 6: no blocking findings.
  - Round 1:
    - the same spec point, applied;
    - the spec's timing figure of 2026-11-18 was not measured again; it keeps its date, so it claims no new measurement.
    - It found that the probed sample and every other sample classify as before, and that the new tests catch the old defect
      and pin the 200/201 edge in both orders.
    - It found the installed copies and the approval records consistent with the package, and no security exposure.
  - Round 2: no findings on the final sentence.
- Left for the owner: nothing.

## Deferred work

None.

## Result

### Increment A

- **Done in the tree:**
  - `_gate` and `_gate_command` in `workbench/cli.py` check the harness name with `NAME_PATTERN.match`, and `cli.py` holds no
    copy of the pattern.
  - `digest_refusal` in `workbench/levelrun.py` starts each refusal with "a terminal was seen" or "no terminal was seen". At `ask`
    with no terminal, it also says "or run it in a terminal, where it takes no digest".
  - `DigestRefusal` in `tests/test_levelrun.py` has a test for each opening and for the terminal route.
  - The spec paragraph after the table of "The installer commands at `ask`" says this for the shared refusals. It names `attach`'s
    own terminal text, its damaged-settings prefix and each command's stale-digest check as exceptions.
- **Verification, on macOS at `2f992eb` plus the change:**
  - `tests.test_levelrun` failed the new test before the text changed. It ran 33 tests, OK, after the change and again after the
    review fix.
  - `test_command_gate.py` and `test_gate_hook.py`, discovered with `tests` as the top level: OK.
  - `wb check` found no problems, before and after the fix. `wb run code-work check` found no problems (166 plans).
- **Not run:** the tests of the commands that call `digest_refusal`, because no test asserts its text. A search of `tests/` and
  `packages/*/*/tests/` for every old refusal phrase found none. The gate tests were not rerun after the review fix, which
  changed only refusal text and the spec.
- **Deferred to the owner's list:** `attach`'s own terminal refusal text, and the `digest_refusal` docstring.

### Increment B

- **Done in the tree:**
  - `check_shown` in `tests/support_confirm.py` checks the lowered text for the old prompt.
  - `load` in `tests/support_helpers.py` registers `confirmcode` with the other kit modules.
  - The docstring of `entry_findings` in `workbench/doctor.py` says why every installed module may be read as first-party.
- **Step 2, met differently.** The two refusals when a module is parsed already had a test:
  `ModuleHooksTest.test_only_the_first_party_package_may_declare_them`. So one new test in `LoadPackageTest`, with a case for
  `hooks` and one for `status_line`, pins the route verify takes. A package loaded outside the first-party package gets a
  problem for that field, and the module is not loaded. The same module loads with no problem as first-party. The test passed
  at once, which shows the rule holds.
- **Verification, on macOS at `b8838cc` plus the change:**
  - `tests.test_declarations`, `tests.test_confirm` and `tests.test_wbkit_confirmcode`: OK (113 tests in `test_declarations`).
  - `test_doctor.py`, discovered with `tests` as the top level: OK.
  - `wb check` and `wb run code-work check` found no problems.
- **Not run:** the other tests that use the two support modules, 52 files in all. A case-insensitive search of `workbench/` and
  the package helpers for the old prompt found none, so the lowered check cannot fail a current prompt. `confirmcode` is
  registered as the same module the tests already patch.

### Increment C

- **Scope amended.** C's Scope gained the ask-claude spec sentence on the owner's word, after the spec was found to state the
  defect as current behaviour. The plan was approved again at `ask`.
- **Done in the tree:**
  - `_NO_MODEL` in the ask-claude helper has `\b` before each of its two phrase groups.
  - `test_askclaude_errors.py` has two new tests:
    - the gaps of 200 and 201 characters, in both orders and for both phrases;
    - "cannot access" and "cannot exist" are not read as the model row.
  - The todo helper's comment on the placed anchors is on its own line, and names an anchor git could not place.
  - The ask-claude spec's sentence says where the boundary is.
  - The release and the upgrade installed the two helpers and wrote three approval records.
- **Verification as run:**
  - In a scratch copy, the new "cannot" test failed for all three texts before the change. The gap tests already passed, as
    pins of the edge.
  - On the tree, after the owner's release and the upgrade from its preview at `ask`: `test_askclaude_errors.py` OK;
    `test_todo_review.py` under `-W error` OK.
  - `wb verify packages/workbench` lists 14 modules; `wb check` and `wb run code-work check` find no problems.
- **Left out of the commit:** the three approval records the release replaced (`18d29791` for ask-claude, `39091c85` for
  groundwork, `65e74d7d` for the package). They are removed at the close.
