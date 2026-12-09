# The freecad module on FreeCAD 26.3: checked examples, corrected skills and skills that get loaded

Status: Completed
Created: 2026-12-08
Candidate: none (a correction of the completed `workbench-v1#cad-modules` that follows from findings in use and from an upstream version change; it adds no new direction)
Specs: module-contract, harness-modules

## Goal

The `freecad` module gives advice that holds on the FreeCAD and freecad-mcp versions the owner now runs, every example in it
proves its own result when it runs, and an agent working on a CAD task actually loads the skills. When the plan is done, each
Python example is either run headless with checks on its result, run live through the MCP server, or marked as a fragment that
is not run; a repeatable runner shows which pass; the errors and gaps found in the owner's CAD projects are fixed; the
`freecad-mcp` skill is written from running server 0.1.33; and the module has a route, shown by a trial, that makes the right
skill load before FreeCAD code is written.

## Scope

- A runner for the module's examples, and a structural test that every example is marked and every headless example checks
  its result.
- The twenty skills: their examples, their version references, the corrections and gaps listed under "Findings", and the 26.3
  features that change what a script does.
- A rewrite of `freecad-mcp` from runs against the live server.
- Getting the skills loaded: sharper descriptions and an entry skill that routes to the others, with a trial before and after.
- The module's declaration and tests.

## Non-goals

- Skills for CAM, BIM, OpenSCAD or Material, and a `cad-work` way of working: they stay deferred as in `workbench-v1#cad-modules`.
- Installing, pinning or shipping FreeCAD, the MCP server or any addon. The module still ships no program.
- The experimental Sketcher text tool, and 26.3 features with no effect on scripting (TechDraw speed, the CAM and BIM tools).
- Editing the roadmap, or any file in the owner's CAD projects.

## Assumptions and constraints

- FreeCAD 26.3.0 (build `20261203`, Python 3.13.18, OpenCASCADE 8.0.2, Qt 6.11.3) runs from the official AppImage, with
  `freecadcmd` on the path through a wrapper; the snap is removed. The freecad-mcp server and addon are both 0.1.33, protocol 6,
  and `get_rpc_status` reports `version_check: ok`. Read on 2026-12-08.
- FreeCAD now numbers releases `YY.N` (year of the January release, then 1 to 3), with patches as `YY.N.P`; 26.3 directly
  follows 1.1. Source: https://www.freecad.org/news/new-freecad-versioning-scheme-and-development-cycle/, retrieved
  2026-12-08 with `curl -sSL` (HTTP 200), sha-256 of the page as served
  `3d983eae031290e7866def134114db9f61130ed7a135b9bc488079c9ffb12d42`; the page states the `YY.N` and `YY.N.P` formats.
- The 26.3 wiki release notes refused an automated fetch, so no list of Python API changes was read. The runner's results on
  26.3 are the evidence of what changed; nothing is changed on the strength of release notes alone.
- `freecadcmd file.py` sets `__name__` to the module name, not `"__main__"`, and reports an exception as one line and exit
  status 0; `freecadcmd -c "exec(open(path).read())"` prints a traceback and exits 1. Both run on 26.3 on 2026-12-08. The
  runner uses the second form.
- Skill files cannot be edited in place while the gates hold approvals for them: each increment writes its files in a scratch
  directory, copies them in with one command, and asks the owner to run `wb release-approvals`, as the earlier freecad plans did.
- A headless run starts the AppImage, which adds a second or two per example; the runner is therefore a script the agent runs
  at the owner's word, not part of `tests/run_all.py`.
- Every increment is carried out with `run-increment`: implement, verify, then a review through `request-review` whose
  findings are judged with `evaluate-findings` and recorded under `## Result`, within the caps `wb settings` prints, and only
  then the one local commit at the owner's word. An increment whose review leaves a finding open is not committed.
- Every live run through the MCP server (C, G, H) follows one protocol. Before it: `get_rpc_status` shows a healthy, idle
  GUI thread, and `list_documents` shows no document; if the owner has any open, stop and ask the owner to close them or to
  choose another time. Then `create_document` makes a disposable document with a name that starts `wbcheck_`, and every call
  of the run names that document. Before any call that can change several documents (`rollback=True`), `list_documents`
  shows that document as the only one open. After the run, close it without saving, and `list_documents` shows none open. A
  check that fails stops the run for the owner.
- The owner's memory search was refused on 2026-12-08 because its model is not cached; no recalled decision informs this plan.

## Findings this plan acts on

From four session logs of two of the owner's CAD projects (FreeCAD 1.1.4 snap, addon 0.1.31 and 0.1.32), read on
2026-12-08 and not cited further because they are private and untracked, and from runs on 26.3 the same day:

1. Of twenty skills, only `freecad-mcp` and `freecad-parameters` were ever loaded in four sessions; most wrong code came from
   the model's memory while the right skill was not loaded (for example `sketch.Support` for `AttachmentSupport`).
2. Wrong: `freecad-macros` advises an `if __name__ == "__main__":` guard, whose body never runs under `freecadcmd file.py`.
3. Missing (`freecad-python`): the one-line error and exit status 0 of `freecadcmd file.py`.
4. Missing (`freecad-mcp`): a snap install's confinement breaks `execute_code_headless` and paths under `/tmp`; `execute_code`
   keeps its globals for the life of the FreeCAD process; no recipe gives a zoomed screenshot (`getCameraNode` failed without
   pivy, `getCamera` and `setCamera` worked); and, since 0.1.33, a timed-out call returns a `task_id` for `get_task_status`
   and `execute_code` takes `rollback`, where the skill says the result is lost.
5. Missing (`freecad-partdesign`): fillet edge names picked by geometry broke when a parameter changed, while rounds drawn in
   the sketch held; removing the Tip feature leaves `body.Tip` as `None`.
6. Missing (`freecad-parameters`): a Body keeps its last valid shape when a feature fails, so validity and volume look right;
   the check is `State` holding `Invalid`.
7. Missing (`freecad-measure-and-inspection`): `isValid()` can be true while `check(True)` reports boolean errors; a tool face
   that only touches the target should overshoot; a half-and-half volume sum caught it.
8. Missing (`freecad-mesh`): `crossSections` on an unrepaired mesh returns fragments; `getSelfIntersections` returns tuples
   of two facet indices and two vectors.
9. Wording (`freecad-part`): the Compound with no `CenterOfMass` also comes from a Body's shape, not only from a boolean.

## Completion criteria

1. Every ` ```python ` block in the module's skills carries a run marker on its first line, and the module's tests enforce it.
2. Every block marked headless asserts on its result, and the runner reports every one of them passing on FreeCAD 26.3, with
   a provenance line recorded in the Result.
3. Every block marked live was run through the MCP server 0.1.33 and its result recorded in the Result.
4. Findings 2 to 9 are each either corrected in a skill with a run that shows it, or recorded as deferred with a reason.
5. Every skill names FreeCAD 26.3 in its opening; no skill names 1.1 or 1.1.4 as the version it was checked on.
6. The module has a loading route (Increment I), and two owner-run trials with the same request, one before and one after
   it, are recorded in the Result saying which skills loaded.
7. The full suite, `wb check`, `wb run code-work check` and `git diff --check` pass at the last increment.

## Increments

### Increment A — The example runner, the markers and the baseline

**Outcome:** a runner exists that runs every headless example of the module under `freecadcmd` and reports pass or fail with
provenance, the markers are defined, and the Result holds a baseline run of the unchanged examples on 26.3.
**Dependencies:** none.
**Affected areas:** `packages/workbench/freecad/tests/run_examples.py` (new), `packages/workbench/freecad/tests/test_freecad_module.py`.
**Steps:**
1. Define the markers, one comment as the first line of a block: `# run: headless` (run by the runner, must assert),
   `# run: live` (run through the MCP server, result recorded in this plan), `# run: fragment` (not run; the text around it
   must say so).
2. Test first: add to the module's tests a `CHECKED` tuple of skills (empty now) and checks that apply to those skills only:
   every python block has a marker, every headless block holds an `assert`, the opening names FreeCAD 26.3. Change the scope
   test to accept "FreeCAD 26.3" for skills in `CHECKED` and "FreeCAD 1.1" for the rest. See them pass with an empty tuple and
   fail when one skill is added.
3. Write `run_examples.py`: standard library only; it takes skill names or none for all; it extracts each headless block,
   writes it to a fresh temporary directory and runs `freecadcmd -c "exec(open(path).read())"` there with a timeout; it prints
   one line per block (skill, block number, pass or fail, first error line) and a provenance header (`FreeCAD.Version()`,
   Python, OpenCASCADE, the git commit). It skips with a message when `freecadcmd` is absent. It is not named `test_*`, so the
   suite does not run it.
4. With the owner's word, run it once over all twenty skills treating every unmarked block as headless, and record the
   baseline (counts per skill, and each failure's first error line) in the Result. This list drives B to H.
**Verification:** the module's tests (`env PYTHONPATH=. python3 -B -W error -m unittest discover -s packages/workbench/freecad/tests -t packages/workbench/freecad/tests`);
the runner's baseline output recorded; `git diff --check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#A`.

### Increment B — freecad-python and freecad-macros

**Outcome:** the core skill and the macros skill are marked, checked and correct on 26.3, including findings 2 and 3, the
`YY.N` version scheme, the headless command's name and the snap confinement note.
**Dependencies:** A.
**Affected areas:** the two skills' `SKILL.md` and `reference.md`; the module's tests (`CHECKED`, and a test for each correction).
**Steps:**
1. Test first: add both skills to `CHECKED`, and add tests that `freecad-macros` no longer advises the `__main__` guard for a
   script run by `freecadcmd` and that `freecad-python` states the exit-status behaviour.
2. In a scratch directory, rewrite the examples with markers and asserts; correct the guard advice to a form that runs under
   both `freecadcmd file.py` and the GUI, shown by a run of each; state how `freecadcmd file.py` reports an error and that
   `-c "exec(...)"` gives a traceback and exit 1; explain `YY.N`; say that a snap build names the command `freecad.cmd` and
   cannot read hidden folders or the host's `/tmp`. Word it within the module's text tests, which forbid a home-directory
   path, a harness name, a URL and the words "install" and "download": for example "a hidden folder in the home directory".
3. Run the runner on both skills until every headless block passes; copy the files in; ask the owner for `wb release-approvals`.
**Verification:** the module's tests; the runner on the two skills, output recorded; `git diff --check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#B`.

### Increment C — freecad-mcp from the running server

**Outcome:** `freecad-mcp` describes server 0.1.33 as run, not as read, and covers finding 4.
**Dependencies:** A.
**Affected areas:** `freecad-mcp/SKILL.md` and `reference.md`; the module's tests.
**Steps:**
1. Test first: add the skill to `CHECKED`, and a test that the text no longer says a timed-out result is lost.
2. Run, through the MCP tools and under the live-run protocol, each behaviour the skill states: `execute_code` with and without a screenshot, `timeout`, a
   deliberate timeout followed by `get_task_status`, `rollback=True` on a failing script (it opens a transaction in every
   open document, so it runs only after `list_documents` shows the test document is the only one open), globals surviving between calls,
   `execute_code_headless` (where its script is written and what a crash returns), `execute_code_async` with `commit`,
   `get_rpc_status` fields (`version_check`, `access_policy`, `script_execution`), `get_view` with `focus_object`, and a
   camera change that yields a zoomed screenshot, or a recorded statement that none was found. Record each call and result in
   the Result.
3. Rewrite the skill from those runs; mark every block `live` or `headless`; keep the credential rule; add the snap
   confinement symptom and its fix, worded within the module's text tests as in B.
4. Copy in; ask for `wb release-approvals`.
**Verification:** the module's tests; the recorded live runs; the runner on any headless block; `git diff --check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#C`.

### Increment D — Part, Sketcher and PartDesign

**Outcome:** the three modelling skills are checked on 26.3, carry findings 5 and 9, and name the 26.3 PartDesign features a
script would use.
**Dependencies:** A.
**Affected areas:** `freecad-part`, `freecad-sketcher`, `freecad-partdesign` (`SKILL.md`, `reference.md`); the module's tests.
**Steps:**
1. Test first: add the three to `CHECKED`; add tests for the Tip-is-None note, the fillet-edge-name warning and the widened
   Compound wording.
2. Fix every baseline failure of these skills from A.
3. Add, each with a headless run: the Tip behaviour after removing the Tip feature; a parametric fillet whose edge names break
   after a parameter change, against rounds drawn in the sketch; the start offsets on Pad, Pocket, Hole, Revolution and
   Groove, the point, path and circular patterns, Common and Defeaturing, only as far as their Python API exists in 26.3 (any
   that does not is recorded and left out); sketch dimensions to external edges.
4. Copy in; ask for `wb release-approvals`.
**Verification:** the module's tests; the runner on the three skills, output recorded; `git diff --check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#D`.

### Increment E — Parameters and measure-and-inspection

**Outcome:** both skills are checked on 26.3 and carry findings 6 and 7, and the inspection skill covers the 26.3 Mass
Properties command as far as scripts can reach it.
**Dependencies:** A; D for the PartDesign examples the parameter checks build on.
**Affected areas:** `freecad-parameters`, `freecad-measure-and-inspection`; the module's tests.
**Steps:**
1. Test first: add both to `CHECKED`; add tests for the stale-Body note and for `check(True)` beside `isValid()`.
2. Fix every baseline failure of these skills from A.
3. Add, with headless runs: a failed feature leaving the Body's shape at the last good result while `State` holds `Invalid`;
   a boolean whose `isValid()` is true and whose `check(True)` raises, then the overshoot that clears it and a half-volume
   symmetry check; Mass Properties from Python, or a recorded statement that it has no scripting entry point.
4. Copy in; ask for `wb release-approvals`.
**Verification:** the module's tests; the runner on the two skills, output recorded; `git diff --check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#E`.

### Increment F — Mesh, reverse engineering, image to model, import and export

**Outcome:** the four skills are checked on 26.3 and carry finding 8.
**Dependencies:** A.
**Affected areas:** `freecad-mesh`, `freecad-reverse-engineering` (its bundled script unchanged), `freecad-image-to-model`,
`freecad-import-export`; the module's tests.
**Steps:**
1. Test first: add the four to `CHECKED`; add tests for the cross-section caveat and the `getSelfIntersections` return shape.
2. Fix every baseline failure of these skills from A; run the bundled `mesh_report.py` on a generated mesh under 26.3 and
   record it (its hash is pinned by the tests and does not change).
3. Add, with headless runs: cross-sections of a mesh with a defect against the same mesh repaired; the shape of what
   `getSelfIntersections` returns.
4. Copy in; ask for `wb release-approvals`.
**Verification:** the module's tests; the runner on the four skills, output recorded; `git diff --check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#F`.

### Increment G — Assembly and FEM

**Outcome:** both skills are checked on 26.3, with the changes a script meets: the refactored CalculiX solver as the
default, Gmsh hexahedral meshing, and Rigid Group joints, as far as their Python API exists.
**Dependencies:** A.
**Affected areas:** `freecad-assembly`, `freecad-fem`; the module's tests.
**Steps:**
1. Test first: add both to `CHECKED`.
2. Fix every baseline failure from A; add the changes above with runs, recording any that has no scripting entry point.
3. Run one FEM analysis live through `run_fem_analysis`, under the live-run protocol, and record it.
4. Copy in; ask for `wb release-approvals`.
**Verification:** the module's tests; the runner on the two skills and the live FEM run, recorded; `git diff --check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#G`.

### Increment H — Draft, Surface, TechDraw, Curves, Curved Shapes, GUI and workbenches

**Outcome:** the remaining six skills are checked on 26.3; the GUI skill's camera advice matches what C found.
**Dependencies:** A; C for the camera finding.
**Affected areas:** `freecad-draft`, `freecad-surface`, `freecad-techdraw`, `freecad-curves`, `freecad-curved-shapes`,
`freecad-gui-and-workbenches`; the module's tests.
**Steps:**
1. Test first: add the six to `CHECKED`.
2. Fix every baseline failure from A. The Curves (0.6.83) and Curved Shapes (1.00.15) examples run with those addons
   installed, and the skills name those versions. GUI examples are marked `live` and run through `execute_code`,
   under the live-run protocol.
3. Copy in; ask for `wb release-approvals`.
**Verification:** the module's tests; the runner on the six skills and the live GUI runs, recorded; `git diff --check`.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#H`.

### Increment I — A route that loads the skills

**Outcome:** an agent starting FreeCAD work is led to the right skill before writing code: `freecad-python` opens with a
routing table from task to skill, and every description names the words a request uses (the object types, API names and
tasks), within the description limit.
**Dependencies:** B to H, so the table points at the final skills.
**Affected areas:** the twenty `SKILL.md` front matters; `freecad-python/SKILL.md`; the module's tests; this plan's Result;
and, only if the second trial shows no gain (step 6), the first paragraph of `freecad-mcp/SKILL.md` and of
`freecad-partdesign/SKILL.md`, the two skills the first trial loaded.
**Steps:**
1. Before any change, ask the owner to run a trial: a fresh session in a scratch CAD project with the module installed from
   this branch, given one fixed request that needs a sketch attached to a plane, a fillet, and a script tested headless before
   the live session. Record the request and which skills loaded, and when, in the Result.
2. Test first: a test that the routing table names every other skill exactly once, and that each description stays under
   `neutral.MAX_DESCRIPTION_CHARS` and starts with "Use when ".
3. Rewrite the descriptions from the requests in the findings (sketch attachment, fillet, mesh section, headless run) and
   add the table, with the rule to load the named skill before the first FreeCAD call.
4. Copy in; ask for `wb release-approvals`.
5. Ask the owner to run the same trial with the same request, and record which skills loaded. A route that loads no more
   than before is reported to the owner, not committed as a fix.
6. Added after the second trial loaded the same two skills as the first, on the owner's word: add to the first paragraph of
   `freecad-mcp` and `freecad-partdesign` a sentence that says to load `freecad-python` before the first FreeCAD call and
   names the other skill each one leaves out for a request like the trial's (`freecad-sketcher` for a sketch), with a
   test that each carries it; copy in; ask for `wb release-approvals`; ask the owner to run a third trial with the same
   request and record which skills loaded. A route that still loads no more than before is reported to the owner, who
   decides whether the one commit holds the table and descriptions as unproven advice or nothing of this increment.
**Verification:** the module's tests; `git diff --check`; the two or three recorded trials.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#I`.

### Increment J — Close: declaration and full checks

**Outcome:** every skill is in `CHECKED`, so the transitional test is removed; the declaration names FreeCAD 26.3; the full
suite and the document checks pass.
**Dependencies:** A to I.
**Affected areas:** `packages/workbench/freecad/module.json`; the module's tests; this plan's Result.
**Steps:**
1. Replace `CHECKED` with all skills and remove the "FreeCAD 1.1" branch of the scope test; change the declaration's
   description to FreeCAD 26.3.
2. Run the runner over all skills and record the final output with its provenance line.
3. Copy in; ask for `wb release-approvals`. Run the full suite, `wb check`, `wb run code-work check` and `git diff --check`.
**Verification:** `python3 -B -W error tests/run_all.py` with no stale-approval skip; the document checks report no
problems; the runner over all skills, recorded.
**Evidence:** the one local commit, with the trailer `Plan: 2026-12-08-freecad-26-refresh#J`.

## Verification for the plan as a whole

Each increment's recorded runner output stands unless a later increment changed that skill; I changes front matter and the
opening of `freecad-python` only, so J's full runner pass is the one rerun. J runs the full suite once because the
declaration and the shared tests change; no wider run is named.

## Risks and sensitive actions

- Running the examples starts FreeCAD processes on the owner's machine; each runs in a fresh temporary directory, writes
  nowhere else, and runs only at the owner's word.
- Live MCP runs (C, G, H) change the open FreeCAD session: they follow the live-run protocol under "Assumptions and
  constraints", so they run only with no document of the owner's open, work in one disposable document and close it.
- `rollback` and a deliberate timeout (C) can leave FreeCAD busy; `get_rpc_status` is checked before and after, and a stuck
  state stops the increment for the owner.
- The findings come from the owner's private CAD sessions; the skills and this plan record only API behaviour, never the
  subject of those projects.
- The branch was cut from `main` with uncommitted changes the owner made before this plan, to `.workbench/manifest.json` and
  to installed files of the ask-claude, ask-codex, ask-ollama and security-review modules. This plan never stages them. If J's
  full suite or `wb check` fails on them, that is reported to the owner rather than fixed here; ask the owner what they are
  before A starts.
- Commits are local, on the branch `freecad-26-refresh`, through `wb run safe-git commit`, each at the owner's word; nothing is
  pushed.

## Review record

Peer review at the owner's request on 2026-12-08, through the review engine's `ask-codex` bridge (profile `standard`;
models `gpt-5.6-terra` in rounds 1 and 2, `gpt-6.1-sol` in round 3). Three rounds of a bound of 3; converged in round 3 with
no meaningful findings. Before the review, an advisor read led to three changes: the FreeCAD agent moved to deferred work
after reading the Claude layout, the loading trial moved into Increment I as a before-and-after pair, and the module's
text-test wording was named in B and C.

Applied:
- R1-F2: the versioning source now carries its URL, retrieval date, HTTP status and the sha-256 of the page as served.
- R1-F3: one live-run protocol in the assumptions (no owner document open, one disposable `wbcheck_` document, a
  sole-document check before `rollback`, close and confirm), named by C, G, H and the risks.
- R2-F1: the assumptions state that each increment is reviewed and its findings judged and recorded before its commit.

Rejected:
- R1-F1 (missing `## Result`): the plan holds exactly one `## Result` heading; the engine leaves that section out of what
  the reviewer reads.

Left for the owner: approval of the plan, and what the uncommitted changes the branch carries are (see the risks).

## Deferred work

- A FreeCAD agent shipped by the module. It cannot work today: the Claude harness module translates an agent's `tools` into
  an explicit list of Read, Grep, Glob, Edit, Write and Bash only (`packages/workbench/claude/module.json`, the `agent`
  layout), so a translated agent reaches neither the FreeCAD MCP tools nor the tool that loads skills. Allowing it changes the
  neutral agent format in `harness-modules`, which is a change of direction for the owner.
- Skills for CAM and BIM, which changed most in 26.3 and have none.
- Pinning the freecad-mcp server and addon to one version on the owner's machine; that is the owner's setup, not the module's.

## Result

### Increment A

Done, in a scratch copy first and then copied in: `tests/run_examples.py` (new) and `tests/test_freecad_module.py`
(`CHECKED`, the scope test that reads it, an `Examples` class of seven tests, and a docstring naming 26.3). Outside the
increment's listed areas: the row for the runner in `docs/development.md` (AGENTS.md asks for new commands to be recorded
there), and the two approval records the owner's `wb release-approvals` wrote under `workbench/shipped_approvals/packages/`.

Verification as run:
- Module tests: 28 tests OK in scratch, then in place after the first copy-in; `git diff --check` printed nothing. With
  `CHECKED = ("freecad-python",)` the two checked-skill tests fail as they should (blocks with no marker; opening does not
  name FreeCAD 26.3).
- Baseline, `run_examples.py --unmarked --timeout 180`, every block run on its own. Provenance: FreeCAD 26.3.0 build
  20261203 (AppImage), Python 3.13.18, OpenCASCADE 8.0.2, skills at commit `e34b1b0` (the runner ran from scratch, so it
  printed `commit unknown`). Result: 95 pass, 65 fail of 160.
  Per skill (pass/run): assembly 1/6, curved-shapes 1/1, curves 1/5, draft 21/21, fem 1/8, gui-and-workbenches 8/12,
  image-to-model 2/5, import-export 5/5, macros 4/7, mcp 2/3, measure-and-inspection 6/6, mesh 1/8, parameters 2/7,
  part 10/10, partdesign 1/11, python 4/6, reverse-engineering 1/7, sketcher 8/8, surface 13/13, techdraw 3/11.
- Classification of the 65 failures (a scratch diagnostic reran each `NameError` block with the earlier blocks of its file
  prepended):
  - 53 `NameError`: the block uses a name an earlier block defines. 38 pass when chained, so they are order-dependent, not
    broken; 15 still fail, below.
  - 11 need the GUI (`FreeCADGui` has no `addCommand`, `Selection`, `Control`, `Workbench`, `ActiveDocument`,
    `runCommand` headless): curves 4, gui-and-workbenches 4, macros 3, and they are to be marked `live`.
  - 1 `ModuleNotFoundError`: `freecad-reverse-engineering` reference block 1 puts a placeholder folder on `sys.path` and
    imports the bundled `mesh_report`, so it fails anywhere; its blocks 2 to 6 fail with `NameError` because block 1 did.
  - A 26.3 API change: `freecad-fem` sets `solver.GeometricalNonlinearity = "linear"`; on 26.3 the CalculiX solver's
    `GeometricalNonlinearity` is `App::PropertyBool` (checked with `getTypeIdOfProperty`), so the string raises
    `TypeError: type must be bool, not str`. It fails fem blocks 2 to 8.
  - Example defects: `freecad-python` reference blocks 2 and 4 use `box` after block 1 removed it (`ReferenceError`);
    `freecad-mcp` reference block 3 uses `base`, which no block defines.
- Runner bug found and fixed before copying in: the output filter dropped the FreeCAD version line of the provenance header.

Review (reviewer agent, round 1 of 3): no blocking findings. Applied, in scratch, then copied in:
- F1, the classification above did not add up to 65 (11 GUI blocks, not 12; one import error left out): corrected above.
- F2, blocks that call `tempfile.mkdtemp()` wrote outside the work directory: the runner now sets `tempfile.tempdir` to the
  work directory in the code it sends. Setting `TMPDIR` instead was tried and failed, because the AppImage mounts itself
  under `TMPDIR` and the cleanup then hit that mount. FreeCAD still writes its own user configuration under the home folder,
  which the Risks line does not mention.
- F4, the test named for the programs the runner starts did not read them: it now reads every `run([...])` call and
  allows only `freecadcmd` and `git`, and `subprocess.Popen` inside `run()` as the only start.
- F5, an `assert` in a function body, a class body or a string counted: the check now parses the block and needs an
  `assert` outside them.
- F6, a python fence the parser cannot read passed unchecked: `problems()` now compares every python fence, in any
  spelling, with the blocks read.
- F7, a timeout could leave FreeCAD running: each block runs in its own process group, killed whole at the timeout.
- F8: the provenance call no longer ends the runner on a timeout and says when the version query or git failed; a run with
  no `freecadcmd` exits 2, not 0; the runner's command is in `docs/development.md`; the test docstring names 26.3.
- F3, a security observation: the runner executes every python block of the folder it is given, with the user's rights,
  environment, home folder and network, and in B to H it runs blocks the agent drafted before the owner has released them.
  Not changed; put to the owner as a security-review question. The owner accepted the risk on 2026-12-08 and asked for no
  security review of the runner.

Verification after the fixes:
- Module tests in scratch: 30 tests OK. The three new and changed tests fail against the first runner (fence check, the
  assert that never runs, the programs started).
- Throwaway skills in scratch: a block that calls `mkdtemp()` left no folder in the system temporary directory; a block
  that sleeps 60 s was reported `timed out after 3 s` with `--timeout 3`, and no example process was left running.
- The full baseline again with the revised runner: the same pass or fail for each of the 160 blocks (95 pass, 65 fail).

Not run: no block was run live (that is C, G and H).

### Increment B

Done in scratch, then copied in: `freecad-python` and `freecad-macros` (`SKILL.md` and `reference.md` of each), and the
module's tests (both skills in `CHECKED`; a `Corrections26` class of five tests).

What runs on 26.3 showed, and the skills now say:
- `freecadcmd file.py` imports a `.py` file under its own name (`__name__` is the file name), so a `__main__` check skips
  the work; a `.FCMacro` started the same way runs as `__main__`. The macros skill's `.FCMacro` layout was therefore right,
  and what failed in use was the same layout in a `.py` file. The skill now ends a macro with a plain `main()` call and says
  why.
- A `.py` file named like a module on FreeCAD's path does not run at all: `freecadcmd build.py` imported the bundled
  `build` package, printed nothing and exited 0. Found while checking the examples; `json.py` shows it in the example.
- An exception in `freecadcmd file.py` (`.py` or `.FCMacro`) prints one line and exits 0; through `-c "exec(...)"` it
  prints a traceback and exits 1.
- Every row of the removed-API table holds on 26.3, checked by import and attribute probes; `import CAM` now works beside
  `import Path`. A Pad outside a Body still recomputes valid. `Console` still exposes only `GetObservers`.
- `freecad-python` gains the `YY.N` version scheme, comparing `Version()` parts as numbers, and the snap command name
  `freecad.cmd` with its confinement.
- Example defects from A fixed: every block now stands alone (the `box` used after removal is gone).

Verification as run:
- Runner on the scratch copies: `freecad-python` 9 pass; `freecad-macros` 5 pass, 2 live, 1 fragment; no failure.
- Live, under the live-run protocol: `get_rpc_status` healthy and idle, `list_documents` empty; document
  `wbcheck_macros` created; both selection blocks run as written (with one line first asserting the active document), and
  the macro text from block 1 run with `runpy` in the GUI (`GuiUp` 1, result 1000 mm³); the document closed unsaved and
  `list_documents` empty again. The observer received names as strings, and `clearSelection` an empty document name.
- Module tests: against the unchanged skills the five new tests and the two `CHECKED` tests fail (7 failures of 35); in a
  scratch copy of the repository with the new skills, 35 tests OK.

Not run: the GUI's own macro dialog, which is modal; the skill marks its `__main__` behaviour (read).

Evidence for statements without a block of their own:
- The removed-API table, one probe script under `freecadcmd -c` on 26.3.0: `PySide2` no module; `PySide`, `PySide6` load;
  `FEM` no module, `Fem` loads; `ObjectsFem` lacks `makeSolverCalculixCcxTools` and has `makeSolverCalculiXCcxTools` and
  `makeSolverCalculiX`; `Drawing`, `importOBJ` and `Raytracing` no module, `TechDraw` loads; `Draft` has `makeArray`,
  `make_ortho_array`, `makeLine` and `make_line`; `Path` and `CAM` load; a sketch has `AttachmentSupport` and no `Support`;
  a Gmsh mesh object has `Shape` and no `Part`; `Sketcher.Constraint("Fixed", 0)` raises `TypeError`.
- The snap note: on the 26.3.0 RC2 snap removed on 2026-12-08, a script in the system temporary folder failed with
  `Unknown file`, and `execute_code_headless` failed with `Permission denied` on its script in a hidden folder of the home
  directory; the session logs show the same on the 1.1.4 snap. The AppImage runner reads scripts from the temporary folder.
- Arguments: `freecadcmd fc_argv.py -- one two` gave `sys.argv` ending `['--', 'one', 'two']`; with anything after a `-c`
  code FreeCAD opened its console and ran nothing; setting `sys.argv` inside the code worked. The last block of the
  reference now shows all three.

Review (reviewer agent, round 1 of 3): no blocking findings. Applied, in scratch, then copied in again:
- F1, statements neither run nor marked: the `--` arguments now have a block; the snap note names its evidence (above);
  the version scheme is marked read from FreeCAD's announcement; `Version()` parts are asserted to be strings; `test.py`
  dropped from the list of shadowed names; the `Mod` folder sentence no longer claims what the block does not assert.
- F2, the "runs both ways" block ran one way only: it now starts its script as a file with arguments, through `-c` with
  `sys.argv` set, through `-c` alone, and shows arguments after `-c` run nothing.
- F3, weak asserts: the failing-script block asserts a traceback in one form and none in the other; the `json.py` case
  asserts exit 0 and no exception text.
- F5, the macros description offered "a guarded main": it now names the plain `main()` call and why a guard skips a
  `.py` file.
- F6, this Result lacked provenance: added below.
- F7, two tests checked less than their names: the macros test reads the example macro and requires no `__name__` and a
  final plain call, and the description test; the exit-status test reads the two `freecadcmd` bullets themselves. The
  revised macros test fails against the first version of B's macros skill.
- Q1, the table's evidence: recorded above.
Deferred to Increment F (F4): `freecad-reverse-engineering` starts `mesh_report.py` as a file with `--` arguments, and the
script runs only when `sys.argv` names it; under the `-c` form it would do nothing. Its hash is pinned, so F rewords how
the skill starts it.

Verification after the fixes, provenance: FreeCAD 26.3.0 build 20261203 (AppImage), Python 3.13.18, OpenCASCADE 8.0.2,
skills from scratch copies of what is copied in, on top of commit `9777ab98`:
- Runner: `freecad-python` 9 pass; `freecad-macros` 5 pass, 2 live, 1 fragment; 0 fail.
- The live blocks are unchanged since their live run above.
- Module tests in a scratch copy of the repository with the revised files: 35 OK. After the first copy-in and release
  they ran in place: 35 OK.
- The approval records: the first release for B wrote two; the owner removed the four superseded record folders (two
  empty, two from A), and the release after this copy-in replaces B's two.
- Committed as `abe7aa33`, with the owner's removal of B's two superseded record folders.

### Increment C

Test first: `freecad-mcp` added to `CHECKED`; two tests in `Corrections26` (no "result is lost", `get_task_status`
named; 0.1.33, rollback named, no "was not run for this module"). Against the old skill: 4 of 37 failed (the two new tests,
the scope test and the marker test).

Live runs, 2026-12-08, through the MCP tools: FreeCAD 26.3.0 AppImage, addon and server 0.1.33, protocol 6,
`version_check` ok, `access_policy.mode` trusted, authentication not required. `get_rpc_status` healthy and
`list_documents` empty before; work in `wbcheck_mcp`, then `wbcheck_mcp2` for the verbatim block runs; both closed unsaved;
`list_documents` empty and no `WB_` global left after.
- `execute_code`, no screenshot: output returned; `GuiUp` 1. With a screenshot in `Front`: an image in that view.
- Globals: a variable set in one call was there in the next (41, then 42); the async job's global was read by
  `execute_code`, so both tools share one namespace.
- Timeout: `timeout=3` on an 8 s sleep returned `GUI_DISPATCH_STUCK`, `still_running` and a task id;
  `get_task_status` gave `timed_out_running`, `get_rpc_status` gave `stuck` and `busy`; polled again, `done`,
  `completed`, with the printed line.
- Rollback, with the test document the only one open: a failing script that added an object and changed `Box.Length`
  returned `rolled_back`; the document was back to `Box` with Length 10 and the Python variable set before the failure
  remained. The same kind of failure without rollback left the added object and returned `partial_or_unknown`.
- A failing call returned the output printed before the error.
- `execute_code_headless`: exit 0 with output; the script runs as `__main__` with `GuiUp` 0, started as
  `freecadcmd -c "exec(open(...).read())"` from a script in a hidden cache folder of the home directory; its working
  directory was the MCP server's, the project folder. A script ending in SIGSEGV returned `crashed with SIGSEGV`, return
  code -11, `partial_or_unknown` and its printed lines. The reference's headless block, sent through the tool: exit 0,
  `built 1979.2`.
- `execute_code_async` with `commit`: `get_async_status` gave `done` and `completed` without printed output; the global
  read back 6429.2 and the object existed.
- `get_view` with `focus_object` and 600 × 400: an image of that size framed on the object.
- Camera: four `zoomIn` calls changed the camera, but the screenshot `execute_code` returned was fitted to the whole
  model; `saveImage(path, 800, 500, "Current")` in the same call kept the zoom (image read, then its folder deleted).
- Not run: `SCRIPT_BUSY` on overlapping scripts, a restricted access mode, `reload_document`, `run_fem_analysis` and
  `insert_part_from_library`; the skill marks them (read) or says another mode was not run. The snap symptom comes from
  B's evidence.

The five `# run: live` blocks of the reference were then run verbatim, each preceded by one line asserting the active
document: `WB_COUNT 1` then `WB_COUNT 2`; rollback as above; the async block (`done`, 6429.2); the zoom block (image
read, folder deleted).

Verification, provenance: FreeCAD 26.3.0 build 20261203 (AppImage), Python 3.13.18, OpenCASCADE 8.0.2, skill from scratch
copies, on top of commit `abe7aa33`:
- Runner on `freecad-mcp`: 2 pass, 5 live, 0 fail.
- Module tests in a scratch copy of the repository with the new files: 37 OK.
- `get_rpc_status` fields as returned before the runs: `gui_dispatch.state` healthy; `script_execution` `idle`,
  `namespace_lifetime` `FreeCAD process`, `concurrency` `exclusive`; `configuration.applied` remote disabled, allowed IPs
  127.0.0.1, authentication not required; `access_policy` mode trusted, no project roots; `addon_version` 0.1.33,
  `protocol_version` 6, `execute_code_timeout` 90, `max_execute_code_timeout` 1800, `version_check` ok. While stuck it named
  `operation: execute_code` and the task id. The rollback failure message read: "Undo-recorded document changes were
  rolled back. Python state, files and view settings are not restored."; the async start message said the Report View
  shows printed output.
- Documents: `list_documents` was empty before `wbcheck_mcp`, before `wbcheck_mcp2` and before `wbcheck_mcp3`; each was
  the only one open at its `rollback=True` call. In `wbcheck_mcp2` a setup call made a `Part::Box` named `Box` before the
  verbatim blocks; it was not recorded above.

Review (reviewer agent, round 1 of 3): blocking findings. Applied, in scratch, before any copy-in:
- F1 (blocking), statements neither run nor marked: the field values above are now recorded; marked (read): the modal
  dialog section, the token variable, files and view settings under rollback, `get_async_status` states other than
  `done`, the no-argument forms of both status tools, and the tool table's arguments and defaults, taken from the tool
  list the session showed.
- F2, the rollback block relied on an earlier import and an unstated `Part::Box`: it imports `App` and names its
  precondition, and the text says a call made the box first. Rerun in `wbcheck_mcp3` (the only document open): setup
  call, then the block verbatim with `rollback=True`: `rolled_back`; then `['Box']`, Length 10, the variable kept.
- F3, protocol across documents: recorded above.
- F4, the first headless block's GUI branch was unrun: run verbatim through `execute_code` in `wbcheck_mcp3`; the GUI
  branch ran. The text now says it ran both ways.
- F5, the snap fallback named `freecadcmd`: it names `freecad.cmd` and says "most likely a snap build", with the RC
  snap as its evidence.
- F6, the run test checked little: it requires the "was run against" sentence, no source-read wording, the run sections
  unmarked and no `# (read)` block in the reference; the timeout test reads both files.
`wbcheck_mcp3` closed unsaved; `list_documents` empty; no `WB_` global left.

After the fixes: runner on `freecad-mcp` 2 pass, 5 live, 0 fail; module tests in the scratch copy 37 OK.

Review round 2 of 3 (same reviewer): F1 to F6 resolved; no blocking findings. Applied:
- N1, the `get_view` list of views: marked (read), with Isometric and Front named as run.
- N2, (read) also marked text the calls returned: the skill now defines (read) as from the tools' descriptions or the
  messages they return, not tested itself.
- N3, order in `wbcheck_mcp3`: the F4 block ran first and made a `Part::Feature` named `Box`; the setup call removed it
  and made a `Part::Box` named `Box`; then the rollback block ran.
The revised tests fail against the current module skill (4 of 37: the two new tests, the scope test, the marker test) and
pass with the new files: 37 OK in the scratch copy. Runner unchanged by these wording fixes: 2 pass, 5 live, 0 fail.
After the copy-in and the owner's release: module tests in place OK (37); `git diff --check` no output. The release wrote
two records and made B's two (`7c01db08`, `b765876a`) stale.
- Committed as `cf01a6de`, with the owner's removal of B's two superseded record folders.

### Increment D

Probes on FreeCAD 26.3.0 under `freecadcmd -c`, in scratch, before writing (findings 5 and 9 and step 3):
- Feature types: `PointPattern`, `PathPattern`, `CircularPattern` and `Defeaturing` exist; there is no `PartDesign::Common`
  type, `Common` is a `Type` of `PartDesign::Boolean` (`Fuse`, `Cut`, `Common`). Pad, Pocket, Hole, Revolution and Groove
  have `StartType` (`Profile plane`, `Offset`, `Reference`), `StartOffset` (a length; an angle for Revolution and Groove)
  and `StartReference`.
- Tip (finding 5): `body.removeObject(feature)` then `doc.removeObject` moved the Tip back to the previous feature;
  `doc.removeObject` alone left `body.Tip` `None`.
- Fillet names (finding 5): changing a Pad's length kept the names and the fillet built; growing a pocket's radius from 3
  to 12 so that it cut the filleted top edges renumbered them (15 edges to 30): the fillet logged "Invalid edge link",
  its `Base` names became `?Edge4` and so on, its `State` held `Invalid`, while the Body kept the old volume and
  `isValid()` true. The same model with arcs drawn at the corners of the sketch rebuilt `Up-to-date` with the smaller
  volume.
- Start offsets: Pad start offset 4, length 10: z 4 to 14; Pocket and Hole start offset 2 below a sketch at z 10, depth 3:
  wall from z 5 to 8; Revolution offset 30 degrees: the quarter ring's volume and a rotated bound box.
- Patterns: a point pattern put the copies on the points (default `RelativeToFirst` false); a path pattern with the default
  offset each copy from the original by the path point (one hole fell off the plate at x 98.7), and `RelativeToFirst`
  true put them on the path; a circular pattern with 2 circles, 20 and 15 mm, gave 7 holes. A polar pattern about an axis
  outside the part cut nothing and stayed `Up-to-date`.
- `Defeaturing` with `Base = (pocket, [hole wall])` gave back 100000 of a 100 x 100 x 10 plate.
- External edge: a circle dimensioned 6 mm (`DistanceX`) from an edge of an `AdditiveBox`, taken by geometry, moved
  from x 34 to x 54 when the box's length went from 40 to 60, the sketch `Up-to-date`.
- Finding 9: a Body whose last feature is a Pocket, a pattern or a Boolean gave a `Compound` with one solid and no
  `CenterOfMass`; a Body with only an `AdditiveBox` gave a `Solid`; a `Part::Feature` copy of the Compound stayed a
  `Compound` (a first probe that copied a box-only Body said `Solid`, and the skill's first draft was corrected).
- Also: a Body holding two separate `AdditiveBox` features was `Up-to-date` with two solids. `Shape.multiFuse` warns in
  26.3 that it is deprecated and will be removed in 27.2; `fuse` with a list gave the same volumes.

Test first: the three skills added to `CHECKED`; three tests in `Corrections26` (Tip `None` and `body.removeObject`;
"Invalid edge link" and rounds in the sketch; a Body's shape as a Compound). They were written after the probes and before
the copy-in; against the current module skills 5 of 40 failed (the three new tests, the scope test, the marker test).

Changes: every block of the three skills marked `headless` and asserting the value it printed on 26.3 (all printed values
were rerun first; none differed from the old comments except `multiFuse`'s warning). `freecad-partdesign/reference.md`
rewritten so each block stands alone (most from an `AdditiveBox`), fixing the ten baseline NameErrors, with new blocks for
the Tip, start offsets on all five features, the fillet against sketch rounds, point, path and circular patterns,
Common, Defeaturing, and a Tip that never built (null Body shape). `freecad-sketcher` gains a dimension to a feature edge
that follows the model; `freecad-part` the Body-shape Compound block and `fuse` with a list. Carried to Increment H:
`freecad-draft` also names `multiFuse`.

Verification, provenance: FreeCAD 26.3.0 build 20261203 (AppImage), Python 3.13.18, OpenCASCADE 8.0.2, skills from
scratch copies, on top of commit `cf01a6de`:
- Runner on the three skills: 34 pass (part 11, sketcher 8, partdesign 15), 0 fail.
- Module tests in a scratch copy of the repository whose freecad module differs from the real one only in the seven
  files of this increment: 40 OK.

Review (reviewer agent, round 1 of 3): blocking findings. Applied, in scratch, before any copy-in:
- F1 (blocking), the Revolution and Groove start-offset asserts checked only volumes: new probe (`fc_exp10`, `fc_exp11`)
  measured on the feature's shape (the `AddSubShape` centroid was not usable): a quarter-turn ring's centroid at 45.0
  degrees with no offset and 75.0 with 30; the block now asserts 75.0 for the Revolution's added ring and 60.0 for the
  material the Groove (30 degrees from 45) removed. With both offsets set to 0 in a copy, the block fails.
- F2 (blocking), Pocket's start offset had no block: added (start offset 2, depth 3: wall from z 9 to 12).
- F3, the fillet and sketch-rounds comparison was not like with like, and the radius-12 slot could split the plate: new
  probes. `fc_exp12`: a fillet on the four vertical corner edges survived a pocket moved to x 37 and grown to radius 6
  through the right-hand side (one name renamed, `Up-to-date`, one solid); the sketch-arc model also rebuilt.
  `fc_exp13`: a fillet on the right-hand top edge failed when the pocket moved to x 38 and cut that edge (`?Edge9`,
  `Touched, Invalid`), the pocket one solid, the Body's volume unchanged and valid. The block now shows both cases, and
  the skill says a fillet follows a renumbering but breaks when its edge is cut; the sketch-round advice is marked as
  from the 1.1.4 sessions and not rerun. The fillet test now checks that wording and the block's asserts.
- F4, the Sketcher mistakes table contradicted the new paragraph: the row now says to find the edge by geometry.
- F5: `StartReference` and `Spacing` marked (read). A pattern still does not take the Tip on 26.3 (`fc_exp10`: after a
  `LinearPattern` the Tip stayed on the cylinder before it); the skill says so again. The longer Pad that kept its fillet
  names is `fc_exp1` (Length 10 to 25). The polar copies that cut nothing came from the first version of the pattern
  block, which failed for that reason before the box was centred; no probe script holds it.
- F6: the failed Pad's state is asserted as `["Touched", "Invalid"]` again. Not restored: "links out of scope", because
  the loose feature in the example is now an `AdditiveBox` with no sketch, and "the console says why", which no block
  can assert from the console.
- F7: the Part block first asserts a `Solid` for the box-only Body, then the `Compound` after a subtractive cylinder; the
  text names the cylinder as run and the pocket, pattern and boolean as from a probe.
After the fixes: runner on the three skills 34 pass, 0 fail; module tests in the scratch copy 40 OK; against the
current module skills 5 of 40 fail.

Review round 2 of 3 (same reviewer): F1 to F7 resolved; no blocking findings. Applied:
- N1, the Part skill tied the Compound to material being removed, though the probe's boolean was a `Fuse`: it now names
  the four cases and the box-only `Solid`.
- N2, the renamed-fillet assert compared lists: it compares sets.
- N3, "not rerun on 26.3" overstated: the skill says the sketch-round model rebuilt on 26.3 under the renaming change and
  that the cut-corner case was not run.
- N4, the Sketcher reason contradicted the fillet result: it now says a cut or split edge can be lost, and that whether
  an external reference follows a renumbering was not run.
After the fixes: runner on the three skills 34 pass, 0 fail; module tests in the scratch copy 40 OK.
After the copy-in and the owner's release: module tests in place 40 OK; `git diff --check` no output. The release wrote
two records and made C's two (`3ffd5d43`, `ceb26a29`) stale.
- Committed as `6c7c2833`, with the owner's removal of C's two superseded record folders.

### Increment E

Test first, before any probe: both skills added to `CHECKED`; three tests in `Corrections26` (the stale Body: "last good
shape", `Invalid`, an assert on `Invalid`; `check(True)` beside `isValid()` and "overshoot"; Mass Properties named).
Against the current module skills 5 of 43 failed (the three new tests, the scope test, the marker test).

Runs on FreeCAD 26.3.0 (AppImage, OpenCASCADE 8.0.2) under `freecadcmd -c`, in scratch:
- Old examples: all six inspection blocks and, run with their helper, all six parameters blocks printed the values in
  their comments.
- Finding 6: a VarSet drove a fillet's radius (1 mm, volume 3983.22); at 12 mm the Fillet's `State` was
  `Touched, Invalid` while the Body, the box and the VarSet read `Up-to-date` and the Body kept volume 3983.22 and
  `isValid()` true; at 2 mm it rebuilt (3934.4).
- Finding 7: 27 touching and near-touching booleans (flush, coincident, tangent, gaps from 1e-3 to -1e-3, seam on seam;
  the B-spline and after-a-fillet cases never ran, the script stopping at a face it could not build) all passed `isValid()` and `check(True)`; the reported failure was not reproduced on OCCT 8.0.2, so the
  skill marks it as from the 1.1.4 sessions. A pocket tool ending 1e-5 below the top face left a skin: valid, volume
  3900.0002, top-face area 400 against 375 with a flush or overshooting tool. Halves by `common` about x = 10: a holed box
  1858.63 and 1858.63, summing to the whole; a compound of two overlapping boxes reported 8000 and halves of 0 and 0; fused,
  6000 and 3000 and 3000. (A side fuse with a 1e-5 gap gave two solids; not used in the skill.)
- Mass Properties: `Std_MassProperties` ("Calculates mass properties of selected objects") was listed in the running
  GUI through the MCP server, with `get_rpc_status` healthy and `list_documents` empty, read-only, no document opened and
  the command not run; `MeasureGui` exposes only `QuickMeasure`; `Mod/Measure/MassProperties.py` and
  `MassPropertiesGui.py` are 22-line stubs. A shape's `Mass` equalled its volume, and `MatrixOfInertia`,
  `PrincipalProperties`, `getMomentOfInertia` and `getRadiusOfGyration` matched the box formulas; a `Compound` lacks them.

Changes: every block of both skills marked `headless` and asserting; the parameters reference rewritten so each block
stands alone (the five baseline NameErrors fixed; VarSet and derived values in one block, the sheet and its formula in
another, the bad expression on an `AdditiveBox`), with a new block for a value that breaks a feature and a helper that
lists every `Invalid` object; the inspection reference gains the near-miss skin, the halves check and mass properties.
Both skills name 26.3; the inspection skill adds `check(True)` beside `isValid()`, overshooting tools, the halves check
and mass properties.

Verification, provenance: FreeCAD 26.3.0 build 20261203 (AppImage), Python 3.13.18, OpenCASCADE 8.0.2, skills from
scratch copies, on top of commit `6c7c2833`:
- Runner on the two skills: 14 pass (parameters 5, inspection 9), 0 fail.
- Module tests in a scratch copy of the repository whose freecad module differs from the real one only in the five files
  of this increment: 43 OK.

Review of E: the `reviewer` agent (read-only), round 1 of 3, recommendation "blocking findings".
- Applied F1 (blocking): the flush-tool warning was unrun on 26.3; the reference now asserts a flush tool opens the pocket
  (top 375), and the skill says so and marks the touching-face warning as from the 1.1.4 sessions.
- F2 (blocking, the owner's): step 3's boolean with `isValid()` true and `check(True)` raising, and the overshoot that
  clears it, was not reproduced on 26.3 (27 cases). Recorded as a deviation from step 3 and, against completion
  criterion 4, as deferred for that part of finding 7: no 26.3 case exists to run. The skill carries the 1.1.4 report as
  (read) and adds the stops-short skin and the halves check, which were run. Left to the owner to accept.
- Applied F3 as a record: the `Std_MassProperties` listing used the live GUI outside E's headless verification and
  outside the live-run protocol (no `wbcheck_` document; read-only, `list_documents` empty before, no document opened).
- Applied F4: the tests now require "call it beside `isValid()`", the flush assert, "no scripting entry point" and the
  `PrincipalProperties["Moments"]` block; still 5 of 43 fail against the current module skills.
- Applied F5: the halves block asserts `common` returned 0 and 0 for the overlapping compound, and the skill says the
  sum against the whole caught it.
- Applied F6: `Dims.Outer` became `Dims.BaseWidth`, and the unasserted console claim was removed from both files.
- Applied F7: "no scripting entry point that returns its figures (read)", with `FreeCADGui.runCommand` only opening the
  dialog (read).
- After the fixes: runner 14 pass, 0 fail; module tests in the scratch repository 43 OK. No second round asked: the
  remaining blocking item is the owner's decision, not a text fix.
- The owner accepted the F2 deviation (finding 7's failing boolean left unmet on 26.3, followed up outside this plan) and
  released the package tree; in place, the module tests ran 43 OK and `git diff --check` was clean.
- Committed as `bee21899`, with the owner's removal of D's two superseded record folders.

### Increment F

Test first, before any probe: the four skills added to `CHECKED`; two tests in `Corrections26` (the mesh skill says a
cross-section of an unrepaired mesh breaks up and names `crossSections` and `repair`; it gives the shape of
`getSelfIntersections()` as two facet indices and two vectors, and the reference calls both); one test for the runner
(below). Against the current module skills 4 of 46 failed (the two mesh tests, the scope test, the marker test).

Runs on FreeCAD 26.3.0 (AppImage, OpenCASCADE 8.0.2) under `freecadcmd -c`, in scratch:
- Old examples: image-to-model and import-export gave the values in their comments (image blocks chained with their
  helper; import-export blocks 1 to 5 as written). The mesh blocks chained gave all but the mesh Booleans: the skill's
  `intersect` 541.7 and `difference` 333.3 were each one of several values (below).
- Finding 8, cross-sections of a 164-facet cylinder cut at z = 10: sound, one closed polyline of 85 points; three facets
  removed, one open polyline of 82 points, and `fillupHoles` returned the closed 85; 40 facets doubled, a closed polyline
  of 85 and an open fragment of 41 points with `isSolid()` still true, and `removeDuplicatedFacets` returned one closed 85;
  two box meshes joined with `addMesh`, three polylines of 3, 5 and 9 points. Flipped normals (55 of them) and unmerged
  vertices at 1e-3 did not change the section (`isSolid()` stayed true for the first).
- `getSelfIntersections()` on two overlapping box meshes: a `tuple` of 12, each `(int, int, Vector, Vector)`, the first
  `(3, 16, Vector(10, 5, 5), Vector(10, 5, 10))`. `hasSelfIntersections()` true and `isSolid()` true together.
  `fixSelfIntersections` left 14 facets, no intersections and `isSolid()` false.
- Mesh Booleans are not repeatable: 20 calls on two boxes with coincident faces gave `unite` 1166.7 every time,
  `intersect` 416.7, 541.7, 666.7 or 791.7 (1, 9, 7 and 3 times) and `difference` 208.3 or 333.3 (12 and 8 times), all open;
  20 calls on two boxes with no coincident face gave volume 1875.0 every time, 35 or 36 facets, and `isSolid()` true 11
  times and false 9 times.
- `mesh_report.py` (sha256 `4f7930f4…`, the pinned value, file untouched) on a generated 1025-facet part with one stray
  triangle: started as `freecadcmd <script> -- part.stl --repair --json out.json`, exit 0, 1 tiny component before the
  repair, a closed solid after, coverage 0.992, cylinders of radius 4.0 and 8.0; started as `-c` with `sys.argv` set,
  the same report byte for byte; started as `-c "exec(open(script).read())"` with no argv, nothing printed, exit 0; a
  `--json` target equal to the input, exit 2 with "refusing"; a missing mesh file, one line `Exception while processing
  file`, exit 0. This settles F4: the skill now says how to start it each way.
- `getSegmentsOfType("Plane", 0.05, 30)` on that part: three segments (130, 130, 252 facets), not all of its faces;
  "Cylinder": none. `cv2` and `skimage` raise `ModuleNotFoundError`; `PIL`, `numpy`, `scipy` import.

Changes: every block of the four skills marked `headless` and asserting, each standing alone (the 15 baseline failures
fixed); a new mesh block for self-intersections and one for cross-sections of a defective mesh; a new reverse-engineering
block that starts the script all four ways through `subprocess`; mesh Boolean claims rewritten as ranges; the `isSolid()`
caveat and the cross-section caveat added to the mesh skill; the import-export text no longer uses the word "installs".

One change outside the five skill folders, in the module's tests: `run_examples.py` now replaces the text `<skill folder>`
in a block with the skill's own folder (`with_folder`, refusing a folder with a quote, a backslash or a line break; one
test), because the reverse-engineering blocks name the bundled script by that placeholder, the baseline's one
`ModuleNotFoundError` came from it, and a block runs in an empty temporary folder.

Verification, provenance: FreeCAD 26.3.0 build 20261203 (AppImage), Python 3.13.18, OpenCASCADE 8.0.2, skills from scratch
copies, on top of commit `bee21899`:
- Runner on the four skills: 25 pass (mesh 9, reverse-engineering 7, image-to-model 4, import-export 5), 0 fail; the mesh
  skill three more times, 9 pass each.
- Module tests in a scratch copy of the repository whose freecad module differs from the real one only in the eleven files
  of this increment: 46 OK.

Review of F: the `reviewer` agent (read-only), round 1 of 3, recommendation "no blocking findings", six non-blocking items,
all applied:
- F1: the reverse-engineering reference said three ways to start the script and showed two; it now says two, and the
  third (no `sys.argv`, nothing runs) is in the paragraph under it.
- F2: the skill and the reference now use one spelling, `<skill folder>`.
- F3: the vacuous `none.json` assert became an assert on the output; the upside-down block now measures a mask and
  flips it (centre 5.45 mm down, 42.55 mm up).
- F4: the cross-section test now needs "`crossSections` on an unrepaired mesh returns fragments" and "one closed
  polyline"; still 4 of 46 fail against the current module skills.
- F5: the overlapping-boxes cut in the mesh block is at z = 7 and only asserts more than one polyline; the skill says
  "more than one polyline" and no longer "several that cross". (The 3, 5 and 9 points above were at z = 10.)
- F6: the image-to-model skill says the libraries were present "in the 26.3 AppImage".
- After the fixes: runner 25 pass, 0 fail; module tests in the scratch repository 46 OK.
- The owner released the package tree; in place, the module tests ran 46 OK and `git diff --check` was clean.
- Committed as `db1a2601`, with the owner's removal of E's two superseded record folders.

### Increment G

Test first, before any probe: both skills added to `CHECKED`; two tests in `Corrections26` (the FEM skill names
`GeometricalNonlinearity = False`, `SubdivisionAlgorithm = "All Hexahedra"`, `run_fem_solver` and `Fem::FemPostPipeline`, and
its reference calls the last two; the assembly skill names `JointObject.RigidGroupJoint` and `Placement1`, and its reference
creates one and reads `ObjectsToRigidGroup`). Against the current module skills 4 of 48 failed (the two tests, the scope
test, the marker test).

Runs on FreeCAD 26.3.0 (AppImage, OpenCASCADE 8.0.2) under `freecadcmd -c`, in scratch:
- Old examples: the FEM blocks, chained with their helper after replacing `GeometricalNonlinearity = "linear"` by `False`
  (the baseline's only API break; the property is `App::PropertyBool` on both solver makers), gave the values of the old
  text: tip 1.591 mm (0.835 of the 1.905 of beam theory), 0.604, 0.834 and 0.935 at 5.0, 2.5 and 1.5 mm, a force of 1000.0
  and 1000000.0 mm*kg/s^2 for a bare number and for 1000 N, the "neither volume nor shell or edge elements" message, and
  `Part` an `AttributeError`. `ccx` and `gmsh` are in the AppImage and on `PATH`. The assembly blocks, chained, gave the
  structure and joint types, the Fixed joint (z 10 to 20), the wrong form accepted (z 0 to 10, both placements the identity),
  the flip and second flip, the Revolute joint unmoved (45.0 deg, change 0.0); two values differed (below).
- Differences in the assembly skill on 26.3: with the correct form `Placement1` is (0, 0, 10) and `Placement2` the identity
  (the old text had `Placement2` at (0, 0, 10)); a joint `Offset2` of +5 in X moved the block to `XMin` -5.0, and the
  expression-driven shifts of 8 and 12 gave -8.0 and -12.0 (the old text said 5.0, 8.0 and 12.0).
- Rigid Group: the GUI command for it calls `JointObject.RigidGroupJoint(joint, objects)` on an `App::FeaturePython` made in
  the joint group; made so, headless, with a block (joined to the base) and a third link: after a 5 mm offset of the block's
  joint the third link's placement went from (100, 50, 40) to (95, 50, 40); with no group it stayed. `JointTypes` has no
  Rigid Group (13 entries, unchanged). Creating the group logs an `AttributeError` ("Property container has no property
  'RigidPlacements'") from `onChanged`; it does not stop it and `RigidPlacements` and `ObjectsToRigidGroup` exist afterwards.
- Gmsh hexahedra, on a 100 x 10 x 10 mm box at `CharacteristicLengthMax` 2.5: default 3585 tetrahedra; `RecombineAll` with
  `Recombine3DAll` 3590 tetrahedra; `Algorithm3D = "HXT"` 3684 tetrahedra; `SubdivisionAlgorithm = "All Hexahedra"` 14172
  hexahedra and no tetrahedra (with the recombine flags too, 14236). At 5.0 mm: 502 tetrahedra, tip 1.121 to 1.149 mm
  (0.59 to 0.60), against 1984 to 2008 hexahedra, 1.851 mm (0.972); at 10 mm, 888 hexahedra, 0.952.
- The framework solver: `ObjectsFem.makeSolverCalculiX` makes a `Fem::FemSolverObjectPython` with `WorkingDirectory` and no
  `WorkingDir`; `femsolver.run.run_fem_solver(solver, folder, blocking=True)` returned `None` and wrote `FEMMesh.inp`,
  `.frd`, `.dat` and a `.vtm`; no `Fem::FemResultObject` appeared, but a `Fem::FemPostPipeline` `FrameworkSolverResult`
  (and a `FrameworkSolverOutput` text document); `getDataSet()` is a `vtkUnstructuredGrid` of 2779 points whose point data
  holds `Displacement`, `Stress`, `Strain`, `Error`, the principal stresses and their directions, `von Mises Stress`,
  `Tresca Stress`; the largest displacement 1.853 mm (0.973), against 1.851 mm from the ccx tools solver on a hexahedral
  mesh of the same size. Not checked: whether the GUI makes it the default solver of a new analysis.

Live FEM run (step 3), under the live-run protocol, through the MCP tools: `get_rpc_status` healthy (`version_check: ok`,
addon 0.1.33, protocol 6, `quiescent`), `list_documents` `[]`; `create_document wbcheck_fem`; one `execute_code` (no
screenshot) built the 100 x 10 x 10 mm beam, material, fixed face, 1000 N force along `Edge2`, and a Gmsh mesh of 3526
tetrahedra (`create_mesh()` returned `None`), with no solver; `run_fem_analysis` (`include_screenshot` false, timeout 300)
returned success: max von Mises 456 MPa, max displacement 1.578 mm (0.828 of 1.905), 1061 nodes, the load "Force = 1000 N
... direction [0, 1, 0] (along Beam:Edge2)", result object `CCX_Results`, solver object `CalculiX`, and a working folder under
the system temporary folder. A following `execute_code` showed the solver it made to be a `Fem::SolverCcxTools` (the ccx
tools solver, not the framework one) with both `WorkingDir` and `WorkingDirectory`, and the analysis holding `CalculiX`,
`CCX_Results`, `Pipeline_CCX_Results` and `ccx_dat_file`. Every call of the run named `wbcheck_fem` (`create_document`, the
build call through `App.getDocument("wbcheck_fem")`, `run_fem_analysis` with `doc_name`, the check call, and the close);
`rollback` was not used. Cleanup: `closeDocument` through `execute_code`, nothing saved; `list_documents` `[]`;
`get_rpc_status` healthy and `quiescent` again. Left behind: the solver's working folder under the system temporary folder,
which `run_fem_analysis` made, outside the document and outside the protocol; the owner may remove it.

Changes: every block of both skills marked `headless` and asserting, each standing alone (the 12 baseline failures fixed:
two blocks for assembly, two for FEM, with Gmsh-dependent figures asserted as ranges); the FEM skill gains the bool
property, hexahedral meshing, the framework solver and `run_fem_analysis`; the assembly skill gains the corrected
placements and offset sign and the Rigid Group.

Verification, provenance: FreeCAD 26.3.0 build 20261203 (AppImage), Python 3.13.18, OpenCASCADE 8.0.2, skills from scratch
copies, on top of commit `db1a2601`:
- Runner on the two skills: 4 pass (assembly 2, FEM 2), 0 fail, three times in a row; mutated copies (a reversed sign, a
  reversed order of tips) failed as they should.
- Module tests in a scratch copy of the repository whose freecad module differs from the real one only in the five files of
  this increment: 48 OK.

Review of G: the `reviewer` agent (read-only), round 1 of 3, recommendation "no blocking findings", four non-blocking items,
all applied:
- F1: the framework-solver block's "no result object" assert passed on the ccx tools run's leftover; it now counts the
  result objects before and after `run_fem_solver` and requires the count unchanged.
- F2: the live record now says every call named `wbcheck_fem`, that `rollback` was not used, and that the solver's working
  folder under the system temporary folder was left behind.
- F3: the FEM skill now says the `run_fem_analysis` result is the Python-object class `Fem::FemResultObjectPython` of the
  `Fem::FemResultObject` the ccx tools solver makes.
- F4: the skill now says which solver the GUI makes by default has no scripting entry point that was found; the plan's
  "as the default" part of the outcome is therefore recorded as having none, not as verified.
- After the fixes: runner 4 pass, 0 fail; module tests in the scratch repository 48 OK.
- The owner released the package tree; in place, the module tests ran 48 OK and `git diff --check` was clean.
- Committed as `101e2291`, with the owner's removal of F's two superseded record folders.

### Increment H

- Test first: the six skills were added to `CHECKED` and three `Corrections26` tests were added (Draft names and array fusing;
  the addon versions and the `Position` keyword; the GUI camera advice and live examples). Against the unchanged module
  skills 5 of 51 tests failed (the three new ones, the scope test and the marked-blocks test), as expected.
- Baseline from A for these six: draft 21/21, curved-shapes 1/1, curves 1/5, gui-and-workbenches 8/12, techdraw 3/11 and
  surface 13/13 ran. Every unmarked print-and-comment block was converted into an asserting `# run: headless` block (a
  scratch converter ran each block under `freecadcmd`, read the printed values and wrote asserts; the loops with a print were
  turned into one assert on a list, by hand where nested). The techdraw blocks that failed (`make_page` not defined)
  now define the two helper functions at their top.
- Found on 26.3 and written into the skills:
  - Draft: the camelCase names (`makeLine`, `makeCircle`, `makeRectangle`, `makePolygon`, `makeWire`, `makeArray`) are
    deprecated since 26.3, removal in 28.3; each call raises `DeprecationWarning`; they are no longer the same objects as the
    snake_case names (the skill said they were). `make_polar_array` and `make_circular_array` take `axis=None` (Z),
    and `axis=Vector(0,1,0)` turns a polar array about Y. 45 `make_` names, not 38. `Part.Shape.multiFuse` is deprecated
    since 26.3 (removal 27.2): the skill's mistakes table now says `fuse([...])`, with an asserting example (two half-overlapping
    faces: 100.0 as a compound, 75.0 fused).
  - Surface and TechDraw: every value of the 1.1.4 runs held on 26.3 (seven Surface types, the fill results and areas, the
    page, view, dimension and DXF examples) except one: TechDraw has 55 object types on 26.3, not 45 (the review found
    the skill still said 45; corrected). Otherwise only the version wording changed.
  - Curves: the installed addon is 0.7.1, not 0.6.83 as this plan says. The four feature examples ran live and gave the
    owner's 0.6.71 values (1066.7, 20.0, 100.01, 100.0 and 200.0); the library modules import headless and the four
    feature modules raise `AttributeError` (`addCommand`) headless, now an assert.
  - Curved Shapes 1.00.15: the example gave 62758 (6 items) and 62863 (8 items); `Axis=V(100,0,0)` still gives an empty
    result with no error. The skill's `Positions=` keyword is wrong: `makeCurvedArray` takes `Position=[...]`, and
    `Positions` is the property. Each is used and its wire count asserted; the wrong keyword `Positions=` was seen to
    raise `TypeError` in a probe, not in an example. The unchecked constructors stay marked as not run.
  - GUI: the task panel, the command, the view provider, a workbench class (add, activate, check its toolbar and menu,
    remove), the scene graph and the 3D view calls ran live and are asserted. Camera advice now matches C: the
    `execute_code` screenshot is fitted to the whole model, `saveImage(path, w, h, "Current")` keeps a zoom, `get_view` with
    `focus_object` frames an object. Registering a command name twice raised no error on 26.3, and a command stays registered
    until FreeCAD restarts. The folder-loading of a workbench at start-up was not run.
- Live runs, 2026-12-09, FreeCAD 26.3.0, addon and server 0.1.33 (protocol 6): before each, `get_rpc_status` healthy and
  `list_documents` `[]`; a disposable document (`wbcheck_gui`, `wbcheck_gui2`, `wbcheck_gui3`, `wbcheck_curves`,
  `wbcheck_curves2`) each time, closed with `FreeCAD.closeDocument`; after the last, `list_documents` `[]` and the server
  healthy. `rollback` was not used. Two probe commands (`WbCheck_Command`, `WbCheck_Command2`) and the example's
  `My_Command` stay registered in the owner's running FreeCAD until it restarts: no call removes a command. The 3D view's
  camera type was Orthographic before the first run and Perspective after it; the view belonged to the closed disposable
  document. The 3D-view example now sets the camera type back, and the workbench example removes its stand-in module; both
  changed blocks were run again live, as written, and their asserts held (the type was Orthographic at the end). Every
  live block was run as written in the reference: Curves four blocks together, the task panel, command, view provider,
  workbench and 3D view together, the scene graph alone, and the workbench and 3D view again after the review.
  The first run of the workbench example left its stand-in `MyCommands` module in the running session's `sys.modules`; the
  rerun replaced it and deleted it, and the last check read `"MyCommands" in sys.modules` as False.
- Verification as run: `run_examples.py` over the six skills, pass 57, fail 0, live 10, fragment 2, unmarked 0 (FreeCAD
  26.3.0, Python 3.13.18, OpenCASCADE 8.0.2); mutation checks (one asserted value changed in each of Draft, Surface, TechDraw,
  Curved Shapes and GUI) each failed one block; module tests in the scratch repository 51 OK.
- Changes: `SKILL.md` and `reference.md` of `freecad-draft`, `freecad-surface`, `freecad-techdraw`, `freecad-curves`,
  `freecad-curved-shapes`, `freecad-gui-and-workbenches`; `tests/test_freecad_module.py`.

Review of H: the `reviewer` agent (read-only, it ran nothing), round 1 of 3, recommendation "blocking findings", three
blocking and the rest non-blocking:
- B1 (applied): the TechDraw skill said 45 object types while its example asserts 55; the skill now says 55 (45 on 1.1.4),
  and the stale echo comments of the old prints in the TechDraw and Draft references were removed.
- B2 (applied): the Draft skill's "Not run" section still said 38 `make_` functions; it says 45.
- B3 (applied): the 3D-view example left the camera type changed against the skill's own advice; it now sets it back, and
  the workbench example removes its stand-in module. Both blocks were run again live and held.
- Non-blocking, applied: the Curved Shapes example asserts `Items` for the keyword and the property paths; the Curves
  skill marks the 1000.0 straight-rail area as the owner's 0.6.71 value, not repeated, and the README remark as (read);
  the Draft skill marks the "same objects on 1.1.4" claim as read from the earlier checks; the empty Helpers heading was
  removed; the TechDraw example asserts that `TechDrawGui` cannot be imported headless; the Result's live-run counts and
  its Surface and TechDraw claim were corrected.
- Non-blocking, not applied, with the reason: the looser range asserts for the Curved Shapes volume with 8 items (62863
  varies with the loft) and the surface area; asserts of defaults of `makeArray`, `rotate`, `scale` and `use_link`; the
  GUI skill's statements with no example (`QUiLoader`, `claimChildren`, the colour properties and `setCamera`), and the
  `Twists` property. None is a claim of a run; they are advice carried over from the earlier skill. Recorded as a todo.
- Not checked by the reviewer: the runner output, the live runs, the mutation checks and the test counts.
- After the fixes: runner pass 57, fail 0, live 10, fragment 2; module tests in the scratch repository 51 OK.
- The owner released the package tree; in place, the module tests ran 51 OK and `git diff --check` was clean.
- Committed as `1c534a4b`, with the owner's removal of G's two superseded record folders.

### Increment I

- Step 1, the trial before any change. The fixed request, to be given word for word in both trials:
  "In a new FreeCAD document make a 40 by 25 by 10 mm plate: sketch a rectangle attached to the XY plane, pad it 10 mm,
  fillet the four vertical edges at 3 mm, and check the volume. Test the script headless first, then run it in the live
  session." It needs a sketch attached to a plane (freecad-sketcher, freecad-partdesign), a fillet (freecad-part,
  freecad-partdesign) and a headless test before the live run (freecad-python, freecad-mcp). The owner runs it in a fresh
  session in a scratch CAD project with the module from this branch at `1c534a4b`.
- Trial 1 (before any change), run by the owner, module at `1c534a4b`, the fixed request, word for word. Skills loaded:
  `freecad-mcp`, then `freecad-partdesign`, both before the model was built (the paste shows them as the first two
  actions, then the headless run, then the live run). Not loaded: `freecad-python`, `freecad-sketcher`, `freecad-part`,
  although the request names a sketch, a fillet and a headless test. The result was correct: a fully constrained sketch
  on XY, a 10 mm pad, four 3 mm fillets picked by geometry, volume 9922.7433 mm3 against the hand value 9922.7433, valid,
  one solid, headless first and then live; nothing saved or committed. The record is the owner's pasted summary, not a
  log, so the order of the loads against the first FreeCAD call is as the paste shows it.
- Test first: a `Routing` test class (4 tests): the `freecad-python` section "Which skill to load" has a table whose second
  column names each of the other 19 skills exactly once; the section says to load the skill before the first FreeCAD
  call; the `freecad-python` description says "any FreeCAD", "headless" and "table"; and the descriptions of the sketcher
  (attach, plane), part and partdesign (fillet), mcp (live, headless) and mesh (cross-section) carry the words the
  trial request used. Against the unchanged skills all 4 failed (55 tests, 4 failures). After the review a fifth test
  (the rows for the headless test, a plain fillet and mesh cross-sections) and two checks (each row has a task text; the
  reverse-engineering description carries no "section") were added, 56 tests.
- Changes (the existing description rules, "Use when " and at most 300 characters, already hold and are tested):
  - `freecad-python`: a "Which skill to load" section before "Version numbers", with the rule and a 19-row table; the
    description now starts "Use when starting any FreeCAD task, before the first FreeCAD call" (234 characters).
  - `freecad-sketcher`: the description names attaching a sketch to a plane or face (243); `freecad-mcp`: a live
    session and testing headless first (226); `freecad-mesh`: cross-sections (265). `freecad-reverse-engineering` was
    first given "cross-sections" too (262) and the review found it teaches none, so that description was restored.
  - `freecad-part` and `freecad-partdesign` already name fillets and were not changed.
  - A first draft of the FEM row named Gmsh, and the existing Gmsh-row test (exactly one line with that word) failed;
    the row was reworded.
- Verification as run: module tests in the scratch repository 56 OK; `run_examples.py` over the four touched skills
  and reverse-engineering, pass 35, fail 0, live 5. The routing itself is shown only by the second trial.

Review of I: the `reviewer` agent (read-only, it ran nothing), round 1 of 3, recommendation "blocking findings", one
blocking and the rest non-blocking:
- B1 (applied): the reverse-engineering description named cross-sections that its skill does not teach (only the mesh
  skill does); the description is restored to its committed text and a test now requires that it carry no "section".
- Non-blocking, applied: the Part row now names a fillet or chamfer on a plain solid; the live-session row also names
  testing a script headless; the mesh row (editing, cross-sections, repair) and the file row (STEP, IGES, BREP, STL or
  3MF for printing or exchange) say which skill wins when both could apply; each table row must have a task text.
- Non-blocking, not applied: a table that pairs the right skills with wrong task text can still pass the name check; the
  test cannot judge meaning, and the second trial is the check of the routing. Substring checks stay substring checks.
- Not checked by the reviewer: the test and runner counts, exact character counts, the trial 1 paste and the effect of the
  routing.
- The owner released the package tree; in place, the module tests ran 56 OK and `git diff --check` was clean after the
  trailing blank line of this record was removed.
- Trial 2 (after the change), run by the owner: the project upgraded from this branch with the preview's digest, the skills
  rendered again, a fresh session, the fixed request word for word. Read afterwards: both the module copy and the rendered
  copy of the project carry the new descriptions of `freecad-python` and `freecad-sketcher`, so the session had them.
  Skills loaded: `freecad-mcp`, then `freecad-partdesign`, before the first FreeCAD call: the same two as trial 1, in
  the same order. Not loaded: `freecad-python`, `freecad-sketcher`, `freecad-part`. The result was again correct (valid,
  one solid, 9922.743 mm3 headless and live; nothing saved). The record is the owner's pasted summary, not a log.
- Outcome of step 5: the route loads no more skills than before. By the plan this is reported to the owner and not committed
  as a fix; the owner decides. One trial each way is a small sample of a model's choice, and the request was answered
  correctly both times, so what the table and the descriptions bought is not shown.
- The owner's decision after trial 2: try a chain from the skills that did load (recommendation: option 3, accepted). The
  plan's Increment I gained step 6 and one affected area for it; that needs the owner's new approval before any of it is
  done. Nothing of step 6 has been started. The uncommitted state is the package tree as released for the first part.
- The owner approved the changed plan (`wb plan-status` reads approved). A first attempt by the agent with the previewed
  digest was refused as owner-run; the owner's own run from this session's input was refused for lack of a terminal; the
  agent's second attempt, after the owner asked for it, was accepted. No other route was tried.
- Step 6, test first: two tests in the `Routing` class: the opening paragraph of `freecad-mcp` and of `freecad-partdesign`
  starts "Before the first FreeCAD call, load `freecad-python`" and names `freecad-sketcher`, and the PartDesign opening
  names `freecad-mcp`. Against the current skills both failed (58 tests, 2 failures).
- Step 6, change: one sentence at the start of the opening paragraph of each of the two skills. `freecad-mcp`: load
  `freecad-python` (its table names the other skills), and, when the task builds a model from a sketch, `freecad-sketcher`
  and `freecad-partdesign`; this skill covers only the tools. `freecad-partdesign`: load `freecad-python`, `freecad-sketcher`
  for the sketch under a Pad, Pocket or other sketch-based feature, and `freecad-mcp` when the script runs live.
  Before the change, `freecad-partdesign` already named `freecad-python` and `freecad-sketcher` in passing later in the
  paragraph, and trial 2 shows that did not load them; `freecad-mcp` named `freecad-python` and `freecad-image-to-model`
  and never `freecad-sketcher`, so for it the change adds a pointer as well as moving one.
- Verification as run for step 6: module tests in the scratch repository 58 OK; `run_examples.py` on the two skills, pass 17,
  fail 0, live 5 (their examples are not edited).

Review of step 6: the `reviewer` agent (read-only, it ran nothing), round 2 of 3 for the increment, recommendation "no
blocking findings", five non-blocking items:
- Applied: the PartDesign sentence said the sketcher is for "the sketch under every feature", which is wrong for a Fillet,
  pattern or Boolean (it now says a Pad, Pocket or other sketch-based feature); the `freecad-mcp` sentence said sketcher "or"
  PartDesign (now "and", as the routing table has it); the Result's claim that both skills already named the sketcher was
  false for `freecad-mcp` and is corrected above; the tests now require both of those wordings.
- Recorded, not changed: the tests cannot tell that a sentence that starts right says something wrong after it; the
  existing scope test still passes by looking anywhere in the opening paragraph although the scope sentence is no longer
  first; the PartDesign sentence also names `freecad-mcp`, which the plan's step 6 text does not list (it follows from the
  trial, where `freecad-mcp` loaded, and costs nothing).
- Not checked by the reviewer: the test and runner counts and any effect on what loads; that needs trial 3.
- After the fixes: module tests in the scratch repository 58 OK; runner on the two skills pass 17, fail 0, live 5.
- The owner released the package tree for step 6; in place, the module tests ran 58 OK and `git diff --check` was clean.
- Trial 3 (after step 6), run by the owner: the project upgraded and rendered again from this branch, a fresh session, the
  fixed request word for word. Skills loaded, in this order and before the first FreeCAD call: `freecad-python`,
  `freecad-mcp`, `freecad-sketcher`, `freecad-partdesign`. Not loaded: `freecad-part`, which the request does not need.
  The result was correct (valid, one solid, 9922.743 mm3 headless and live; the script asserts it); the session wrote
  one script into the scratch project, which is the owner's and outside this repository. The record is the owner's pasted
  summary, not a log.
- Outcome of step 6: the route loads two more skills than in trials 1 and 2 (`freecad-python` and `freecad-sketcher`), both
  the ones those trials left out. It is one run of a model's choice, so it shows the change did something on this request,
  not that it will every time; the first part of the increment (table and descriptions) was not shown to help on its own
  in trial 2, and the chain sentences were added after it, so the two are not separated.
- Committed as `a9d77db6`, with the owner's removal of H's two superseded record folders and of the two never-committed
  records of this increment's first release.

### Increment J

- Test first: with `CHECKED` removed (every test that used it now uses `SKILLS`) and the scope test requiring "FreeCAD
  26.3" of all twenty openings, the declaration gets a test that its description names FreeCAD 26.3 and not 1.1. See it
  fail against the current `module.json`, then change the description. Run against the unchanged declaration, 59 tests,
  1 failure: the new declaration test only (the scope test already held, as the twenty openings name 26.3).
- Changes: `tests/test_freecad_module.py` without `CHECKED` (the docstring, the scope test, the marked-blocks test now
  over all twenty skills, and the new declaration test); `module.json`: the description is now "Advice for scripting
  FreeCAD 26.3 from Python: a core skill and skills for single workbenches, addons and tasks, with examples run on 26.3."
- The runner over all twenty skills, run from the repository's own skills folder (provenance: FreeCAD 26.3.0 build 20261203
  (Git shallow), Python 3.13.18, OpenCASCADE 8.0.2, repository at commit `a9d77db6`, run 2026-12-09): pass 150, fail 0,
  live 17, fragment 3, unmarked 0, exit 0. This output came from the in-place run (see the mistake below); the files are
  unchanged since. The 17 live blocks (curves 4, gui 6, macros 2, mcp 5) and 3 fragments are not run by the runner; the live
  blocks were run through the MCP server in B, C and H and are recorded there; G ran the live FEM analysis, which is not a
  marked block. "Examples run on 26.3" in the description therefore means the 150 headless blocks plus those live runs.
- Module tests in the scratch repository with both changed files: 59 OK.
- Not yet run at this point: the copy-in, the release, the module tests in place, `tests/run_all.py`, `wb check`,
  `wb run code-work check` and `git diff --check`.
- Review of J: the `reviewer` agent (read-only, it ran nothing), round 3 of 3 for the increment, recommendation "no blocking
  findings". It found the test diff exactly as step 1 says, nothing weakened or dropped, and no other test or document that
  reads the old description. Applied: the Result's live-run letters (B, C, H, not G), the passing scratch run, the list of
  checks not yet run, and the note that the runner output came from the in-place run. Recorded, not changed: "examples run on
  26.3" counts live runs as well as the runner (stated above); a historical docstring in `Corrections` still says 1.1.4,
  which is accurate for those corrections; the plan's finding 7 criterion is only partly met (the failing boolean was not
  reproduced on 26.3, the owner accepted this in E). Todos added for what the Result lists as undone: the runner's
  in-place `__pycache__` hazard, the leftover solver folder and registered test commands, and the two unverified claims
  (framework solver default, workbench folder loading) with the Curves version; the finding 7 reproduction and the unverified
  advice were already listed. The roadmap still says "FreeCAD 1.1" in two places; a roadmap change is the owner's
  decision and was not made.
- The owner released the package tree. In place: the module tests 59 OK; `git diff --check` clean; `wb check` "found no
  problems"; `wb run code-work check` "checked 129 plans, found no problems".
- The full suite, `python3 -B -W error tests/run_all.py`, ran 9080 tests in 15 roots. Every root passed except the
  repository's own `tests` (4701 tests, 4 failures, 3 skipped); the freecad module root passed. The four failures:
  two in `test_boundary` (the scan finds module names in `workbench/agent_gate.py`, `workbench/reviewrecords.py` and
  several of their tests), one in `test_run` (`reviewrecords.py` names a module command), and one in `test_install`
  (a profile file has mode 0o664 under the owner's umask 0002, the test wants no group write). None of those files is in
  this plan's changes (the tracked changes are the plan, `module.json` and the freecad test file), and the last commits
  to those sources are not this plan's. They are reported to the owner as outside this plan and not fixed here; the suite
  was not run on an earlier commit to prove they predate it.
- A mistake in this increment: running the runner against the in-place skills folder made FreeCAD import the bundled
  `mesh_report.py` and write a `scripts/__pycache__` under `packages/`, which differed the tree from its release and locked
  the agent's tools. The owner listed the directory (it was the only `__pycache__` there) and deleted it; the tree was
  then as released and no release was made. Later runs of the runner use a scratch copy of the skills.
- Committed as `58388113`, with the owner's removal of I's two superseded record folders.
- The plan is set to Completed after J. Its deferred work (a FreeCAD agent, CAM and BIM skills, pinning the server and
  addon) was added to the owner's todo list, and the items the Result lists as undone were already there.
