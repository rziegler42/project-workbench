# The shared `wb` launcher is written only by the commands that set up a project

Status: Proposed
Created: 2026-12-22
Candidate: none (a correction that follows from the owner's survey of machine-wide shared state on 2026-12-21 and the lockout of 2026-11-02)
Specs: trust-and-approval, installer-interface, command-permissions

## Goal

Today every `wb` command rewrites the one launcher, `bin/wb` in the guarded store, to name the workbench directory that ran
it (`workbench/launch.py`, `install_wrapper`, called from about twenty places in `workbench/cli.py`, the two hooks
included). A single command run from a second copy of the workbench therefore points every project's hooks and every
agent's `wb` at that copy. On 2026-11-02 that copy had no `packages/`, so every hook in every project refused until the owner
repaired the launcher from a terminal.

When the plan is done, the launcher is moved to another directory only by the commands that set up a project from a
distribution: `install`, `adopt`, `upgrade`, `attach` and `rerender`. Every other command, the hooks included, leaves a
launcher that names another working directory as it is and warns, naming both directories. A missing or damaged launcher,
or one that names a directory that no longer holds a workbench, is still written by any command, so a first run and a moved
repository still work.

## Scope

- `workbench/launch.py`: the rule for when the launcher is written, the reading of the directory an existing launcher
  names, and the warning.
- `workbench/cli.py`: each call of `install_wrapper` says whether its command may move the launcher.
- `tests/test_launch.py`, which gains the tests of the rule, through `install_wrapper` and through `cli.main`.
- The specs that state the old rule: `trust-and-approval.md` ("Initialization" and the `wb` entry), `installer-interface.md`
  ("The commands", the sentence on what every command writes first) and `command-permissions.md` (the sentence "which every
  command does first").

## Non-goals

- Running projects on two distributions at once (option 2 of the owner's choice on 2026-12-22). One launcher still names
  one directory; a second distribution moves it only by setting up a project.
- Any change to what the launcher script runs, how it isolates Python, or where it lives.
- Any change to how a hook finds `wb` on `PATH`.

## Assumptions and constraints

- The launcher text is fixed apart from one path (`launch.WRAPPER`), so the directory a launcher names can be read back by
  matching that text exactly. A file that matches no known form of it is damaged, not another distribution's.
- The comment inside the launcher says it is rewritten whenever the store is initialized. The plan changes that comment, so
  the reader also accepts the launcher text of the current commit as a known form. Without that, every existing launcher
  would read as damaged and be rewritten by the first command of either copy.
- "Holds a workbench" means the named directory has a `workbench/__main__.py` that is a regular file. It is read no-follow
  and is not trusted: the check only decides whether a dead launcher may be repaired.
- Previews (`preview install`, `preview upgrade`, `preview attach`, `preview rerender` and the others) change nothing, so they
  do not move the launcher.
- `workbench/*.py` is edited atomically, one write per file, because the hooks import it (keep the installer importable).
  Nothing under `packages/` changes, so no release of approvals is needed.
- Calls of the decision on isolated launcher invocation (`2026-10-20-isolated-launcher-invocation`) are unchanged: agents and
  scripts still call `wb`.

## Completion criteria

1. Run from a directory other than the one the launcher names, `wb settings`, `wb check`, `wb run ...`, `wb gate` and
   `wb gate-command` leave the launcher's bytes unchanged and, except the two hooks, print a warning naming both directories.
2. Run from such a directory, `install`, `adopt`, `upgrade`, `attach` and `rerender` rewrite it to name their own directory and
   print a note naming the directory it named before.
3. Any command writes the launcher when it is missing, when its text is no known form, and when the directory it names holds
   no workbench.
4. A launcher that is a link or not a regular file is still neither followed nor replaced.
5. The three specs state the new rule, and no tracked document still says every command rewrites the launcher.

## Increments

### Increment A — Write the launcher only where the command may move it

**Outcome:** criteria 1 to 4 hold, shown by tests.
**Dependencies:** none.
**Affected areas:** `workbench/launch.py`, `workbench/cli.py`, `tests/test_launch.py`.
**Steps:**
1. Write the tests first, in `tests/test_launch.py`, and see them fail. They call `install_wrapper` directly, and
   `cli.main` with a scratch store and a `distribution` for `settings`, `gate`, `install` and `attach`:
   - a launcher naming another real workbench directory is left unchanged by an ordinary call, with one warning naming both
     directories, and by a hook call, with no warning;
   - it is rewritten by a call that may move it, with a note naming the old directory;
   - a missing launcher, a damaged one, and one that names a directory with no `workbench/__main__.py` are written by an
     ordinary call;
   - a launcher in the current commit's text form is read as naming its directory, not as damaged;
   - the existing tests (fixed text, no change on a second call, link not followed) still pass.
2. In `launch.py`, add a reader of the directory an existing launcher names, by exact match against each known text form.
   Give `install_wrapper` a `moves` argument, false by default. Write the launcher when it is missing, damaged, or dead, or
   when `moves` is true; otherwise, when it names another directory, write nothing and return the warning. Change the
   launcher's comment to say when it is written.
3. In `cli.py`, pass `moves=True` only from `install`, `adopt`, `upgrade`, `attach` and `rerender`, and not from their
   previews.
**Verification:** `tests/test_launch.py`, `tests/test_kit_call_launcher.py` and `tests/test_install_attach.py`, and the hooks'
own tests, `tests/test_agent_gate.py` and `tests/test_command_gate.py`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-launcher-written-only-by-the-commands-that-set-up-a-project#A`.

### Increment B — State the rule in the specs

**Outcome:** criterion 5 holds.
**Dependencies:** A.
**Affected areas:** `docs/specs/trust-and-approval.md`, `docs/specs/installer-interface.md`,
`docs/specs/command-permissions.md`.
**Steps:**
1. Rewrite "Initialization" and the `wb` entry of `trust-and-approval.md`: which commands move the launcher, the three cases
   any command repairs, and the warning.
2. Correct the sentence in `installer-interface.md`, "The commands", and the sentence in `command-permissions.md` that says
   every command refreshes the launcher first.
3. Add a limit: one launcher still names one directory, so two distributions cannot serve two projects at once, and a
   command that sets up a project from a second copy still moves it for every project.
4. Search the tracked documents for other statements of the old rule and correct those in living documents.
**Verification:** `wb check`, and each changed sentence read against the code of A.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-22-launcher-written-only-by-the-commands-that-set-up-a-project#B`.

## Verification for the plan as a whole

A's tests stand unless B changes code, which it does not. After B, `wb check` and `wb run code-work check` are rerun. No wider
run is named.

## Risks and sensitive actions

- **Every hook runs the launcher.** A mistake in A that writes a wrong launcher, or none, refuses every edit and command in
  every project, as on 2026-11-02. The tests drive the real file in a scratch store, `launch.py` and `cli.py` are each written
  in one atomic write, and the hooks' tests run in A.
- **A new read of a path named by the launcher.** The dead-launcher check reads `workbench/__main__.py` in the directory the
  launcher names. The launcher is in the owner-only store, and the check only decides whether to repair; it runs nothing.
  This is a filesystem read on the path every command takes, so the owner is asked once whether to run a security review of A.
- **A repair can still be steered.** Whoever can make the named directory lose its workbench, such as by moving the owner's
  repository, lets the next command of any copy take the launcher. That is the owner's own act, as today.

## Review record

Empty until a review is asked for.

## Deferred work

- Several distributions at once, if the owner later wants projects on different workbench copies (option 2).

## Result

Empty until work starts.
