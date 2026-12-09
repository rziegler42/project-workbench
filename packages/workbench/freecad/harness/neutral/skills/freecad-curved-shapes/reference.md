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
