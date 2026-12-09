# Reference: reverse-engineering examples

Every example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the
values it gave there, with the script as it is in `scripts/` beside this skill. `<skill folder>` stands for the folder
that holds this skill's `SKILL.md`. The examples that need a part to work on build a box with a boss and a through
hole, standing in for a scanned part.

## Starting the script on a file

Two ways to start it, in a folder that holds `part.stl`. Both printed the same report. The first is the plainest.

```sh
freecadcmd <skill folder>/scripts/mesh_report.py -- part.stl --repair --min-component 20 --json report.json
freecadcmd -c "import sys; sys.argv = ['mesh_report.py', '--', 'part.stl', '--repair', '--json', 'report.json']; exec(open('<skill folder>/scripts/mesh_report.py').read())"
```

The script runs only when `sys.argv` names `mesh_report.py`, so `freecadcmd -c "exec(open(...).read())"` on its own does
nothing and exits 0, and arguments placed after a `-c` code are ignored: set `sys.argv` in the code, as in the second
line. Arguments after `--` are the mesh file, then `--repair` (repair a copy before fitting), `--min-component N` (the
smallest component to keep, default 20) and `--json path` (also write the report there). A `--json` target that is the
input file, a symbolic link, or not named `*.json` is refused with exit status 2. A mesh file that does not exist
prints one line, `Exception while processing file`, and exits 0, so check that the file is there before you start it.

```python
# run: headless
import json
import os
import shutil
import subprocess
import sys

import FreeCAD as App
import MeshPart
import Part

V = App.Vector
src = (Part.makeBox(40, 30, 10).fuse(Part.makeCylinder(8, 20, V(20, 15, 0)))
       .cut(Part.makeCylinder(4, 40, V(20, 15, -5))).removeSplitter())
mesh = MeshPart.meshFromShape(Shape=src, LinearDeflection=0.01, AngularDeflection=0.1)
mesh.addFacet(100, 100, 100, 101, 100, 100, 100, 101, 100)                  # a stray triangle
mesh.write("part.stl")

script = "<skill folder>/scripts/mesh_report.py"
freecadcmd = shutil.which("freecadcmd")
assert freecadcmd and os.path.isfile(script)


def run(*arguments):
    done = subprocess.run([freecadcmd, *arguments], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                          timeout=600)
    return done.returncode, done.stdout


code, _ = run(script, "--", "part.stl", "--repair", "--json", "file_form.json")
assert code == 0
report = json.load(open("file_form.json"))
assert report["triage"]["facets"] == 1025 and report["triage"]["tiny_components"] == 1
assert report["triage_after_repair"]["is_solid"] and report["coverage"] > 0.98
assert sorted(round(f["radius"], 3) for f in report["fits"] if f["type"] == "Cylinder") == [4.0, 8.0]

code, _ = run("-c", "import sys; sys.argv = ['mesh_report.py', '--', 'part.stl', '--repair', '--json', 'c_form.json']; "
                    "exec(open(%r).read())" % script)
assert code == 0 and json.load(open("c_form.json")) == report            # the same report

code, output = run("-c", "exec(open(%r).read())" % script)                 # no argv: nothing runs
assert code == 0 and "fits" not in output and "coverage" not in output

code, output = run(script, "--", "part.stl", "--json", "part.stl")         # the input file as the target
assert code == 2 and "refusing --json target" in output
```

## Triage

```python
# run: headless
import sys

import FreeCAD as App
import MeshPart
import Part

sys.path.insert(0, "<skill folder>/scripts")
import mesh_report as mr                  # importing the script runs nothing

V = App.Vector
src = (Part.makeBox(40, 30, 10).fuse(Part.makeCylinder(8, 20, V(20, 15, 0)))
       .cut(Part.makeCylinder(4, 40, V(20, 15, -5))).removeSplitter())
mesh = MeshPart.meshFromShape(Shape=src, LinearDeflection=0.01, AngularDeflection=0.1)
report = mr.triage(mesh)
assert {k: report[k] for k in ("facets", "bbox_mm", "is_solid", "non_manifold", "components", "tiny_components")} == {
    "facets": 1024, "bbox_mm": [40.0, 30.0, 20.0], "is_solid": True, "non_manifold": False, "components": 1,
    "tiny_components": 0}
assert report["notes"] == []                                  # clean closed part

small = MeshPart.meshFromShape(Shape=Part.makeBox(0.01, 0.01, 0.01), LinearDeflection=0.001, AngularDeflection=0.5)
assert any("metres" in note for note in mr.triage(small)["notes"])        # the unit warning
```

## Repair a copy

```python
# run: headless
import sys

import FreeCAD as App
import MeshPart
import Part

sys.path.insert(0, "<skill folder>/scripts")
import mesh_report as mr

V = App.Vector
src = (Part.makeBox(40, 30, 10).fuse(Part.makeCylinder(8, 20, V(20, 15, 0)))
       .cut(Part.makeCylinder(4, 40, V(20, 15, -5))).removeSplitter())
mesh = MeshPart.meshFromShape(Shape=src, LinearDeflection=0.01, AngularDeflection=0.1)
mesh.addFacet(100, 100, 100, 101, 100, 100, 100, 101, 100)       # debris
fixed, log = mr.repair(mesh)
assert [entry["step"] for entry in log][:3] == ["removeDuplicatedPoints", "removeDuplicatedFacets", "removeComponents"]
assert (mesh.CountFacets, fixed.CountFacets) == (1025, 1024)      # the original is untouched; the debris is gone
assert mr.triage(fixed)["is_solid"] and not mr.triage(mesh)["is_solid"]
```

## Plane and cylinder segmentation

```python
# run: headless
import FreeCAD as App
import MeshPart
import Part

V = App.Vector
src = (Part.makeBox(40, 30, 10).fuse(Part.makeCylinder(8, 20, V(20, 15, 0)))
       .cut(Part.makeCylinder(4, 40, V(20, 15, -5))).removeSplitter())
mesh = MeshPart.meshFromShape(Shape=src, LinearDeflection=0.01, AngularDeflection=0.1)
planes = mesh.getSegmentsOfType("Plane", 0.05, 30)
assert sorted(len(p) for p in planes) == [130, 130, 252]          # three plane segments, not all seven faces
cylinders = mesh.getSegmentsOfType("Cylinder", 0.05, 30)
assert len(cylinders) == 0                                        # the built-in segmentation finds none here
```

## Fit planes and cylinders

```python
# run: headless
import sys

import FreeCAD as App
import MeshPart
import Part

sys.path.insert(0, "<skill folder>/scripts")
import mesh_report as mr

V = App.Vector
src = (Part.makeBox(40, 30, 10).fuse(Part.makeCylinder(8, 20, V(20, 15, 0)))
       .cut(Part.makeCylinder(4, 40, V(20, 15, -5))).removeSplitter())
mesh = MeshPart.meshFromShape(Shape=src, LinearDeflection=0.01, AngularDeflection=0.1)
fits, coverage = mr.fit_primitives(mesh)
assert coverage > 0.98
radii = sorted(round(f["radius"], 3) for f in fits if f["type"] == "Cylinder")
assert radii == [4.0, 8.0]                                        # the hole and the boss, exactly
assert all(f["quality"] in ("good", "marginal", "poor") for f in fits)
assert any(f["type"] == "Plane" for f in fits)
```

## Rebuild with parameters and check the deviation

```python
# run: headless
import sys

import FreeCAD as App
import MeshPart
import Part
import Sketcher

sys.path.insert(0, "<skill folder>/scripts")
import mesh_report as mr

V = App.Vector
src = (Part.makeBox(40, 30, 10).fuse(Part.makeCylinder(8, 20, V(20, 15, 0)))
       .cut(Part.makeCylinder(4, 40, V(20, 15, -5))).removeSplitter())
mesh = MeshPart.meshFromShape(Shape=src, LinearDeflection=0.01, AngularDeflection=0.1)
fits, coverage = mr.fit_primitives(mesh)
cylinders = sorted([f for f in fits if f["type"] == "Cylinder"], key=lambda f: f["radius"])
hole, boss = cylinders[0], cylinders[-1]
bb = mesh.BoundBox
params = dict(BaseLength=bb.XLength, BaseWidth=bb.YLength, BaseHeight=10.0,
              BossRadius=boss["radius"], BossHeight=bb.ZLength - 10.0, HoleRadius=hole["radius"],
              CenterX=boss["point"][0], CenterY=boss["point"][1])

doc = App.newDocument("Rebuild")
dims = doc.addObject("App::VarSet", "Dims")
for name, value in params.items():
    dims.addProperty("App::PropertyLength", name, "Dimensions", name)
    setattr(dims, name, value)
doc.recompute()

body = doc.addObject("PartDesign::Body", "Body")
xy = next(o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane")


def new_sketch(name, z=0.0):
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(xy, "")]
    sk.MapMode = "FlatFace"
    sk.AttachmentOffset = App.Placement(V(0, 0, z), App.Rotation())
    return sk


def named(sk, index, name, expression):
    sk.renameConstraint(index, name)
    sk.setExpression("Constraints." + name, expression)


base = new_sketch("BaseSketch")
pts = [(0, 0), (40, 0), (40, 30), (0, 30)]
for i in range(4):
    a, b = pts[i], pts[(i + 1) % 4]
    base.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
for i in range(4):
    base.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
for g in (0, 2):
    base.addConstraint(Sketcher.Constraint("Horizontal", g))
for g in (1, 3):
    base.addConstraint(Sketcher.Constraint("Vertical", g))
base.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))
named(base, base.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 40.0)), "len", "Dims.BaseLength")
named(base, base.addConstraint(Sketcher.Constraint("DistanceY", 1, 1, 1, 2, 30.0)), "wid", "Dims.BaseWidth")
pad = body.newObject("PartDesign::Pad", "BasePad")
pad.Profile = base
pad.setExpression("Length", "Dims.BaseHeight")


def circle_sketch(name, z, radius_property):
    s = new_sketch(name, z)
    c = s.addGeometry(Part.Circle(V(20, 15, 0), V(0, 0, 1), 5))
    named(s, s.addConstraint(Sketcher.Constraint("Radius", c, 5.0)), "r", "Dims." + radius_property)
    named(s, s.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, c, 3, 20.0)), "cx", "Dims.CenterX")
    named(s, s.addConstraint(Sketcher.Constraint("DistanceY", -1, 1, c, 3, 15.0)), "cy", "Dims.CenterY")
    return s


boss_pad = body.newObject("PartDesign::Pad", "BossPad")
boss_pad.Profile = circle_sketch("BossSketch", 10.0, "BossRadius")
boss_pad.setExpression("Length", "Dims.BossHeight")
pocket = body.newObject("PartDesign::Pocket", "HolePocket")
pocket.Profile = circle_sketch("HoleSketch", 30.0, "HoleRadius")
pocket.Type = 1                                              # through all
doc.recompute()

assert all("Invalid" not in o.State for o in doc.Objects)
assert abs(body.Shape.Volume - src.Volume) < 0.01 and round(body.Shape.Volume, 2) == 13005.31
assert [s.FullyConstrained for s in (base, doc.BossSketch, doc.HoleSketch)] == [True, True, True]
dev = mr.deviation(mesh, body.Shape, samples=800, tol=0.05)
assert dev["max"] < 1e-3 and dev["within_tol"] == 1.0

dims.BossRadius = 10                                         # change a dimension; the model follows
doc.recompute()
assert round(body.Shape.Volume, 2) == 14136.28
```

## The ReverseEngineering module

```python
# run: headless
import ReverseEngineering

names = ("approxSurface", "approxCurve", "normalEstimation", "poissonReconstruction",
         "regionGrowingSegmentation", "sampleConsensus", "featureSegmentation")
assert all(hasattr(ReverseEngineering, n) for n in names)
for n in ("approxSurface", "normalEstimation"):
    assert (getattr(ReverseEngineering, n).__doc__ or "").strip()       # these two document their arguments
```
