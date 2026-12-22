# First-party modules declare advisory hooks and a status line, and the installer renders them

Status: Superseded by 2026-12-22-rendered-module-entries-name-their-capability-and-stop-only-the-helper
Date: 2026-12-22

## Context

A hook that a module needs is pasted by hand today. The compaction resume hook (`wb run code-work resume`, a `SessionStart` hook with
the matcher `compact`) sits in the owner's user-level `~/.claude/settings.json`, on each machine. The status-line advisor, which would
say when a compaction is cheap, was left unbuilt for the roadmap candidate `workbench-v1#module-hook-rendering`. Plan
`2026-12-22-module-hook-rendering` builds that candidate.

These constrain the choice:

- **The per-clone file is the rendered permissions file.** `.claude/settings.local.json` holds the rendered permission rules and
  the two hooks the installer owns, the edit gate and the command gate (`harness-modules.md`). While the file differs from its
  rendering record, every relaxed key reads `block`, and a rerender carries only its `allow` rules forward. An entry made beside
  the rendering is therefore not possible; an entry must be part of it.
- **Which file wins.** Claude Code merges hooks from every settings file, but a single-value key such as `statusLine` is taken from
  the highest file that sets it, and the per-clone file is above the user's. A rendered status line therefore replaces the owner's.
- **The role rule.** A hook that decides or records for the owner must sit where the project cannot reach. A hook that only advises
  costs at most a worse suggestion when it fails or is changed. This was reasoned with the owner on 2026-11-05 and is decided here.
- **What a `SessionStart` hook can do.** Its output is added to the agent's context. It can also write `export` lines to the file
  named by `CLAUDE_ENV_FILE`, and Claude Code applies them to every shell command it runs later in the session. That second effect
  changes what later commands do, so it is not advice.
- **The rejected alternative of 2026-10-22.** Decision `2026-10-22-installer-owns-the-edit-gate` rejected "a hook the module ships",
  because a module that could name any command at every tool call would widen what the approval of that module covers. The same
  decision keeps tool names out of the installer: a harness is added by data.
- **The current spec.** `harness-modules.md`, "Hooks", says a module's hooks "ship only as files under `harness/<name>/`, are listed
  under `ships`", and lists the edit gate, the agent gate and the command gate as the only hooks the installer renders. This record
  changes both statements; the plan's increments B and C edit that spec to match.
- **What the code-work helper may do.** The `code-work` helper starts no program and holds no git code (`code-work.md`,
  `safe-git.md`). `safe-git` runs `git` under its own rules ("How it runs git").
- **The owner's settings are one file for every project.** `settings` in the guarded store, versions 1 to 4 today
  (`workbench/settings.py`).

## Decision

1. **The declaration.** A module's manifest may hold two new fields.
   - `hooks`, a list of entries of exactly the fields `harness`, `event`, `matcher` (optional), `timeout`, `command` and `argument`.
     For example: `{"harness": "claude", "event": "SessionStart", "matcher": "compact", "timeout": 30, "command": "code-work",
     "argument": "resume"}`.
   - `status_line`, a list of entries of exactly the fields `harness`, `command` and `argument`, at most one per harness.

   The checks, each refusal naming the module and the field:
   - `harness` is a harness name (the name of a module of type `harness`, as a string; whether it is installed is checked at attach).
   - `event` is one of the advisory events of point 3.
   - `matcher` is 1 to 64 characters of ASCII letters, digits, `_`, `-` and `|`.
   - `timeout` is a whole number of seconds from 1 to 60.
   - `command` is one of the module's own `commands`, and `argument` one of its `arguments`. The argument is a plain one: it is in
     none of the command's `owner`, `asks`, `levels` and `describes` lists. So an argument that is owner-run, asks or carries a level
     cannot be declared. A plain argument may still write the module's own records or reach a network (`todo add`, `review-plan`);
     what covers that is the first-party rule of point 2 and the approval display of point 6, not this check.
   - Two `hooks` entries with the same `harness`, `event` and `matcher` are a duplicate, and two `status_line` entries with the same
     `harness` are a duplicate.
   - An unknown field, a wrong type and an empty list are refused.
2. **First-party only.** Only a module of the first-party package may declare either field. A declaration in another package is
   refused by `wb verify` and at attach. Entries from other packages are a later candidate.
3. **Advisory events only, and the installer holds that list.** The workbench holds one fixed set of advisory events, today
   `SessionStart` alone, because whether an event can decide is a safety rule that a package's data must not widen. This departs, for
   this one list, from the 2026-10-22 rule that the installer holds no tool name. The harness layout's `hooks` object gains two fields:
   - `module_events`, a list that may hold only events of that set: the events this harness accepts from a module;
   - `status_line`, the settings key that holds a status line (for Claude, `statusLine`), or absent for none.

   The `status_line` key is a single top-level key of letters only, and not the layout's `settings_key` or a key of the permission
   lists. Module entries are rendered only for a harness module that provides `hooks`, as the edit gate is. A declared event the
   harness's `module_events` does not list, and a `status_line` entry for a harness with no `status_line` key, are refused at attach. An event joins the fixed set only by a later decision showing that the harness acts on none of its output
   as a decision about a tool call, a prompt or a permission, and that it changes nothing that later commands read.
4. **The launcher form and its environment.** The rendered command is `env -u CLAUDE_ENV_FILE wb run <command> <argument>`, with `wb`
   found as the gates' rendered commands find it. Removing `CLAUDE_ENV_FILE` keeps a `SessionStart` hook from setting the
   environment of later shell commands. The helper that runs is the one the owner pinned, and the entry holds no path to a module's
   file. The helper receives the harness's standard input, which `wb run` already passes on. `wb doctor`'s check that `wb` is found on
   `PATH` and is the guarded store's launcher covers this form and the status line, as it covers the gates.
5. **The rendered JSON.** A hook entry is added to the layout's `settings_key` object under its event, beside the gates' entries,
   which are unchanged: `{"SessionStart": [{"matcher": "compact", "hooks": [{"type": "command", "command": "env -u CLAUDE_ENV_FILE wb run
   code-work resume", "timeout": 30}]}]}`. Entries of several modules for one event are listed in the order of the modules' names. A
   status line is the top-level `{"statusLine": {"type": "command", "command": "env -u CLAUDE_ENV_FILE wb run safe-git
   <argument>"}}`. An entry with no matcher has no `matcher` key.
6. **A hook's output is plain text, and it is data.** A `SessionStart` hook's JSON output can end the turn (`continue`), supply the
   first user message of a `-p` session (`initialUserMessage`), watch files and reload skills. So a declared hook's helper prints
   plain text only, never a JSON value, and each declaring module's tests pin that. A hook's output reaches the agent as context.
   The module's approval display and the previews say, for each entry, which event runs it, the command it runs, and that its output
   reaches the agent.
7. **The status line is the owner's opt-in.** Settings version 5 is version 4 with one optional entry added,
   `"status_line": "<package>/<module>"`, naming the module whose status line a clone receives; everything version 4 holds, version 5
   holds the same way. With no entry, no status line is rendered.
   - A clone whose project does not have that module, or whose module declares no status line for the harness, receives no status
     line, and attach and rerender print a note. Attach is never refused for it.
   - In a settings file of version 4 or older the entry is an unknown entry, ignored with a note as now, so no status line is rendered.
   - A value that is not a string naming a first-party module in that form is a settings problem: it is ignored with a note, and no
     status line is rendered.
8. **The rendering record.** The entries are rendered into the per-clone settings file at attach (also through `wb install`) and by
   `wb rerender`. The file's hash in the rendering record covers them, so a hand edit is a difference, as for the gates. The record
   gains a list `module_entries`, one item per rendered entry naming its module, its kind (`hook` or `status_line`), and its event
   and matcher, for `wb doctor`. The opt-in does not enter the table digest, so changing it does not drop any key to `block`; `wb
   doctor` and `wb preview rerender` say the rendering is behind. A record of the format before `module_entries` reads as one with no
   entries, so existing records do not go stale. `wb upgrade` writes no harness file; it says the rendering may be behind, as now.
9. **The deny.** A rendered entry turns on the deny rules that protect `.claude/settings.local.json` and `.git/info/exclude`, as the
   two gates do now.
10. **A stopped call leaves nothing behind.** Claude Code cancels a status line that is still running when the next update comes,
    and how it cancels is unknown (below). Every `wb run` writes a private copy of the helper into the guarded store and removes it in
    a `finally` block, which a default `SIGTERM` skips. So `wb run`, when stopped by `SIGTERM`, `SIGINT` or `SIGHUP`, stops its helper's
    process group and removes its copy, and a test pins it before any status line is rendered.
11. **The first two entries.** `code-work` declares the resume hook (`SessionStart`, matcher `compact`, timeout 30). `safe-git`
    declares the status line: a plain argument of its command that prints the `/compact` line when `context_window.used_percentage`
    is above 60 and the working tree is clean, prints a short line otherwise, always exits 0, and runs `git` by the rules of
    `safe-git.md`.

## Alternatives considered

- **A hook the module ships as a file, rendered by its path** (the first wording of the candidate, and the current spec). The entry
  would hold a path into the project's `.workbench/` copy, and the bytes would be pinned only if the installer added a second pinning
  route for hook files. Rejected for the declared command, which reuses the pins, the approval and `wb run`.
- **The same as the rejected 2026-10-22 alternative.** That alternative put a module's command at every tool call, where it decides.
  This decision allows only events the installer lists as advisory, only for first-party modules, only plain arguments, and only
  through a declared, pinned command with `CLAUDE_ENV_FILE` removed. The edit gate and the command gate stay the installer's.
- **The advisory events as harness data alone.** It would keep the installer free of event names, but a harness package could then
  list a deciding event. Rejected for the fixed set of point 3.
- **Every event a harness offers.** A `PreToolUse` or `PermissionRequest` hook decides. Rejected by the role rule.
- **A `SessionStart` hook with its environment file.** Rejected: it changes later commands, so it is not advice.
- **Entries from any module.** A third-party module's `SessionStart` hook would put its text into the agent's context at each matching
  session start. Rejected for now; the owner may take it up as a later candidate.
- **The status line rendered always, or chosen in the project.** Always would replace the owner's user-level status line without a
  choice. A project file could be written by the agent. Rejected for the guarded store's settings.
- **The opt-in in the table digest.** A change to it would drop every relaxed key to `block` in every attached clone until a terminal
  rerender. Rejected for a record field that `wb doctor` reads.
- **Refusing attach when the opt-in's module is missing.** The settings are one file for every project, so this would refuse attach
  in every project without that module. Rejected for a note.
- **`wb upgrade` writing the harness file.** It would cross the split of decision `2026-10-27-rerender-is-terminal-only`, since a
  rewrite of the file carries `allow` rules forward. Rejected; the owner runs `wb rerender`.
- **The advisor in `code-work`.** Its helper is specified and tested to start no program. Rejected for `safe-git`.
- **Keeping the hand-pasted user-level hook.** It works, but must be pasted on every machine, and it is invisible to the approval
  and to `wb doctor`. Rejected; the rendered hook replaces it, and the owner removes the hand-pasted one so that it does not run twice.

## Consequences

- The owner stops pasting the resume hook on each machine, and a new advisory hook reaches every clone through the same approval.
- The installer gains a write of code that runs into a file the harness reads; its security review is asked about in the plan.
- The installer now holds one list of event names, the advisory set.
- A fault in the rendering of the shared file can make every relaxed key read `block`, or lose a rule; the tests pin the rules and
  the gates' entries byte for byte.
- A rendered status line replaces the owner's user-level one in that clone; that is why it is an opt-in.
- Every matching session start runs a first-party helper whose output the agent reads. Its output is data, but a fault in it
  misleads the agent until the next session start.
- A rerender, which only the owner runs in a terminal, is needed after an upgrade that changes a declaration, and after a change to
  the opt-in.
- `wb run` gains signal handling (point 10), which every command run through it shares.
- A `SIGKILL` still leaves a copy; nothing sweeps `bin/run/` today.
- `harness-modules.md`, "Hooks", no longer holds as written; the plan changes it.
- Plan `2026-11-03-module-conformance-levels-and-hooks`, increment C, steps 3 and 4, must be revised against this record before
  that plan is approved.

## Unknowns, observed in the plan's increment G

- How Claude Code cancels an in-flight status line (a signal, and which one), and so whether point 10's handling is reached.
- Whether the hook's and the status line's `PATH` finds `wb` when Claude Code was not started from a shell, as for the gates.
- That a hook and a status line in `.claude/settings.local.json` run, in a trusted folder, on the installed version.
- That `env -u` is available as written on both systems the owner uses (macOS and Linux).

## Evidence

- **Claude Code's documentation**, under `https://code.claude.com/docs/en/`, retrieved 2026-12-22 with `curl` 8.7.1 and hashed as
  fetched (SHA-256), at commit `fe6ef59`, with Claude Code 2.1.356 installed. The hashes equal those recorded the same day in
  `code-work.md`:

  | page | hash |
  |---|---|
  | `hooks.md` | `f6820567253f00461f5220ce718e20b1e4453e4df9e3682614441ad657dc6ab8` |
  | `statusline.md` | `4a7bfc654fd044780aeafca029090d70338ca6ef59ac9aa61e0174769dd95edc` |
  | `settings.md` | `2bcfa3922abd19838dec8831c74c210ea5de6efcb87bfa62c9a132efd97da9ce` |
  | `settings-reference.md` | `4f566b6ea6aadef65e8801afcfb2e6127142118e22a155267bac472fe6607f17` |

  What they say:
  - **The status line's input.** It "receives JSON session data on stdin". `context_window.used_percentage` is "Pre-calculated", and
    "In a local session, `used_percentage` is `total_input_tokens` as a percentage of your auto-compact window, or of
    `context_window_size` when auto-compact is off"; before v2.1.336 it was a percentage of `context_window_size`. It "may be `null`
    early in the session".
  - **How often it runs.** It runs once at session start and on update triggers, among them a new assistant message and the end of
    `/compact`. "Claude Code debounces updates at 300ms", and "If a new update triggers while your script is still running, Claude Code
    cancels the in-flight script." The pages do not say how it cancels.
  - **Its failures.** Its output shows "only after the script exits with code 0"; a non-zero exit or no output leaves it blank. The
    `statusLine` entry has no timeout field.
  - **Which file wins.** "Settings precedence, highest first: managed settings, command line, project local, shared project, user."
    `statusLine` may be set in "Any file".
  - **Hooks.** For a command hook, "input arrives on stdin". The `SessionStart` matchers are `startup`, `resume`, `clear`, `compact`
    and `fork`; `compact` is "Auto or manual compaction". A `SessionStart` hook may return `additionalContext`, and "SessionStart
    hooks have access to the `CLAUDE_ENV_FILE` environment variable, which provides a file path where you can persist environment
    variables for the shell commands Claude runs later in the session." Every event accepts the universal JSON fields: "`continue`
    ... If `false`, Claude ends its turn after the hook runs". A `SessionStart` hook may also return `initialUserMessage`, "used as the
    first user message in non-interactive mode with the `-p` flag and in Agent SDK, VS Code extension, and cloud sessions", and
    `sessionTitle`, `watchPaths` and `reloadSkills`.
  - **Trust.** An interactive session "holds back hooks from every settings file" until the workspace trust dialog is accepted, and
    the status line "runs under the same workspace trust rule as hooks in settings files". A "`-p` or SDK session" is different:
    Claude Code "never shows the dialog and treats the folder as trusted", so settings-file hooks run in a folder never trusted.
    For this decision, that means a rendered hook also runs in a `-p` or SDK session in an attached clone. It runs only the pinned
    helper the owner approved. The entry is in the per-clone file, which is untracked and excluded, so a repository's own commits
    cannot add one. That file is not written by the installer alone: Claude Code adds `allow` rules to it, and the owner may edit it.
    The deny rules stop the agent's file tools but not a shell, so a shell write to it by the agent changes what runs, as it already
    can for the gates. A status line has no use in a `-p` session.
  - **One switch.** `disableAllHooks` turns off hooks and a custom status line at once.
- **Standard input through `wb run`.** `workbench/commands.py` reaches `launch.launch`, which leaves standard input inherited, read at
  commit `fe6ef59`. A test of the plan's increment C pins it.
- **The private copy.** `workbench/launch.py` writes the helper's private copy under the guarded store's `bin/run/` and removes it in
  a `finally` block; it sets no signal handler. Read at commit `fe6ef59`.
- **The owner's settings.** `workbench/settings.py` accepts versions 1 to 4 and reports an entry it does not know as "an unknown
  entry ..., which is ignored". Read at commit `fe6ef59`.
- **The cost of a `wb run` call.** On 2026-12-22, at commit `fe6ef59`, on this macOS machine with Python 3.15.0, the owner ran
  `wb run code-work plans` 20 times under `/usr/bin/time -p`. The median wall time was 0.12 seconds, both middle values being 0.12.
  That is below the 300 ms debounce, so a status line through `wb run` costs about one launcher call per update. The `git` call
  adds to that, and it is measured with the advisor.
