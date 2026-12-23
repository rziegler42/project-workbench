# Hooks and a status line that a module declares, rendered by the installer

Status: Completed
Created: 2026-12-22
Candidate: workbench-v1#module-hook-rendering
Specs: module-contract, module-boundary, harness-modules, harness-rerender, installer-interface, command-permissions, trust-and-approval, code-work, safe-git

## Goal

A first-party module that ships an advisory hook, or a status line, declares it, and the installer writes the entry into the harness's
per-clone settings file. The owner then no longer pastes hook entries by hand on each machine.

The entry runs one of the module's declared commands through the launcher, as `env -u CLAUDE_ENV_FILE wb run --provides <capability> <command> <argument>`
(decision `2026-12-22-rendered-module-entries-name-their-capability-and-stop-only-the-helper`), so the bytes that run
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
   - a command the module does not declare, or an argument that is owner-run, asks, carries a level or is described;
   - a duplicate entry, or an unknown field;
   - an entry in a module outside the first-party package.
3. **What a temporary project receives:**
   - **attach** writes the `SessionStart` hook into the settings file and its rendering record, beside the gates' entries, which
     are unchanged;
   - **the status line** is written only when the owner's opt-in names the module, and an opt-in naming a module the project lacks
     gives a note, not a refusal;
   - **an event the harness layout does not list** is refused at attach;
   - **the deny** that protects the settings file is rendered whenever an entry is;
   - **each rendered command** is `env -u CLAUDE_ENV_FILE wb run --provides <capability> <command> <argument>`, the capability the
     first unprefixed one the declaring module provides, and a declaring module that provides none is refused at attach;
   - **a change to the opt-in** leaves every key's level as it was, and shows as the rendering being behind;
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
   - it, and the resume hook, print plain text that is never a JSON value;
   - a `wb run` stopped by `SIGTERM`, `SIGINT` or `SIGHUP` stops its helper and leaves no private copy in the guarded store;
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
   - **The rendered command** is `env -u CLAUDE_ENV_FILE wb run <command> <argument>`.
   - **The events.** The harness layout lists the events a module may declare, and Claude lists `SessionStart` alone.
   - **The output.** A hook's output reaches the agent as data, and the module's approval display says so.
   - **First-party only.** Only first-party modules may declare an entry.
   - **The opt-in.** It is a versioned entry in the owner's settings in the guarded store, naming the module whose status line a
     clone receives. The rendering record lists the entries it rendered, and the opt-in stays out of the table digest, so a change
     to it shows as the rendering being behind without dropping any key to `block`.
   - **The output.** A declared hook prints plain text, never JSON, because a `SessionStart` hook's JSON can end the turn or supply a
     prompt.
   - **A stopped call.** `wb run`, when stopped by a signal, stops its helper and removes its private copy.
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
  `workbench/rerender.py`, `workbench/settings.py`, `workbench/launch.py`, and `workbench/preview.py`, which stages the harness for
  `wb install` (the owner's word of 2026-12-22);
- their tests: `tests/test_harnessplan.py`, `tests/test_hook_render.py`, `tests/test_rendering.py`, `tests/test_attach.py`,
  `tests/test_install_attach.py`, `tests/test_rerender.py`, `tests/test_settings.py`, `tests/test_launch.py`;
- six more test files, on the owner's word of 2026-12-22: `tests/test_run.py`, `tests/test_runner.py` and
  `tests/test_owner_argument_run.py`, whose mocks of the launcher's `subprocess.run` follow it to `subprocess.Popen`, and
  `tests/test_incrementcheck.py`, `tests/test_settingscmd.py` and `tests/test_delegation.py`, whose example of an unsupported settings
  version moves from 5 to 6;
- `docs/specs/harness-modules.md`, `docs/specs/harness-rerender.md`, `docs/specs/command-permissions.md` and
  `docs/specs/trust-and-approval.md` (the settings entry), and `docs/specs/module-contract.md` (its `hooks` and `status_line`
  rows say where the rendering is; the owner's word of 2026-12-22);
- decision `2026-12-22-rendered-module-entries-name-their-capability-and-stop-only-the-helper`, accepted after the security review of
  step 3, and the status line of the record it supersedes.
**Steps:**
1. Write the tests first, and see them fail, for completion criterion 3, on fixture packages and a temporary store. Cover these
   cases:
   - two modules that declare the same event;
   - an opt-in that names a module that is not installed or declares no status line: a note at attach and at a rerender, and no
     status line;
   - settings version 5 holding everything version 4 holds, and the opt-in ignored with a note in version 4 or older;
   - a record of the format before `module_entries`, read as one with no entries;
   - a file that differs from its record: refused as now;
   - the gates' entries and the permission rules, byte for byte as before when no module declares an entry.

   Also write tests in `test_launch.py`: a launched helper reads the caller's standard input, and a `wb run` stopped by `SIGTERM`,
   `SIGINT` or `SIGHUP` stops its helper and removes its private copy, as decision
   `2026-12-22-rendered-module-entries-name-their-capability-and-stop-only-the-helper` says. The helper stays in the caller's process
   group, so a caller that kills that group kills the helper too, and only the helper is signalled; a helper run at a terminal stays in
   the terminal's foreground group and can still read the terminal; a signal noted before the helper starts leaves no private copy;
   and `launch_captured` signals its helper's group only while the leader is not reaped. A test pins each. Then make `launch.py` do
   so. A rendered entry names the declaring module's first unprefixed capability with `--provides`, and a test pins that a module
   that provides none is refused.
2. Build the rendering, the settings entry and the record entries. No level changes.
3. **The security review.** Ask the owner once whether to run it on a copy before this commit. Its surfaces are the installer's new
   write into the harness file, the reading of a module's declaration, the opt-in entry, and the signal handling of `wb run`. If the owner says so, run it with the
   `security-reviewer` agent, and give each fix a regression test that fails first.
4. Write the specs' rendering as built.
**Verification:**
- the eight test files above and the six more, each as `python3 -B -m unittest discover -s tests -p <file>`;
- `test_permissions.py` and `test_command_gate.py`, because the permission rules and the gate's entry share the file;
- `test_preview.py` and `test_doctor.py`, because staging and the rendering record changed;
- `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-module-hook-rendering#C`.

### Increment D — The display and the previews

**Outcome:** completion criterion 4 holds.
**Dependencies:** C.
**Affected areas:**
- where each display is built (amended on the owner's word of 2026-12-22, after the code was read): `workbench/request.py` (the
  approval display), `workbench/firstparty.py` (the shipped-approval preview), `workbench/installplan.py` (`wb preview install`),
  `workbench/attach.py` (`wb preview attach`), `workbench/rerender.py` (`wb preview rerender`), `workbench/upgradeplan.py`
  (`wb preview upgrade`), and `workbench/harnessstage.py`, whose `Staged` carries the rendered entries with their timeout and command
  to the previews; and `workbench/harnessplan.py`, which holds the one line every display gives an entry (amended on the owner's
  word of 2026-12-22, after the review found it missing);
- `tests/test_request.py`, `tests/test_firstparty.py`, `tests/test_release_ask.py`, `tests/test_installplan.py`,
  `tests/test_preview.py`, `tests/test_attach.py`, `tests/test_attach_ask.py`, `tests/test_rerender.py`, `tests/test_upgrade_preview.py`,
  `tests/test_upgradeplan.py`;
- `docs/specs/installer-interface.md`.
**Steps:**
1. Write the tests first, and see them fail. Each display and preview names each entry, its event, its matcher, its timeout and its
   command, and says that a hook's output reaches the agent. An upgrade preview names an entry that the next rerender would add,
   change or remove.
2. Build the lines. Write the spec's display and preview lines as built.
**Verification:** the ten test files above, and `tests/test_hook_render.py` and `tests/test_harnessplan.py` because `Staged`
gains a field, each as `python3 -B -m unittest discover -s tests -p <file>`, and `wb check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-module-hook-rendering#D`.

### Increment E — `wb doctor` for declared entries

**Outcome:** `wb doctor` notes, in plain terms, naming the file, the event and the module but not the command's arguments:
- a declared entry that the rendering lacks;
- an opt-in that names a module with no status line;
- a rendered entry whose module is no longer installed;
- a rendered status line that the opt-in no longer names, or an opt-in whose status line is not rendered, so a changed opt-in shows
  as the rendering being behind;
- the existing check that `wb` is on `PATH` and is the guarded store's launcher, extended to the `env -u CLAUDE_ENV_FILE wb ...` form
  and to the status line.

**Dependencies:** D.
**Affected areas:** `workbench/doctor.py`, `tests/test_doctor.py`, `docs/specs/harness-modules.md`; and, amended on the owner's
word of 2026-12-22 after the review found that doctor cannot tell what the attached harness takes, `workbench/rendering.py` and
`workbench/harnessstage.py`, so the rendering record keeps the module events and the status-line key the harness accepted, with
`tests/test_rendering.py`, `tests/test_hook_render.py` and `docs/specs/harness-rerender.md` (the record's format).
**Steps:**
1. Write the tests first, and see them fail, for each note. Also test that a clone rendered as C renders gives no note, for a
   harness that takes module entries and for one that takes none, and that a record without the harness's facts gives no note
   that an entry is lacking.
2. Build the notes, and the record's facts of the harness. Write the spec's `wb doctor` lines and the record's new field.
**Verification:** `python3 -B -m unittest discover -s tests -p test_doctor.py`, the same for `test_rendering.py`,
`test_hook_render.py` and `test_rerender.py`, and `wb check`.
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
- `packages/workbench/code-work/module.json`, and `packages/workbench/code-work/tests/test_codework_module.py`, which pins the
  declaration (amended on the owner's word of 2026-12-23, after the review found it missing);
- `packages/workbench/safe-git/module.json`, its helper and `packages/workbench/safe-git/tests/`;
- the shipped approvals under `workbench/shipped_approvals/packages/`, and the tracked `.workbench/` files the owner's upgrade
  changes;
- `docs/specs/safe-git.md`, `docs/specs/code-work.md`, `docs/development.md` (the owner steps).
**Steps:**
1. **Build the advisor in a scratch clone, tests first.** Write the `safe-git` tests and see them fail, for each case of
   completion criterion 5. They use recorded status-line inputs and a temporary git repository whose configuration sets the file
   system monitor, a clean filter and a submodule to recording programs, none of which may run. Then build the argument on the
   helper's existing git runner. Add a `code-work` test that the resume output is never a JSON value.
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
- **Increment G, reviewer agent, 3 rounds of 3:**
  - **Round 1:** one blocking finding, that step 2's live readings above 60% were not taken. It was applied as a departure,
    recorded in the Result with the owner's choice.
  - **Applied from round 1:** two stale `safe-git.md` sentences, the missing live `/compact` in `code-work.md`, "confirms"
    softened, the piped command named exactly, and the cause stated as sufficient rather than isolated.
  - **Deferred from round 1:** the `docs/development.md` wording, which is outside G's affected areas.
  - **Round 2:** no blocking findings. One new `safe-git.md` sentence about commits and pushes in a live session was false and
    was removed. The other point was rejected, because both deferrals were already on the owner's list.
  - **Round 3:** no findings.
- **Increment G, review engine, codex `gpt-5.6-terra`:**
  - **Round 1 of 3:** one finding, the same as the reviewer's first. It was rejected with the departure and the owner's choice as
    the reason.
  - **Round 2:** refused by the bridge for a codex usage limit, so no round was spent. The engine has not seen the final files.
    On 2026-12-23 the owner gave the verdict on G instead, and G was committed on the owner's word with no increment check.

## Deferred work

- Declarations by modules outside the first-party package.
- An event other than `SessionStart`, and the hooks of other modules.
- A status line for opencode or another harness.

## Result

- **Approval:** approved on 2026-12-22 at `ask` through `wb approve-plan --digest`, region
  `c2015a0ae8811ef68e1a3f3449d199dc073bd6c3a61509e757a7405d9ffb8590`. The plan and the reworded candidate were committed together
  before the approval.
- **Increment A (in progress):**
  - **Step 1.** The four pages were fetched with `curl` on 2026-12-22, and their hashes equal those `code-work.md` records for the
    same day. Claude Code is 2.1.356. The record's evidence holds what the pages say. Two facts the plan did not foresee:
    - `used_percentage` is already a percentage of the auto-compact window (since v2.1.336), so the advisor compares it with 60;
    - the `statusLine` entry has no timeout, and Claude Code cancels a status line that is still running when the next update comes.
  - **Step 2.** The command gate reads `wb run code-work plans` as a relaxed key's words, so a timing loop over it cannot be
    run by the agent. The owner runs it.
  - **Step 3.** The record is written as `Proposed`. `docs/decisions/README.md` keeps no index rows, so no row was added.
  - **Owner's timing:** median 0.12 s, recorded in the record's evidence.
  - **Engine round 1 of 3.** It found that the trust rule for `-p` and SDK sessions was missing. Applied.
  - **Reviewer agent, exchange 1 of 6:** 2 blocking findings and 8 more, all applied in a rewrite of the record:
    - the event set is named, and the departure from the 2026-10-22 rule is stated;
    - the opt-in's form and version, with no refusal of attach;
    - the opt-in is kept out of the table digest, through `module_entries`;
    - the field names, the rendered JSON and the duplicate rule;
    - only plain arguments may be declared;
    - the signal leak of `wb run`;
    - a list of unknowns, the spec passages this changes, and provenance.

    Its question about what a `SessionStart` hook can do was checked against `hooks.md`. Such a hook can set the environment of
    later shell commands through `CLAUDE_ENV_FILE`, so the rendered command removes that variable.
  - **Engine round 2 of 3.** It found that keeping the opt-in out of the table digest contradicts this plan's step A.3. Rejected
    for the record. Instead, the plan is amended for the owner's new approval: in the digest, a change to the store-wide opt-in would
    drop every relaxed key to `block` in every clone until a terminal rerender.
  - **Reviewer agent, exchange 2 of 6:** 2 blocking findings and 5 more.
    - **Applied in the record:**
      - the claim that a plain argument cannot write is corrected;
      - `wb doctor`'s launcher check covers the new form;
      - the per-clone file is not written by the installer alone;
      - settings version 5 is version 4 plus the opt-in;
      - the status-line key, an entry with no matcher, and the `hooks` capability;
      - checked against `hooks.md`: a `SessionStart` hook's JSON can end the turn or supply a prompt, so a declared hook prints plain
        text only.
    - **Its blocking point on drift is answered by amending the plan.** The amendments are:
      - in A.3, the opt-in, the output and a stopped call;
      - in completion criteria 2, 3 and 5;
      - in C, a note rather than a refusal, the settings version, the old record format, and the signal handling of `wb run` with
        `launch.py` added;
      - in E, the launcher check;
      - in F, the resume output.
  - The plan changed after its approval, so it needs the owner's new approval before A is accepted and committed.
  - **New approval:** the owner approved the amended plan again on 2026-12-22 at `ask`, region
    `7a1fdbc76626c77381d0a8592bc98bf3ab60e5305ff5d314ee421affa0a4246d`.
  - **Engine round 3 of 3,** on the final record: converged, no findings.
  - **Reviewer agent, exchange 3 of 6:** no blocking findings. Three points are left for one plan amendment after A's commit, with
    the owner's new approval:
    - **The process group.** "Stops its helper's process group" in point 10 and in C must not signal a group `wb run` did not create,
      and must not move a helper run at a terminal out of the foreground group. C's tests should pin both.
    - **A missing note.** E lacks a note for a rendered status line that the opt-in no longer names.
    - **Stale wording.** The Goal and A.3 still give the rendered command without `env -u CLAUDE_ENV_FILE`; criterion 3 is correct.

    Record point 10 is left as written: C reads it within those two limits.
  - **Accepted** by the owner at `ask`, through `wb run groundwork accept --digest 2785caacbe91671a0b939f59965eb2a5`. The record's
    sha256 before acceptance was `39853d12…`.
  - **The increment check refused at first**, because the acceptance had changed the record after the engine's last round. The
    owner extended the engine's bound from 3 to 4 at `ask`, and round 4, on the accepted record, converged with no findings.
  - **Committed** under `delegated`, after `wb increment-check`, with the plan file and the review files.
- **The amendment after A:** wording in the Goal and A.3, the process-group limits in C, and E's opt-in note. The owner approved
  it at `ask` on 2026-12-22, region `05c0f0d0f4101a09a04e9eb202d5b15f2dc70e192f6a094fd6264c76b6713b17`. It is committed with B.
- **Increment B:**
  - **Built in a scratch clone at `198c6dc`, tests first.**
    - `declarations.py` reads `hooks` (`ModuleHook`) and `status_line` (`StatusLine`), with every check of decision point 1, the
      first-party rule of point 2, and a plain argument only.
    - `layout.py` holds `ADVISORY_EVENTS` (`SessionStart`), reads `module_events` and a letters-only `status_line` key, and gives
      them through `module_hook_facts`. `layout.facts` is unchanged, because the harness packages' tests pin its shape.
    - `verify.py` needed no change: it already passes the real first-party flag.
  - **Beyond the decision:** three restrictions the decision does not name, all only narrowing, and stated in `module-contract.md` and
    `module-boundary.md`:
    - a harness module may declare neither field;
    - at most 8 entries in each list;
    - an event listed twice in `module_events` is refused.
  - **Specs written as built:**
    - `module-contract.md`, the field table and the optional-field sentence;
    - `module-boundary.md`, "Declaration schema";
    - `harness-modules.md`, the layout `hooks` row and "Hooks".
  - **Applied to the tree.** `layout.py` and `declarations.py` were put in place by atomic renames, `layout.py` first.
  - **Verification as run, in the tree:**
    - `test_declarations.py`, `test_layout.py`, `test_verify.py`: OK;
    - `wb check`: no problems;
    - `verify.verify_package` on `packages/workbench`, run by import: no problems.

    Because `Module` gained fields, `test_module_asks`, `test_request`, `test_package`, `test_firstparty` and `test_harnesses` were
    run in the scratch clone: OK.
  - **Against the code before B** (both modules stashed in the scratch clone), the final tests fail: declarations 34 failures and
    8 errors, layout 21 failures and 3 errors, verify 6 failures. The harness-module test fails on its own as well.
  - **Engine round 1 of 3:** the status-line key took digits, though the decision says letters only. Applied, test first.
  - **Reviewer agent, exchange 1 of 6:** one blocking finding, the same key, and six more.
    - **Applied:**
      - the refusal tests now prove that their own check fired, not the old unknown-field refusal;
      - a described argument with no level is tested alone;
      - the `unittest.main()` guard is moved to the end of all three files;
      - a `wb verify` test of `status_line`;
      - the "ship only" contradiction in the spec.
    - **Kept and recorded above:** the three narrowing restrictions.
    - **Noted for C:** `commands.py` and `enrollplan.py` parse every installed module as first-party, so C takes first-party status
      from the installed package and not from those parses.
  - **Engine round 2 of 3:** converged, no findings.
  - **Reviewer agent, exchange 2 of 6:** no blocking findings. Its F8, that the harness-module test could pass under the old refusal,
    is applied, and the test fails against the old code. Its F9, the note for the narrowing restrictions, is this record.
  - **Engine round 3 of 3,** on the final files: converged, no findings.
  - **Committed** under `delegated`, after `wb increment-check`, with the plan file and the review files.
- **Increment C, in progress:**
  - **Built in a scratch clone at `a0980a3`, tests first.** The new tests failed without the code: in `test_launch.py`, the stop
    tests; the selection, render and record tests; and, in `test_rerender.py`, 9 of its 10 attach and rerender tests.
    - **Signals:** `launch.py` starts the helper with `subprocess.Popen` so that it can stop it.
    - **Settings:** version 5 with `status_line`.
    - **Rendering:** `harnessplan.module_entries`, and `render_permissions` with `module_entries`.
    - **The record:** `module_entries` is written only when there is an entry.
    - **Staging:** `harnessstage.stage` reads the opt-in, and takes the first-party package names from `attach.py` and
      `preview.py`. `install.py` needed no change.
  - **Outside the plan's list.** The owner said yes on 2026-12-22 to `preview.py` and six test files, and the amendment lists them.
  - **Verification in scratch,** before the security review's fixes:
    - all eight files C names, the six more, `test_permissions.py`, `test_command_gate.py`, `test_preview.py` and
      `test_doctor.py` pass;
    - `test_run.py` has one failure, which is also there at `a0980a3`: `reviewrecords.py` names a module command. It is on the
      owner's todo list.
  - **The security review.**
    - **Asked, and agreed:** the owner said on 2026-12-22 to run it on a copy before C's commit.
    - **The run:** the `security-reviewer` agent ran it on a copy, run `hook-rendering-c`. Its first start stopped without a run name
      and did nothing.
    - **Findings:** no Critical or High.
      - Medium 1: away from a terminal the helper ran in a session of its own, so a kill of the caller's group did not reach it.
      - Medium 2: a rendered entry found its command by name alone when it ran.
      - Three Low ones: a copy left by a signal noted before the helper starts; a group member that outlives the leader; and
        `launch_captured` signalling a group after its leader is reaped.
    - **The owner's choices, on 2026-12-22:** keep the helper in the caller's group, and add `--provides` to the rendered command.
    - **The decision:** decision `2026-12-22-rendered-module-entries-name-their-capability-and-stop-only-the-helper` was written and
      accepted at `ask`, with digest `e4cef0f83e0ff9eef11f7ec7cff6da8d`. The record it supersedes has its status line changed.
    - **The plan:** amended to match, for the owner's approval again.
  - **Approved again:** the owner approved the amended plan on 2026-12-22 at `ask`, region `8e934e84…`.
  - **The fixes, tests first,** each test failing before its fix:
    - **Launch:**
      - the helper now stays in the caller's process group, and only the helper is signalled;
      - a kill of the caller's group kills the helper;
      - a signal noted before the helper starts leaves no copy.
    - **`launch_captured`:**
      - it signals its group only while the leader is unreaped, waiting with `os.waitid` and `WNOWAIT`;
      - it kills a child that ignores `SIGTERM`.
    - **The rendered command** is `wb run --provides <capability> <command> <argument>`, and a declaring module with no unprefixed
      capability is refused.
    - The non-reaping wait was checked on macOS only. Linux is on the owner's todo list.
  - **The files** were copied into the tree, each atomically. `wb run` was run once after `launch.py` landed, and it worked. The
    tree's diff equals the tested scratch diff.
  - **Engine round 1 of 3:** one major finding, R1-F1, applied. The stop handlers did not cover the writing and the removal of the
    copy. They now cover the run from before the copy is written until it is removed, and a signal during the cleanup is only noted,
    then sent again. Four tests failed first.
  - **Reviewer agent, exchange 1 of 6:** recommendation "blocking findings".
    - F1 (blocking), applied: `launch_captured` swallowed a stop signal, so `wb check` went on to the next check. It now passes the
      signal on to itself after the cleanup. The test failed first.
    - F2, applied: `os.waitid` is missing on macOS Pythons before 3.13, and the project supports 3.11. There is now a fallback
      that reaps to see an exit and signals no group after that. Its test failed first, and the limit is in
      `trust-and-approval.md`.
    - F3, applied: R1-F1 had already closed these windows. The docstring now says that a `SIGKILL` leaves the copy.
    - F4, applied: attach now refuses more than 32 entries, or a module name over 64 characters, instead of writing a record its
      reader refuses. Two tests failed first.
    - F5, applied on the owner's word of 2026-12-22: `docs/specs/module-contract.md`, whose two rows say "rendered by increment
      C", is added to C's affected areas, and the amended plan is approved again.
    - F6, part applied:
      - applied: the `StopTest` docstring citation, and the note for a version-4 opt-in now checked at attach;
      - rejected: two "same bytes" tests, because the exact-byte gate rendering tests from before C still pass unchanged and pin the
        file without entries.
    - F7, applied: the spec now says that the opt-in never refuses an attach by itself.
    - Its question, no change: killing the group without a grace once both pipes close was already the behaviour at `a0980a3`.
  - **Engine round 2 of 3:** no meaningful changes. R2-F1 (minor), applied: the profile paragraph of `command-permissions.md` now
    names versions 3, 4 and 5.
  - **Reviewer agent, exchange 2 of 6:** no blocking findings.
    - N1, applied: `launch` now quiets the handlers before its return, so the cleanup cannot be cut short. No test: the window is a
      few bytecodes wide and timing-dependent.
    - N2, applied: the `SIGTERM`-ignoring captured-run test is skipped without `os.waitid`.
    - N3, kept as built: a checked `wb run` stopped by `SIGTERM` or `SIGHUP` leaves its attempt line without an outcome, as a killed
      process did at `a0980a3`. The level log already reads such a line as unfinished.
  - **Reviewer agent, exchange 3 of 6:** no findings.
  - **Engine round 3:** refused twice, with no round spent. The bridge reported `reply_too_large`: codex returned more than the
    bridge accepts. The first refusal came before round 2, and its retry ran that round. The second came on the final files, which
    reached the cap on retries of one failure, so the run stopped for the owner.
    - The owner said on 2026-12-22 to retry once more, and to add `module-contract.md` to C's affected areas (F5).
    - The retry ran round 3 of 3, with one major finding. R3-F1, applied: the hook acceptance criterion of `harness-modules.md` named
      only a hook shipped under `harness/<name>/`. It now also names the declared first-party hook and the opted-in status line.
  - **The bound:** extended from 3 to 4 at `ask`, which the owner confirmed (digest `ef0ab8bf7a919a84ee4f93b6fadf6645`).
  - **Reviewer agent, exchange 4 of 6,** on that fix: no blocking findings. Its note, kept as built: the criterion leaves out the
    installer's own gate hooks. That gap was there before C, and it is on the owner's todo list.
  - **Engine round 4 of 4,** on the final files: no meaningful changes. The review has converged.
  - **Verification as run,** on files byte-identical to the tree's:
    - `test_launch` 101 OK, `test_harnessplan` 93, `test_rendering` 88, `test_hook_render` 53, `test_rerender` 92, `test_attach` 76,
      `test_install_attach` 21, `test_settings` 130, `test_runner` 37, `test_owner_argument_run` 25, `test_incrementcheck` 45,
      `test_settingscmd` 46, `test_delegation` 121, `test_permissions` 30, `test_command_gate` 201, `test_preview` 17,
      `test_doctor` 98, all OK.
    - Beyond the plan's line, for the changed `launch_captured` and its callers: `test_checks` 29 OK and `test_approvalcmd` 50 OK.
    - `test_run` 27 with the one failure that is also there at `a0980a3`.
    - `test_settings` and the six version-change files ran before the last launcher fixes, which do not touch them.
    - `wb check` and `wb run code-work check`: no problems.
  - **A misstep, no effect:** one `decide` ran with the scratch clone as its working directory. It was refused there, before any
    write, and the clone was checked unchanged. It was then run from the project.
  - **Committed** under `delegated`, after `wb increment-check`, with the plan file and the review files.
- **Increment D:**
  - **Built,** tests first, in a scratch clone at `6f6fdc4`, then landed and checked byte-identical to the tree. One line per entry,
    `harnessplan.describe_entry`, names a hook or a status line, its module, the harness, a hook's event, matcher and timeout, the
    whole command line, and that a hook's output reaches the agent (a status line's is shown in the status line, rendered only on
    the opt-in). It is used by the approval display, the release-approvals preview, `wb preview install` and `attach`, and the
    `rerender` (`+`, `=` already recorded, `-`) and `upgrade` (`+`, `~`, `-`, `?`) previews. `Staged` carries the rendered entries.
    The spec's "What a preview shows" says it as built.
  - **Tests first:** the new tests failed before the code, except the no-entry line and the hostile-text test, which held already.
    Two fixture slips of my own were corrected. The regression tests added for the review fixes were not run against the code
    before those fixes.
  - **A wider run, on the owner's word:** `test_approve` 59 OK, and `test_marker_record`, whose one error showed that the upgrade
    preview read the installed declaration as bytes; it reads the record's data now, and says when the file is missing.
  - **The plan amended:** the reviewer found `workbench/harnessplan.py` missing from D's affected areas. The owner said to add it,
    and approved the plan again at `ask` (region `ebba74e9…`, digest `edf9aebf9cc674bff86d7d62b3164f41`).
  - **Engine round 1 of 3:** converged, one minor finding. R1-F1, applied: the upgrade preview's reason for an unreadable
    declaration could keep a lookalike letter; it goes through `ascii_text` now.
  - **Reviewer agent, exchange 1 of 6:** one blocking finding and seven more, all applied:
    - F1, blocking: an upgrade that drops a module its package no longer declares showed no removal of its entries, which the next
      rerender removes. The installed modules left out of the selection now have their entries as `-`;
    - F2: a long command line was cut at 129 characters; it is shown whole;
    - F3: the same as R1-F1;
    - F4: an unreadable installed declaration hid what the module declares now; its entries follow the `?` line as `+`;
    - F5: the rerender preview's `=` read as kept for a changed timeout or command; its legend says what `=` means instead;
    - F6: the spec's upgrade line now names `wb add`, a dropped module and `?`;
    - F7: the amendment above;
    - F8: tests for `build` passing the changes, the hash-mismatch branch, the new-module branch and the dropped module.
  - **Engine round 2 of 3** and **reviewer agent, exchange 2 of 6,** on the final files: no findings, and no blocking findings. The
    review has converged. Of the reviewer's two new notes:
    - N1, deferred to the owner's todo list: a dropped module stays in the manifest, so each later upgrade preview names its
      entries as removed again; telling that they are gone needs each clone's rendering record;
    - N2, kept as built: `describe_entry` doubles backslashes after `ascii_text`, the reverse of `_show`; the command is already
      checked to be ASCII with no backslash, so nothing prints differently.
  - **Verification as run,** on files byte-identical to the tree's: `test_request` 53, `test_firstparty` 58, `test_release_ask` 37,
    `test_installplan` 28, `test_preview` 17, `test_attach` 76, `test_attach_ask` 23, `test_rerender` 94, `test_upgrade_preview` 22,
    `test_upgradeplan` 84, `test_hook_render` 53, `test_harnessplan` 93, and `test_marker_record` 14, all OK; `wb check`: no
    problems.
  - **Missteps, no effect:** the copy script first ran from the old scratch clone and wrote seven older files into the tree; it was
    pointed at the new clone and every file copied again, and the tree's diff was checked equal to the tested one. The tree's
    `workbench/upgradeplan.py` was edited with the edit tools, because the command gate refuses its name in a shell command.
  - **Committed** under `delegated`, after `wb increment-check`, with the plan file and the review files.
- **Increment E:**
  - **Built,** tests first, in the scratch clone, then landed and checked byte-identical to the tree. `wb doctor` gives, under the
    area `module-entries`, the notes of E's outcome, naming the file (or the settings), the event, the matcher and the module but no
    command or argument. The launcher check reads the `env -u CLAUDE_ENV_FILE wb ...` form and the status line, as `status-line:`
    findings. The rendering record keeps `module_hooks`, what the harness takes from a module, only for a harness that takes one,
    and doctor reads it. The specs `harness-modules.md` and `harness-rerender.md` say it as built.
  - **The plan amended:** the reviewer's blocking finding showed that doctor could not tell what the attached harness takes. The
    owner chose, on my recommendation, to keep that in the rendering record rather than read the layout from the distribution
    (which `wb rerender` does not use). E's affected areas gained `rendering.py`, `harnessstage.py`, `test_rendering.py`,
    `test_hook_render.py` and `harness-rerender.md`, and its verification `test_rendering.py`, `test_hook_render.py` and
    `test_rerender.py`; the owner approved the plan again at `ask` (region `9abc478e…`, digest `d6a6755089921d93eccf5b0b581da3d7`).
    `rendering.py` and `harnessstage.py` were in C's security review; this adds only what the record keeps, not how a file is
    written, so no new review was asked about.
  - **Tests first:** the new tests failed before the code, except two launcher tests that check no false finding, which held
    already, and the end-to-end test for a harness that takes no entry, which passed early only because the area's name had not
    changed yet; the unit test for that case failed first.
  - **Engine round 1 of 3:** one major finding. R1-F1, applied: the status line was looked for only at `statusLine`; it is checked
    under the key the record names.
  - **Reviewer agent, exchange 1 of 6:** one blocking finding and six more:
    - F1, blocking, applied by the amendment: a harness that takes no module entry would give false "lacks" notes;
    - F3, applied: the `unittest.main()` guard of `test_doctor.py` moved to the end;
    - F4, applied in the docstring; the area list of `command-permissions.md` deferred to the owner's todo list;
    - F5, applied: the areas are `module-entries` and `status-line`, with their own report counts;
    - F6, applied: names shown whole;
    - F7, applied: the spec says the opt-in notes name the settings;
    - F2, deferred to the owner's todo list: doctor reads every installed module as first-party, which `wb verify` makes
      unreachable by reading.
  - **Engine round 2 of 3:** no findings. **Reviewer agent, exchange 2 of 6:** no blocking findings; N1 (an old record's entries
    called no longer declared) and N3 (opt-in names shortened) applied, N2 (the facts are those of the last render) stated in the
    spec, N4 kept (the unit test covers it).
  - **Engine round 3 of 3** and **reviewer agent, exchange 3 of 6,** on the final files: no findings, and no blocking findings. The
    review has converged. The reviewer's one note, that the `entry_findings` docstring lags the code on a record without
    `module_hooks`, is deferred to the owner's todo list, since a fix would need a round past the bound.
  - **Verification as run,** on files byte-identical to the tree's: `test_doctor` 118, `test_rendering` 90, `test_hook_render` 53,
    `test_rerender` 94, all OK; `wb check`: no problems. Not run: test files beyond E's line, such as `test_attach` and
    `test_preview`; only the test layouts carry module hooks before F.
  - **Committed** under `delegated`, after `wb increment-check`, with the plan file and the review files.
- **Increment F:**
  - **Built,** tests first, in a scratch clone at `6f6fdc4` holding D and E, then applied in one scripted pass and checked
    byte-identical to the clone:
    - the Claude layout gains `"module_events": ["SessionStart"], "status_line": "statusLine"`;
    - `code-work` declares the `SessionStart` hook, matcher `compact`, timeout 30, running `resume`;
    - `safe-git` gains the plain argument `advise` and declares it as its status line. It reads `context_window.used_percentage`
      with the standard JSON reader (the kit's strict one refuses fractions), and above 60 runs one `git status` by the helper's
      rules, after the repository's configuration and index and a listing of every scope show nothing `status` would start.
      `run()` now reads `GIT_TIMEOUT` when called, so `advise` bounds each call to 5 seconds and puts the bound back.
  - **Tests first:** the 14 first advise tests errored before the code; each later fix had a test that failed first. The
    resume-never-JSON test passed at once: `resume` already printed plain text.
  - **A departure, kept on purpose:** the advice follows the whole percentage the line shows, so a value above 60 and below 61
    gives no `/compact` line, where completion criterion 5 and the decision say "above 60". It came from the security review's
    minor point that 60.0000001 showed "context 60%" with the advice; `safe-git.md` states it.
  - **The security review,** on the owner's word of 2026-12-22, by the `security-reviewer` agent on copies, six exchanges, the cap.
    Its first start stopped for want of a run name and did nothing.
    - Round 1: M1 (Medium), a cancelled run left `git status` running for good on a named pipe; L1, a filter from the owner's
      own configuration ran; L2, the lazy-fetch guard rested on one variable; L3, assume-unchanged files read as clean; minor
      points. The owner chose for L1 that a clean or process filter in any scope checks nothing. M1 (signal handlers), L1, L2 and
      the minor points were applied; L3 and the input's missing time bound are stated limits.
    - Round 2: N1, a signal during the restore escaped; N2, a signal right after `git` starts leaks it; N3, the listings have no
      size bound; N4, the spec's `SIGKILL` sentence was wrong. On the owner's word N1, the 1 MiB cap on the new listing and N4
      were applied; N2 and the older listing are stated limits and on the owner's todo list.
    - Rounds 3 to 5: A, the handler could raise twice; B, a stale docstring; C, a signal during the install lost an original
      handler, and a handler set outside Python broke the restore. All applied on the owner's word, each with a test that
      failed first.
    - Round 6: no Critical, High or Medium. D, a `SIGINT` during the install before its own handler is in, ends with a traceback;
      the owner chose to state it as a limit, since a fix would need a look past the cap.
  - **The owner's steps,** on 2026-12-22 and 2026-12-23: `wb release-approvals` at `ask` (digest `2f2247f9…`, 15 approvals;
    the four records it replaced were removed through `wb run safe-git remove` on the owner's approval), `wb upgrade`, the
    opt-in (`"status_line": "workbench/safe-git"`, version 5) and `wb rerender`. The removal of the hand-pasted user-level hook
    and the session restart were not yet confirmed when F was committed; G checks them.
  - **The plan approved again,** at `ask`, after the upgrade changed `code-work`'s declaration (region `9abc478e…` unchanged,
    digest `fe3f97b3…`), and again after the amendment that adds `test_codework_module.py` to F's affected areas, on the owner's
    word of 2026-12-23 (region `a0905d6e…`, digest `9212d885…`).
  - **Engine:** round 1 was refused three times with `reply_too_large` and no round spent: once on all 25 paths and once on the
    12 files, which reached the retry cap; on the owner's word it was retried and ran. Round 1 of 3 converged, no findings. The
    shipped approvals and the `.workbench/` files are left out of its list and go in a commit of their own, as F's evidence
    allows; three of the `.workbench/` files are byte-identical to the package files.
  - **Reviewer agent, exchange 1 of 6:** one blocking finding and six more. F1 (blocking), F2, F5 and F7, stale or missing lines in
    `code-work.md`, `safe-git.md` and `docs/development.md`, applied; F3, the departure above, recorded; F4, the module test outside
    F's affected areas, added by the amendment; F6, a submodule test whose recorder could not fire, deferred to the owner's todo
    list, since a package edit needs another release.
  - **Reviewer agent, exchange 2 of 6:** no blocking findings. Its one new point, that the spec overview names only one
    `git status` for `advise`, is deferred to the owner's todo list.
  - **Verification as run:**
    - in the scratch clone, on files byte-identical to the tree's: `claude` 34 OK (12 skipped), `code-work` 410 OK (2 skipped),
      `safe-git` 739 OK at the final code; the advise tests 24 OK with `-W error::ResourceWarning`; `verify_package` by import:
      accepted, with both entries read;
    - the root tests of B to E (29 files, including `test_approve`): OK, but `test_run` keeps the one failure that is also on the
      committed tree (`reviewrecords.py`), now on the owner's todo list; they ran before the helper-only security fixes;
    - after the owner's steps: `.claude/settings.local.json` holds the `statusLine` and the one `SessionStart` group beside the
      two gate groups; `wb doctor` gives no module-entry or status-line note (its two problems are unknown `kb` keys in the
      owner's settings); `wb check`: no problems.
  - **Missteps, no effect:** a `git` loop over package paths was refused by the command gate and run as separate calls; one test
    of A first checked the wrong window and was rewritten before the fix.
- **G, the live walk-through (Claude Code 2.1.357):**
  - **Compaction 1, session not restarted since the global entry was removed:** the rendered hook ran on `/compact`; the agent
    received the resume text (plans under way from their headers and increment headings, then the step to run
    `wb plan-status` and read the Result first), but twice. On disk, `~/.claude/settings.json` holds no `SessionStart` entry and
    `.claude/settings.local.json` holds one group, so the second copy is taken to be the hand-pasted entry the unrestarted
    session still held.
  - **Compaction 2, after the restart:** the rendered hook ran on `/compact` and the agent received the same resume text once,
    which is consistent with the second copy having come from the stale entry.
  - The plans read `Proposed` in the text because it reads the `Status:` header; that matches the spec.
  - **Status line, after the restart:** the owner read `context 8%`, the bare line below the threshold, as the spec says.
  - **Status line above 60%:** the session was far below it, so the agent piped `{"context_window":{"used_percentage":75}}` into
    `wb run --provides commit safe-git advise`, the status line's command without its `env -u CLAUDE_ENV_FILE` prefix, from the
    tree with one changed file (the plan). It printed `context 75% - tree not checked`. The owner's global git configuration
    defines the git-lfs clean and process filters (`filter.lfs.clean`, `filter.lfs.process`), and that alone is enough to give
    this: a clean or process filter in any scope is read as not checked, as the spec says and as the owner chose in F's
    security review. On this machine the line therefore never reaches `uncommitted changes` or `tree clean`; those two lines
    are shown by the advise tests only.
  - **Departure from step 2:** the owner read the live status line only below the threshold, and the clean-tree reading above
    60% could not show the `/compact` line here, so the plan's headline behaviour was not seen live. The owner chose to
    record `tree not checked` as G's result, leave the git configuration as it is, and defer to a later plan a way for the
    owner to name trusted filters. The clean-tree reading is taken after G's commit and recorded at the plan's close.
  - **`wb doctor`, at `36d3389` with the plan changed:** exit 1, the same as after F: its two problems are the unknown `kb` keys
    in the owner's settings, the risks are the owner's `ask` and `delegated` levels, and it gives no module-entry or
    status-line note.
  - **Specs (step 3):** `safe-git.md` said that no end-to-end run in a live session had been done and that a live run was
    G's; both are replaced by the live run as seen. `code-work.md`'s F entry now records the live `/compact`. No other
    sentence of a spec was contradicted.
  - **Not done in G:** `docs/development.md` describes the status line's `/compact` advice without saying that a global
    clean or process filter, such as git-lfs, makes it read `tree not checked`; it is outside G's affected areas and is
    deferred.
  - **Changed files:** the plan, `docs/specs/safe-git.md`, `docs/specs/code-work.md`.
  - **Committed** as `7c10e7a`, on the owner's word.
- **Close, at `7c10e7a` with a clean tree:**
  - **Clean-tree reading:** `git status --porcelain` printed nothing, and the same 75% input given to
    `wb run --provides commit safe-git advise` printed `context 75% - tree not checked`, as G found.
  - **The whole-plan confirmations:**
    - The hand-pasted entry is gone: `~/.claude/settings.json` names no `SessionStart`.
    - The rendered entry ran: one `SessionStart` group is in `.claude/settings.local.json`, and its text arrived at G's
      compactions.
    - `wb check`: no problems.
    - `wb doctor`: exit 1, so it is not clean. Its two problems are the unknown `kb` keys in the owner's settings, which this
      plan did not touch. Its risks are the owner's levels, and it gives no module-entry or status-line note.
  - **Reruns:** each increment's recorded verification stands, because G changed no code.
