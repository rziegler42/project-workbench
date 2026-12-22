# A rendered module entry names its module's capability, and a stopped `wb run` stops only its helper

Status: Accepted by Robert Ziegler <25854477+rziegler42@users.noreply.github.com> on 2026-12-22
Date: 2026-12-22

## Context

Decision `2026-12-22-modules-declare-advisory-hooks-and-a-status-line` lets a first-party module declare an advisory hook and a status
line, which the installer renders into the per-clone settings file. Two of its points did not hold up in the security review of plan
`2026-12-22-module-hook-rendering`, increment C, run on a copy before that increment's commit:

- **Point 4, the rendered command.** It is `env -u CLAUDE_ENV_FILE wb run <command> <argument>`. `wb run` finds the command by its
  name among every installed module (`commands.resolve`), and command names carry no package. When the first-party module that declared
  the entry is dropped or replaced by `wb upgrade`, which writes no harness file, the entry stays until a rerender. Until then it runs
  whatever installed and pinned module declares the same command name and plain argument, which can be a third-party one, and its
  output reaches the agent at each session start. That walks around point 2, the first-party rule, at the time the entry runs.
- **Point 10, a stopped call.** It says that `wb run`, when stopped, "stops its helper's process group". As built, that meant
  starting the helper in a session of its own whenever none of its standard streams is a terminal, which is always so for a hook and
  a status line. A test killed the caller's process group with `SIGKILL`: at commit `a0980a3` the helper died with it, and with the
  new session it ran on, orphaned. If Claude Code cancels a status line or times out a hook by killing the process group, which is
  not documented (point 10's "Unknowns" there), the helper would outlive the cancel and the declared timeout, and a status line that
  updates often would leave helpers running.

The owner chose, on 2026-12-22, to bind the rendered command to the declaring module's capability, and to keep the helper in the
caller's process group. Both change what an accepted record says, so they are this new record. Every other point of
`2026-12-22-modules-declare-advisory-hooks-and-a-status-line`, points 1 to 3, 5 to 9 and 11, stands as written there, with its
alternatives, consequences, unknowns and evidence.

What the code gives to work with, at commit `a0980a3`:

- `wb run --provides <capability> <command> <argument>` refuses, and runs nothing, unless the module that declares the command
  provides that capability, read from the declaration whose hash was just compared with the recorded one (`commands.resolve`).
- Only a first-party module may provide a capability without a package prefix: `wb verify` refuses an unprefixed capability in any
  other package ("the unprefixed capability ... is reserved"). `code-work` provides `plans` and `safe-git` provides `commit`.
- `launch.launch_captured` already starts its helper in a session of its own, reads its output and kills its process group at the end.
  It is not the path of a hook or a status line, which run through `launch.launch`.

## Decision

1. **The rendered command names a capability.** It is `env -u CLAUDE_ENV_FILE wb run --provides <capability> <command> <argument>`.
   `<capability>` is the first, in sorted order, of the capabilities the declaring module provides that carry no package prefix. A
   declaring module that provides none is refused at attach, so it cannot have an entry rendered. For the two entries of point 11
   there, the lines are `env -u CLAUDE_ENV_FILE wb run --provides plans code-work resume` and `env -u CLAUDE_ENV_FILE wb run
   --provides commit safe-git <argument>`.
   - So a stale entry, left by an upgrade that dropped its declarer, runs only a module that provides that unprefixed capability, which
     is a first-party one, and with none it is refused and runs nothing.
   - The capability is checked against `[a-z0-9][a-z0-9._-]{0,63}` before it is put in the command line, as the command and the
     argument are. The rendered JSON of point 5 there takes this command in place of the old one, and is otherwise unchanged.
   - `wb doctor`'s launcher check of point 4 there covers this form.
2. **A stopped `wb run` stops only its helper.** `launch.launch` starts the helper in the caller's process group, as before this plan,
   whether or not a terminal is attached.
   - When `wb run` receives `SIGTERM`, `SIGINT` or `SIGHUP` while its helper runs, it sends `SIGTERM` to the helper alone. If the helper
     is still running after a short grace (2 seconds), it sends `SIGKILL` to the helper alone. It then reaps the helper, removes the
     private copy, and returns 128 plus the signal's number.
   - The helper is signalled only while it is not yet reaped, so its process ID is still this run's.
   - A signal that was ignored when the run began stays ignored. The handlers are set only on the main thread and put back afterwards.
   - A signal noted before the helper has started is acted on once it has, or, if it never starts, is sent again to `wb run` only
     after the copy is removed.
   - A caller that kills the whole process group kills the helper with it, as before this plan.
3. **`launch_captured` keeps its own session.** On a stop signal it stops its helper's process group, as it does at the end of every
   run. Before it signals that group it waits for the leader without reaping it, so that the group's ID is still this run's, and it
   then reaps the leader.

## Alternatives considered

- **Keep the helper's own session, and accept the escape.** It would stop the helper's children on a signal to `wb run`, but an
  orphaned helper outlives a harness that kills the group, which a status line that updates often makes likely to repeat. Rejected by
  the owner.
- **A new process group in the caller's session.** A group kill of the caller's group does not reach it either, so it has the same
  escape.
- **Accept the name lookup, and rely on a rerender and on `wb doctor`.** A stale entry would run another module's command for as long
  as nobody rerenders, and its output reaches the agent. Rejected by the owner.
- **A new option of `wb run` that names the package and module.** It would bind the entry more tightly than a capability, but it adds
  a form to the launcher and to the command gate's reading of `wb run`. `--provides` exists, is read by the gate, and the first-party
  rule already reserves unprefixed capabilities, so the capability is enough to keep the entry to a first-party module.
- **Render the module's prefixed capability.** A first-party module's capabilities are unprefixed, so there would be none to render.

## Consequences

- The rendered entries are longer by `--provides <capability>`, and a first-party module that declares an entry must provide at least
  one unprefixed capability. The two modules of point 11 there do.
- A stale entry after an upgrade either runs the first-party module that now provides that capability and declares that command, or is
  refused with a line on standard error, until the owner rerenders.
- A program that the helper starts, and that outlives the helper, is not stopped by a signal to `wb run` alone, unless the helper stops
  it itself. A helper that starts a program bounds it by its own time limit (the `safe-git` advisor does, by the rules of
  `safe-git.md`).
- A `SIGKILL` to `wb run` alone still leaves the private copy in the guarded store, as before this plan.
- The plan `2026-12-22-module-hook-rendering` names the old command form and the old stop rule. It is amended to this record and
  approved again before its increment C is committed.

## Unknowns, observed in the plan's increment G

- How Claude Code cancels an in-flight status line or a hook that runs past its timeout: a signal to the process, to its group, and
  which signal.

## Evidence

- **The security review of plan `2026-12-22-module-hook-rendering`, increment C**, by the `security-reviewer` agent on 2026-12-22,
  on a copy of the scratch clone at commit `a0980a3` with increment C applied, with Python 3.15.0 on macOS (Darwin 25.6.0). It found no
  Critical or High issue and two Medium ones, which this record decides:
  - Medium 1, tested: a wrapper process led its own group and ran `launch.launch` with piped streams, and the test then sent
    `SIGKILL` to that group. With the helper in the caller's group, as at `a0980a3`, the helper died. With the new session, it ran on.
  - Medium 2, read only: `commands.resolve` matches a command by its name across the installed modules, and refuses only an ambiguous
    one.
  - Its Low findings are fixed in increment C, under point 2 and point 3 above. They concern a signal noted before the helper starts,
    a group member that outlives the leader, and `launch_captured` signalling a group after its leader was reaped.
- **The code**, read at commit `a0980a3`: `workbench/commands.py`, `resolve` (the `--provides` check); `workbench/launch.py`,
  `launch_captured`; `workbench/declarations.py` and `workbench/verify.py` (the reserved unprefixed capabilities);
  `packages/workbench/code-work/module.json` and `packages/workbench/safe-git/module.json` (`provides`).
