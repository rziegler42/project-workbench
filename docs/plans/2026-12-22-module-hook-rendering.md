# Hooks and a status line that a module declares, rendered by the installer

Status: Proposed
Created: 2026-12-22
Candidate: workbench-v1#module-hook-rendering
Specs: module-contract, module-boundary, harness-modules, harness-rerender, installer-interface, command-permissions, trust-and-approval, code-work, safe-git

## Goal

A first-party module that ships an advisory hook, or a status line, declares it, and the installer writes the entry into the harness's
per-clone settings file. The owner then no longer pastes hook entries by hand on each machine.

The entry runs one of the module's declared commands through the launcher, as `wb run <command> <argument>`, so the bytes that run
are the ones the owner pinned. It is shown in plain terms when the module is approved, and previewed before it is written. A rerender
writes, replaces or removes it.

When the plan is done, two entries are declared and rendered for Claude:

- **by `code-work`:** the `SessionStart` hook with the matcher `compact`, which runs `wb run code-work resume`. It replaces the
  entry the owner pasted by hand into the user-level settings;
- **by `safe-git`:** the status-line advisor, rendered only where the owner has opted in. It shows the `/compact` line when the
  context is above 60% of the automatic compaction window and the working tree is clean.

## Scope

- **A `Proposed` decision record**, which the owner accepts at the `accept-decision` checkpoint. It settles:
  - the declaration's shape, for a hook and for a status line;
  - which events a module may declare: only those the harness layout lists as advisory;
  - that only first-party modules may declare an entry, and that a hook's output reaches the agent as data;
  - the launcher form;
  - where the owner's opt-in for a status line is kept;
  - how the entries sit in the rendering record and under the deny that protects the settings file;
  - why this differs from "a hook the module ships", which decision `2026-10-22-installer-owns-the-edit-gate` rejected.
- **The Claude Code facts the design rests on, checked first** against the current documentation, and the cost of a `wb run` call
  measured on this machine.
- **The declaration**, in the module manifest: a `hooks` list and a `status_line` entry, checked by `wb verify` and by the
  installer's declaration reader. **The harness layout fields** say which events a harness accepts from a module and which settings
  key holds a status line.
- **The rendering.** `wb install`'s attach, `wb attach` and `wb rerender` write the entries into the per-clone settings file and its
  rendering record. A harness whose layout lists none receives none.
- **The display and the previews:** the approval display, the shipped-approval display, and `wb preview` of attach, rerender and
  upgrade.
- **`wb doctor`** for the new entries.
- **One package pass:**
  - the Claude layout's new fields;
  - the `code-work` hook declaration;
  - the `safe-git` status-line argument, its code and its tests;
  - the shipped approvals.
- **Security reviews**, each asked about once:
  - the installer's new write and the declaration reader, before the rendering increment's commit;
  - the status-line code's use of `git`, before the package pass.
- **The specs as built,** and the owner steps in `docs/development.md`.

## Non-goals

- **A hook that decides or records for the owner,** such as the `action-review` shadow hook or a hook that would allow a command. It
  stays in the user-level configuration, outside a project's reach. The layout lists no event that can decide.
- **Entries declared by a module outside the first-party package.** These are a later candidate.
- **A status line written without the owner's choice.** It replaces a user-level one, so it is rendered only on the owner's opt-in.
- **A change to the upgrade and rerender split.** `wb upgrade` writes no harness file, and `wb rerender` stays terminal-only
  (decision `2026-10-27-rerender-is-terminal-only`).
- **Any change to the edit gate's or the command gate's judgement,** a harness other than Claude, and opencode.
- **Anything that starts a compaction,** or changes the thresholds of automatic compaction.
- **The guide and the `wb doctor` note of plan `2026-11-03-module-conformance-levels-and-hooks`, increment C,** for a hook the owner
  registers by hand.

## Assumptions and constraints

- **The dependency is met.** `compaction-support` is complete: plan `2026-12-22-resume-after-compaction` is `Completed`, and its
  hook ran after a compaction in use on 2026-12-22.
- **The roadmap candidate is reworded first,** on the owner's word of 2026-12-22, at the `change-direction` checkpoint. The rewording:
  - replaces "a script shipped under a module's `harness/claude/`" with a declared command;
  - limits declarations to first-party modules.

  This plan's text follows the reworded candidate.
- **An overlap with a Proposed plan.** In plan `2026-11-03-module-conformance-levels-and-hooks`, increment C:
  - step 4 adds a declared `hooks` field only if another record chooses one;
  - step 3 counts only the two gates as hooks the installer rendered.

  After this plan, both steps must be revised against what it built. That needs the owner's new approval of that plan, and this plan
  does not edit it.
- **The role rule.** It is recalled from a design discussion with the owner on 2026-11-05, and the record of A states it as a
  decision:
  - a hook that decides or records belongs in the user-level settings;
  - a hook that only advises may live in the per-clone file.
- **The per-clone file is the rendered permissions file.** While `.claude/settings.local.json` differs from its rendering record,
  every relaxed key reads `block`, and a rerender carries only its `allow` rules into the new file. So the entries are part of the
  rendering and of its record, never an edit made beside it.
- **Where the file is written.** The file is assembled in `workbench/harnessplan.py` and staged by `workbench/harnessstage.py`. It is
  written at attach (also through `wb install`) and by `wb rerender`. `wb upgrade` only prints that the rendering may be behind.
- **A rendered command reaches its helper's standard input.** `wb run` reaches `launch.launch`, which leaves standard input inherited
  (`commands.py`, `launch.py`, read at `06f6974`). A test in C pins it.
- **The `code-work` helper runs no program and holds no git code** (`code-work.md`, `safe-git.md`, the helper's import test). So the
  advisor goes in `safe-git`, which already runs `git` by the rules of `safe-git.md`, "How it runs git".
- **Package edits.** A write under `packages/` locks the tools until the owner releases the shipped approvals and upgrades. So every
  package change of this plan is in increment F, prepared and tested in a scratch clone and applied in one scripted pass.
- **Where it is tried.** Every attach and rerender run before F is on a temporary store and project in the tests. The scratch clone
  never runs `wb` or `python3 -m workbench` against the shared launcher; its tests run by importing.
- **A plan approval binds the process module's declaration and its helper.** F changes `code-work`'s declaration, so after the owner's
  upgrade the plan reads `changed since approval`, and the owner approves it again before G.

## Completion criteria

1. **The decision record of A is accepted.** Its evidence holds the Claude Code facts with a provenance line, and the measured cost of
   a `wb run` call.
2. **`wb verify` checks a declaration.** It accepts a valid `hooks` list and `status_line` entry, and refuses each of these, naming
   the module and the field:
   - an event outside the fixed set the record of A names;
   - a matcher outside its grammar;
   - a timeout outside its bound;
   - a command the module does not declare, or an argument that is owner-run;
   - a duplicate entry, or an unknown field;
   - an entry in a module outside the first-party package.
3. **What a temporary project receives:**
   - **attach** writes the `SessionStart` hook into the settings file and its rendering record, beside the gates' entries, which
     are unchanged;
   - **the status line** is written only when the owner's opt-in names the module;
   - **an event the harness layout does not list** is refused at attach;
   - **the deny** that protects the settings file is rendered whenever an entry is;
   - **a rerender** after a change to the opt-in, or to the declarations, rewrites the file and its record;
   - **a rerender** after the declarations are gone removes the entries;
   - **after each**, `wb doctor` reports no difference from the record;
   - **a harness whose layout lists no module hooks** receives none.
4. **The display and the preview** name each entry, its event, its matcher, its timeout and the command it runs. This covers the
   approval display, the shipped-approval display, and `wb preview` of attach, rerender and upgrade.
5. **The status-line command:**
   - it prints the `/compact` line above 60% of the window with a clean tree;
   - it prints no such line below 60%, or with a changed or untracked file;
   - it prints a short line and exits 0 on input it cannot read, and when `git` fails or times out;
   - it runs `git` by the rules of `safe-git.md`, "How it runs git", and starts no program from the repository's configuration: not
     the file system monitor, not a clean filter, and not a submodule's.
6. **The live clone, after the owner's upgrade, opt-in and rerender:**
   - after a `/compact`, the agent receives the plans under way through the rendered hook, with the hand-pasted user-level entry
     removed;
   - the status line shows the advisor.
7. **The specs** name the declaration, the layout fields, the rendering, the opt-in and the advisor as built.

## Increments

### Increment A — The decision record, on checked facts

**Outcome:** a decision record, accepted by the owner, settles the points of Scope on facts checked this session.
**Dependencies:** the reworded roadmap candidate, committed.
**Affected areas:** `docs/decisions/2026-12-22-modules-declare-advisory-hooks-and-a-status-line.md` and the index in
`docs/decisions/README.md`.
**Steps:**
1. **Fetch and hash the pages.** Fetch `hooks.md`, `statusline.md`, `settings.md` and `settings-reference.md` under
   `https://code.claude.com/docs/en/`, and hash each as fetched. From them, record:
   - the fields a status-line command receives about context use and about the automatic compaction window;
   - how often it runs, and how long it may take;
   - which file's `statusLine` wins;
   - what a `SessionStart` hook and a status line receive on standard input;
   - which `SessionStart` matchers exist;
   - the folder-trust rule for hooks in a project file.

   Record what the pages do not say as unknown, to be observed in G.
2. **Measure the cost.** Time `wb run code-work plans`, an existing pinned read-only command, 20 times on this clone, and record
   the median.
3. **Write the record as `Proposed`.** It covers each point of Scope's first bullet, with the alternatives and why each was rejected:
   - **The `hooks` entries.** Each entry gives the harness, the event, an optional matcher, a bounded timeout, and a command and
     argument from the module's own `commands`. The argument may not be owner-run.
   - **The `status_line` entry.** It gives the harness, and a command and argument.
   - **The rendered command** is `wb run <command> <argument>`.
   - **The events.** The harness layout lists the events a module may declare, and Claude lists `SessionStart` alone.
   - **The output.** A hook's output reaches the agent as data, and the module's approval display says so.
   - **First-party only.** Only first-party modules may declare an entry.
   - **The opt-in.** It is a versioned entry in the owner's settings in the guarded store, naming the module whose status line a
     clone receives. It enters the rendering record's table digest.
   - **The deny.** A rendered entry turns on the deny that protects the settings file.
   - **Why this is not the rejected "hook the module ships".** These hooks run only on advisory events, never at a tool call.
4. Run `wb run groundwork preview <record>`, show its output, and run `wb run groundwork accept <record> --digest <digest>` at the
   level `wb settings` prints.
**Verification:** `wb check`, which runs the document check, and the preview's digest matching the accepted record's bytes.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-module-hook-rendering#A`.

### Increment B — The declaration and the layout fields, read and verified

**Outcome:** the installer's declaration reader and `wb verify` know `hooks`, `status_line` and the layout's new fields, as the
record of A says. A package that has them is accepted or refused with a reason. Nothing is rendered yet.
**Dependencies:** A accepted.
**Affected areas:**
- `workbench/declarations.py`, `workbench/verify.py`, `workbench/layout.py`;
- `tests/test_declarations.py`, `tests/test_verify.py`, `tests/test_layout.py`;
- `docs/specs/module-contract.md`, `docs/specs/module-boundary.md` ("Declaration schema"), `docs/specs/harness-modules.md`.
**Steps:**
1. Write the tests first, and see them fail, for completion criterion 2 and the layout fields' shapes: an unknown event, an empty
   list, and a status-line key that is not a single safe key. Use fixture packages under the tests.
2. Build the readers. A workbench without the fields keeps reading old packages as now, and a package with them hashes its
   declaration as written.
3. Write the three specs' fields as built.
**Verification:** `python3 -B -m unittest discover -s tests -p test_declarations.py`, the same for `test_verify.py` and
`test_layout.py`, and `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-module-hook-rendering#B`.

### Increment C — Rendering the entries

**Outcome:** attach (also through `wb install`) and `wb rerender` write the entries into the per-clone settings file and its
rendering record, with the opt-in read from the owner's settings, the deny rendered with them, and an event the layout does not list
refused.
**Dependencies:** B.
**Affected areas:**
- `workbench/harnessplan.py`, `workbench/harnessstage.py`, `workbench/rendering.py`, `workbench/attach.py`, `workbench/install.py`,
  `workbench/rerender.py`, `workbench/settings.py`;
- their tests: `tests/test_harnessplan.py`, `tests/test_hook_render.py`, `tests/test_rendering.py`, `tests/test_attach.py`,
  `tests/test_install_attach.py`, `tests/test_rerender.py`, `tests/test_settings.py`, `tests/test_launch.py`;
- `docs/specs/harness-modules.md`, `docs/specs/harness-rerender.md`, `docs/specs/command-permissions.md` and
  `docs/specs/trust-and-approval.md` (the settings entry).
**Steps:**
1. Write the tests first, and see them fail, for completion criterion 3, on fixture packages and a temporary store. Cover these
   cases:
   - two modules that declare the same event;
   - an opt-in that names a module that is not installed or declares no status line: refused with a reason at attach, and noted
     by a rerender;
   - a file that differs from its record: refused as now;
   - the gates' entries and the permission rules, byte for byte as before when no module declares an entry.

   Also write a test in `test_launch.py` that a launched helper reads the caller's standard input.
2. Build the rendering, the settings entry and the record entries. No level changes.
3. **The security review.** Ask the owner once whether to run it on a copy before this commit. Its surfaces are the installer's new
   write into the harness file, the reading of a module's declaration, and the opt-in entry. If the owner says so, run it with the
   `security-reviewer` agent, and give each fix a regression test that fails first.
4. Write the specs' rendering as built.
**Verification:**
- the eight test files above, each as `python3 -B -m unittest discover -s tests -p <file>`;
- `test_permissions.py` and `test_command_gate.py`, because the permission rules and the gate's entry share the file;
- `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-module-hook-rendering#C`.

### Increment D — The display and the previews

**Outcome:** completion criterion 4 holds.
**Dependencies:** C.
**Affected areas:**
- `workbench/approve.py`, `workbench/preview.py`, `workbench/upgradeplan.py`, and the shipped-approval display in `workbench/cli.py`;
- `tests/test_approve.py`, `tests/test_preview.py`, `tests/test_upgrade_preview.py`, `tests/test_upgradeplan.py`,
  `tests/test_release_ask.py`;
- `docs/specs/installer-interface.md`.
**Steps:**
1. Write the tests first, and see them fail. Each display and preview names each entry, its event, its matcher, its timeout and its
   command, and says that a hook's output reaches the agent. An upgrade preview names an entry that the next rerender would add,
   change or remove.
2. Build the lines. Write the spec's display and preview lines as built.
**Verification:** the five test files above, each as `python3 -B -m unittest discover -s tests -p <file>`, and `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-module-hook-rendering#D`.

### Increment E — `wb doctor` for declared entries

**Outcome:** `wb doctor` notes, in plain terms, naming the file, the event and the module but not the command's arguments:
- a declared entry that the rendering lacks;
- an opt-in that names a module with no status line;
- a rendered entry whose module is no longer installed.

**Dependencies:** D.
**Affected areas:** `workbench/doctor.py`, `tests/test_doctor.py`, `docs/specs/harness-modules.md`.
**Steps:**
1. Write the tests first, and see them fail, for each note. Also test that a clone rendered as C renders gives no note.
2. Build the notes. Write the spec's `wb doctor` lines.
**Verification:** `python3 -B -m unittest discover -s tests -p test_doctor.py`, and `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-module-hook-rendering#E`.

### Increment F — The package pass: the Claude layout, the two declarations and the advisor

**Outcome:**
- the Claude layout lists `SessionStart` and the `statusLine` key;
- `code-work` declares a `hooks` entry, `SessionStart` with the matcher `compact`, running `resume`;
- `safe-git` declares a `status_line` entry, running a new read-only argument of its command that behaves as completion criterion 5
  says.

**Dependencies:** E.
**Affected areas:**
- `packages/workbench/claude/module.json` and `packages/workbench/claude/tests/`, whose layout tests pin the layout exactly;
- `packages/workbench/code-work/module.json`;
- `packages/workbench/safe-git/module.json`, its helper and `packages/workbench/safe-git/tests/`;
- the shipped approvals under `workbench/shipped_approvals/packages/`, and the tracked `.workbench/` files the owner's upgrade
  changes;
- `docs/specs/safe-git.md`, `docs/specs/code-work.md`, `docs/development.md` (the owner steps).
**Steps:**
1. **Build the advisor in a scratch clone, tests first.** Write the `safe-git` tests and see them fail, for each case of
   completion criterion 5. They use recorded status-line inputs and a temporary git repository whose configuration sets the file
   system monitor, a clean filter and a submodule to recording programs, none of which may run. Then build the argument on the
   helper's existing git runner.
2. **Ask about the security review.** Ask the owner once whether to run one on the status-line code before the pass. If the owner
   says so, run it on the scratch clone.
3. **Test the whole pass in the scratch clone.** Make the Claude layout and `code-work` changes, update the `claude` package's layout
   tests, and run, by import:
   - all three packages' tests;
   - `wb verify`;
   - the root tests of B to E.
4. **Apply the pass.** Apply every file under `packages/` in one scripted pass to the tree, with the shipped approvals. The owner
   then, in a terminal:
   - runs `wb release-approvals` and `wb upgrade`;
   - sets the opt-in;
   - runs `wb rerender`;
   - removes the hand-pasted `SessionStart` entry from `~/.claude/settings.json`;
   - approves the plan again.
5. Write `safe-git.md`, `code-work.md` and the owner steps as built, replacing the hand-pasted hook's steps.
**Verification:**
- each of the three packages' tests, as `python3 -B -m unittest discover -s packages/workbench/<package>/tests -t
  packages/workbench/<package>/tests`, for `claude`, `code-work` and `safe-git`;
- the test files of B, C, D and E, because the new declarations are their inputs;
- after the owner's steps: `wb doctor`, `wb check`, and a read of the rendered `.claude/settings.local.json` for the two entries.
**Evidence:** the local commits, with the trailer `Plan: 2026-12-22-module-hook-rendering#F`. The shipped approvals and tracked
`.workbench/` files go in a commit of their own, if the increment check does not take them.

### Increment G — Walk-through on the live clone

**Outcome:** completion criterion 6 holds and is recorded, with the facts A left unknown.
**Dependencies:** F, and the owner's steps of F, including the new approval.
**Affected areas:** the plan's Result, and any spec sentence the walk-through shows to be false.
**Steps:**
1. **The hook.** The owner runs `/compact`, and the agent records the text it received from the rendered hook.
2. **The status line.** The owner reads the status line with a clean tree above 60%, then again with one changed file.
3. Correct any spec sentence the walk-through contradicts.
**Verification:** the two observations, recorded in the Result with the Claude Code version, and `wb doctor`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-module-hook-rendering#G`.

## Verification for the plan as a whole

Each increment's recorded verification stands unless a later increment changed its inputs:
- F's new declarations are inputs to the tests of B to E, so F reruns them;
- G changes no code.

At the end, the confirmations are:
- that `wb doctor` and `wb check` are clean on the live clone;
- that the hand-pasted entry is gone and the rendered one ran.

## Risks and sensitive actions

- **The installer gains a write of code that runs** into a file the harness reads. The security review of C is asked about before
  C's commit.
- **A hook's output enters the agent's context** at each matching session start. Only first-party modules may declare one, the
  approval display says so, and the output is data.
- **The per-clone file holds the permission rules.** A rendering fault there makes every relaxed key read `block`, or loses rules.
  C's tests pin the rules and the gates' entries.
- **A project-level `statusLine` replaces the owner's user-level one,** which is the reason for the opt-in.
- **The package pass locks the tools** until the owner releases and upgrades. It is one pass, in F.
- **The hand-pasted hook and the rendered one would both run** if the owner kept the user-level entry. F's owner steps remove it.
- **The status line runs `git` in the project often.** It uses `safe-git`'s runner, and the security review of F is asked about.

## Review record

- **Reviewer agent, exchange 1 of 6, on the first draft:** 6 blocking findings and 12 more. Each was checked against the files
  named. All were applied, three of them as the owner decided on 2026-12-22:
  - **Upgrade does not rerender.** `wb upgrade` writes no harness file, so the owner runs `wb rerender` after the opt-in. The
    split stays.
  - **`code-work` runs no program.** Its helper holds no git code and starts no program, so the advisor moves to `safe-git`
    (owner's decision).
  - **The launcher form.** It is `wb run <command> <argument>`.
  - **A's check.** It is `wb check`, which runs the document check.
  - **The `claude` package tests.** They pin the layout exactly, so they join the package pass.
  - **The approval after F.** The plan reads `changed since approval` after F's upgrade, so the owner approves it again before G.
  - **The files and specs added:**
    - `harnessplan.py`, `harnessstage.py` and `wb install`;
    - the shipped approvals and the tracked `.workbench/` files;
    - the specs `module-boundary`, `command-permissions`, `trust-and-approval` and `safe-git`.
  - **The deny and the opt-in.** A rendered entry turns on the deny that protects the settings file, and the opt-in enters the
    rendering record.
  - **The order.** The opt-in and the rerender come after the upgrade.
  - **A's measurement.** It times an existing pinned command, and the live facts move to G.
  - **The roadmap wording.** The candidate is reworded at the `change-direction` checkpoint (owner's decision), and the record
    answers the rejected "hook the module ships".
  - **The declaration checks.** There is a fixed event set, a matcher grammar and a timeout bound, and an event the layout does
    not list is refused at attach.
  - **First-party only.** Only first-party modules may declare an entry, and a hook's output is data (owner's decision).
  - **The status line's `git`.** It runs by `safe-git`'s rules, covering the clean filter and submodules, and a security review is
    asked about in F as well as in C.
  - **The size of C.** It is split, and the display and previews become D.
  - **F's verification.** It reruns the tests of B to E.
  - **The overlap with the 2026-11-03 plan.** It names step 3 as well as step 4.

## Deferred work

- Declarations by modules outside the first-party package.
- An event other than `SessionStart`, and the hooks of other modules.
- A status line for opencode or another harness.

## Result

Empty until work starts.
