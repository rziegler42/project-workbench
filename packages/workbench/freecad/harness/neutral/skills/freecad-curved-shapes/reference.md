# Reference: Curved Shapes addon examples

Checked with Curved Shapes 1.00.15 on FreeCAD 26.3 (the addon's `package.xml` says 1.00.15). Each block runs headless and
asserts what the skill says. Read the version from the addon's `package.xml` and re-test if it differs.

## Ribs between two hull curves

```python
# run: headless
import FreeCAD
import Part
import CurvedShapes

V = FreeCAD.Vector
doc = FreeCAD.ActiveDocument or FreeCAD.newDocument("CS")


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


# a circular rib at x=0 and two straight hull curves that diverge in Z along X
rib = feat("Rib", Part.Wire(Part.makeCircle(10, V(0, 0, 0), V(1, 0, 0))))
top = feat("HullTop", Part.makeLine((0, 0, 10), (100, 0, 30)))
bottom = feat("HullBottom", Part.makeLine((0, 0, -10), (100, 0, -30)))
doc.recompute()

arr = CurvedShapes.makeCurvedArray(Base=rib, Hullcurves=[top, bottom], Axis=V(1, 0, 0), Items=6, Solid=True)
assert (arr.Shape.ShapeType, arr.Shape.isValid(), round(arr.Shape.Volume)) == ("Solid", True, 62758)

arr.Items = 8                       # properties stay editable; a recompute rebuilds the shape
doc.recompute()
assert arr.State == ["Up-to-date"] and 62800 < arr.Shape.Volume < 62900          # 62863 on 26.3

# the expected volume from the geometry is about 62832 (the ellipse grows in Z while Y stays 10), so these are loft approximations
assert abs(arr.Shape.Volume - 62832) < 100
```

## Axis is a direction mask, not a length

```python
# run: headless
import FreeCAD
import Part
import CurvedShapes

V = FreeCAD.Vector
doc = FreeCAD.newDocument("CS")


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


rib = feat("Rib", Part.Wire(Part.makeCircle(10, V(0, 0, 0), V(1, 0, 0))))
top = feat("HullTop", Part.makeLine((0, 0, 10), (100, 0, 30)))
bottom = feat("HullBottom", Part.makeLine((0, 0, -10), (100, 0, -30)))
doc.recompute()
bad = CurvedShapes.makeCurvedArray(Base=rib, Hullcurves=[top, bottom], Axis=V(100, 0, 0), Items=6, Solid=True)
# no error and an up-to-date state, but an empty result
assert bad.State == ["Up-to-date"] and len(bad.Shape.Faces) == 0 and bad.Shape.Volume == 0.0
```

## Ribs only, a surface, explicit positions, twist

```python
# run: headless
import FreeCAD
import Part
import CurvedShapes

V = FreeCAD.Vector
doc = FreeCAD.newDocument("CS")


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


rib = feat("Rib", Part.Wire(Part.makeCircle(10, V(0, 0, 0), V(1, 0, 0))))
top = feat("HullTop", Part.makeLine((0, 0, 10), (100, 0, 30)))
bottom = feat("HullBottom", Part.makeLine((0, 0, -10), (100, 0, -30)))
doc.recompute()
hulls = dict(Base=rib, Hullcurves=[top, bottom], Axis=V(1, 0, 0))

ribs = CurvedShapes.makeCurvedArray(Items=4, **hulls)                    # neither Surface nor Solid: only the ribs
assert (ribs.Shape.ShapeType, len(ribs.Shape.Wires)) == ("Compound", 4)

surface = CurvedShapes.makeCurvedArray(Items=6, Surface=True, **hulls)   # a lofted face
assert (surface.Shape.ShapeType, len(surface.Shape.Faces)) == ("Face", 1) and 9700 < surface.Shape.Area < 9850

placed = CurvedShapes.makeCurvedArray(Items=4, Position=[0.0, 0.5, 1.0], **hulls)    # the keyword is Position, a list
assert len(placed.Shape.Wires) == 3 and list(placed.Positions) == [0.0, 0.5, 1.0]
assert placed.Items == 4                                               # the positions override Items, which is not changed

moved = CurvedShapes.makeCurvedArray(Items=4, **hulls)
moved.Positions = [0.0, 0.5, 1.0]                                        # the property is Positions
doc.recompute()
assert len(moved.Shape.Wires) == 3 and moved.State == ["Up-to-date"] and moved.Items == 3      # setting the property also sets Items

twisted = CurvedShapes.makeCurvedArray(Items=4, Twist=90.0, **hulls)
assert twisted.State == ["Up-to-date"] and len(twisted.Shape.Wires) == 4
```

## Twist and Twists

```python
# run: headless
import math

import FreeCAD
import Part
import CurvedShapes

V = FreeCAD.Vector
doc = FreeCAD.newDocument("CS")


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


# a rectangular rib, so that a turn about the axis moves its corners (a round rib would look the same)
rib = feat("Rib", Part.makePolygon([V(0, -10, -5), V(0, 10, -5), V(0, 10, 5), V(0, -10, 5), V(0, -10, -5)]))
top = feat("HullTop", Part.makeLine((0, 0, 10), (100, 0, 30)))
bottom = feat("HullBottom", Part.makeLine((0, 0, -10), (100, 0, -30)))
doc.recompute()
hulls = dict(Base=rib, Hullcurves=[top, bottom], Axis=V(1, 0, 0))


def corners(obj):
    return [[(v.Y, v.Z) for v in w.Vertexes] for w in obj.Shape.Wires]


def rotated(points, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [(y * c - z * s, y * s + z * c) for y, z in points]


def turned(obj, angles):
    """True when rib i has the corners of the untwisted rib i turned by angles[i] about the axis."""
    got_all, want_all = corners(obj), corners(plain_for(obj))
    return len(got_all) == len(want_all) == len(angles) and all(
        all(abs(p[0] - q[0]) < 1e-6 and abs(p[1] - q[1]) < 1e-6 for p, q in zip(got, rotated(want, angle)))
        for got, want, angle in zip(got_all, want_all, angles))


def plain_for(obj):
    return CurvedShapes.makeCurvedArray(Items=int(obj.Items), **hulls) if int(obj.Items) != int(plain.Items) else plain


plain = CurvedShapes.makeCurvedArray(Items=4, **hulls)
assert plain.getTypeIdOfProperty("Twist") == "App::PropertyFloat" and plain.getTypeIdOfProperty("Twists") == "App::PropertyFloatList"
assert plain.Twist == 0.0 and list(plain.Twists) == []

# Twist is a total: the first rib stays and the last turns by Twist, the others in equal steps
assert turned(CurvedShapes.makeCurvedArray(Items=4, Twist=90.0, **hulls), [0, 30, 60, 90])
assert turned(CurvedShapes.makeCurvedArray(Items=3, Twist=90.0, **hulls), [0, 45, 90])       # Twist / (Items - 1) a rib

# Twists is one angle per rib, as the keyword or as the property
listed = CurvedShapes.makeCurvedArray(Items=4, Twists=[0.0, 45.0, 10.0, 0.0], **hulls)
assert list(listed.Twists) == [0.0, 45.0, 10.0, 0.0] and turned(listed, [0, 45, 10, 0])
by_property = CurvedShapes.makeCurvedArray(Items=4, **hulls)
by_property.Twists = [0.0, 30.0, 60.0, 90.0]
doc.recompute()
assert by_property.State == ["Up-to-date"] and by_property.Items == 4 and turned(by_property, [0, 30, 60, 90])

# a short list leaves the later ribs unturned; given both, Twists is used and Twist is ignored
assert turned(CurvedShapes.makeCurvedArray(Items=4, Twists=[0.0, 45.0], **hulls), [0, 45, 0, 0])
assert turned(CurvedShapes.makeCurvedArray(Items=4, Twist=90.0, Twists=[0.0, 10.0, 20.0, 30.0], **hulls), [0, 10, 20, 30])
```
