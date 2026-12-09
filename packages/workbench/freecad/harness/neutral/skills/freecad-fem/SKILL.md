---
name: freecad-fem
description: Use when scripting a FreeCAD FEM analysis: the analysis, solver, material, constraints and Gmsh mesh, generating the mesh, running CalculiX, reading results, and checking them against a hand calculation.
---

# FreeCAD FEM

This skill is for finite element analysis from Python in FreeCAD 26.3, with the CalculiX solver and the Gmsh mesher. If FreeCAD, `freecadcmd`, `ccx` or `gmsh` is not available, stop and tell the owner. On the FreeCAD used here (the AppImage) the solver and the mesher came with it, and the runs had their folder on `PATH`. The environment and the table of removed APIs are in `freecad-python`, and checking a number against another is `freecad-measure-and-inspection`. Every example in `reference.md` was run headless on FreeCAD 26.3.0 and asserts its result, including the solver, except the last two blocks, which were run in a GUI session; a statement marked (read) was not run.

## Build the analysis

1. `ObjectsFem.makeAnalysis(doc, name)`.
2. A solver: `ObjectsFem.makeSolverCalculiXCcxTools(doc, name)`, then set `AnalysisType = "static"`, `GeometricalNonlinearity = False`, `ThermoMechSteadyState = False` and `MatrixSolverType = "default"`. `GeometricalNonlinearity` is a bool on 26.3: the string `"linear"` that earlier versions took raises `TypeError: type must be bool, not str`. The name with a lower-case `x` (`makeSolverCalculixCcxTools`) no longer exists. `ObjectsFem.makeSolverCalculiX` is the framework solver, run with `run_fem_solver` (below).
3. A material: `ObjectsFem.makeMaterialSolid`, then copy its `Material` dictionary, set `YoungsModulus` (`"210000 MPa"`), `PoissonRatio` and `Density`, and assign it back.
4. Constraints: `makeConstraintFixed` and `makeConstraintForce`, with `References = [(object, "FaceN")]`. A force also takes a `Direction`, an edge or a face of the solid as `(object, ["Edge2"])`, and `Reversed`.
5. A mesh: `ObjectsFem.makeMeshGmsh`. The property that names the solid is `Shape`; `Part` no longer exists and assigning it raises an `AttributeError`. Set `CharacteristicLengthMax` for the element size. The mesh gives tetrahedra by default; `SubdivisionAlgorithm = "All Hexahedra"` turns them into hexahedra (below).
6. Add each of these to the analysis with `analysis.addObject(...)`.

## A force is not a bare number

`force.Force = 1000.0` is stored as `1000.0 mm*kg/s^2`, which is **1 N**. Newtons need a quantity: `force.Force = "1000 N"` or `App.Units.Quantity(1000, "N")`, stored as `1000000.0 mm*kg/s^2`. A load of 1 N instead of 1000 N gave a tip deflection a thousand times too small and an analysis that ran without complaint. Print `force.Force` and read its unit.

## Generate the mesh, then solve

The mesh must be made explicitly: `err = GmshTools(mesh).create_mesh()` from `femmesh.gmshtools`, which returns `None` on success. Then `ccxtools.FemToolsCcx(analysis, solver)` from `femtools`, and in order `update_objects()`, `setup_working_dir(folder)`, `setup_ccx()`, `check_prerequisites()` (an empty string when ready), `purge_results()`, `write_inp_file()`, `ccx_run()` (0 on success) and `load_results()`. Give the solver a working folder you made and remove afterwards; FreeCAD also writes its own temporary files for the mesher. With no mesh, `check_prerequisites()` returned "FEM mesh has neither volume nor shell or edge elements" and nothing ran; the source reports that the solver fails with a missing node set instead, which was not seen.

## Hexahedra

`RecombineAll = True` and `Recombine3DAll = True` alone left a box meshed with tetrahedra (3590 of them, no hexahedra), as did `Algorithm3D = "HXT"`. `SubdivisionAlgorithm = "All Hexahedra"` gave a mesh of hexahedra only, from the same `CharacteristicLengthMax`: 2008 at 5 mm, against 502 tetrahedra. Count the kinds with `mesh.FemMesh.TetraCount` and `HexaCount`. On the cantilever below, hexahedra at 5 mm gave 0.97 of the beam-theory tip where tetrahedra gave 0.60, so they are worth the cost for a bending part.

## The framework solver

`ObjectsFem.makeSolverCalculiX(doc, name)` makes the framework solver, which has `WorkingDirectory` and not `WorkingDir`. Run it with `from femsolver.run import run_fem_solver` and `run_fem_solver(solver, folder, blocking=True)`; it sets `WorkingDirectory` to the folder, writes the input and result files there and returns `None`. Its result is not a `Fem::FemResultObject` but a `Fem::FemPostPipeline` named after the solver (`FrameworkSolverResult`), and `pipeline.getDataSet()` gives a VTK grid whose point data holds `Displacement`, `Stress`, `Strain` and `von Mises Stress`. On the same hexahedral mesh the framework solver gave a tip within 1% of the ccx tools solver's. What a new analysis gets depends on the FEM preference `DefaultSolver`, an integer in the parameter group `User parameter:BaseApp/Preferences/Mod/Fem/General` that is 0 when it is not set (on the FreeCAD used here it was not set). With the FEM workbench active and nothing selected, `FreeCADGui.runCommand("FEM_Analysis")` made an analysis with an empty `Group` while the setting was unset (`femsolver.settings.get_default_solver()` gave `None`), and with the setting at 1, 2, 3 and 4 it made the analysis and one solver in it, `SolverCalculiX`, `SolverElmer`, `SolverMystran` and `SolverZ88` (`get_default_solver()` gave `CalculiX`, `Elmer`, `Mystran` and `Z88`), each of type `Fem::FemSolverObjectPython`. The solver at 1 was the kind `FEM_SolverCalculiX` makes (the framework solver above), not the ccx tools solver; other values were not run. A mesh object selected, and a box selected, made no difference at 0: the group stayed empty and the selection was not added to it. The setting is the owner's: read it first, and put it back afterwards, removing it when it was unset (`RemInt`), as the example in `reference.md` does. Each solver command adds one solver of its own kind to the active analysis: `FEM_SolverCalculiX` made `SolverCalculiX`, `FEM_SolverCalculiXCcxTools` made `SolverCcxTools`, `FEM_SolverElmer`, `FEM_SolverMystran` and `FEM_SolverZ88` made `SolverElmer`, `SolverMystran` and `SolverZ88`. `FEM_SolverControl` left a task panel open (`FreeCADGui.Control.activeDialog()` was true), which `FreeCADGui.Control.closeDialog()` closes; it added no object in the earlier run either. `FEM_SolverRun`, run on an analysis with one solver and no mesh, was active and showed no message box (the call to `QMessageBox.critical` in `femsolver.run` was replaced by a recorder, and it was never called). After the two commands a new temporary folder named `fem_` and a random suffix appeared, empty when listed later; which of the two made it was not checked. The call that held the GUI thread once, when the five solver commands, `FEM_SolverControl` and `FEM_SolverRun` were sent in one script, was not reproduced: a script that sent `FEM_SolverRun` and then `FEM_SolverControl` in one call, with that message box call replaced, ran without a hang, and the cause of the first is not known. A task panel left open by `FEM_SolverControl` is one possible cause that was not tested, so do not send those two commands through the MCP server together. `reference.md` runs the five solver commands and the setting.

## Through the FreeCAD MCP server

`run_fem_analysis` solves an analysis that already has a material, constraints and a generated mesh. If the analysis has no solver it makes a ccx tools one (a `Fem::SolverCcxTools`, named `CalculiX`), not the framework solver, and the result is a `Fem::FemResultObjectPython` named `CCX_Results`. On the cantilever it reported a tip of 1.578 mm, a maximum von Mises stress of 456 MPa and 1061 nodes for 3526 elements. Its reply lists the loads it applied in newtons, so read that and check it is the 1000 N you meant.

## Read the result

The result of the ccx tools solver is a `Fem::FemResultObject` (a Python-object class of it, `Fem::FemResultObjectPython`, when made by `run_fem_analysis`) in the document. Its properties include `DisplacementLengths` and `DisplacementVectors`, the node stresses and strains (`NodeStressXX` and so on), `NodeNumbers` and `MaxShear`. `max(result.DisplacementLengths)` is the largest displacement, in millimetres.

## Check the answer against a hand calculation

A solver that ran has not shown that the answer is right. For a cantilever of 100 by 10 by 10 mm, fixed at one end and loaded with 1000 N across the other, beam theory gives a tip deflection of F L cubed over 3 E I, which is 1.905 mm for steel at 210000 MPa. The analysis gave:

| Element size | Elements | Tip deflection | Share of 1.905 |
|---|---|---|---|
| 5.0 mm, tetrahedra | about 500 | about 1.15 mm | about 0.60 |
| 2.5 mm, tetrahedra | about 3600 | about 1.59 mm | about 0.84 |
| 1.5 mm, tetrahedra | about 15300 | about 1.78 mm | about 0.94 |
| 5.0 mm, hexahedra | about 2000 | about 1.85 mm | about 0.97 |

First-order elements are too stiff on a coarse mesh, so the answer approaches the true value from below as the mesh is refined. Refine until the result stops changing, say so, and report the element size and the figure at each level. Gmsh is not exactly repeatable: counts and tips varied by about 1% between runs.

## Common mistakes

| Mistake | Instead |
|---|---|
| `force.Force = 1000.0` | `"1000 N"` or `Quantity(1000, "N")`, and print it |
| Solving without a generated mesh | `GmshTools(mesh).create_mesh()` first |
| `mesh.Part = obj` | `mesh.Shape = obj` |
| Trusting one coarse mesh | Refine until the answer settles, and compare with a hand calculation |
| `ObjectsFem.makeSolverCalculixCcxTools` | `makeSolverCalculiXCcxTools` |
| `solver.GeometricalNonlinearity = "linear"` | `= False` |
| Looking for a `Fem::FemResultObject` after `run_fem_solver` | Read the `FemPostPipeline` named after the solver |
