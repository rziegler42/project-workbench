# Reference: Sketcher examples

Each code block is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the values
it gave there.

## Constraint argument forms

| Constraint | Arguments | Meaning |
|---|---|---|
| `Coincident` | `geo1, pt1, geo2, pt2` | two points coincide |
| `Horizontal`, `Vertical` | `geo` | a line is horizontal or vertical |
| `Parallel`, `Perpendicular`, `Tangent`, `Equal` | `geo1, geo2` (a `Tangent` can also name points) | the relation between two elements |
| `Symmetric` | `geo1, pt1, geo2, pt2, line` | two points symmetric about a line |
| `Distance` | `geo1, pt1, geo2, pt2, value` | distance between two points |
| `DistanceX`, `DistanceY` | `geo1, pt1, geo2, pt2, value`, or `geo, value` | horizontal or vertical distance; the second form is a line's extent |
| `Radius`, `Diameter` | `geo, value` | circle or arc size |
| `Angle` | `geo1, geo2, value` | angle between two lines |
| `Block` | `geo` | lock one geometry element |

Point ids: `1` start, `2` end, `3` centre. Index `-1` is the origin or X axis, `-2` the Y axis, and `-3` downward the external geometry.

## A rectangle in a Body, fully constrained

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

V = App.Vector
doc = App.newDocument("Rect")
body = doc.addObject("PartDesign::Body", "Body")
xy = next(o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane")
sk = body.newObject("Sketcher::SketchObject", "Sketch")
sk.AttachmentSupport = [(xy, "")]
sk.MapMode = "FlatFace"

pts = [(0, 0), (30, 0), (30, 20), (0, 20)]
for i in range(4):
    a, b = pts[i], pts[(i + 1) % 4]
    sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
for i in range(4):
    sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
assert (sk.solve(), sk.DoF, sk.FullyConstrained) == (0, 8, False)

sk.addConstraint(Sketcher.Constraint("Horizontal", 0))
sk.addConstraint(Sketcher.Constraint("Horizontal", 2))
sk.addConstraint(Sketcher.Constraint("Vertical", 1))
sk.addConstraint(Sketcher.Constraint("Vertical", 3))
sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 30.0))
sk.addConstraint(Sketcher.Constraint("DistanceY", 1, 1, 1, 2, 20.0))
sk.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))   # corner on the origin
assert (sk.solve(), sk.DoF, sk.FullyConstrained) == (0, 0, True)
assert sk.ConflictingConstraints == sk.RedundantConstraints == sk.MalformedConstraints == []
```

## Conflicts and redundancy

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

doc = App.newDocument("Conflict")
sk = doc.addObject("Sketcher::SketchObject", "Sketch")
sk.addGeometry(Part.LineSegment(App.Vector(0, 0, 0), App.Vector(10, 0, 0)))
sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 10.0))
sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 12.0))   # contradicts the first
result = sk.solve()
assert result < 0 and sk.ConflictingConstraints == [1, 2] and sk.RedundantConstraints == []   # 1-based indices
```

## Naming a constraint and driving it

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

doc = App.newDocument("Named")
varset = doc.addObject("App::VarSet", "VarSet")
varset.addProperty("App::PropertyLength", "BaseLength", "Dimensions", "Base length")
varset.BaseLength = 40.0
sk = doc.addObject("Sketcher::SketchObject", "Sketch")
sk.addGeometry(Part.LineSegment(App.Vector(0, 0, 0), App.Vector(10, 0, 0)))
sk.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))
sk.addConstraint(Sketcher.Constraint("Horizontal", 0))
index = sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 10.0))
sk.renameConstraint(index, "len")
sk.setExpression("Constraints.len", "VarSet.BaseLength")
doc.recompute()
assert sk.Constraints[index].Value == 40.0
varset.BaseLength = 55.0
doc.recompute()
assert sk.Constraints[index].Value == 55.0
```

## Names that fail

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

doc = App.newDocument("Names")
sk = doc.addObject("Sketcher::SketchObject", "Sketch")
sk.addGeometry(Part.LineSegment(App.Vector(0, 0, 0), App.Vector(10, 0, 0)))
sk.addConstraint(Sketcher.Constraint("Coincident", 0, 1, -1, 1))
sk.addConstraint(Sketcher.Constraint("Horizontal", 0))
index = sk.addConstraint(Sketcher.Constraint("DistanceX", 0, 1, 0, 2, 10.0))
accepted = []
for name in ("h", "m", "s", "l", "t", "g", "in", "mm", "N", "V", "width", "len", "w", "r"):
    sk.renameConstraint(index, name)
    try:
        sk.setExpression("Constraints." + name, "10 mm")
        accepted.append(name)
    except Exception as error:                  # 'Failed to parse expression': the name is a unit
        assert "Failed to parse expression" in str(error)
assert accepted == ["width", "len", "w", "r"]
```

## Construction, tangent and spline geometry

```python
# run: headless
import math
import FreeCAD as App
import Part
import Sketcher

V = App.Vector
doc = App.newDocument("More")
sk = doc.addObject("Sketcher::SketchObject", "Sketch")

ref = sk.addGeometry(Part.LineSegment(V(0, 0, 0), V(10, 0, 0)), True)    # construction
assert sk.getConstruction(ref)

arc_sk = doc.addObject("Sketcher::SketchObject", "Tangent")
arc = arc_sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), 5), 0, math.pi / 2))
line = arc_sk.addGeometry(Part.LineSegment(V(5, 0, 0), V(5, -10, 0)))
arc_sk.addConstraint(Sketcher.Constraint("Tangent", arc, 1, line, 1))   # implies the coincidence
arc_sk.addConstraint(Sketcher.Constraint("Radius", arc, 5.0))
arc_sk.addConstraint(Sketcher.Constraint("Coincident", arc, 3, -1, 1))  # arc centre on the origin
assert (arc_sk.solve(), arc_sk.DoF, arc_sk.RedundantConstraints, arc_sk.ConflictingConstraints) == (0, 3, [], [])

spline_sk = doc.addObject("Sketcher::SketchObject", "Spline")
spline = Part.BSplineCurve()
spline.interpolate([V(0, 0, 0), V(5, 5, 0), V(10, 0, 0), V(15, 5, 0)])
spline_sk.addGeometry(spline)
assert spline_sk.solve() == 0
```

## A Coincident beside an end-point Tangent

```python
# run: headless
import math
import FreeCAD as App
import Part
import Sketcher

V = App.Vector
doc = App.newDocument("Redundant")
sk = doc.addObject("Sketcher::SketchObject", "Sketch")
arc = sk.addGeometry(Part.ArcOfCircle(Part.Circle(V(0, 0, 0), V(0, 0, 1), 5), 0, math.pi / 2))
line = sk.addGeometry(Part.LineSegment(V(5, 0, 0), V(5, -10, 0)))
sk.addConstraint(Sketcher.Constraint("Tangent", arc, 1, line, 1))
assert (sk.solve(), sk.RedundantConstraints) == (0, [])
sk.addConstraint(Sketcher.Constraint("Coincident", arc, 1, line, 1))
assert (sk.solve(), sk.RedundantConstraints) == (-2, [2])         # the extra constraint is reported
```

## External geometry

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

V = App.Vector
doc = App.newDocument("External")
body = doc.addObject("PartDesign::Body", "Body")
xy = next(o for o in body.Origin.OriginFeatures if o.Role == "XY_Plane")

base = body.newObject("Sketcher::SketchObject", "BaseRect")
base.AttachmentSupport = [(xy, "")]
base.MapMode = "FlatFace"
for a, b in (((0, 0), (20, 0)), ((20, 0), (20, 20)), ((20, 20), (0, 20)), ((0, 20), (0, 0))):
    base.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
doc.recompute()                                       # the edge must exist before it is referenced

uses = body.newObject("Sketcher::SketchObject", "UsesExternal")
uses.AttachmentSupport = [(xy, "")]
uses.MapMode = "FlatFace"
uses.addExternal("BaseRect", "Edge1")
uses.addExternal(body.Origin.Name, "X_Axis")          # this Body's own origin
line = uses.addGeometry(Part.LineSegment(V(0, 5, 0), V(10, 5, 0)))
uses.addConstraint(Sketcher.Constraint("Parallel", line, -3))   # the first external edge is -3
assert (len(uses.ExternalGeometry), uses.solve()) == (2, 0)
```

## A dimension to an edge of the model

An edge of a PartDesign feature can be brought in as external geometry and dimensioned to. Pick the edge by its geometry,
not by a name typed from the first build. The dimension then follows the model: here the circle stays 6 mm from the
box's right-hand top edge when the box grows.

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

V = App.Vector
doc = App.newDocument("ToEdge")
body = doc.addObject("PartDesign::Body", "Body")
box = body.newObject("PartDesign::AdditiveBox", "Box")
box.Length, box.Width, box.Height = 40, 20, 10
doc.recompute()
top = next("Face%d" % (i + 1) for i, f in enumerate(box.Shape.Faces) if abs(f.CenterOfMass.z - 10) < 1e-6)
right = next("Edge%d" % (i + 1) for i, e in enumerate(box.Shape.Edges)
             if all(abs(v.Point.x - 40) < 1e-6 and abs(v.Point.z - 10) < 1e-6 for v in e.Vertexes))
sk = body.newObject("Sketcher::SketchObject", "OnTop")
sk.AttachmentSupport = [(box, top)]
sk.MapMode = "FlatFace"
sk.addExternal(box.Name, right)                        # external geometry -3
circle = sk.addGeometry(Part.Circle(V(30, 10, 0), V(0, 0, 1), 2))
sk.addConstraint(Sketcher.Constraint("DistanceX", circle, 3, -3, 1, 6))   # edge x minus centre x = 6
doc.recompute()
assert sk.solve() == 0 and sk.Geometry[circle].Center.x == 34.0
box.Length = 60
doc.recompute()
assert sk.State == ["Up-to-date"] and sk.Geometry[circle].Center.x == 54.0
```
