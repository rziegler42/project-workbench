# The shared `wb` launcher is written only by the commands that set up a project

Status: Completed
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
- A named directory "holds no workbench" only when its `workbench/__main__.py` is missing (no such file, or a part of the
  path is not a directory), can never be reached (a loop of links, or a name too long), or is not a regular file. The
  file is read without following a link at it and is not trusted: the check only decides whether a dead launcher may be
  repaired. Any other error, such as a directory that cannot be read, counts as holding one, so a briefly unreadable
  directory does not let any copy take the launcher (the security reviews of A, Low).
- When an ordinary command finds a launcher that names the same live directory under another spelling, such as through
  a link, it keeps the spelling already written. Writing the command's spelling would let a later repointing of the link
  move the launcher with no setup command. A setup command writes its own spelling, so it can replace a link spelling.
  Whether the directory is live and whether it is the same are each judged once per call (the security reviews of A,
  Low).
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
3. Add the limits: one launcher still names one directory, so two distributions cannot serve two projects at once, and a
   command that sets up a project from a second copy still moves it for every project. A launcher that names another live
   workbench is no longer brought back by the next ordinary command. `settings`, `check`, `wb run`, the previews,
   `acknowledge`, `enroll`, `recover`, `pin` and `approve` say so on standard error, and `verify` says so on standard
   output when it accepts the package; the plan commands, `increment-check`, `release-approvals`, `doctor`, `launch`,
   the hooks and a setup command that is refused or fails stay silent (the security review of A, Low, residual). A setup
   command that changes nothing still exits 0, so it still moves the launcher.
   From the third security review of A, each Low and older than this plan: a launcher whose text is right but which has
   lost its execute bit, or cannot be read, is repaired by no command; nothing locks the read, decision and write, so an
   ordinary call can undo a setup move that lands between them; and a dead launcher is taken over with no notice.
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

### Increment A — built in a scratch clone, stopped at the security review

- **Built** in a scratch clone of this repository at `c209809`, so that no test or run could rewrite the owner's real
  launcher. The new tests failed against the old code (8 failures, 21 errors) and passed after it. A setup command moves
  the launcher only after it exits 0, through `_moved` in `cli.py`, so a refused setup run from a copy leaves it. `wb
  settings` prints the one warning on standard error, so its standard output stays the settings lines.
- **Security review** (the owner asked for it on 2026-12-22), `security-reviewer`, on the clone's commit. No Critical, High or
  Medium finding. Two Low findings and one Low residual:
  - Low: a launcher naming the same directory through a link was rewritten to the link's spelling by any command, so a
    later repointing of the link moved it with no setup command.
  - Low: any error reading the named directory counted as dead, so an unreadable directory let any copy take it.
  - Low, residual: a launcher naming another live workbench is no longer brought back by the next ordinary command, and
    most commands stay silent about it.
- **The owner's decision,** on this session's recommendation: fix the two Low findings in A, each with a regression test,
  amend the plan's definition of a dead directory and re-approve it, and record the residual as a limit in B.
- **Fixed in the clone:** three regression tests failed before the fixes and pass after them. The verification of A then
  passed in the clone: `test_launch` 80, `test_kit_call_launcher` 7, `test_install_attach` 21, `test_agent_gate` 79,
  `test_command_gate` 195. The owner's launcher was read after each run and still named this repository.
- **Second security review,** of the two fixes, `security-reviewer`. No Critical, High or Medium finding. Four Low:
  - the kept spelling also stuck against setup commands, so a link spelling already written could never be replaced;
  - the "same directory" comparison ran twice, and a link flipped between the two let an ordinary call write its spelling
    (reproduced with a real link flip);
  - a dead launcher whose path folds by text to the caller's (`missing/..`) counted as the same, so its own copy never
    repaired it;
  - an error such as a loop of links or a name too long read as live, though it never clears; the reviewer judged this
    the accepted trade and named it optional.
- **The owner's decision,** on this session's recommendation: judge once, keep a spelling only for an ordinary call and a
  live directory, count a loop and a name too long as dead, amend the two definitions and re-approve, and have the
  security reviewer look again.
- **Fixed in the clone:** four regression tests failed before the fixes and pass after them. The verification of A passed
  again in the clone: `test_launch` 84, `test_kit_call_launcher` 7, `test_install_attach` 21, `test_agent_gate` 79,
  `test_command_gate` 195. The owner's launcher still named this repository.
- **Third security review,** of those fixes, `security-reviewer`: every earlier finding closed, tested with real link flips.
  No Critical, High or Medium finding. Three Low, each older than this plan by the reviewer's comparison of the three
  versions: a launcher with the right text but no execute bit, or unreadable, is never repaired; a setup move can be lost
  to an ordinary call landing between its read and write; a dead launcher is taken over silently. One expected effect: a
  setup command started through a link writes the link's spelling, as the owner chose.
- **The owner's decision,** on this session's recommendation, at the cap of three review rounds: no more fixes in A for
  these; record the three as limits in B, and add the execute-bit repair and a lock to the owner's list.
- **Copied in** from the clone with one archive call. In this tree the verification of A passed: `test_launch` 84,
  `test_kit_call_launcher` 7, `test_install_attach` 21, `test_agent_gate` 79, `test_command_gate` 195. `wb check` reported
  one problem not caused by A: the tracked Markdown has passed the check's 8 MiB cap (about 8.40 MB), so it stops part way;
  that is on the owner's list.
- **Reviewer agent** (Claude Code `reviewer`, Opus 5.5), exchange 1: no blocking findings. **Engine** (`gpt-5.6-terra`),
  round 1 at head `c209809`: one major and one minor finding. Both raised that `wb run` stays silent against criterion 1,
  and that a setup command prints a "left as it is" warning just before it moves the launcher.
- **The owner's decision:** make `wb run` print the warning on standard error, and amend B step 3 to match; re-approve.
- **Applied,** built in the clone and copied in again: `wb run` warns on standard error; the setup commands drop that
  warning before they run; a test pins the earlier launcher text written out by hand (it matched `c209809` byte for byte,
  checked by import); the `settings` and `wb run` test reads the two streams apart; a misleading test name and the module
  docstring are corrected. The new tests failed against the previous code. Engine R1-F1 and R1-F2 recorded as applied.
- **Rejected,** reviewer F6: the dispatch tests stub the commands; the reviewer confirmed by reading that every preview
  passes no move, and a real setup run needs a whole project.
- **In this tree after the fixes:** `test_launch` 88, `test_kit_call_launcher` 7, `test_install_attach` 21,
  `test_agent_gate` 79, `test_command_gate` 195, all OK; the owner's launcher names this repository.
- **Engine, round 2:** converged, no findings. **Reviewer agent, exchange 2:** no blocking findings. Applied two: the
  failed-setup test now also checks that no "left as it is" warning is printed, and `_moved` labels only the move as a
  note and any other launcher message as a warning. Deferred one to B: step 3's list of the commands that say a launcher
  was left is incomplete. The previews, `acknowledge`, `enroll`, `recover`, `pin` and `approve` also print it, `verify`
  prints it on standard output, and `increment-check`, `release-approvals`, `doctor` and a refused setup command are
  silent. The list is corrected, with the owner's re-approval, before B is written.
- **Final, in this tree:** the same five test files, same counts, all OK; the owner's launcher names this repository.
- **Engine, round 3 of 3,** on the final files: converged, no findings. **Reviewer agent, exchange 3,** on the two last
  changes: no findings.
- **Committed** under `delegated`, after `wb increment-check`.
- **The owner's decision** after A: correct B step 3's list of the commands that warn, nothing else; re-approved.

### Increment B — written, stopped at its verification

- **Written:** `trust-and-approval.md`, "Initialization" and the `wb` entry (which commands repair, move and leave the
  launcher, which warn and on which stream, the spelling rule, and the limits of step 3); `installer-interface.md`, "The
  commands"; `command-permissions.md`, the sentence on the refresh before the attempt line. Step 4 found two more living
  documents with the old rule, corrected too: `INSTALL.md` (step 3 and the table row of the launcher) and
  `docs/development.md` (the `wb` launcher entry). Each sentence was read against the code of A: every caller of
  `install_wrapper` in `workbench/cli.py`, and `agent-gate` and `doctor`, which call none, so the specs name them as not
  looking at the launcher. `clone-enrollment.md` was first judged to need no change; the engine's rounds 2 and 3 showed
  otherwise (below).
- **Verification as run:** `wb run code-work check`, no problems. `wb check`, exit 1, one problem: "more documents or
  references than are looked at; not all were looked at", the 8 MiB cap on tracked Markdown, as recorded under A and not
  caused by this plan; and one warning, `.claude/worktrees: not written by attach`, the empty folder left by the removed
  worktree. A failed verification stops the run: B is not reviewed or committed until the owner decides.
- **The owner's decision:** accept that one `wb check` problem for B, as not caused by this plan, and go on to review and
  commit.
- **Reviews, three rounds each.** Engine (`gpt-5.6-terra`), at head `643873f`: round 1, one major (statements that every
  command opens the store or checks the launcher, where `agent-gate` does neither), applied; round 2, two major (the same
  kind, in two more places, and `clone-enrollment.md` criterion 1), applied; round 3, one major, open: the scope of
  `clone-enrollment.md` still says the first run in a clone writes the launcher unconditionally. Reviewer agent: exchange 1,
  no blocking findings, its points on `add`, `verify` refusing, `preview release-approvals` and the order in `acknowledge`
  and `recover` applied, two code comments deferred; exchange 2, one blocking (a sentence of `command-permissions.md` that an
  earlier fix had turned false, restored to say `attach` and `release-approvals` check the launcher before the attempt is
  written), applied, and the exception lists replaced by "a command that uses the store" and "most check" with the rule in
  `trust-and-approval.md`; exchange 3, no blocking findings, two precision points deferred (an earlier-form launcher under
  another spelling; the `INSTALL.md` table row).
- **Changed, final:** `docs/specs/trust-and-approval.md`, `docs/specs/installer-interface.md`,
  `docs/specs/command-permissions.md`, `docs/specs/clone-enrollment.md` (criterion 1), `INSTALL.md`, `docs/development.md`.
  The specs name `agent-gate`, `doctor` and `preview release-approvals` as never checking the launcher.
- **Verification as run on the final text:** `wb run code-work check`, no problems; `wb check`, the one accepted problem.
- **Stopped at the cap of three review rounds** with engine R3-F1 open; B is not committed. The owner decides.
- **The owner's decision:** fix R3-F1 and extend the engine review by one round. Fixed in the scope of
  `clone-enrollment.md` and recorded as applied; the extend was run at `ask` with the digest of a fresh preview (the
  first was refused because the decision had changed the review's state). Reviewer agent, exchange 4, on that sentence:
  no blocking findings; its one point, that the sentence calls the first run the first step of `INSTALL.md` when it is
  step 2, is older wording and was put on the owner's list.
- **Engine, round 4 of 4:** two major, both applied: three more statements that every command makes the store's
  bootstrap (`docs/development.md`, "The guarded store"; `trust-and-approval.md`, the plan gate's "Writes";
  `installer-interface.md`, the check order and the refusal paragraph), now "every command that uses the store"; and
  `INSTALL.md` step 2, which now says a launcher already naming another live clone is left with a warning. A search of
  the living documents for "every command", "each command" and "any command" next to the store or the launcher found no
  other; the roadmap's candidate outcome says the same of the store and is left, as a roadmap changes only on the
  owner's word. `wb run code-work check`, no problems; `wb check`, the one accepted problem. Not converged: the bound is
  4 of a ceiling of 5. The owner decides.
- **The owner's decision,** on this session's recommendation: extend the engine review to its ceiling of 5 for one last
  round; run at `ask` with the digest of its preview.
- **Engine, round 5 of 5:** converged, no findings. **Reviewer agent, exchange 5,** on the round-4 sentences: no
  blocking findings; its one point, a code docstring of `_open_store` that says every command makes sure of the store, is
  code and was put on the owner's list.
- **Committed** under `delegated`, after `wb increment-check`.
