# One confirmation code for the commands the owner confirms by typing

Status: Completed
Created: 2026-12-22
Candidate: none (a correction of how the existing typed confirmation is shown and read, from the owner's finding that it is hard to use)
Specs: trust-and-approval, module-boundary, installer-interface, clone-enrollment, groundwork

## Goal

The owner confirms eleven terminal commands by typing the first 12 characters of a hash: `wb install`, `wb upgrade`,
`wb add`, `wb acknowledge`, `wb recover`, `wb rerender`, `wb enroll`, `wb approve`, `wb pin`, `wb approve-plan` and the
`groundwork` helper's `accept`. Each prompt names a different value ("the digest", "the region hash", "the tree hash", "the
sha256", "the record's SHA-256"), the value is printed earlier as a full 64-character hash that the owner has to count out,
and `wb approve` shows several tree hashes and does not say which one it means. Three commands (`approve`, `pin`,
`approve-plan`) and the `groundwork` helper read the answer with their own code, which does not discard typed-ahead input.

Done means every one of them ends with the same three lines, printed by one function of the kit:

```
Confirmation code: 3f9a 2c71 b0de  (the first 12 characters of the digest above)
To upgrade, type the confirmation code and press Enter; the spaces are optional.
Anything else cancels and writes nothing.
```

The code is the first 12 characters of the same value the command printed before, in three groups of four; the
parenthesis names that value. The answer is read by the same function: typed-ahead input discarded first, at most 200
characters read, surrounding space removed, spaces inside removed and letters compared without case, and anything else
cancels. Only the verb, the name of the value and the "writes nothing" or "records nothing" clause differ between commands.

## Scope

- A new kit module, `workbench/wbkit/confirmcode.py`: the code text of a value, the three lines, and the check of one answer.
- `workbench/confirm.py` built on it, and the ten installer commands above reading their answer through it.
- The `groundwork` helper's terminal `accept` route (`packages/workbench/groundwork/helper/groundwork`) reading its answer
  through it.
- The tests that state the prompt's text or feed an answer, and the documents that tell the owner what to type:
  `docs/specs/trust-and-approval.md`, `docs/specs/module-boundary.md` (the kit's list), `docs/specs/installer-interface.md`,
  `docs/specs/clone-enrollment.md`, `docs/specs/groundwork.md`, `docs/development.md` and `INSTALL.md`.

## Non-goals

- The length of the code, which stays 12 characters, and the value each command binds, which does not change.
- The 32-character `--digest` of the runs at `ask`, which the agent gives and the owner confirms in the harness's prompt.
- Commands that ask for no typed code (`wb attach`, `wb release-approvals`), and the harness's own permission prompts.
- A code made of words, a shorter code, or any other way of confirming.

## Assumptions and constraints

- The typed code is friction, not authentication: what stops an agent is the deny rule a harness renders for each command
  (`workbench/confirm.py`'s docstring; `trust-and-approval.md`, "Residual risk"; decision
  `2026-10-20-preview-then-owner-run-write`). An agent that could run one of these commands at a terminal could already read
  the hash it printed. Printing the code beside the prompt removes the counting, not a protection.
- Decision `2026-10-20-preview-then-owner-run-write` (accepted) says a write command "asks for the first 12 characters of its
  digest". That stays true: the code is those characters, shown grouped, and the answer is compared with them.
- The kit already carries code that the installer and the `groundwork` helper share (`wbkit/digest.py`, `wbkit/identity.py`).
  A new kit module that changes none a helper imports needs no new kit API number (`module-boundary.md`, "The kit").
- The installer is imported by the harness's hooks: a half-edited `workbench/*.py` locks every tool. The new kit module is
  added first, and each installer file is changed in one edit that leaves it importable.
- A write under `packages/` locks the agent's edits until the owner releases the shipped approvals and runs `wb upgrade`.
  The `groundwork` change is prepared in a scratch clone and copied in with one archive call.
- The answer today: `confirm.typed_matches` discards typed-ahead input and reads at most 200 characters; `approve.py`,
  `pins.py` and `planapprovals.py` read at most 200 without discarding; the `groundwork` helper reads an unbounded line
  without discarding. All of them compare the stripped answer with the 12 characters exactly.

## Completion criteria

1. Each of the eleven commands, at a terminal, prints the three lines with the code of the value it binds, the name of that
   value, its verb and its "nothing" clause, and with no other wording of the request.
2. Each accepts the 12 characters typed plainly, in groups of four, with surrounding space or in capitals, and cancels on
   anything else (11 or 13 characters, another character, a dash, an empty line), writing or recording nothing.
3. Each discards typed-ahead input before it reads, and reads at most 200 characters.
4. The kit module is the only place that holds the wording and the check; the installer and the helper import it.
5. The documents say what the owner types in the new words, and `wb check` finds no problems.

## Increments

### Increment A — The kit's confirmation code, and the commands that share `confirm.py`

**Outcome:** criteria 1 to 4 hold for `wb install`, `wb upgrade`, `wb add`, `wb acknowledge`, `wb recover`, `wb rerender`
and `wb enroll`.
**Dependencies:** none.
**Affected areas:** a new `workbench/wbkit/confirmcode.py`; `workbench/confirm.py`; `workbench/install.py`,
`workbench/upgrade.py`, `workbench/acknowledge.py`, `workbench/recover.py`, `workbench/rerender.py`, `workbench/enroll.py`;
a new `tests/test_wbkit_confirmcode.py`; `tests/test_confirm.py` and the tests of those commands that state the prompt's text
(`test_enroll.py`, `test_rerender.py`, `test_install_levels.py`); `docs/specs/module-boundary.md` (the kit's list).
**Steps:**
1. Write `tests/test_wbkit_confirmcode.py` first and see it fail: the code text of a value; the three lines for a verb, a
   value's name and a clause; the answers accepted and refused in criterion 2; typed-ahead input discarded before the read;
   the read bounded at 200.
2. Add `workbench/wbkit/confirmcode.py`, then build `confirm.token_of` and `confirm.typed_matches` on it and add the prompt.
3. In each of the six command files, replace its "type the first 12 characters" lines with the kit's lines, naming the value
   it binds; update the three tests that state the old text, and add to each command's test an answer typed in groups.
4. Add the kit module to the kit's list in `module-boundary.md`, with the note that it adds a module and changes none a helper
   imports.
**Verification:** `python3 -B -m unittest discover -s tests -p <file>` for `test_wbkit_confirmcode.py`, `test_confirm.py`,
`test_install.py`, `test_install_levels.py`, `test_install_attach.py`, `test_upgrade.py`, `test_upgrade_pins.py`,
`test_add.py`, `test_acknowledge.py`, `test_acknowledge_pins.py`, `test_recover.py`, `test_recover_pins.py`,
`test_rerender.py`, `test_enroll.py`, `test_refresh.py`, `test_adopt.py` and `test_adopt_lifecycle.py` (the tests that feed
these commands an answer); `grep` over `workbench/` shows no "type the first" left in the six files; `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-one-confirmation-code-for-the-owner-typed-commands#A`.

### Increment B — `wb approve`, `wb pin` and `wb approve-plan` on the same code

**Outcome:** criteria 1 to 4 hold for `wb approve`, `wb pin` and `wb approve-plan`; their own constants and reads are gone.
**Dependencies:** A.
**Affected areas:** `workbench/approve.py`, `workbench/pins.py`, `workbench/planapprovals.py`; `tests/test_approve.py`,
`tests/test_approve_levels.py`, `tests/test_pins.py`, `tests/test_pinplan.py`, `tests/test_planapprovals.py`.
**Steps:**
1. Write the tests first and see them fail: each command prints the kit's lines with the code of the value it binds (the
   package's or the named module's tree hash, the helper's SHA-256, the plan's region hash), accepts an answer in groups and
   discards typed-ahead input.
2. Replace each file's prompt and read with the kit's, and remove its own `CONFIRM_CHARS` where nothing else uses it.
**Verification:** `python3 -B -m unittest discover -s tests -p <file>` for the five test files above and `test_confirm.py`;
`grep` shows no "type the first" left in `workbench/`; `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-one-confirmation-code-for-the-owner-typed-commands#B`.

### Increment C — The `groundwork` helper's `accept` at a terminal

**Outcome:** criteria 1 to 4 hold for `wb run groundwork accept` at a terminal.
**Dependencies:** B.
**Affected areas:** `packages/workbench/groundwork/helper/groundwork`,
`packages/workbench/groundwork/tests/test_decision_accept_helper.py`, the shipped approvals the release writes and replaces
under `workbench/shipped_approvals/packages/`, and the tracked `.workbench/` files the owner's upgrade changes.
**Steps:**
1. In a scratch clone, write the tests first and see them fail: the terminal route prints the kit's lines with the code of
   the record's SHA-256, accepts an answer in groups, refuses the answers of criterion 2, discards typed-ahead input and
   reads at most 200 characters.
2. Replace the route's prompt and read with the kit's.
3. Copy the helper and the test into the tree with one archive call, then stop for the owner to release the shipped
   approvals and run `wb upgrade`.
4. Hold in the commit the tracked `.workbench/` files the upgrade changed, each checked byte for byte against the package
   source; commit the shipped approvals the release wrote and replaced in a commit of their own after C's, if the increment
   check does not take them.
**Verification:** in the clone and then in the tree,
`python3 -B -m unittest discover -s packages/workbench/groundwork/tests -t packages/workbench/groundwork/tests -p test_decision_accept_helper.py`;
after the owner's upgrade, `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-one-confirmation-code-for-the-owner-typed-commands#C`.

### Increment D — The documents

**Outcome:** criterion 5 holds.
**Dependencies:** C.
**Affected areas:** `docs/specs/trust-and-approval.md`, `docs/specs/installer-interface.md`, `docs/specs/clone-enrollment.md`,
`docs/specs/groundwork.md`, `docs/development.md`, `INSTALL.md`.
**Steps:**
1. State once, in `trust-and-approval.md`, the three lines, the answers accepted and how the answer is read, and point to it
   where each command's section tells the owner what to type.
2. In `docs/development.md` and `INSTALL.md`, tell the owner to type the confirmation code the command prints.
**Verification:** `grep` over the six documents for "type the first" shows only text that is still true; `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-one-confirmation-code-for-the-owner-typed-commands#D`.

## Verification for the plan as a whole

Each increment's tests stand unless a later increment changed their inputs: B changes none of A's files and C none of the
installer's, so only `wb check` is rerun after D, with a `grep` over `workbench/`, `packages/workbench/groundwork/helper/`
and the documents for "type the first". The owner's next confirmation at a terminal (C's own `wb upgrade` is one) is the live
try: the owner says whether the code was easy to find and type, and that is recorded in the Result. No wider run is named: the tests listed are the ones that feed these commands an answer or state
their prompt, found by searching the tests for the prompt's words and for "cancelled: nothing".

## Risks and sensitive actions

- **The owner's confirmation of a write.** The change is in how the owner confirms eleven commands that write the guarded
  store or a project. A wrong check could accept a wrong answer or refuse every answer; criterion 2's tests cover both, and
  the value each command binds and checks again before writing is unchanged. The owner is asked once whether to run a
  security review of the answer's reading.
- **Edits to the installer.** A half-edited `workbench/*.py` locks every tool; each file is changed in one edit.
- **A package write.** C locks the agent's edits until the owner releases the shipped approvals and runs `wb upgrade`.

## Review record

Empty until a review is asked for.

## Deferred work

None.

## Result

- **Before work (2026-12-22).** The owner asked for one confirmation code that is obvious to type and the same everywhere,
  and for this plan. Approved at `ask`, region `82fc30b2…`. Asked once about a security review of how the answer is read;
  the agent recommended none, because the deny rules, the terminal test and the value each command binds are unchanged and
  the reading becomes stricter apart from spaces and capitals, which criterion 2's tests pin; the owner agreed.
- **Increment A, built.** `workbench/wbkit/confirmcode.py` (12 tests in the new `tests/test_wbkit_confirmcode.py`, written
  first; they failed on the missing module). `confirm.py` takes its code, its prompt and its check from the kit (its own
  `discard_typed_ahead` was kept at first for two tests and removed after the review, below). The six
  command files print the kit's lines (`install`, `upgrade` and `add` through `upgrade.py`, `acknowledge`, `recover` with
  "removes nothing", `rerender`, `enroll`). Each command's tests gained an answer typed as shown, in groups (`upgrade` also in
  capitals, and `install` and `upgrade` through a real pseudo-terminal); the tests that stated the old text, and one that
  cut the output at it (`test_install.py`, `test_preview_matches_install_plan`), now use the new first line. A small test
  helper, `tests/support_confirm.py`, reads the code as the command showed it; it is beyond the files the increment names,
  and only the tests use it. The kit's list in `module-boundary.md` names the module.
- **Increment A, verification:** all 17 files the increment names pass, each run on its own: `test_wbkit_confirmcode.py` 12,
  `test_confirm.py` 12, `test_install.py` 45, `test_install_levels.py` 44, `test_install_attach.py` 21, `test_upgrade.py` 48,
  `test_upgrade_pins.py` 13, `test_add.py` 21, `test_acknowledge.py` 47, `test_acknowledge_pins.py` 12, `test_recover.py` 54,
  `test_recover_pins.py` 11, `test_rerender.py` 81, `test_enroll.py` 29, `test_refresh.py` 70, `test_adopt.py` 19,
  `test_adopt_lifecycle.py` 11; and `test_kit.py` 13, for the kit's boundary. `grep` finds "type the first" only in the
  three files of increment B. `wb check`: no problems.
- **Increment A, engine round 1:** converged, no findings.
- **Increment A, reviewer agent, exchange 1:** no blocking findings; three applied. F1: `strip()` removed any Unicode white
  space around an answer, wider than criterion 2's "surrounding space"; it now removes only ASCII spaces, tabs and line
  ends, and the kit's tests refuse a code padded with U+3000, U+00A0, U+2028 or 0x1C (accepted before the fix), and now reach
  the ASCII test with 12-character cases (U+0130, the Kelvin sign). F2: `confirm.typed_matches` repeated the kit's read
  order; it now calls the kit's `read_matches`, and the two tests that watch the discard run before the read patch the
  kit's `discard_typed_ahead`. F3: the kit's entry in `module-boundary.md` now says no helper uses it until increment C.
  After the fixes all 17 files and `test_kit.py` pass again, each run on its own, and `wb check` finds no problems.
- **Increment A, reviewer agent, exchange 2:** no blocking findings; the three fixes confirmed. One point applied: the
  "built" entry above still said `confirm.py` kept its own discard; corrected.
- **Increment A, engine round 2:** converged, no findings.
- **Committed** under `delegated`, after `wb increment-check`, with the plan file. The gate refused the check when the
  agent ran it, because two of the paths are named after an owner-run command; the owner ran the same check from the
  prompt and it printed `ok:` for the 25 paths.
- **Increment B, built.** The tests came first and failed for the right reasons: no code shown, no discard, and a grouped
  answer cancelled. `approve.py`, `pins.py` and `planapprovals.py` print the kit's lines and check the answer with the kit's
  `read_matches`, so they now discard typed-ahead input. `approve` and `pins` no longer have their own `CONFIRM_CHARS` and
  `MAX_ANSWER`. In `planapprovals.py` the constant also set how much of the declaration and helper hashes the request shows,
  so it remains for that alone, renamed `SHORT_HASH`. The two tests that expected a code typed in capitals to cancel
  (`test_approve.py`, `test_pins.py`) now count a dashed code as the refused case, and capitals are accepted. Each command
  gained tests for an answer typed in groups and in capitals, and for the discard happening before the read.
  `test_approve.py`'s own pseudo-terminal driver now uses the shared one in `tests/support.py`, which waits before typing,
  so the discard cannot swallow the answer.
- **Increment B, verification:** each file run on its own: `test_approve.py` 59, `test_approve_levels.py` 39,
  `test_pins.py` 41, `test_pinplan.py` 18, `test_planapprovals.py` 54, `test_confirm.py` 12, all OK. `grep` finds no
  "type the first" in `workbench/`. `wb check`: no problems.
- **Increment B, engine round 1:** converged, no findings.
- **Increment B, reviewer agent, exchange 1:** one blocking finding and two others, all three applied.
  - F1 (blocking): for a package, the code's line said "the tree hash", but the request also lists a tree hash for each
    module. It now says "the package's tree hash" or "the module's tree hash", and the tests check those words.
  - F2: two imports in `test_approve.py` were left unused when its driver went; removed.
  - F3: the cancel cases for `approve-plan` now include a 13-character answer and a dashed code.
  - After the fixes, `test_approve.py`, `test_planapprovals.py` and `test_approve_levels.py` were rerun and pass, and
    `wb check` finds no problems.
- **Increment B, reviewer agent, exchange 2:** no findings; the three fixes confirmed.
- **Increment B, engine round 2:** converged, no findings.
- **Committed** under `delegated`, with the plan file.
- **Increment C, built in a scratch clone.** The helper's terminal route prints the kit's lines: verb "accept it", value
  "the record's SHA-256", and the clause "changes nothing". The Goal lists only "writes nothing" and "records nothing";
  this is a third clause, matching the helper's own refusal ("nothing was changed"), as A's `recover` added "removes
  nothing". The answer is checked with the kit's `read_matches`, so the route now discards typed-ahead input and reads at
  most 200 characters; before, it read an unbounded line. The helper's own `same`, `CONFIRM_CHARS` and `hmac` import
  are gone; nothing else used them. The test's case that expected capitals to cancel now expects them to be accepted
  (criterion 2), and its cancel cases gained 13 characters, a dashed code and the full hash.
- **Increment C, verification:**
  - The gate refuses the increment's test command when the agent runs it, because the test's path holds the words of
    `groundwork accept`. The owner ran it, from the clone's root.
  - Before the helper change: 2 errors and 1 failure, for the right reasons (the helper had no kit import, and the
    prompt was the old one). After it: 51 tests, OK.
  - The owner copied the two files in with one archive call, released the shipped approvals (15 written, the package's
    and `groundwork`'s two old records named as stale), and ran `wb acknowledge` and `wb upgrade` at a terminal.
  - The installed `.workbench/workbench/groundwork/helper/groundwork` is byte for byte the package source (`cmp`); its
    SHA-256, `a2c67ab9…`, is the new pin. `.workbench/manifest.json` changed only that file's hash and the package's
    record. `wb check`: no problems.
- **Live try (the plan as a whole):** at a terminal, `wb acknowledge` and then `wb upgrade` each showed the code in
  groups. The owner typed it as shown, spaces included, and each run went through. The owner's view (2026-12-22): "the
  code was easy to find and type".
- **Increment C, reviewer agent, exchange 1** (on the clone, before the copy): no blocking findings.
  - F1: the clause above is now recorded here.
  - F2 to F4: outside C, deferred to the owner's list: the module boundary spec's wording on which helpers use the kit
    modules, a case-insensitive check of the old prompt, and the kit alias in the helper test loader.
  - F5: no kit API number is needed, because a new module breaks no helper.
- **Increment C, in the tree:** the owner ran the test command from the project's root after the upgrade: 51 tests, OK.
- **Increment C, engine round 1:** converged, no findings. The owner ran it, because the gate refuses the round's path
  list.
- **Committed** under `delegated`, with the plan file. The owner ran the increment check and the commit, for the same
  reason. The shipped approvals the release wrote go in a commit of their own.
- **Shipped approvals:** committed on their own (`76371ba`): the two records the release wrote, and the removal of the
  two it replaced, which the owner approved after the `safe-git remove` preview.
- **Increment D, built.**
  - `trust-and-approval.md` gains "The confirmation code" under "Approvals". It states once:
    - the three lines;
    - the value each command names;
    - that the code is still the first 12 characters, as the accepted decision says;
    - how the answer is read, and what cancels.
  - The passages there for `acknowledge`, `approve-plan`, `approve` and `pin`, and its acceptance line for `approve` and
    `pin`, now say "the confirmation code" and point to the new section.
  - `installer-interface.md`'s principle 4 points to the section and gives the 200-character bound and the comparison
    without spaces and case. Its `acknowledge` and `recover` passages say "the confirmation code".
  - `clone-enrollment.md` adds a sentence to the agreed form and changes the known limit on how the answer is read.
  - `docs/development.md` and `INSTALL.md` tell the owner to type the confirmation code the command prints. In
    `development.md` the `install` passage says the other commands show it the same way.
  - `groundwork.md` does not describe the prompt and is unchanged.
- **Increment D, verification:**
  - `grep` over the six documents for "type the first", "types the first", "first 12 characters" and "first twelve":
    each line left is still true. Some describe the shortened hashes a request shows; the others say that the code is
    those characters.
  - `command-permissions.md`, outside D, says "the owner types the first 12 characters" in five rows. That stays true.
  - `wb check`: no problems.
- **Increment D, engine round 1:** two findings, both applied.
  - R1-F1: passages in `development.md` still told the owner to type the first 12 characters without naming the code the
    command prints: the command table's `enroll` and `approve-plan` rows, and the `upgrade`, `acknowledge` and
    `recover` passages. They now name it.
  - R1-F2: three passages in `installer-interface.md` did the same: the `rerender` write order, the prompt limit and the
    separate-verbs note. They now name it.
- **Increment D, reviewer agent, exchange 1:** no blocking findings; all applied.
  - F1: the section's list of commands left out `wb adopt`, which uses the same prompt through `install.py`. It now
    lists twelve commands.
  - F2: "the digest" named its commands only as those of `installer-interface.md`, but that spec also describes
    `approve`, `pin` and `approve-plan`. It now names them.
  - F3: principle 4 said the answer is compared with the digest. It now says the first 12 characters, gives the rule for
    spaces, and says "a `cancelled:` line", since `recover` says "removed".
  - F4: the pointer to "Residual risk" now states what that section says.
  - F5: the overlap with R1-F1 and R1-F2.
  - A line in `development.md` that was too long is rewrapped.
  - The plan's Goal also counts eleven commands. It is in the approved part of the plan, so it is left as written and
    corrected here.
- **Increment D, after the fixes:** the `grep` again finds only text that is still true. `wb check`: no problems.
- **Increment D, reviewer agent, exchange 2:** no blocking findings; the five fixes confirmed. Two wording points:
  - N1 (applied): `development.md`'s connecting sentence now says "a confirmation code".
  - N2 (left as written): the prompt limit in `installer-interface.md` sits in the output section of the installer's own
    write commands, which all bind the digest.
- **Increment D, engine round 2:** one finding, applied.
  - R2-F1: `INSTALL.md` still said "type the digest" in its general note and in the `acknowledge` and pin steps. They
    now say "the confirmation code it prints".
  - The account of an earlier run there ("the typed digest was accepted") is left as it happened.
  - `wb check`: no problems.
- **Increment D, reviewer agent, exchange 3:** no new findings. The reviewer accepted the reason for leaving N2.
- **Increment D, engine round 3** (the last the cap allows): converged, no findings.
- **Committed** under `delegated`, after `wb increment-check`, with the plan file.
- **The plan as a whole:**
  - Each increment's recorded verification stands. No later increment changed an earlier one's inputs: B and C touched
    none of A's files, and D only documents.
  - Rerun after D, as the plan names: `wb check` found no problems. `grep` for "type the first" over `workbench/`,
    `packages/workbench/groundwork/helper/` and the six documents found nothing.
  - The live try is recorded above: the owner found the code easy to find and type.
  - The items deferred during the work are on the owner's list. Their source is this plan or the spec each is about.
