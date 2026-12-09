# Reference: FEM examples

Every example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the
values it gave there. The solver and the mesher that ran were the CalculiX (`ccx`) and Gmsh programs inside the
AppImage, found on `PATH`. FreeCAD writes its own temporary files for the mesh and the solver; the examples give the
solver a working folder and remove it afterwards. Gmsh is not exactly repeatable, so a figure that depends on a mesh is
asserted as a range. The two examples share a helper, written out in each so that each stands alone. The last two blocks start
`# run: live`: they need the interface and were run in a GUI session through the FreeCAD MCP server, on a disposable open document.

## A complete static analysis, the units of a force, and what goes wrong

```python
# run: headless
import math
import os
import shutil
import tempfile

import FreeCAD as App
import ObjectsFem
import Part

FORCE_N, LENGTH, SIDE, YOUNG_MPA = 1000.0, 100.0, 10.0, 210000.0
# A cantilever with an end load: the tip deflection is F * L^3 / (3 * E * I), with I = side^4 / 12.
EXPECTED_TIP_MM = FORCE_N * LENGTH ** 3 / (3 * YOUNG_MPA * SIDE ** 4 / 12)


def build_beam(doc, mesh_length=2.5):
    """A beam of 100 x 10 x 10 mm, fixed at one end face and loaded across the other, with a mesh object."""
    obj = doc.addObject("Part::Feature", "Beam")
    obj.Shape = Part.makeBox(LENGTH, SIDE, SIDE)
    doc.recompute()

    analysis = ObjectsFem.makeAnalysis(doc, "Analysis")
    solver = ObjectsFem.makeSolverCalculiXCcxTools(doc, "Solver")
    solver.AnalysisType = "static"
    solver.GeometricalNonlinearity = False                  # a bool on 26.3, not the string "linear"
    solver.ThermoMechSteadyState = False
    solver.MatrixSolverType = "default"
    analysis.addObject(solver)

    material = ObjectsFem.makeMaterialSolid(doc, "Steel")
    data = material.Material
    data["Name"] = "Steel"
    data["YoungsModulus"] = "210000 MPa"
    data["PoissonRatio"] = "0.3"
    data["Density"] = "7900 kg/m^3"
    material.Material = data
    analysis.addObject(material)

    fixed = ObjectsFem.makeConstraintFixed(doc, "Fixed")
    fixed.References = [(obj, "Face1")]
    analysis.addObject(fixed)

    force = ObjectsFem.makeConstraintForce(doc, "Force")
    force.References = [(obj, "Face2")]
    force.Force = App.Units.Quantity(FORCE_N, "N")      # a bare number would be in kg*mm/s^2: 1000.0 is only 1 N
    force.Direction = (obj, ["Edge2"])
    force.Reversed = False
    analysis.addObject(force)

    mesh = ObjectsFem.makeMeshGmsh(doc, "FEMMesh")
    mesh.Shape = obj                                    # the property is Shape
    mesh.CharacteristicLengthMax = mesh_length
    analysis.addObject(mesh)
    doc.recompute()
    return obj, analysis, solver, mesh


def solve(analysis, solver, folder):
    """Run the CalculiX tools; return (prerequisite message, solver status)."""
    from femtools import ccxtools
    fea = ccxtools.FemToolsCcx(analysis, solver)
    fea.update_objects()
    fea.setup_working_dir(folder)
    fea.setup_ccx()
    message = fea.check_prerequisites()                 # an empty string when ready
    if message:
        return message, None
    fea.purge_results()
    fea.write_inp_file()
    status = fea.ccx_run()                              # 0 on success
    fea.load_results()
    return message, status


def results_of(doc):
    return [o for o in doc.Objects if o.TypeId.startswith("Fem::FemResultObject")]

from femmesh.gmshtools import GmshTools

doc = App.newDocument("Fem")
obj, analysis, solver, mesh = build_beam(doc)
assert solver.getTypeIdOfProperty("GeometricalNonlinearity") == "App::PropertyBool"      # False, not "linear"
error = GmshTools(mesh).create_mesh()                  # None on success: the mesh must be made before solving
doc.recompute()
assert error is None and mesh.FemMesh.TetraCount == mesh.FemMesh.VolumeCount > 3000

folder = tempfile.mkdtemp()
message, status = solve(analysis, solver, folder)
assert (message, status) == ("", 0)
results = results_of(doc)
assert len(results) == 1
tip = max(results[0].DisplacementLengths)
assert round(EXPECTED_TIP_MM, 3) == 1.905
assert 0.80 < tip / EXPECTED_TIP_MM < 0.87             # about 1.59: first-order tetrahedra are stiff
shutil.rmtree(folder)

# A bare number is not in newtons.
force = doc.getObject("Force")
force.Force = 1000.0
assert str(force.Force) == "1000.0 mm*kg/s^2"           # which is 1 N
force.Force = "1000 N"
assert str(force.Force) == "1000000.0 mm*kg/s^2"
force.Force = App.Units.Quantity(1000, "N")
assert str(force.Force) == "1000000.0 mm*kg/s^2"

# What a result object holds.
result = results[0]
assert {"DisplacementLengths", "DisplacementVectors", "NodeNumbers", "MaxShear", "NodeStrainXX"} <= set(result.PropertiesList)
assert len(result.NodeNumbers) == len(result.DisplacementLengths) == mesh.FemMesh.NodeCount

# The mesh property is Shape, not Part.
assert hasattr(mesh, "Shape") and not hasattr(mesh, "Part")
try:
    mesh.Part = obj
    raise AssertionError("assigned")
except AttributeError:
    pass

# Without a mesh the solver does not run.
bare = App.newDocument("NoMesh")
obj2, analysis2, solver2, mesh2 = build_beam(bare)
folder = tempfile.mkdtemp()
message, status = solve(analysis2, solver2, folder)
assert "neither volume nor shell or edge elements" in message and status is None and results_of(bare) == []
shutil.rmtree(folder)

# The names of the makers.
assert {n: hasattr(ObjectsFem, n) for n in ("makeSolverCalculixCcxTools", "makeSolverCalculiXCcxTools",
                                           "makeSolverCalculiX", "makeAnalysis", "makeMaterialSolid",
                                           "makeConstraintFixed", "makeConstraintForce", "makeMeshGmsh")} == {
    "makeSolverCalculixCcxTools": False, "makeSolverCalculiXCcxTools": True, "makeSolverCalculiX": True,
    "makeAnalysis": True, "makeMaterialSolid": True, "makeConstraintFixed": True, "makeConstraintForce": True,
    "makeMeshGmsh": True}
```

## Refine the mesh, mesh with hexahedra, and run the framework solver

Tetrahedra approach the beam-theory tip from below as the mesh is refined. Hexahedra, made by subdividing the tetrahedra,
come close at the same element size. `makeSolverCalculiX` is the framework solver: `run_fem_solver` runs it, and it
returns no result object but a post-processing pipeline.

```python
# run: headless
import math
import os
import shutil
import tempfile

import FreeCAD as App
import ObjectsFem
import Part

FORCE_N, LENGTH, SIDE, YOUNG_MPA = 1000.0, 100.0, 10.0, 210000.0
# A cantilever with an end load: the tip deflection is F * L^3 / (3 * E * I), with I = side^4 / 12.
EXPECTED_TIP_MM = FORCE_N * LENGTH ** 3 / (3 * YOUNG_MPA * SIDE ** 4 / 12)


def build_beam(doc, mesh_length=2.5):
    """A beam of 100 x 10 x 10 mm, fixed at one end face and loaded across the other, with a mesh object."""
    obj = doc.addObject("Part::Feature", "Beam")
    obj.Shape = Part.makeBox(LENGTH, SIDE, SIDE)
    doc.recompute()

    analysis = ObjectsFem.makeAnalysis(doc, "Analysis")
    solver = ObjectsFem.makeSolverCalculiXCcxTools(doc, "Solver")
    solver.AnalysisType = "static"
    solver.GeometricalNonlinearity = False                  # a bool on 26.3, not the string "linear"
    solver.ThermoMechSteadyState = False
    solver.MatrixSolverType = "default"
    analysis.addObject(solver)

    material = ObjectsFem.makeMaterialSolid(doc, "Steel")
    data = material.Material
    data["Name"] = "Steel"
    data["YoungsModulus"] = "210000 MPa"
    data["PoissonRatio"] = "0.3"
    data["Density"] = "7900 kg/m^3"
    material.Material = data
    analysis.addObject(material)

    fixed = ObjectsFem.makeConstraintFixed(doc, "Fixed")
    fixed.References = [(obj, "Face1")]
    analysis.addObject(fixed)

    force = ObjectsFem.makeConstraintForce(doc, "Force")
    force.References = [(obj, "Face2")]
    force.Force = App.Units.Quantity(FORCE_N, "N")      # a bare number would be in kg*mm/s^2: 1000.0 is only 1 N
    force.Direction = (obj, ["Edge2"])
    force.Reversed = False
    analysis.addObject(force)

    mesh = ObjectsFem.makeMeshGmsh(doc, "FEMMesh")
    mesh.Shape = obj                                    # the property is Shape
    mesh.CharacteristicLengthMax = mesh_length
    analysis.addObject(mesh)
    doc.recompute()
    return obj, analysis, solver, mesh


def solve(analysis, solver, folder):
    """Run the CalculiX tools; return (prerequisite message, solver status)."""
    from femtools import ccxtools
    fea = ccxtools.FemToolsCcx(analysis, solver)
    fea.update_objects()
    fea.setup_working_dir(folder)
    fea.setup_ccx()
    message = fea.check_prerequisites()                 # an empty string when ready
    if message:
        return message, None
    fea.purge_results()
    fea.write_inp_file()
    status = fea.ccx_run()                              # 0 on success
    fea.load_results()
    return message, status


def results_of(doc):
    return [o for o in doc.Objects if o.TypeId.startswith("Fem::FemResultObject")]

import numpy as np
from femmesh.gmshtools import GmshTools
from femsolver.run import run_fem_solver
from vtkmodules.util.numpy_support import vtk_to_numpy


def tip_of(length, subdivision="None"):
    doc = App.newDocument("Refine")
    obj, analysis, solver, mesh = build_beam(doc, length)
    mesh.SubdivisionAlgorithm = subdivision
    GmshTools(mesh).create_mesh()
    doc.recompute()
    folder = tempfile.mkdtemp()
    message, status = solve(analysis, solver, folder)
    assert status == 0
    tip = max(results_of(doc)[0].DisplacementLengths) / EXPECTED_TIP_MM
    counts = (mesh.FemMesh.TetraCount, mesh.FemMesh.HexaCount)
    shutil.rmtree(folder)
    App.closeDocument(doc.Name)
    return tip, counts


coarse, medium, fine = (tip_of(length)[0] for length in (5.0, 2.5, 1.5))
assert 0.52 < coarse < 0.66 and 0.80 < medium < 0.87 and 0.90 < fine < 0.97    # about 0.60, 0.84 and 0.94
assert coarse < medium < fine < 1.0                                              # from below

ratio, (tets, hexas) = tip_of(5.0, "All Hexahedra")          # the same element size, subdivided into hexahedra
assert tets == 0 and hexas > 1500 and 0.94 < ratio < 1.0     # about 0.97 against 0.60 for tetrahedra

flags = App.newDocument("Flags")
obj, analysis, solver, mesh = build_beam(flags, 5.0)
mesh.RecombineAll = mesh.Recombine3DAll = True                     # these alone do not give hexahedra
GmshTools(mesh).create_mesh()
assert mesh.FemMesh.HexaCount == 0 and mesh.FemMesh.TetraCount > 400

# The framework solver, on a hexahedral mesh.
doc = App.newDocument("Framework")
obj, analysis, old, mesh = build_beam(doc, 5.0)
mesh.SubdivisionAlgorithm = "All Hexahedra"
GmshTools(mesh).create_mesh()
doc.recompute()
folder = tempfile.mkdtemp()
message, status = solve(analysis, old, folder)                      # the ccx tools solver, for comparison
ccx_tools_tip = max(results_of(doc)[0].DisplacementLengths)
shutil.rmtree(folder)

results_before = len(results_of(doc))                              # the ccx tools run left one
framework = ObjectsFem.makeSolverCalculiX(doc, "FrameworkSolver")
analysis.addObject(framework)
analysis.removeObject(old)
assert not hasattr(framework, "WorkingDir") and hasattr(framework, "WorkingDirectory")
folder = tempfile.mkdtemp()
run_fem_solver(framework, folder, blocking=True)                   # sets WorkingDirectory; returns None
doc.recompute()
assert "FEMMesh.inp" in os.listdir(folder) and "FEMMesh.frd" in os.listdir(folder)
pipeline = doc.getObject("FrameworkSolverResult")
assert pipeline.TypeId == "Fem::FemPostPipeline" and len(results_of(doc)) == results_before   # no new result object
dataset = pipeline.getDataSet()
point_data = dataset.GetPointData()
names = [point_data.GetArrayName(i) for i in range(point_data.GetNumberOfArrays())]
assert names[:3] == ["Displacement", "Stress", "Strain"] and "von Mises Stress" in names
displacement = vtk_to_numpy(point_data.GetArray("Displacement"))
tip = float(np.linalg.norm(displacement, axis=1).max())
assert abs(tip - ccx_tools_tip) < 0.01 * ccx_tools_tip             # the two solvers agree on the same mesh
shutil.rmtree(folder)
```

## The solvers the GUI makes (needs a GUI session)

```python
# run: live
import FreeCAD
import FreeCADGui
import FemGui
from femsolver import settings

workbench = FreeCADGui.activeWorkbench().name()
try:
    assert not FreeCADGui.Selection.getSelection()                                     # nothing selected
    assert settings.get_default_solver() is None, "the DefaultSolver setting is on; this block needs it unset or 0"
    FreeCADGui.activateWorkbench("FemWorkbench")
    FreeCADGui.runCommand("FEM_Analysis")
    analysis = FemGui.getActiveAnalysis()
    assert analysis.TypeId == "Fem::FemAnalysis" and list(analysis.Group) == []         # none made while the setting is unset
    names = []
    for command in ("FEM_SolverCalculiX", "FEM_SolverCalculiXCcxTools", "FEM_SolverElmer", "FEM_SolverMystran", "FEM_SolverZ88"):
        before = {o.Name for o in analysis.Group}
        FreeCADGui.runCommand(command)
        added = [o for o in analysis.Group if o.Name not in before]
        assert len(added) == 1 and added[0].TypeId == "Fem::FemSolverObjectPython", command
        names.append(added[0].Name)
    assert names == ["SolverCalculiX", "SolverCcxTools", "SolverElmer", "SolverMystran", "SolverZ88"]
finally:
    FreeCADGui.activateWorkbench(workbench)                                              # put the owner's workbench back
```

## The default solver setting and the selection (needs a GUI session)

```python
# run: live
# Needs a disposable document with nothing selected. It changes the FEM preference DefaultSolver and puts it back.
import re

import FreeCAD
import FreeCADGui
import ObjectsFem
import Part
from femsolver import settings

group = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Mod/Fem/General")
was_set = "DefaultSolver" in list(group.GetInts())                 # an unset setting is put back by removing it
original = group.GetInt("DefaultSolver", 0)
doc = FreeCAD.ActiveDocument
assert not doc.Objects, "needs a disposable document with nothing in it"
workbench = FreeCADGui.activeWorkbench().name()
assert not FreeCADGui.Selection.getSelection()


def new_analysis():
    """Run the New Analysis command; return the names of the solvers it put in the new analysis."""
    before = {o.Name for o in doc.Objects}
    FreeCADGui.runCommand("FEM_Analysis")
    analysis = [o for o in doc.Objects if o.Name not in before and o.TypeId == "Fem::FemAnalysis"][0]
    return [re.sub(r"\d{3}$", "", o.Name) for o in analysis.Group]          # FreeCAD adds 001, 002 to a repeated name


try:
    FreeCADGui.activateWorkbench("FemWorkbench")
    for value, (chosen, solvers) in {0: (None, []), 1: ("CalculiX", ["SolverCalculiX"]), 2: ("Elmer", ["SolverElmer"]),
                                     3: ("Mystran", ["SolverMystran"]), 4: ("Z88", ["SolverZ88"])}.items():
        group.SetInt("DefaultSolver", value)
        assert "DefaultSolver" in list(group.GetInts())          # a setting that is set is listed, even at 0
        assert settings.get_default_solver() == chosen
        assert new_analysis() == solvers, value
    group.SetInt("DefaultSolver", 0)
    box = doc.addObject("Part::Feature", "SelBox")
    box.Shape = Part.makeBox(10, 10, 10)
    mesh = ObjectsFem.makeMeshGmsh(doc, "SelMesh")
    for chosen_object in (mesh, box):                              # a selection makes no difference to the group
        FreeCADGui.Selection.clearSelection()
        FreeCADGui.Selection.addSelection(chosen_object)
        assert new_analysis() == []
finally:
    FreeCADGui.Selection.clearSelection()
    if was_set:
        group.SetInt("DefaultSolver", original)
    else:
        group.RemInt("DefaultSolver")
    FreeCADGui.activateWorkbench(workbench)
assert ("DefaultSolver" in list(group.GetInts())) == was_set and group.GetInt("DefaultSolver", 0) == original
```
