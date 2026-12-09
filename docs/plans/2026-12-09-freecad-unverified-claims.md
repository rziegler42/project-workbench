# Check the unverified claims left in the FreeCAD skills

Status: Completed
Created: 2026-12-09
Candidate: none (a correction that follows from the review of increments G and H of plan `2026-12-08-freecad-26-refresh`)
Specs: module-contract

## Goal

Every statement in the `freecad` module's skills that the earlier plan left without an example or a "not checked" note is either
shown true on FreeCAD 26.3 by an example the runner or a recorded live run checks, corrected where it is wrong, or marked as
not checked where it cannot be checked here. When the plan is done, none of the eight claims below is unmarked.

The claims, from the review of increment H and the Results of increments G and H of `2026-12-08-freecad-26-refresh`, each
with where it sits today:

1. `QUiLoader` loads a `.ui` file from Qt Designer: `freecad-gui-and-workbenches/SKILL.md`, the task panel paragraph.
2. `claimChildren` on a view provider puts children under their parent in the tree: the view provider paragraph of the same file.
3. The colour properties of a view object, `ShapeAppearance`, `ShapeColor` and `Transparency` (0 to 100): the same paragraph; only
   `Transparency` has an asserted example.
4. `setCamera` and `getCamera` on the active view, beside `setCameraType` (which has an example): the same paragraph.
5. `Twists`, the plural property of a curved-shapes object, beside `Twist` (which has an example): `freecad-curved-shapes/SKILL.md`.
6. The defaults of `Draft.makeArray`, the name that still exists in 26.3: `freecad-draft/SKILL.md` and the removed-name table of
   `freecad-python/SKILL.md`; the call is run in the Draft reference but its defaults are not stated by an example.
7. Which solver the GUI makes by default for a new analysis: `freecad-fem/SKILL.md`, "The framework solver", which says it "was not
   checked".
8. A workbench folder in the user's data folder is loaded at start-up (`Init.py` without a GUI, `InitGui.py` with one):
   `freecad-gui-and-workbenches/SKILL.md` and its reference; the reference's example stands in for the folder and does not
   start FreeCAD with one.

## Scope

- The text and examples of `SKILL.md` and `reference.md` of `freecad-gui-and-workbenches`, `freecad-curved-shapes`, `freecad-draft`,
  `freecad-fem` and, where claim 6 changes a table row, `freecad-python`; the module's tests where a skill test names the text.
- Checking each claim by running FreeCAD 26.3: headless with `freecadcmd` for 1, 5, 6 and 8; in the live session through the
  FreeCAD MCP server for 2, 3, 4 and 7.
- The release records the owner's releases write, one pair per increment, and the removal of each previous pair on the owner's
  word, as in the earlier plans.

## Non-goals

- New skills, new workbenches, or advice beyond the eight claims. A check that turns up another unverified statement adds a
  line to the owner's todo list and no work to this plan.
- Changing the runner, the module's declaration or the harness.
- The Curves addon version in the earlier plan's text (0.6.83 there, 0.7.1 installed): that plan is complete and its Result
  already records the installed version.
- Running anything on the owner's own models; every live run is in one disposable document.

## Assumptions and constraints

- FreeCAD 26.3.0 (`freecadcmd` and the running GUI with freecad-mcp 0.1.33), as in the earlier plan.
- The live-run protocol of `2026-12-08-freecad-26-refresh` holds for every live run: `get_rpc_status` healthy and
  `list_documents` empty before; one document named `wbcheck_...` named in every call; no `rollback`; the document closed and
  `list_documents` empty after; any view or camera setting a run changes is put back.
- The package tree gate: any in-place edit under `packages/` locks every agent tool until the owner releases the approvals, so
  each increment's files are written in a scratch copy, copied in with one command, and released by the owner with
  `wb preview release-approvals` and `wb release-approvals --digest <digest>`. The runner is safe to run on the in-place skills
  now (commit `8e39bc0a`), but it is run on a scratch copy here anyway.
- Claim 8 needs FreeCAD started with a user data folder that is not the owner's: the check uses a temporary configuration and
  data folder given by a command-line option or an environment variable (the probe finds which), never
  `~/.local/share/FreeCAD`. If 26.3 offers neither, the Init half is marked "was not checked" and the reason is recorded.
- A claim found wrong is corrected in the skill, with the example that shows the right behaviour. A claim that cannot be
  checked (a GUI behaviour with no scripting entry point) gets a sentence in the skill that says "was not checked" and what
  was tried, the form `freecad-fem/SKILL.md` already uses; it is never left unmarked. A claim that holds because a block was
  run live says so in the same way the earlier increments' live blocks do (`# run: live`, and the run recorded in the Result).
- A result that depends on the owner's preferences or the active workbench is recorded as "with these settings", not stated as a
  universal default.
- The work is on the branch `freecad-26-refresh`; nothing is pushed.

## Completion criteria

1. For each of the eight claims the skill states, in one of three forms: backed by a `# run: headless` block that asserts it
   and passes in the runner, backed by a `# run: live` block whose live run is recorded in this plan's Result, or marked "not
   checked" with what was tried. No claim stays unmarked.
2. The runner over the changed skills: pass, fail, live and fragment counts recorded, fail 0, unmarked 0.
3. The module's tests pass in place; `wb check`, `wb run code-work check` and `git diff --check` report no problems.
4. No FreeCAD document of the owner's is changed, `list_documents` is empty after the last live run, and any camera, view or
   configuration a check changed is put back; the temporary data folder of claim 8 is removed.
5. What was found for each claim is recorded in this plan's Result, and the owner's list of deferred work is updated to match
   when the plan is complete.

## Increments

### Increment A — The claims that run headless: QUiLoader, Twists, the makeArray defaults and workbench loading

**Outcome:** claims 5, 6 and 8 are each backed by an asserting headless block, corrected, or marked "was not checked"; claim 1
too, or moved to B.
**Dependencies:** none.
**Affected areas:** `freecad-gui-and-workbenches`, `freecad-curved-shapes` and `freecad-draft` (`SKILL.md` and `reference.md`),
`freecad-python/SKILL.md` if the `makeArray` row changes; `test_freecad_module.py` if a test names a changed sentence; the two
approval records of the release and the removal of the previous pair; this plan's Result.
**Steps:**
1. Probe, in scratch with `freecadcmd`: (1) load a small `.ui` with `QUiLoader` and read a widget back (it may need a `QApplication` that `freecadcmd` does not
   have; if the probe fails or aborts the process, that is the outcome "cannot run headless", not a failed increment, and claim 1
   moves to B to be tried in the live session before it is marked "was not checked"); (5) make a curved array
   with `Twist` and with `Twists` (read the property's type and whether its length must match `Items`), and compare a rib's
   vertex positions against an untwisted array to show the rotation, where the existing example asserts only the state and the
   wire count; the new block asserts that rotation for both; (6) read the defaults of `Draft.makeArray`
   (`inspect.signature`; if the deprecation wrapper hides them, read the function source and show the defaults by running it with
   and without its optional arguments); (8) find how FreeCAD 26.3 takes a user data folder (a command-line option or an environment variable; the probe says which),
   start `freecadcmd` with a temporary folder holding `Mod/WbProbe/Init.py` and see whether it ran, whether it made `Mod` itself,
   and whether `InitGui.py` was left alone without a GUI. Record the output.
2. Test first, one test per claim in `test_freecad_module.py`, in the style of the existing tests that read a skill: a
   claim that holds is tested by the reference containing its asserting block; a claim that was not checked, by the skill
   containing "was not checked" in that claim's sentence; a claim found wrong, by the corrected sentence. See each fail
   against the current skills.
3. Add an asserting `# run: headless` block for each claim that holds, correct the text of each that is wrong, and add the
   "was not checked" sentence for any that could not be run, with what was tried. Claim 8's block starts a nested `freecadcmd`
   with `subprocess` (found with `shutil.which`, given the temporary folder by the mechanism the probe found, with a timeout) and
   asserts the `Init.py` half; the `InitGui.py` half cannot run without a GUI, so its sentence says "was not checked" unless B's
   live session shows it. The module's guard test of the runner (the programs a runner starts) is about the runner, not a block;
   step 4 shows the block passes the runner. If the probe finds `Mod` is made by FreeCAD, which `freecad-macros` says it is not,
   that contradiction goes on the owner's list of deferred work and is not fixed here.
4. Run the runner on the changed skills (the three of A, and `freecad-python` if its row changed) in a scratch copy and the
   module's tests in a scratch repository.
5. Ask the `reviewer` agent to review. Record the review in the plan.
6. Copy in with one command; the owner releases; run the module's tests in place; preview removing the previous pair of records;
   wait for the owner's word; commit.
**Verification:** the module's tests (`env PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/freecad/tests -t packages/workbench/freecad/tests`),
the runner on the changed skills (`python3 -B packages/workbench/freecad/tests/run_examples.py --skills-dir <scratch copy> <skills>`), `wb check`,
`wb run code-work check`, `git diff --check`. No wider run: the other skills are unchanged and their recorded runner output stands.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-09-freecad-unverified-claims#A`.

### Increment B — The claims that need the live GUI: claimChildren, colour properties, setCamera and the default solver

**Outcome:** claims 2, 3, 4 and 7 (and 1, if A moved it) are each backed by a live block with a recorded run, corrected, or
marked "was not checked".
**Dependencies:** A, so the two skills' files are in one state before the next release.
**Affected areas:** `freecad-gui-and-workbenches` (`SKILL.md`, `reference.md`) and `freecad-fem` (`SKILL.md`, `reference.md`);
`test_freecad_module.py` if a test names a changed sentence; the two approval records and the removal of the previous pair; this
plan's Result.
**Steps:**
1. Probe in the live session under the live-run protocol, in one disposable document: (2) a view provider with `claimChildren`
   on an object with a child, then read the tree (a `QTreeWidget` found through `getMainWindow().findChildren`, after
   `processEvents`, since the tree updates lazily) to see the child nested under its parent; (3) set `ShapeColor`, `ShapeAppearance` and
   `Transparency` and read each back, in an order that shows whether setting one changes another (setting `ShapeColor` changes
   `ShapeAppearance`), including `Transparency` at 0 and at 100 and a value outside the range; (4) read `getCamera`, change it with
   `setCamera`, read it back and put the original back; (7) activate the FEM workbench, find the command the
   toolbar button of a new analysis runs (read from `FreeCADGui.listCommands()` and the workbench's command list), run it with
   `FreeCADGui.runCommand` and read which solver object the analysis holds, or find that it needs a dialog and mark the claim
   "was not checked". The result is recorded with the preferences in force. The active workbench is put back afterwards.
   Record the output.
2. Test first, one test per claim, as in A.
3. Add a `# run: live` block for each claim that holds, with its recorded run in the Result; correct the text of each that is
   wrong; mark "not checked" for any that could not be run, with what was tried.
4. Run the runner on the two changed skills in a scratch copy (the live blocks are counted, not run) and the module's tests in a
   scratch repository; then run each live block once through the MCP server under the protocol and record the output.
5. Ask the `reviewer` agent to review. Record the review in the plan.
6. Copy in; the owner releases; run the module's tests in place; preview removing the previous pair of records; wait for the
   owner's word; commit. Then update the owner's list of deferred work to match what was found, and set this plan to Completed.
**Verification:** as in A for the two skills, plus the recorded live runs; `list_documents` is empty and the camera and view
are as they were after the last one.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-09-freecad-unverified-claims#B`.

## Verification for the plan as a whole

Each increment's recorded verification stands unless a later increment changed its inputs. B changes `freecad-gui-and-workbenches`
again after A; the runner is rerun on that skill in B, and the module's tests in place. No full-repository run is named: the
change is skill text and its examples, and the failing tests of the repository's root suite, seen at the end of the earlier plan, are outside this plan and are not
touched.

## Risks and sensitive actions

- Live runs change the owner's open FreeCAD session. They follow the protocol: one disposable document, no `rollback`, views,
  camera and active workbench put back, nothing of the owner's open (checked first and the run stops if a document is open).
- Claim 7 may involve a GUI command that opens a dialog, which blocks the GUI thread; the probe uses the command only if it
  needs none, and otherwise marks the claim not checked. A stuck state stops the increment for the owner.
- Claim 8 starts FreeCAD with a temporary user folder; it reads and writes only that folder, which is removed. A result that
  needs the owner's real data folder is not run.
- A copy into `packages/` locks the agent's tools until the owner releases the approvals; the release is the owner's act.
- A probe can show a claim wrong in a way that needs a larger rewrite of a section; the section is corrected to what the probe
  shows and anything beyond the eight claims goes to the todo list.

## Review record

- The `reviewer` agent (read-only, it ran nothing), one round, no blocking findings, ten non-blocking, all applied: claim 8's
  block starts a nested `freecadcmd` and asserts the `Init.py` half only, the option for a user data folder may be an
  environment variable, claim 1 moves to the live session if `QUiLoader` cannot run headless, claim 7 names how the command is
  found and run and puts the active workbench back, the changed-skill count in A, one test per claim (so "none stays
  unmarked" is testable) and one wording for a claim that was not checked, the todo list is not cited by item in this tracked
  plan, what the `Twists` block asserts, how the tree and the colour properties are read, and the full path of the runner.
  The reviewer could not check whether `QUiLoader`, the user-data-folder mechanism, the FEM command or the signature of
  `Draft.makeArray` behave as the probes assume; the probes are the first step of each increment for that reason.
- The review engine with Codex (`ask-codex`), one round of 3, converged in round 1 with no findings, on the text as corrected
  above. Its record is in `.workbench/workbench/review-engine/` under `plan-be2341646d40ede6`.

## Deferred work

None.

## Result

### Increment A

Approved by the owner (region `b991fac3…`, at `ask`; plan committed as `7221ffe0`, reviewed by the `reviewer` agent and Codex
round 1, no findings left). Probes ran on FreeCAD 26.3.0 (build 20261203), Python 3.13.18, in scratch, never against `packages/`.

- Claim 1, `QUiLoader`: with the import fine, loading a `.ui` under `freecadcmd` (no `QApplication`) ends the process with a
  segmentation fault, exit status 139. It cannot run headless, so claim 1 moves to Increment B and is tried in the live session.
- Claim 5, `Twist` and `Twists`: on a rectangular rib, `Twist` is an `App::PropertyFloat`; with `Twist=90.0` and four ribs the
  first rib is unchanged and rib i has the corners of the untwisted rib i turned by 30 i degrees about the axis (right-handed).
  `Twists` is an `App::PropertyFloatList`, one angle per rib, as the keyword or the property (`Items` is not changed, state
  up to date); a list shorter than `Items` leaves the later ribs unturned; given both, the ribs follow `Twists` and `Twist` is
  ignored. The old text said only that they rotate the ribs.
- Claim 6, the defaults of `Draft.makeArray`: `inspect.signature` shows `arg4=None, arg5=None, arg6=None, name='Array',
  use_link=False` (the wrapper exposes them, `__wrapped__` is set), exactly as the skill said; the claim holds and is now asserted.
- Claim 8, a workbench folder at start-up: `freecadcmd` has no option for the user data folder (`--set-config UserAppData=...`
  was ignored, `getUserAppDataDir()` stayed the owner's), but the environment variable `FREECAD_USER_DATA` replaces it: with a
  temporary folder holding `Mod/WbProbe/Init.py` and `InitGui.py`, `Init.py` ran, `getUserAppDataDir()` returned the temporary
  folder, `InitGui.py` did not run without a GUI, FreeCAD wrote only a `CrashReports` folder there, and with an empty folder it
  did not create `Mod` (as `freecad-macros` says). `InitGui.py` at GUI start-up cannot be run headless and is marked "was not
  checked"; whether a GUI started with such a folder loads it is left unchecked (it needs a second GUI process).
- Test first: three tests in a new class `Claims` of `test_freecad_module.py` (one per claim 5, 6 and 8). Against the unchanged
  skills: 68 tests, 3 failures, the three new ones.
- Changes: `freecad-curved-shapes` (SKILL text on `Twist` and `Twists`, a new asserting block "Twist and Twists" in the reference);
  `freecad-draft` (one assert of the defaults in "The old array function", and a pointer in the SKILL sentence);
  `freecad-gui-and-workbenches` (the workbench paragraph says what was run and what was not, and a new asserting block in the
  reference that starts a nested `freecadcmd` with `FREECAD_USER_DATA`). `freecad-python` is unchanged (its `makeArray` row held).
- Verification in scratch: module tests 68 OK; the runner on the three skills in a scratch copy: pass 35, fail 0, live 6,
  fragment 1, unmarked 0.
- Review of A: the `reviewer` agent (read-only, it ran nothing), recommendation "no blocking findings", seven items. Applied:
  the `Twist / (Items - 1)` formula is asserted at a second value (`Items=3` gives 0, 45, 90); `turned` checks the number of
  ribs against the list of angles; "it does not make `Mod`" is now said for an empty folder and asserted by a second nested run;
  the skill states what was seen for claim 1 (a segmentation fault under `freecadcmd`, exit 139) and that loading in a GUI was
  not checked, with a test. After the fixes: module tests 68 OK; runner on the three skills pass 35, fail 0, live 6, fragment 1.
- Correction to the plan's Risks text: the nested `freecadcmd` of claim 8 writes the marker files and a `CrashReports` folder
  into its temporary data folder, which is removed, but `FREECAD_USER_DATA` does not move FreeCAD's configuration folder
  (`getUserConfigDir()` stayed `~/.config/FreeCAD/v26-3/`), so FreeCAD may still write its configuration there, as it does for
  every block the runner starts (the runner's docstring says so). The plan's text said the check "reads and writes only that
  folder"; that is true of the data folder only.
- For Increment B: claim 1 is stated in the skill as seen under `freecadcmd` and "was not checked" in a GUI session. B must try
  it in the live session (a probe, a test, and a `# run: live` block if it loads, or a corrected sentence if it does not), as its
  Outcome says; B's steps 1 to 3 list only claims 2, 3, 4 and 7, so claim 1 is added to them when B starts, as the Outcome
  allows. Recorded but not changed: the three tests of `Claims` read text and substrings and cannot tell a block is `# run:
  fragment` or that a skill sentence is wrong; the plan's step 2 asks for that.
- The owner released the package tree. In place: the module tests 68 OK; the runner on the three skills (safe in place since
  the copy change) pass 35, fail 0, live 6, fragment 1, unmarked 0, with `git status --short -- packages` the same before and
  after and no `__pycache__`; `wb check` and `wb run code-work check` found no problems; `git diff --check` clean.
- The owner approved removing the previous release's two folders (`24c1d7dd…`, `af92601c…`) and the commit, which carries the
  trailer `Plan: 2026-12-09-freecad-unverified-claims#A`.

### Increment B

Run in the owner's open FreeCAD session (26.3.0, MCP server protocol 6) under the live-run protocol: RPC healthy and no document
open first; one disposable document each time (`wbcheck_b`, then `wbcheck_b2` for the block runs), no `rollback`; both closed
afterwards with `list_documents` empty; the active workbench (PartDesign) and the camera put back. Preferences were the defaults
(the FEM preference groups held no values).

- Claim 1, `QUiLoader`: in the GUI a `.ui` file with a label and a spin box loaded as a `QWidget`; the label text and the spin
  value were read back. The skill now says what was seen under `freecadcmd` (segmentation fault) and in the GUI (loads).
- Claim 2, `claimChildren`: a read of the tree straight after the view provider was made still showed the child at top level,
  even after `processEvents` in the same call; after a 500 ms `QEventLoop` the child stood under its parent. The skill says so.
- Claim 3, colour properties: `ShapeAppearance` is `App::PropertyMaterialList` and `Transparency` is `App::PropertyPercent`;
  `ShapeColor` is not in `PropertiesList` but reads and writes, and setting it changed the diffuse colour of `ShapeAppearance`,
  as setting `ShapeAppearance` changed `ShapeColor`; `DiffuseColor` is also not listed and also reads and writes, so the
  gui skill's phrase "the removed `DiffuseColor`" was wrong and is replaced (the row in `freecad-python`, "use
  `ShapeAppearance`", stays true and is unchanged). `Transparency` 0, 40 and 100 read back, 150 gave 100 and -5 gave 0, and 40 gave
  a material transparency of 0.4.
- Claim 4, camera: `getCamera` returns Open Inventor text; `setCamera` with a changed `position` line moved the camera, a
  `PerspectiveCamera` text switched the type to Perspective, and setting back the first text restored the text and the type.
- Claim 7, the default solver: after `activateWorkbench("FemWorkbench")`, `runCommand("FEM_Analysis")` with nothing selected made
  an analysis whose `Group` was empty, so the GUI makes no default solver; the five creation commands each added one
  `Fem::FemSolverObjectPython` (`SolverCalculiX`, `SolverCcxTools`, `SolverElmer`, `SolverMystran`, `SolverZ88`). The mesh
  selected case was not tried.
- Incident: my first probe loop also ran `FEM_SolverControl` and `FEM_SolverRun`, which create nothing; one of them opened a
  dialog, the call timed out at 90 s and the GUI dispatch was `stuck` until the owner clicked Ok in the dialog. The call then
  finished with its output intact. The text now says not to run those two through the MCP server, and the live block does not.
  No file of the owner's was opened or saved by me; whether that run wrote anything to disk was not checked.
- Test first: five tests in a new class `LiveClaims`; against the unchanged skills 73 tests, 5 failures, the new ones.
- Changes: `freecad-gui-and-workbenches` (`SKILL.md` text for claims 1 to 4 and four new live blocks: `.ui` file, children in the
  tree, colour properties, camera) and `freecad-fem` (`SKILL.md` sentence for claim 7, the header sentence about a live block,
  and one live block).
- Verification in scratch: module tests 73 OK; runner on the two skills in a scratch copy: pass 10, fail 0, live 11,
  fragment 1, unmarked 0; the five new live blocks run once each through the MCP server, extracted from the scratch skill
  files so that the text run is the text shipped, all passed.
- Review of B: the `reviewer` agent (read-only, ran nothing), recommendation "no blocking findings", eight items. Applied: the
  `freecad-fem` skill header no longer says every example ran headless (the last block ran in a GUI session); the `DiffuseColor`
  claim was backed only by a read in the block, so the block now writes it and asserts that `ShapeColor` follows (the probe had
  seen this); the tree sentence now says what was seen (a read after `processEvents` still showed the child at top level, the
  child nested after a 500 ms event loop, a shorter wait was not tried) and does not name a cause; the FEM sentence says "with
  the default preferences", and its block asserts that nothing is selected. Not changed: the five tests read text and cannot
  tell a wrong block (as in A, per the plan's step 2); the camera block's `Perspective` assertion shows a switch only if the
  camera was Orthographic, which it was here (read at the start of the probes); the blocks add objects and the active analysis
  to the open document, so they are for a disposable document, as the references' headers say; whether the stuck dialog wrote a
  file was not checked.
- After the fixes: module tests 73 OK; runner on the two skills in a scratch copy pass 10, fail 0, live 11, fragment 1,
  unmarked 0; the two changed blocks (colour, FEM) rerun through the MCP server in `wbcheck_b3`, both passed, document closed,
  `list_documents` empty, workbench PartDesign.
- The owner released the package tree. In place: the module tests 73 OK; the runner on the two skills pass 10, fail 0, live 11,
  fragment 1, unmarked 0, with `git status --short -- packages` the same before and after and no `__pycache__`; `wb check` and
  `wb run code-work check` found no problems; `git diff --check` clean.
- The owner approved removing Increment A's two records (`5711fb6a…`, `878e063c…`) and the commit, which carries the trailer
  `Plan: 2026-12-09-freecad-unverified-claims#B`.

### Plan as a whole

Both increments are committed (A as `9d250892`, B as `7e740dde`). All eight claims are backed by an asserting example (headless
or live), corrected, or marked "was not checked": the `InitGui.py` half of claim 8 and a new analysis made with a mesh selected
(claim 7). B changed `freecad-gui-and-workbenches` again after A; the module's tests and the runner were rerun on it in place
and passed. No full-repository run was made; the four failing tests of the repository's root suite are outside this plan.
The owner's list of deferred work: the two items this plan implemented were dropped (the framework solver and workbench folder
item, and the unverified advice item); two items were added: the Curves addon version the earlier plan text gives (carried over
from the first dropped item) and the FEM live-check leftovers.
