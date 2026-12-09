# Reference: import and export examples

Every example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the
values it gave there. Each writes into a temporary folder and removes it again. STEP export and import print OCCT
transfer statistics to the console on 26.3, many lines for each file: they are not an error and a script should not parse
them.

## Shapes: STEP, IGES and BREP

```python
# run: headless
import os
import shutil
import tempfile

import FreeCAD as App
import Part

folder = tempfile.mkdtemp()
doc = App.newDocument("Shapes")
obj = doc.addObject("Part::Feature", "Part")
obj.Shape = Part.makeBox(10, 20, 30).cut(Part.makeCylinder(4, 40, App.Vector(5, 10, -5)))
doc.recompute()
assert round(obj.Shape.Volume, 2) == 4492.04

kinds = {}
for name in ("part.step", "part.iges", "part.brep"):
    Part.export([obj], os.path.join(folder, name))              # the extension picks the format
    back = Part.read(os.path.join(folder, name))
    assert round(back.Volume, 2) == 4492.04 and back.isValid()
    kinds[name] = back.ShapeType
assert kinds == {"part.step": "Solid", "part.iges": "Compound", "part.brep": "Compound"}

obj.Shape.exportStep(os.path.join(folder, "direct.step"))       # a shape can also export itself
direct = Part.Shape()
direct.read(os.path.join(folder, "direct.step"))
assert round(direct.Volume, 2) == 4492.04
shutil.rmtree(folder)
```

## Meshes: STL, OBJ and 3MF

```python
# run: headless
import os
import shutil
import tempfile

import FreeCAD as App
import Mesh
import Part

folder = tempfile.mkdtemp()
doc = App.newDocument("Meshes")
obj = doc.addObject("Part::Feature", "Part")
obj.Shape = Part.makeCylinder(10, 20)
doc.recompute()

for name in ("part.stl", "part.obj", "part.3mf"):
    path = os.path.join(folder, name)
    Mesh.export([obj], path)                                    # a Part object is meshed on export
    back = Mesh.Mesh(path)
    assert (back.CountFacets, round(back.Volume, 1), back.isSolid()) == (500, 6280.6, True)
shutil.rmtree(folder)
```

## 3MF for printing: units, fineness and a check on the file

```python
# run: headless
import os
import shutil
import tempfile
import zipfile

import FreeCAD as App
import Mesh
import MeshPart
import Part

folder = tempfile.mkdtemp()
doc = App.newDocument("Print")
shape = Part.makeCylinder(10, 20)
obj = doc.addObject("Part::Feature", "Cylinder")
obj.Shape = shape
doc.recompute()

default = os.path.join(folder, "default.3mf")
Mesh.export([obj], default)

mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.2)
feature = doc.addObject("Mesh::Feature", "ForPrint")
feature.Mesh = mesh
controlled = os.path.join(folder, "controlled.3mf")
Mesh.export([feature], controlled)

# The default export is the finer here, and which is finer depends on the setup: choose the deflection yourself.
assert (Mesh.Mesh(default).CountFacets, Mesh.Mesh(controlled).CountFacets) == (500, 280)

with zipfile.ZipFile(controlled) as archive:
    names = archive.namelist()
    model = archive.read([n for n in names if n.endswith(".model")][0]).decode("utf-8")
assert 'unit="millimeter"' in model                              # 3MF from FreeCAD is in millimetres

back = Mesh.Mesh(controlled)
assert back.isSolid() and not back.hasNonManifolds()
assert (round(back.Volume, 1), round(shape.Volume, 1)) == (6275.0, 6283.2)
bb = back.BoundBox
assert (round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2)) == (19.99, 20.0, 20.0)     # 20 and 20 up the axis, a hair under across it
shutil.rmtree(folder)
```

## Export every solid in a document

```python
# run: headless
import os
import shutil
import tempfile

import FreeCAD as App
import Part

folder = tempfile.mkdtemp()
doc = App.newDocument("Batch")
for name, shape in (("Block", Part.makeBox(10, 10, 10)), ("Ball", Part.makeSphere(5)), ("Plate", Part.makePlane(5, 5))):
    doc.addObject("Part::Feature", name).Shape = shape
doc.recompute()

written = []
for obj in doc.Objects:
    if hasattr(obj, "Shape") and obj.Shape.Solids:                  # solids only: the plate is skipped
        path = os.path.join(folder, obj.Name + ".step")
        Part.export([obj], path)
        written.append(os.path.basename(path))
assert sorted(written) == ["Ball.step", "Block.step"]
assert sorted(os.listdir(folder)) == ["Ball.step", "Block.step"]
shutil.rmtree(folder)
```

## A whole document and the Import module

```python
# run: headless
import os
import shutil
import tempfile

import FreeCAD as App
import Part

folder = tempfile.mkdtemp()
doc = App.newDocument("Whole")
doc.addObject("Part::Feature", "Block").Shape = Part.makeBox(10, 10, 10)
doc.recompute()
saved = os.path.join(folder, "whole.FCStd")
doc.saveAs(saved)
App.closeDocument(doc.Name)
reopened = App.openDocument(saved)
assert [o.Name for o in reopened.Objects] == ["Block"] and round(reopened.Block.Shape.Volume, 1) == 1000.0

import Import

assert [n for n in dir(Import) if not n.startswith("_")] == [
    "StepShape", "export", "insert", "open", "readDXF", "writeDXFObject", "writeDXFShape"]
Import.export([reopened.Block], os.path.join(folder, "via_import.step"))
target = App.newDocument("Target")
Import.insert(os.path.join(folder, "via_import.step"), target.Name)
assert [o.Name for o in target.Objects] == ["Part__Feature"]      # the name comes from the file, not from `Block`
shutil.rmtree(folder)
```
