---
name: freecad-python
description: Use when starting any FreeCAD task, before the first FreeCAD call: scripts, macros, testing a script headless with freecadcmd, the GuiUp guard, units, or an older example whose API was removed. Its table names the skill for each task.
---

# FreeCAD Python

This skill is for Python that runs inside FreeCAD 26.3, headless with `freecadcmd` or in the GUI. If FreeCAD or `freecadcmd` is not available, stop and tell the owner; do not try to fetch or build a copy. The advice was checked on FreeCAD 26.3.0 (Python 3.13, OpenCASCADE 8.0): every example in `reference.md` is marked `# run: headless` (run by the module's example runner, and it checks its own result), `# run: live` (run in a GUI session) or `# run: fragment` (not run). A statement marked (read) was not run. The skills whose names start with `freecad-` cover single workbenches and tasks, and for its own topic a detail in one of them wins over this skill.

## Which skill to load

Load the skill that the table names for the task before the first FreeCAD call. A task that crosses rows needs
each row's skill: a sketch, a pad and a fillet need `freecad-sketcher` and `freecad-partdesign`, and a script that is tested
headless and then run in a live session also needs `freecad-mcp`. Do not write FreeCAD code from memory or from an older
example; the skills hold what was run on 26.3.

| The task | Load |
|---|---|
| A sketch on a plane or face: geometry, constraints, degrees of freedom | `freecad-sketcher` |
| A Body with a pad, pocket, hole, revolution, fillet, chamfer, pattern or datum plane | `freecad-partdesign` |
| Shapes without a Body: primitives, booleans, edges, faces, solids, a fillet or chamfer on a plain solid, loft, sweep | `freecad-part` |
| Named dimensions, a spreadsheet or VarSet, expressions | `freecad-parameters` |
| Checking a result: validity, volume, area, mass, distances | `freecad-measure-and-inspection` |
| Running code in a live FreeCAD, or testing a script headless before it: views, timeouts, rollback | `freecad-mcp` |
| A macro file, the selection API, where macros live | `freecad-macros` |
| Draft 2D objects, move, rotate, offset, arrays | `freecad-draft` |
| A surface from boundary edges or sections, sewing | `freecad-surface` |
| A drawing page, projected views, dimensions, DXF or SVG | `freecad-techdraw` |
| Several Bodies as an assembly with joints | `freecad-assembly` |
| A finite element analysis: mesh, solver, results | `freecad-fem` |
| Editing a mesh: loading, cross-sections, repair, converting to a shape | `freecad-mesh` |
| Rebuilding a scan as an editable model | `freecad-reverse-engineering` |
| Building a model from a photo or drawing | `freecad-image-to-model` |
| A file in or out: STEP, IGES, BREP, STL or 3MF for printing or exchange, saving a document | `freecad-import-export` |
| Two-rail sweeps, Gordon and ruled surfaces (Curves addon) | `freecad-curves` |
| Ribs scaled between hull curves (Curved Shapes addon) | `freecad-curved-shapes` |
| Commands, task panels, scripted objects, workbenches | `freecad-gui-and-workbenches` |

## Version numbers

From 26.3 on, FreeCAD numbers a release `YY.N`: the two-digit year of that year's January release, then the release within the year (1, 2 or 3), so 26.3 is followed by 27.1, 27.2 and 27.3. A bug-fix release adds a third part, as in 27.1.1. Release 26.3 directly follows 1.1 (read, from FreeCAD's announcement of the scheme and its 26.3 release notes). `FreeCAD.Version()` returns the parts as strings, `['26', '3', '0', ...]`, so compare them as numbers, never as text.

## Run a script headless first

Test an unfamiliar call headless before running it in a GUI session. Under `freecadcmd` there is no GUI: `FreeCAD.GuiUp` is false and an object's `ViewObject` is `None`. `import FreeCADGui` still succeeds, but the module has none of the GUI parts (no `Selection`, `Control` or main window), so a successful import is not a test for a GUI. Guard every GUI line with `if FreeCAD.GuiUp:`. In a GUI session a script that opens a modal dialog blocks the GUI thread (read); show a task panel instead.

How you start the script changes what you see:

- `freecadcmd -c "exec(open('script.py').read())"` runs the file as `__main__`. An exception prints a full traceback and the process exits 1. Prefer this form whenever anything reads the exit status or the output. It takes no arguments: anything after the `-c` code makes FreeCAD ignore the code and open its interactive console. Set `sys.argv` inside the code instead, as in `-c "import sys; sys.argv = ['script.py', '--', 'a']; exec(open('script.py').read())"`.
- `freecadcmd script.py` imports a `.py` file as a module named after the file, so `__name__` is `"script"`, not `"__main__"`, and anything under `if __name__ == "__main__":` is skipped without a word. A file named like a module already on FreeCAD's path, such as `json.py` or `build.py`, does not run at all: the other module is imported instead, nothing is printed and the exit status is 0. An exception prints one line, `Exception while processing file: script.py [message]`, with no traceback, and the process still exits 0. A `.FCMacro` file started the same way does run as `__main__`, but an error in it also exits 0.
- Arguments for the script follow a `--`: `freecadcmd script.py -- a b` gives `sys.argv` ending in `['--', 'a', 'b']`, so take what follows `--`. The last example in `reference.md` starts a script each way, with and without arguments.

On a snap build the headless command is named `freecad.cmd`, and the confinement stops it reading files in a hidden folder of the home directory or in the system's temporary folder: a script there fails with `Permission denied` or `Unknown file`. Keep scripts and models in an ordinary folder of the home directory, or pass short code with `-c`. This was seen with snap builds of 1.1.4 and of a 26.3 release candidate. The AppImage names the command `freecadcmd` and reads the temporary folder; a distribution build names it the same way (read).

## Start from a document and recompute

Take the active document or make one, add objects, then call `doc.recompute()` after every change that other objects depend on. Headless, `recompute()` finishes before it returns. An object that failed to recompute shows it in its `State`; read it before trusting `Shape`. When the request names no document, wrap the script in `doc = FreeCAD.ActiveDocument or FreeCAD.newDocument("Name")`.

## Units and scale

FreeCAD stores lengths in millimetres. Convert with `FreeCAD.Units.Quantity` and `getValueAs`, and parse user text with `FreeCAD.Units.parseQuantity`. Establish the units and the scale before measuring anything, and ask for one real dimension when the source has none; a file of unknown units can be off by a factor of 1000. State the unit beside every number you report.

## Check the result against its source

After building, compare the result with what it was built from (a requirement, a drawing, a mesh) and report the numbers, including what was approximated or assumed. A script that ran without an exception has shown only that it ran; end a check script with `assert` lines on the numbers that matter, so a wrong result fails the run. Useful first checks are `shape.isValid()`, `shape.Volume`, `shape.BoundBox` and the object's `State`.

## Removed, renamed and deprecated APIs

Check this table before writing code from memory or from an older example. Every row was checked on 26.3.0 except those marked (read). A deprecated name that still exists may still run; use the new name anyway.

| Do not use | Use instead |
|---|---|
| `from PySide2 import ...` | `from PySide import ...` (FreeCAD's shim) or `PySide6` |
| `dialog.exec_()` (read) | `dialog.exec()` |
| `getStandardButtons` returning `int(A \| B)` (read) | return the flag itself: `SB.Ok \| SB.Cancel` |
| `import FEM` | `import Fem` and `import ObjectsFem` |
| `ObjectsFem.makeSolverCalculixCcxTools` | `makeSolverCalculiXCcxTools` or `makeSolverCalculiX` |
| Gmsh `mesh.Part = obj` | `mesh.Shape = obj` |
| `import Drawing` | `import TechDraw` |
| the `importOBJ` module | `Mesh.export([obj], "x.obj")` |
| `sketch.Support = ...` | `sketch.AttachmentSupport = [(plane, "")]` with `sketch.MapMode = "FlatFace"` |
| `Sketcher.Constraint("Fixed", ...)` | `Block` to lock geometry, or a `Coincident` constraint to the origin `(-1, 1)` |
| `Draft.makeArray(...)` (the name still exists in 26.3) | `Draft.make_ortho_array`, `make_polar_array`, `make_circular_array` |
| Draft camelCase names (`makeLine`, `makeCircle`; still present as aliases in 26.3) | snake_case names (`make_line`, `make_circle`) |
| `ViewObject.DiffuseColor` (read) | `ViewObject.ShapeAppearance` (a list of `FreeCAD.Material`) and `ViewObject.Transparency` |
| the icon path `:/icons/Part_Box.svg` (read) | `:/icons/freecad.svg` or a file path |
| the `Std_Macro` command (read) | `Std_DlgMacroExecute` |
| the Raytracing and Drawing workbenches | removed from the core |

The CAM workbench imports both as `import CAM` and, still, as `import Path`.

A PartDesign feature such as a Pad belongs inside a `PartDesign::Body`: make it with `body.newObject("PartDesign::Pad", ...)`. A Pad made with `doc.addObject` and given a profile also recomputes to a valid solid headless on 26.3, so the tool does not stop you; keeping features in a Body is the modelling rule (read), not an error the tool raises.

## Shorthand to API

When a request is in shorthand, map the words to calls: box to `Part.makeBox`, cylinder to `Part.makeCylinder`, sphere to `Part.makeSphere`, merge, combine or join to `.fuse()`, subtract or cut to `.cut()`, intersect to `.common()`, round edges to `.makeFillet()`, and bevel to `.makeChamfer()`. Assume millimetres unless the request says otherwise, and say so.

## Common mistakes

| Mistake | Instead |
|---|---|
| Using `FreeCADGui` or `ViewObject` without a guard | Wrap it in `if FreeCAD.GuiUp:` |
| Reading `Shape` before `doc.recompute()` | Recompute, then check `State` |
| Trusting a number whose unit is unknown | Establish the scale first and print the unit |
| Copying an older example unchanged | Check it against the table above |
| Reporting "it ran" as "it is right" | Compare with the source, report the numbers and `assert` them |
| Running `freecadcmd script.py` and trusting exit 0 | Run it as `freecadcmd -c "exec(open('script.py').read())"` and read the exit status |
| Putting the work of a `.py` script under `if __name__ == "__main__":` | Call `main()` at the end of the file; `freecadcmd` imports a `.py` file under its own name |
| Naming a script `build.py`, `json.py` or after any module | Give it a distinctive name, or start it with `-c "exec(...)"` |
| Putting arguments after a `-c` code | Set `sys.argv` inside the code |
| Comparing `FreeCAD.Version()` parts as text | Convert them to numbers first |
