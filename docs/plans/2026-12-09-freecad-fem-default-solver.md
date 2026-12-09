# Check the default-solver setting and the Run Solver dialog in the FreeCAD FEM skill

Status: Proposed
Created: 2026-12-09
Candidate: none (a correction that follows from the open items of plan `2026-12-09-freecad-unverified-claims`)
Specs: module-contract

## Goal

The `freecad-fem` skill says the GUI makes no solver for a new analysis. Reading FreeCAD 26.3's own command source after that
plan was committed suggests the claim is only true for one setting: the New Analysis command reads a preference,
`DefaultSolver` (read as 0 none, 1 CalculiX, 2 Elmer, 3 Mystran, 4 Z88, all to be confirmed by a run), and makes the matching
solver. The plan is done when the skill says what a run showed the setting does for each value 0 to 4, the two other open
questions of the earlier plan are answered from runs (a new analysis with a mesh, and with a box, selected; and which command
opened the dialog that held the GUI thread), and the owner's preference was put back exactly.

## Scope

- The sentence in `freecad-fem/SKILL.md` about the solver a new analysis gets and the one about the dialog, and the live block
  at the end of `freecad-fem/reference.md`, which gets the setting and the selection cases. The dialog run is not put in the
  block: it can hold the GUI thread, so the skill records what it showed and the block stays safe to rerun.
- The test class `LiveClaims` of `test_freecad_module.py`: its FEM test is rewritten for the new text, and one test is added.
- The live runs through the FreeCAD MCP server, under the live-run protocol, and the owner's list of deferred work.

## Non-goals

- Any other claim in the FEM skill, other skills, or the FreeCAD agent, the CAM and BIM skills and the `isValid` case.
- Running the repository's root suite.
- Changing FreeCAD's preferences for good: the setting is read first, changed for each probe and put back.

## Assumptions and constraints

- Facts already read, not run, from the FreeCAD 26.3.0 AppImage (`Mod/Fem/femcommands/commands.py` and
  `Mod/Fem/femsolver/settings.py`, read as text with `freecadcmd`): `FEM_Analysis` is described as "Creates an analysis
  container with default solver"; its `Activated` makes the analysis and then, if `get_default_solver()` is set, runs the
  matching solver command (`FEM_SolverCalculiX`, `FEM_SolverElmer`, `FEM_SolverMystran` or `FEM_SolverZ88`); the setting is the
  integer `DefaultSolver` in the parameter group `User parameter:BaseApp/Preferences/Mod/Fem/General`, 0 when absent;
  `FEM_SolverControl` runs `setEdit` on the solver (a task panel); `FEM_SolverRun` calls `run_fem_solver`, which shows
  `QMessageBox.critical` at four places. `Activated` of `FEM_Analysis` does not read the selection. These are the reason for the
  live runs, which decide what the skill says.
- The FreeCAD MCP server is reconnected and healthy, and no document of the owner's is open; the run stops if one is. The live
  runs follow the live-run protocol of the earlier plan: one disposable document, no `rollback`, the document closed, and the
  workbench, camera and preference put back.
- A call that opens a modal dialog holds the GUI thread (it happened once, and the five solver creation commands, run in the
  earlier plan, opened none). The one call that can open one is run last, on its own, with the class attribute
  `QtGui.QMessageBox.critical` (the call style `femsolver.run` uses, found by reading it as text; no other message box call was
  found there) replaced by a function that records its arguments; if it still hangs, the run stops for the owner to answer the
  dialog, and the patch, which a stuck call cannot undo, is then removed by restarting FreeCAD.
- Words the module's tests reject in skill text (a vendor or harness name, a home path, a URL, `install`, `download`) are not
  used in the text this plan writes; a missing program is "absent" or "not found".
- A copy into `packages/` locks the agent's tools until the owner releases the approvals; edits are made in a scratch repository
  first, as in the earlier plans.

## Completion criteria

1. The `freecad-fem` skill says what the `DefaultSolver` setting does for each of the values 0 to 4 (other values were not
   run, and the skill says so), and each was run once in a GUI session, with `get_default_solver()` read after setting it, or
   is marked "was not checked". The skill says which solver object value 1 gave, from the run.
2. The skill says what a new analysis does with a mesh object selected and with a box selected, and which command opened the
   dialog (`FEM_SolverRun`, `FEM_SolverControl`, each tried once with the dialog function replaced), each from a run.
3. The live block holds the setting and selection runs, which are safe to rerun: it reads the setting first, puts it back in a
   `finally` (an unset setting is removed again), and needs a disposable document with nothing selected. The owner's
   `DefaultSolver` setting is as it was, read back after.
4. The module's tests and the runner on `freecad-fem` pass in place, and the item for these leftovers is off the owner's list.

## Increments

### Increment A — The default-solver setting, the selection case and the Run Solver dialog

**Outcome:** the claims of the criteria are each backed by a live run, corrected, or marked "was not checked".
**Dependencies:** none.
**Affected areas:** `freecad-fem` (`SKILL.md`, `reference.md`); `test_freecad_module.py`; the two approval records and the removal
of the previous release's; this plan's Result; the owner's list of deferred work.
**Steps:**
1. Preconditions: `get_rpc_status` healthy and `list_documents` empty (stop otherwise). Create one disposable document
   (`wbcheck_c`). Read the active workbench and the group `Mod/Fem/General`: its integers, and whether `DefaultSolver` is set at
   all. Write what was read (the value, or unset) into this plan's Result before the first change, so that an interrupted run
   leaves the owner the means to put it back; an unset setting is put back by removing it (`RemInt`), not by writing 0.
2. Probe in the GUI session, each run in its own call with a timeout of 60 s, in the order 0, 1, 2, 3, 4. Each call wraps its
   change in its own `try`/`finally` that puts back the value read in step 1 (or removes the setting when it was unset), reads
   it back, and prints the restored state even when a probe fails. A call that is stuck never reaches its `finally`; that case
   is the one the Risks section names. In each call: set `DefaultSolver`,
   read `femsolver.settings.get_default_solver()` (which shows the path and the mapping took effect), run `FEM_Analysis` with
   nothing selected and read the group (the solver objects, their names and types; value 1 shows whether it is the framework
   solver or the CCX Tools solver); delete the analysis objects after each. Then, at the value 0, select a Fem mesh object (made
   with `ObjectsFem.makeMeshGmsh`, not generated) and run `FEM_Analysis`; then select a box and run it again; read the group
   each time. Read the tooltip text of the command. Put the setting back after every run and read it back at the end.
3. Dialog: in an analysis with one solver and no mesh, read `femsolver.run`'s import of `QtGui`, save the original
   `QtGui.QMessageBox.critical`, and replace the class attribute by a recorder that returns the Ok button value. In one
   call, with the replacement in place for both commands and one `finally` that puts the original back after both and checks
   the restored function is the saved one: select the solver (the command needs a selected solver), read whether
   `FEM_SolverRun` is active, run it once and read the recorded title and text; then select the solver again, run
   `FEM_SolverControl` once, read whether `FreeCADGui.Control.activeDialog()` is set and close it. Snapshot the solver's
   `WorkingDirectory` and the system temporary folder before and after, and list the difference. If the call hangs, stop and
   report; a stuck call cannot undo the replacement.
4. Cleanup, run on every way out of steps 1 to 3 (success, a failed probe, or a stop): in one call, close any active task panel
   (`FreeCADGui.Control.closeDialog()` when `activeDialog()` is set), close `wbcheck_c` if it is still open, restore the active
   workbench, then confirm `list_documents` is empty and the setting is as read in step 1. The call of step 3 also closes the
   panel in its own `finally`. The session is several calls, so this cleanup call takes the place of one outer `finally`. A stuck
   call is the exception: the owner answers the dialog or restarts FreeCAD, and the Result says so. Record the output.
5. Test first: rewrite the FEM test of `LiveClaims` for the new text, which today asserts the sentence this plan replaces ("with
   the default preferences", "an empty `Group`", the header wording) and that the reference does not name `FEM_SolverRun`
   (that last assertion stays: the block does not run it); the skill names `DefaultSolver`, its group and the values 0 to 4, says
   that other values were not run, and the earlier unqualified sentence is gone; add a test that the block reads the setting
   first and restores it in a `finally`. See them fail.
6. Edit the skill sentences and the reference. The block reads the setting first, sets each value, asserts
   `get_default_solver()` and the solver each gave, asserts the group at 0 with a mesh and with a box selected, and puts the
   setting back in a `finally` (removing it when it was unset). The skill records the dialog run as what it showed, naming the
   command; it does not put the run in the block.
7. Scratch repository: the module tests; the runner on `freecad-fem` in a scratch copy (live blocks counted, not run); then
   run the changed live block once through the server in a fresh disposable document and confirm the setting after.
8. Ask the `reviewer` agent to review, then Codex through the review engine; record the review.
9. Copy in; the owner releases; run the module's tests and the runner on `freecad-fem` in place; preview removing the previous
   release's approval records; wait for the owner's word; commit. Then drop the item for these leftovers from the owner's list,
   add an item for anything left open, and set this plan to Completed on the owner's word.
**Verification:** `python3 -B -W error -m unittest discover -s packages/workbench/freecad/tests -t packages/workbench/freecad/tests`
with `PYTHONPATH=.` in a scratch repository, then in place; `python3 -B packages/workbench/freecad/tests/run_examples.py
freecad-fem` (the runner copies the skills to a temporary folder) in a scratch copy, then in place, headless blocks run and
assert, live blocks counted; the changed live block run once through the server; `git diff --check` and `wb run code-work
check`. No wider run is named.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-09-freecad-fem-default-solver#A`.

## Verification for the plan as a whole

The plan has one increment, so its recorded verification is the plan's. The earlier plan's verification of the other skills
stands: this plan changes only `freecad-fem` and the test file. The repository's root suite is not run; its four known failures
are outside this plan.

## Risks and sensitive actions

- The live runs change the owner's FreeCAD preference `DefaultSolver`, and the owner's session. Every change is put back in a
  `finally`, read back, and recorded; an unset setting is removed again. If the run is interrupted, the Result says what the
  setting was, so the owner can set it back by hand in the FEM preferences.
- `FEM_SolverRun` is read to show a modal dialog on an analysis with no mesh. It is run once, last, with the dialog function
  replaced, and `FEM_SolverControl` after it; a hang stops the increment for the owner, who answers the dialog and restarts
  FreeCAD if the patch is left in place.
- A solver run can write files. Step 3 takes a snapshot before and after and lists the difference; the plan removes none of the
  owner's files.
- The reference block changes a preference of the owner's, so a rerun elsewhere changes it too. The block reads the setting
  first, restores it in a `finally`, and says in its first line that it needs a disposable document with nothing selected.
- A copy into `packages/` locks the agent's tools until the owner releases the approvals; the release is the owner's act.
- The two sentences this plan corrects were committed as `7e740dde`; the correction is a new commit, never an amend.

## Review record

- The `reviewer` agent (read-only, ran nothing): recommendation "blocking findings", ten items, all applied or answered.
  Blocking, applied: the selection step used a box, which says nothing about a mesh, so a Fem mesh object is selected as well;
  the plan never read `get_default_solver()` back, so a wrong preference path could pass as "the setting does nothing", and the
  Goal now calls the mapping read, to be confirmed; the dialog step named no patch target, restore or `Control` try, so it now
  says `QtGui.QMessageBox.critical` (the call style found in `femsolver.run`), saves and restores it with an identity check,
  selects the solver, and tries `FEM_SolverControl` too. Applied: the existing FEM test of `LiveClaims` is rewritten, not
  only added to; the dialog run stays out of the reference block so a rerun cannot hang; the block reads the setting first and
  restores it (removing it if unset); the original value is written into the Result before the first change; snapshots before and
  after for files; the commands in the verification line; values 0 to 4 only, others not run; words the module rejects avoided.
- Codex through the review engine (plan key `plan-f35889cb6641df3a`, three rounds of the bound of three): round 1, two major
  findings, both applied (the dialog function stays replaced across both commands with one `finally`; each preference probe
  call has its own `finally` that restores and reads back the setting); round 2, one major finding, applied (a cleanup call on
  every exit path closes the task panel and the disposable document and restores the workbench, since one `finally` cannot span
  several calls); round 3 converged with no findings.

## Deferred work

What `DefaultSolver` values above 4 do (the source read maps them with a lookup that has five keys), and whether the CCX Tools
solver, which the setting does not offer, is made by any analysis command, are not checked.

## Result

Empty until work starts.
