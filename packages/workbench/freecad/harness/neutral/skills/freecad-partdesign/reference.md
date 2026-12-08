# Reference: PartDesign examples

Every example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the
values it gave there. Most start from a `PartDesign::AdditiveBox` to stay short; a box drawn in a sketch and padded, as in
the first example, behaves the same.

## A Pad, and what a Body holds

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

V = App.Vector
doc = App.newDocument("Pad")
body = doc.addObject("PartDesign::Body", "Body")
origin = {o.Role: o for o in body.Origin.OriginFeatures}            # XY_Plane, XZ_Plane, YZ_Plane, X_Axis, ...
sk = body.newObject("Sketcher::SketchObject", "Base")
sk.AttachmentSupport = [(origin["XY_Plane"], "")]
sk.MapMode = "FlatFace"
pts = [(0, 0), (20, 0), (20, 20), (0, 20)]
for i in range(4):
    a, b = pts[i], pts[(i + 1) % 4]
    sk.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
for i in range(4):
    sk.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
pad = body.newObject("PartDesign::Pad", "Pad")
pad.Profile = sk
pad.Length = 10
doc.recompute()
assert round(pad.Shape.Volume, 1) == 4000.0 and pad.State == ["Up-to-date"]
assert [x.Name for x in body.Group] == ["Base", "Pad"] and body.Tip == pad
```

## Features made inside and outside a Body

```python
# run: headless
import FreeCAD as App

doc = App.newDocument("Outside")
body = doc.addObject("PartDesign::Body", "Body")
box = body.newObject("PartDesign::AdditiveBox", "Box")
loose = doc.addObject("PartDesign::AdditiveBox", "Loose")          # made with addObject, not body.newObject
doc.recompute()
assert box.getParentGeoFeatureGroup() == body
assert loose.getParentGeoFeatureGroup() is None                     # it belongs to no Body
assert [x.Name for x in body.Group] == ["Box"] and body.Tip == box  # and the Body does not see it
```

## Removing the Tip feature

`body.removeObject(feature)` takes the feature out of the Body and moves the Tip back to the feature before it. Removing
the Tip feature from the document alone leaves `body.Tip` as `None`; set it again.

```python
# run: headless
import FreeCAD as App

doc = App.newDocument("Tip")
body = doc.addObject("PartDesign::Body", "Body")
box = body.newObject("PartDesign::AdditiveBox", "Box")              # 10 mm cube
extra = body.newObject("PartDesign::AdditiveCylinder", "Extra")
doc.recompute()
assert body.Tip == extra
body.removeObject(extra)                                            # out of the Body first
doc.removeObject("Extra")
doc.recompute()
assert body.Tip == box and round(body.Shape.Volume, 1) == 1000.0

again = body.newObject("PartDesign::AdditiveCylinder", "Again")
doc.recompute()
doc.removeObject("Again")                                           # from the document only
doc.recompute()
assert body.Tip is None
body.Tip = box
doc.recompute()
assert body.Tip == box
```

## A Pocket and a Hole

```python
# run: headless
import math

import FreeCAD as App
import Part

V = App.Vector
doc = App.newDocument("Cut")
body = doc.addObject("PartDesign::Body", "Body")
origin = {o.Role: o for o in body.Origin.OriginFeatures}
box = body.newObject("PartDesign::AdditiveBox", "Box")
box.Length, box.Width, box.Height = 20, 20, 10
doc.recompute()
top = next("Face%d" % (i + 1) for i, f in enumerate(box.Shape.Faces)          # found by geometry, not by number
           if abs(f.CenterOfMass.z - 10) < 1e-6 and f.normalAt(0, 0).z > 0.9)

hole_sketch = body.newObject("Sketcher::SketchObject", "HoleSketch")
hole_sketch.AttachmentSupport = [(box, top)]
hole_sketch.MapMode = "FlatFace"
hole_sketch.addGeometry(Part.Circle(V(10, 10, 0), V(0, 0, 1), 2))
hole = body.newObject("PartDesign::Hole", "Hole")
hole.Profile = hole_sketch
hole.Diameter = 4
hole.DepthType = "ThroughAll"
doc.recompute()
assert round(hole.Shape.Volume, 2) == round(4000 - math.pi * 4 * 10, 2) == 3874.34

pocket_sketch = body.newObject("Sketcher::SketchObject", "PocketSketch")
pocket_sketch.AttachmentSupport = [(origin["XY_Plane"], "")]
pocket_sketch.MapMode = "FlatFace"
pocket_sketch.AttachmentOffset = App.Placement(V(0, 0, 10), App.Rotation())    # lifted to the top face
pocket_sketch.addGeometry(Part.Circle(V(4, 4, 0), V(0, 0, 1), 1.5))
pocket = body.newObject("PartDesign::Pocket", "Pocket")
pocket.Profile = pocket_sketch
pocket.Type = 1                                                                # 1 = ThroughAll
doc.recompute()
assert round(pocket.Shape.Volume, 2) == round(4000 - math.pi * 4 * 10 - math.pi * 2.25 * 10, 2)
```

## Starting a feature away from its sketch

Pad, Pocket, Hole, Revolution and Groove have `StartType` (`"Profile plane"`, `"Offset"` or `"Reference"`) and
`StartOffset`, a length for the first three and an angle for the other two.

```python
# run: headless
import math

import FreeCAD as App
import Part
import Sketcher

V = App.Vector
doc = App.newDocument("Start")
body = doc.addObject("PartDesign::Body", "Body")
origin = {o.Role: o for o in body.Origin.OriginFeatures}
circle = body.newObject("Sketcher::SketchObject", "Circle")
circle.AttachmentSupport = [(origin["XY_Plane"], "")]
circle.MapMode = "FlatFace"
circle.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 5))
pad = body.newObject("PartDesign::Pad", "Pad")
pad.Profile = circle
pad.Length = 10
pad.StartType = "Offset"
pad.StartOffset = 4                                       # the pad starts 4 mm from its sketch
doc.recompute()
assert (round(pad.Shape.BoundBox.ZMin, 3), round(pad.Shape.BoundBox.ZMax, 3)) == (4.0, 14.0)

top = body.newObject("Sketcher::SketchObject", "Top")
top.AttachmentSupport = [(origin["XY_Plane"], "")]
top.MapMode = "FlatFace"
top.AttachmentOffset = App.Placement(V(0, 0, 14), App.Rotation())
top.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 2))
hole = body.newObject("PartDesign::Hole", "Hole")
hole.Profile = top
hole.Diameter = 4
hole.DepthType = "Dimension"
hole.Depth = 3
hole.DrillPoint = "Flat"
hole.StartType = "Offset"
hole.StartOffset = 2                                      # into the material: from z 12 down to z 9
doc.recompute()
wall = next(f for f in hole.Shape.Faces if isinstance(f.Surface, Part.Cylinder) and f.Surface.Radius < 3)
assert (round(wall.BoundBox.ZMin, 2), round(wall.BoundBox.ZMax, 2)) == (9.0, 12.0)

beside = body.newObject("Sketcher::SketchObject", "Beside")
beside.AttachmentSupport = [(origin["XY_Plane"], "")]
beside.MapMode = "FlatFace"
beside.AttachmentOffset = App.Placement(V(0, 0, 14), App.Rotation())
beside.addGeometry(Part.Circle(V(3.5, 0, 0), V(0, 0, 1), 1))
pocket = body.newObject("PartDesign::Pocket", "Pocket")
pocket.Profile = beside
pocket.Length = 3
pocket.StartType = "Offset"
pocket.StartOffset = 2                                    # like the hole: from z 12 down to z 9
doc.recompute()
wall = next(f for f in pocket.Shape.Faces if isinstance(f.Surface, Part.Cylinder) and f.Surface.Radius < 1.5)
assert (round(wall.BoundBox.ZMin, 2), round(wall.BoundBox.ZMax, 2)) == (9.0, 12.0)


def angle(shape):                                         # where a piece of material sits round the Z axis
    c = shape.Solids[0].CenterOfMass
    return round(math.degrees(math.atan2(c.y, c.x)), 1)


ring = body.newObject("Sketcher::SketchObject", "Ring")
ring.AttachmentSupport = [(origin["XZ_Plane"], "")]
ring.MapMode = "FlatFace"
pts = [(20, 0), (25, 0), (25, 10), (20, 10)]
for i in range(4):
    a, b = pts[i], pts[(i + 1) % 4]
    ring.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
for i in range(4):
    ring.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
rev = body.newObject("PartDesign::Revolution", "Revolution")
rev.Profile = ring
rev.ReferenceAxis = (ring, ["V_Axis"])
rev.Angle = 90
rev.StartType = "Offset"
rev.StartOffset = 30                                      # degrees: the quarter turn starts 30 degrees round
doc.recompute()
added = rev.Shape.cut(pocket.Shape)                      # the ring the Revolution added
assert round(added.Volume, 2) == round(math.pi * (25 ** 2 - 20 ** 2) * 10 / 4, 2)
assert angle(added) == 75.0                               # from 30 to 120 degrees; 45.0 with no offset

groove = body.newObject("PartDesign::Groove", "Groove")
cut = body.newObject("Sketcher::SketchObject", "Cut")
cut.AttachmentSupport = [(origin["XZ_Plane"], "")]
cut.MapMode = "FlatFace"
pts = [(21, 2), (24, 2), (24, 4), (21, 4)]
for i in range(4):
    a, b = pts[i], pts[(i + 1) % 4]
    cut.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
for i in range(4):
    cut.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
groove.Profile = cut
groove.ReferenceAxis = (cut, ["V_Axis"])
groove.Angle = 30
groove.StartType = "Offset"
groove.StartOffset = 45                                   # degrees
doc.recompute()
removed = rev.Shape.cut(groove.Shape)                     # what the Groove took out of the ring
assert groove.State == ["Up-to-date"]
assert round(removed.Volume, 2) == round(math.pi * (24 ** 2 - 21 ** 2) * 2 * 30 / 360, 2)
assert angle(removed) == 60.0                             # from 45 to 75 degrees
```

## Fillet, chamfer and thickness name edges and faces from geometry

```python
# run: headless
import FreeCAD as App


def body_with_box(name):
    doc = App.newDocument(name)
    body = doc.addObject("PartDesign::Body", "Body")
    box = body.newObject("PartDesign::AdditiveBox", "Box")
    box.Length, box.Width, box.Height = 20, 20, 10
    doc.recompute()
    return doc, body, box


def top_edges(shape):
    return ["Edge%d" % (i + 1) for i, e in enumerate(shape.Edges) if all(abs(v.Point.z - 10) < 1e-6 for v in e.Vertexes)]


doc, body, box = body_with_box("Fillet")
fillet = body.newObject("PartDesign::Fillet", "Fillet")
fillet.Base = (box, top_edges(box.Shape))                   # (feature, [edge names])
fillet.Radius = 1
doc.recompute()
assert len(fillet.Base[1]) == 4 and round(fillet.Shape.Volume, 2) == 3983.22 and fillet.State == ["Up-to-date"]

doc, body, box = body_with_box("Chamfer")
chamfer = body.newObject("PartDesign::Chamfer", "Chamfer")
chamfer.Base = (box, top_edges(box.Shape))
chamfer.Size = 1
doc.recompute()
assert round(chamfer.Shape.Volume, 2) == 3961.33

doc, body, box = body_with_box("Shell")
shell = body.newObject("PartDesign::Thickness", "Thickness")
shell.Base = (box, ["Face%d" % (i + 1) for i, f in enumerate(box.Shape.Faces)
                    if abs(f.CenterOfMass.z - 10) < 1e-6 and f.normalAt(0, 0).z > 0.9])
shell.Value = 2
shell.Mode = 0
shell.Join = 1
doc.recompute()
assert round(shell.Shape.Volume, 1) == 1952.0
```

## A fillet follows renumbered edges, but not a cut one

A fillet keeps the edges it was given through a change that renumbers them: below, moving and growing a pocket renamed
a filleted corner edge, and the fillet rebuilt. When a change cuts through a filleted edge,
the fillet fails with "Invalid edge link", its `Base` names gain a `?`, and the Body keeps its last good shape, so its
volume and `isValid()` look unchanged. Read the feature's `State`.

```python
# run: headless
import FreeCAD as App
import Part
import Sketcher

V = App.Vector


def plate_with_slot(name):
    doc = App.newDocument(name)
    body = doc.addObject("PartDesign::Body", "Body")
    origin = {o.Role: o for o in body.Origin.OriginFeatures}
    box = body.newObject("PartDesign::AdditiveBox", "Plate")
    box.Length, box.Width, box.Height = 40, 20, 10
    slot = body.newObject("Sketcher::SketchObject", "Slot")
    slot.AttachmentSupport = [(origin["XY_Plane"], "")]
    slot.MapMode = "FlatFace"
    slot.AttachmentOffset = App.Placement(V(0, 0, 10), App.Rotation())
    slot.addGeometry(Part.Circle(V(20, 10, 0), V(0, 0, 1), 3))
    x = slot.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, 0, 3, 20))
    radius = slot.addConstraint(Sketcher.Constraint("Radius", 0, 3))
    pocket = body.newObject("PartDesign::Pocket", "Pocket")
    pocket.Profile = slot
    pocket.Type = 1
    doc.recompute()
    return doc, body, slot, x, radius, pocket


def edges(shape, test):
    return ["Edge%d" % (i + 1) for i, e in enumerate(shape.Edges) if test(e)]


# The four vertical corner edges, then a change that adds edges near one of them.
doc, body, slot, x, radius, pocket = plate_with_slot("Renumbered")
corners = edges(pocket.Shape, lambda e: len(e.Vertexes) == 2 and abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1
                and round(e.Vertexes[0].Point.x) in (0, 40) and round(e.Vertexes[0].Point.y) in (0, 20))
fillet = body.newObject("PartDesign::Fillet", "Fillet")
fillet.Base = (pocket, corners)
fillet.Radius = 2
doc.recompute()
first = list(fillet.Base[1])
slot.setDatum(x, App.Units.Quantity("37 mm"))
slot.setDatum(radius, App.Units.Quantity("6 mm"))       # the pocket now breaks through the right-hand side
doc.recompute()
assert fillet.State == ["Up-to-date"] and set(fillet.Base[1]) != set(first)   # renamed, and rebuilt
assert len(body.Shape.Solids) == 1 and body.Shape.isValid()

# A fillet on the right-hand top edge, then a change that cuts that edge.
doc, body, slot, x, radius, pocket = plate_with_slot("CutEdge")
right_top = edges(pocket.Shape, lambda e: all(abs(v.Point.x - 40) < 1e-6 and abs(v.Point.z - 10) < 1e-6
                                                for v in e.Vertexes))
fillet = body.newObject("PartDesign::Fillet", "Fillet")
fillet.Base = (pocket, right_top)
fillet.Radius = 2
doc.recompute()
before = body.Shape.Volume
slot.setDatum(x, App.Units.Quantity("38 mm"))          # the pocket now cuts the filleted edge
doc.recompute()
assert "Invalid" in fillet.State and fillet.Base[1][0].startswith("?")
assert len(pocket.Shape.Solids) == 1                   # the pocket itself rebuilt as one solid
assert body.Shape.Volume == before and body.Shape.isValid()           # the Body still shows the old shape
```

## Linear and polar patterns

```python
# run: headless
import math

import FreeCAD as App
import Part

V = App.Vector
doc = App.newDocument("Patterns")
body = doc.addObject("PartDesign::Body", "Body")
origin = {o.Role: o for o in body.Origin.OriginFeatures}
box = body.newObject("PartDesign::AdditiveBox", "Box")
box.Length, box.Width, box.Height = 20, 20, 10
cut_sketch = body.newObject("Sketcher::SketchObject", "CutSketch")
cut_sketch.AttachmentSupport = [(origin["XY_Plane"], "")]
cut_sketch.MapMode = "FlatFace"
cut_sketch.AttachmentOffset = App.Placement(V(0, 0, 10), App.Rotation())
cut_sketch.addGeometry(Part.Circle(V(3, 3, 0), V(0, 0, 1), 1))
pocket = body.newObject("PartDesign::Pocket", "Pocket")
pocket.Profile = cut_sketch
pocket.Type = 1
lp = body.newObject("PartDesign::LinearPattern", "LinearPattern")
lp.Originals = [pocket]
lp.Direction = (origin["X_Axis"], [""])
lp.Length = 10
lp.Occurrences = 3
body.Tip = lp                                       # set the Tip to the pattern
doc.recompute()
assert round(body.Shape.Volume, 2) == round(4000 - 3 * math.pi * 10, 2) == 3905.75

doc = App.newDocument("Polar")
body = doc.addObject("PartDesign::Body", "Body")
origin = {o.Role: o for o in body.Origin.OriginFeatures}
box = body.newObject("PartDesign::AdditiveBox", "Box")
box.Length, box.Width, box.Height = 20, 20, 10
box.Placement.Base = V(-10, -10, 0)                 # centred on the Z axis, so the copies land on the part
cut_sketch = body.newObject("Sketcher::SketchObject", "CutSketch")
cut_sketch.AttachmentSupport = [(origin["XY_Plane"], "")]
cut_sketch.MapMode = "FlatFace"
cut_sketch.AttachmentOffset = App.Placement(V(0, 0, 10), App.Rotation())
cut_sketch.addGeometry(Part.Circle(V(5, 5, 0), V(0, 0, 1), 1))
pocket = body.newObject("PartDesign::Pocket", "Pocket")
pocket.Profile = cut_sketch
pocket.Type = 1
polar = body.newObject("PartDesign::PolarPattern", "PolarPattern")
polar.Originals = [pocket]
polar.Axis = (origin["Z_Axis"], [""])
polar.Angle = 360
polar.Occurrences = 4                               # the hole at (5, 5) and three copies about the Z axis
body.Tip = polar
doc.recompute()
assert polar.State == ["Up-to-date"]
centres = sorted((round(f.CenterOfMass.x), round(f.CenterOfMass.y)) for f in polar.Shape.Faces
                 if isinstance(f.Surface, Part.Cylinder))
assert centres == [(-5, -5), (-5, 5), (5, -5), (5, 5)]
```

## Point, path and circular patterns

Three patterns new in 26.3. Check where the copies land: in a point pattern the copies sit on the points, while in a path
pattern they are offset from the original by each point of the path unless `RelativeToFirst` is set.

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector


def plate_with_hole(name):
    doc = App.newDocument(name)
    body = doc.addObject("PartDesign::Body", "Body")
    origin = {o.Role: o for o in body.Origin.OriginFeatures}
    plate = body.newObject("PartDesign::AdditiveBox", "Plate")
    plate.Length, plate.Width, plate.Height = 100, 100, 10
    sk = body.newObject("Sketcher::SketchObject", "Hole")
    sk.AttachmentSupport = [(origin["XY_Plane"], "")]
    sk.MapMode = "FlatFace"
    sk.AttachmentOffset = App.Placement(V(0, 0, 10), App.Rotation())
    sk.addGeometry(Part.Circle(V(10, 10, 0), V(0, 0, 1), 2))
    pocket = body.newObject("PartDesign::Pocket", "Pocket")
    pocket.Profile = sk
    pocket.Type = 1
    doc.recompute()
    return doc, body, origin, pocket


def on_plane(body, name, origin):
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(origin["XY_Plane"], "")]
    sk.MapMode = "FlatFace"
    return sk


def hole_centres(body):
    return sorted((round(f.CenterOfMass.x, 1), round(f.CenterOfMass.y, 1)) for f in body.Shape.Faces
                  if isinstance(f.Surface, Part.Cylinder))


doc, body, origin, pocket = plate_with_hole("PointPattern")
points = on_plane(body, "Points", origin)
for x, y in [(10, 10), (30, 10), (50, 40), (80, 80)]:
    points.addGeometry(Part.Point(V(x, y, 0)))
pattern = body.newObject("PartDesign::PointPattern", "PointPattern")
pattern.Originals = [pocket]
pattern.PointObject = (points, [""])
body.Tip = pattern
doc.recompute()
assert hole_centres(body) == [(10.0, 10.0), (30.0, 10.0), (50.0, 40.0), (80.0, 80.0)]

doc, body, origin, pocket = plate_with_hole("PathPattern")
path = on_plane(body, "Path", origin)
path.addGeometry(Part.LineSegment(V(10, 10, 0), V(90, 10, 0)))
pattern = body.newObject("PartDesign::PathPattern", "PathPattern")
pattern.Originals = [pocket]
pattern.Path = (path, ["Edge1"])
pattern.Count = 5                                    # SpacingMode "Fixed count": spread along the whole path
pattern.RelativeToFirst = True                       # without it every copy moved a further (10, 10)
body.Tip = pattern
doc.recompute()
assert hole_centres(body) == [(10.0, 10.0), (30.0, 10.0), (50.0, 10.0), (70.0, 10.0), (90.0, 10.0)]

doc, body, origin, pocket = plate_with_hole("CircularPattern")
pattern = body.newObject("PartDesign::CircularPattern", "CircularPattern")
pattern.Originals = [pocket]
pattern.Axis = (origin["Z_Axis"], [""])
pattern.NumberCircles = 2
pattern.RadialDistance = 20
pattern.TangentialDistance = 15
body.Tip = pattern
doc.recompute()
assert pattern.State == ["Up-to-date"] and len(hole_centres(body)) == 7 and (10.0, 10.0) in hole_centres(body)
```

## Mirrored and MultiTransform

```python
# run: headless
import math

import FreeCAD as App
import Part

V = App.Vector


def body_with_hole(name, x, r):
    doc = App.newDocument(name)
    body = doc.addObject("PartDesign::Body", "Body")
    origin = {o.Role: o for o in body.Origin.OriginFeatures}
    box = body.newObject("PartDesign::AdditiveBox", "Box")
    box.Length, box.Width, box.Height = 20, 20, 10
    sk = body.newObject("Sketcher::SketchObject", "HoleSketch")
    sk.AttachmentSupport = [(origin["XY_Plane"], "")]
    sk.MapMode = "FlatFace"
    sk.AttachmentOffset = App.Placement(V(0, 0, 10), App.Rotation())
    sk.addGeometry(Part.Circle(V(x, x, 0), V(0, 0, 1), r))
    pocket = body.newObject("PartDesign::Pocket", "Pocket")
    pocket.Profile = sk
    pocket.Type = 1
    return doc, body, origin, pocket


doc, body, origin, pocket = body_with_hole("Mirror", 5, 2)
mid = body.newObject("PartDesign::Plane", "MidPlane")       # a plane through the middle of the part (x = 10)
mid.AttachmentSupport = [(origin["YZ_Plane"], "")]
mid.MapMode = "FlatFace"
mid.AttachmentOffset = App.Placement(V(0, 0, 10), App.Rotation())
doc.recompute()
mirrored = body.newObject("PartDesign::Mirrored", "Mirrored")
mirrored.Originals = [pocket]
mirrored.MirrorPlane = (mid, [""])
body.Tip = mirrored
doc.recompute()
assert round(body.Shape.Volume, 2) == round(4000 - 2 * math.pi * 4 * 10, 2) == 3748.67

doc, body, origin, pocket = body_with_hole("Multi", 3, 1)
multi = body.newObject("PartDesign::MultiTransform", "Multi")
multi.Originals = [pocket]
row = body.newObject("PartDesign::LinearPattern", "Row")    # the transformations are separate objects
row.Direction = (origin["X_Axis"], [""])
row.Length = 10
row.Occurrences = 3
multi.Transformations = [row]
body.Tip = multi
doc.recompute()
assert round(body.Shape.Volume, 2) == round(4000 - 3 * math.pi * 10, 2) == 3905.75
```

## Revolution, pipe and loft

```python
# run: headless
import math

import FreeCAD as App
import Part
import Sketcher

V = App.Vector


def new_sketch(body, name, plane, z=0):
    sk = body.newObject("Sketcher::SketchObject", name)
    sk.AttachmentSupport = [(plane, "")]
    sk.MapMode = "FlatFace"
    sk.AttachmentOffset = App.Placement(V(0, 0, z), App.Rotation())
    return sk


def new_body(name):
    doc = App.newDocument(name)
    body = doc.addObject("PartDesign::Body", "Body")
    return doc, body, {o.Role: o for o in body.Origin.OriginFeatures}


doc, body, origin = new_body("Rev")
profile = new_sketch(body, "Profile", origin["XZ_Plane"])
pts = [(0, 0), (10, 0), (10, 20), (0, 20)]
for i in range(4):
    a, b = pts[i], pts[(i + 1) % 4]
    profile.addGeometry(Part.LineSegment(V(a[0], a[1], 0), V(b[0], b[1], 0)))
for i in range(4):
    profile.addConstraint(Sketcher.Constraint("Coincident", i, 2, (i + 1) % 4, 1))
rev = body.newObject("PartDesign::Revolution", "Revolution")
rev.Profile = profile
rev.ReferenceAxis = (profile, ["V_Axis"])           # the sketch's own vertical axis
rev.Angle = 360
doc.recompute()
assert round(rev.Shape.Volume, 1) == round(math.pi * 100 * 20, 1) == 6283.2

doc, body, origin = new_body("Pipe")
path = new_sketch(body, "Path", origin["XZ_Plane"])                          # sketch Y runs along world Z here
path.addGeometry(Part.LineSegment(V(0, 0, 0), V(0, 30, 0)))
prof = new_sketch(body, "Prof", origin["XY_Plane"])
prof.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 3))
pipe = body.newObject("PartDesign::AdditivePipe", "Pipe")
pipe.Profile = prof
pipe.Spine = (path, ["Edge1"])                      # the path sketch and the edge to follow
doc.recompute()
assert round(pipe.Shape.Volume, 1) == round(math.pi * 9 * 30, 1) == 848.2

doc, body, origin = new_body("ArcPipe")
path = new_sketch(body, "Path", origin["XZ_Plane"])
path.addGeometry(Part.ArcOfCircle(Part.Circle(V(20, 0, 0), V(0, 0, 1), 20), math.pi / 2, math.pi))
prof = new_sketch(body, "Prof", origin["XY_Plane"])
prof.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 2))
arc_pipe = body.newObject("PartDesign::AdditivePipe", "Pipe")
arc_pipe.Profile = prof
arc_pipe.Spine = (path, ["Edge1"])
doc.recompute()
assert round(arc_pipe.Shape.Volume, 1) == 394.8 and arc_pipe.Shape.isValid()

doc, body, origin = new_body("Loft")
s1 = new_sketch(body, "L1", origin["XY_Plane"])
s1.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 10))
s2 = new_sketch(body, "L2", origin["XY_Plane"], z=20)
s2.addGeometry(Part.Circle(V(0, 0, 0), V(0, 0, 1), 5))
loft = body.newObject("PartDesign::AdditiveLoft", "Loft")
loft.Profile = s1
loft.Sections = [s2]
doc.recompute()
assert round(loft.Shape.Volume, 1) == round(math.pi * 20 * (100 + 50 + 25) / 3, 1) == 3665.2   # a cone frustum
```

## A datum plane

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
doc = App.newDocument("Datum")
body = doc.addObject("PartDesign::Body", "Body")
origin = {o.Role: o for o in body.Origin.OriginFeatures}
body.newObject("PartDesign::AdditiveBox", "Box")
datum = body.newObject("PartDesign::Plane", "DatumPlane")
datum.AttachmentSupport = [(origin["XY_Plane"], "")]
datum.MapMode = "FlatFace"
datum.AttachmentOffset = App.Placement(V(0, 0, 5), App.Rotation())
doc.recompute()
on_datum = body.newObject("Sketcher::SketchObject", "OnDatum")
on_datum.AttachmentSupport = [(datum, "")]
on_datum.MapMode = "FlatFace"
on_datum.addGeometry(Part.Circle(V(5, 5, 0), V(0, 0, 1), 3))
doc.recompute()
assert on_datum.Placement.Base.z == 5.0
```

## Several Bodies: a binder, Cut and Common

```python
# run: headless
import FreeCAD as App

V = App.Vector
doc = App.newDocument("Bodies")
body_a = doc.addObject("PartDesign::Body", "BodyA")
box_a = body_a.newObject("PartDesign::AdditiveBox", "Box")
box_a.Length, box_a.Width, box_a.Height = 20, 20, 10                          # 4000
body_b = doc.addObject("PartDesign::Body", "BodyB")
box_b = body_b.newObject("PartDesign::AdditiveBox", "Box")
box_b.Length, box_b.Width, box_b.Height = 10, 10, 20                          # 2000
box_b.Placement.Base = V(5, 5, 0)
doc.recompute()

binder = body_a.newObject("PartDesign::SubShapeBinder", "Binder")            # brings in a shape; cuts nothing
binder.Support = [(body_b, [""])]
doc.recompute()
assert round(binder.Shape.Volume, 1) == 2000.0 and round(body_a.Shape.Volume, 1) == 4000.0

cut = body_a.newObject("PartDesign::Boolean", "Boolean")
cut.Type = "Cut"                                                              # "Fuse", "Cut" or "Common"
cut.addObject(body_b)
doc.recompute()
assert round(body_a.Shape.Volume, 1) == 3000.0                                # 4000 - 10 * 10 * 10

body_c = doc.addObject("PartDesign::Body", "BodyC")
box_c = body_c.newObject("PartDesign::AdditiveBox", "Box")
box_c.Length, box_c.Width, box_c.Height = 10, 10, 20
box_c.Placement.Base = V(15, 15, 0)                                           # overlaps a 5 x 5 corner of BodyA
doc.recompute()
common = body_c.newObject("PartDesign::Boolean", "Common")
common.Type = "Common"                                                        # keep only what both share
common.addObject(body_a)
doc.recompute()
assert round(body_c.Shape.Volume, 1) == 250.0                                 # 5 x 5 x 10
```

## Removing a feature's faces with Defeaturing

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
doc = App.newDocument("Defeature")
body = doc.addObject("PartDesign::Body", "Body")
origin = {o.Role: o for o in body.Origin.OriginFeatures}
box = body.newObject("PartDesign::AdditiveBox", "Box")
box.Length, box.Width, box.Height = 20, 20, 10
sk = body.newObject("Sketcher::SketchObject", "HoleSketch")
sk.AttachmentSupport = [(origin["XY_Plane"], "")]
sk.MapMode = "FlatFace"
sk.AttachmentOffset = App.Placement(V(0, 0, 10), App.Rotation())
sk.addGeometry(Part.Circle(V(10, 10, 0), V(0, 0, 1), 2))
pocket = body.newObject("PartDesign::Pocket", "Pocket")
pocket.Profile = sk
pocket.Type = 1
doc.recompute()
assert round(body.Shape.Volume, 1) < 4000.0
hole_faces = ["Face%d" % (i + 1) for i, f in enumerate(pocket.Shape.Faces) if isinstance(f.Surface, Part.Cylinder)]
defeature = body.newObject("PartDesign::Defeaturing", "Defeaturing")
defeature.Base = (pocket, hole_faces)                                         # the faces to remove
doc.recompute()
assert defeature.State == ["Up-to-date"] and body.Tip == defeature and round(body.Shape.Volume, 1) == 4000.0
```

## When a feature does not build

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
doc = App.newDocument("Failing")
body = doc.addObject("PartDesign::Body", "Body")
origin = {o.Role: o for o in body.Origin.OriginFeatures}
box = body.newObject("PartDesign::AdditiveBox", "Box")
open_sketch = body.newObject("Sketcher::SketchObject", "Open")
open_sketch.AttachmentSupport = [(origin["XY_Plane"], "")]
open_sketch.MapMode = "FlatFace"
open_sketch.addGeometry(Part.LineSegment(V(0, 0, 0), V(10, 0, 0)))
open_sketch.addGeometry(Part.LineSegment(V(10, 0, 0), V(10, 10, 0)))        # a profile that is not closed
pad = body.newObject("PartDesign::Pad", "Pad")
pad.Profile = open_sketch
pad.Length = 5
doc.recompute()
assert pad.State == ["Touched", "Invalid"] and not pad.isValid()              # the failed feature says so
assert body.Tip == pad and body.Shape.isNull()                                # a Tip that never built: no shape
```
