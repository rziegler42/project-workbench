# Reference: parameters examples

Every example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the
values it gave there. The VarSet examples follow the owner's source; the Spreadsheet examples were written by the author
of this skill and checked by running them.

## A VarSet holds the dimensions, and a value can be derived

The first two examples share a helper: a Body with a rectangular Pad whose sketch has two named dimensions.

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

V = App.Vector


def padded_box(doc, w=20, d=20, h=10):
    """A Body with a rectangular Pad, constrained by two named dimensions, width and depth."""
    body = doc.addObject("PartDesign::Body", "Body")
    xy = next(o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane")
    sk = body.newObject("Sketcher::SketchObject", "Sketch")
    sk.AttachmentSupport = [(xy, "")]
    sk.MapMode = "FlatFace"
    pts = [(0, 0), (w, 0), (w, d), (0, d)]
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
    for i in range(4):
        sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
    for kind, geo in (("Horizontal", 0), ("Horizontal", 2), ("Vertical", 1), ("Vertical", 3)):
        sk.addConstraint(Sketcher.Constraint(kind, geo))
    sk.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))
    sk.renameConstraint(sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, float(w))), "width")
    sk.renameConstraint(sk.addConstraint(Sketcher.Constraint("DistanceY", 1, 1, 1, 2, float(d))), "depth")
    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.Length = h
    doc.recompute()
    return body, sk, pad


doc = App.newDocument("VarSetModel")
body, sk, pad = padded_box(doc)
varset = doc.addObject("App::VarSet", "Dims")
varset.addProperty("App::PropertyLength", "BaseWidth", "Dimensions", "Width of the base")
varset.addProperty("App::PropertyLength", "BaseDepth", "Dimensions", "Depth of the base")
varset.addProperty("App::PropertyLength", "BaseHeight", "Dimensions", "Height of the base")
varset.addProperty("App::PropertyAngle", "Opening", "Dimensions", "An opening angle")
varset.addProperty("App::PropertyInteger", "Count", "Dimensions", "A count")
varset.BaseWidth, varset.BaseDepth, varset.BaseHeight = 30.0, 20.0, 10.0
varset.Opening, varset.Count = 30, 3

pad.setExpression("Length", "Dims.BaseHeight")                    # a feature property
sk.setExpression("Constraints.width", "Dims.BaseWidth")           # a named sketch constraint
sk.setExpression("Constraints.depth", "Dims.BaseDepth")
doc.recompute()
assert round(pad.Shape.Volume, 1) == 6000.0

varset.BaseHeight = 15
doc.recompute()
assert round(pad.Shape.Volume, 1) == 9000.0
assert pad.ExpressionEngine == [("Length", "Dims.BaseHeight")]
assert (str(varset.Opening), varset.Count) == ("30.0 deg", 3)

# Derive a value instead of precomputing it.
varset.addProperty("App::PropertyLength", "Wall", "Dimensions", "Wall thickness")
varset.Wall = 4.0
sk.setExpression("Constraints.depth", "Dims.BaseWidth - 2 * Dims.Wall")      # derived, not typed in
pad.setExpression("Length", "Dims.Wall * 2")
doc.recompute()
assert round(pad.Shape.Volume, 1) == 30 * 22 * 8 == 5280 and pad.State == ["Up-to-date"]
```

## A Spreadsheet holds the dimensions, and a cell can hold a formula

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

V = App.Vector


def padded_box(doc, w=20, d=20, h=10):
    """A Body with a rectangular Pad, constrained by two named dimensions, width and depth."""
    body = doc.addObject("PartDesign::Body", "Body")
    xy = next(o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane")
    sk = body.newObject("Sketcher::SketchObject", "Sketch")
    sk.AttachmentSupport = [(xy, "")]
    sk.MapMode = "FlatFace"
    pts = [(0, 0), (w, 0), (w, d), (0, d)]
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
    for i in range(4):
        sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
    for kind, geo in (("Horizontal", 0), ("Horizontal", 2), ("Vertical", 1), ("Vertical", 3)):
        sk.addConstraint(Sketcher.Constraint(kind, geo))
    sk.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))
    sk.renameConstraint(sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, float(w))), "width")
    sk.renameConstraint(sk.addConstraint(Sketcher.Constraint("DistanceY", 1, 1, 1, 2, float(d))), "depth")
    pad = body.newObject("PartDesign::Pad", "Pad")
    pad.Profile = sk
    pad.Length = h
    doc.recompute()
    return body, sk, pad


doc = App.newDocument("SheetModel")
body, sk, pad = padded_box(doc)
sheet = doc.addObject("Spreadsheet::Sheet", "Params")
for row, (name, value) in enumerate((("width", "30 mm"), ("depth", "20 mm"), ("height", "10 mm")), 1):
    sheet.set("A%d" % row, name)
    sheet.set("B%d" % row, value)
    sheet.setAlias("B%d" % row, name)              # an alias is the name an expression uses
doc.recompute()

sk.setExpression("Constraints.width", "Params.width")
sk.setExpression("Constraints.depth", "Params.depth")
pad.setExpression("Length", "Params.height")
doc.recompute()
assert round(pad.Shape.Volume, 1) == 6000.0

sheet.set("B3", "15 mm")
doc.recompute()
assert round(pad.Shape.Volume, 1) == 9000.0
assert (str(sheet.get("B3")), sheet.getContents("B3"), sheet.getAlias("B3")) == ("15.0 mm", "=15 mm", "height")

# A leading = makes a formula over other cells.
sheet.set("A4", "wall")
sheet.set("B4", "4 mm")
sheet.setAlias("B4", "wall")
sheet.set("A5", "inner")
sheet.set("B5", "=width - 2 * wall")
sheet.setAlias("B5", "inner")
sk.setExpression("Constraints.depth", "Params.inner")
pad.setExpression("Length", "Params.wall")
doc.recompute()
assert str(sheet.get("B5")) == "22.0 mm" and round(pad.Shape.Volume, 1) == 30 * 22 * 4 == 2640
```

## Reading and clearing expressions, and a bad expression

```python
# run: headless
import FreeCAD as App

doc = App.newDocument("Expr")
body = doc.addObject("PartDesign::Body", "Body")
box = body.newObject("PartDesign::AdditiveBox", "Box")
varset = doc.addObject("App::VarSet", "Dims")
varset.addProperty("App::PropertyLength", "BaseHeight", "Dimensions", "Height")
varset.BaseHeight = 12

box.setExpression("Height", "Dims.BaseHeight")
assert box.ExpressionEngine == [("Height", "Dims.BaseHeight")]
box.setExpression("Height", None)                   # None removes the expression
assert box.ExpressionEngine == []

box.setExpression("Height", "Dims.NoSuchProperty")  # accepted without complaint
doc.recompute()
assert box.State == ["Touched", "Invalid"]
```

## A value that breaks a feature leaves the Body at its last good shape

A VarSet drives a fillet's radius. Set too large, the fillet fails, but only the fillet's own `State` says so: the Body,
the box and the VarSet still read `Up-to-date`, and the Body keeps its last good shape, valid and with the old volume.
Setting a workable value rebuilds it.

```python
# run: headless
import FreeCAD as App

doc = App.newDocument("Stale")
dims = doc.addObject("App::VarSet", "Dims")
dims.addProperty("App::PropertyLength", "Round", "Dimensions", "Edge round")
dims.Round = 1
body = doc.addObject("PartDesign::Body", "Body")
box = body.newObject("PartDesign::AdditiveBox", "Box")
box.Length, box.Width, box.Height = 20, 20, 10
doc.recompute()
top = ["Edge%d" % (i + 1) for i, e in enumerate(box.Shape.Edges) if all(abs(v.Point.z - 10) < 1e-6 for v in e.Vertexes)]
fillet = body.newObject("PartDesign::Fillet", "Fillet")
fillet.Base = (box, top)
fillet.setExpression("Radius", "Dims.Round")
doc.recompute()
good = body.Shape.Volume
assert fillet.State == ["Up-to-date"] and round(good, 2) == 3983.22

dims.Round = 12                                     # more than the box can take
doc.recompute()
assert "Invalid" in fillet.State
assert body.State == box.State == dims.State == ["Up-to-date"]
assert body.Shape.Volume == good and body.Shape.isValid()          # the Body looks fine

dims.Round = 2
doc.recompute()
assert fillet.State == ["Up-to-date"] and body.Shape.Volume < good


def failed(doc):
    """Every object whose State says it did not build."""
    return [o.Name for o in doc.Objects if "Invalid" in o.State]


dims.Round = 12
doc.recompute()
assert failed(doc) == ["Fillet"]
```

## What each one offers

```python
# run: headless
import FreeCAD as App

doc = App.newDocument("Offers")
varset = doc.addObject("App::VarSet", "Dims")
varset.addProperty("App::PropertyLength", "L", "Dimensions", "A length")
varset.addProperty("App::PropertyAngle", "A", "Dimensions", "An angle")
varset.addProperty("App::PropertyInteger", "N", "Dimensions", "A count")
varset.addProperty("App::PropertyBool", "On", "Dimensions", "A flag")
assert [varset.getTypeIdOfProperty(n) for n in ("L", "A", "N", "On")] == [
    "App::PropertyLength", "App::PropertyAngle", "App::PropertyInteger", "App::PropertyBool"]
varset.L = 5
assert type(varset.L).__name__ == "Quantity" and varset.L.Unit.Type == "Length"     # a length keeps its unit

sheet = doc.addObject("Spreadsheet::Sheet", "Table")
sheet.set("A1", "5 mm")
sheet.set("A2", "3")
sheet.set("A3", "text")
doc.recompute()
assert [str(sheet.get(c)) for c in ("A1", "A2", "A3")] == ["5.0 mm", "3", "text"]
assert hasattr(sheet, "importFile") and hasattr(sheet, "exportFile")    # file import and export exist
```
