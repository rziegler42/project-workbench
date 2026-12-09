# Reference: Draft examples

Each block is self-contained and runs headless with `freecadcmd` on FreeCAD 26.3, and its asserts hold the values it was checked against. Every block recomputes the document before it reads a `Shape`.

## Create 2D objects

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
line = Draft.make_line(V(0, 0, 0), V(10, 0, 0))
circle = Draft.make_circle(5)
rect = Draft.make_rectangle(10, 5)
poly = Draft.make_polygon(6, radius=5)                     # a hexagon, inscribed by default
doc.recompute()
rows = [(o.Name, o.TypeId, o.Shape.ShapeType, round(o.Shape.Length, 3), round(o.Shape.Area, 3)) for o in (line, circle, rect, poly)]
assert rows == [
    ("Line", "Part::FeaturePython", "Wire", 10.0, 0.0),
    ("Circle", "Part::Part2DObjectPython", "Face", 31.416, 78.54),
    ("Rectangle", "Part::Part2DObjectPython", "Face", 30.0, 50.0),
    ("Polygon", "Part::Part2DObjectPython", "Face", 30.0, 64.952),
]
assert (str(rect.Length), str(rect.Height), rect.MakeFace, poly.FacesNumber, str(poly.Radius), str(circle.Radius)) == ('10.0 mm', '5.0 mm', True, 6, '5.0 mm', '5.0 mm')
```

## Arc, placement and point

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
arc = Draft.make_circle(5, startangle=0, endangle=90)
shifted = Draft.make_circle(5, placement=App.Placement(V(10, 0, 0), App.Rotation()))
point = Draft.make_point(1, 2, 3)
doc.recompute()
assert (str(arc.FirstAngle), str(arc.LastAngle), round(arc.Shape.Length, 3), arc.Shape.ShapeType) == ('0.0 deg', '90.0 deg', 7.854, 'Edge')
assert (shifted.Shape.BoundBox.XMin, shifted.Shape.BoundBox.XMax) == (5.0, 15.0)
assert (point.Shape.ShapeType, str(point.Shape.Vertexes[0].Point)) == ('Vertex', 'Vector (1.0, 2.0, 3.0)')
```

## Wires and splines

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
pts = [V(0, 0, 0), V(10, 0, 0), V(10, 5, 0)]
open_wire = Draft.make_wire(pts, closed=False)
closed_wire = Draft.make_wire(pts, closed=True)
spline = Draft.make_bspline([V(0, 0, 0), V(5, 5, 0), V(10, 0, 0)])
doc.recompute()
assert (open_wire.Closed, round(open_wire.Shape.Length, 3)) == (False, 15.0)
assert (closed_wire.Closed, closed_wire.Shape.ShapeType, len(closed_wire.Shape.Faces)) == (True, 'Face', 1)
assert round(spline.Shape.Length, 3) == 14.789
assert (open_wire.TypeId, closed_wire.TypeId, spline.TypeId) == ('Part::FeaturePython', 'Part::FeaturePython', 'Part::FeaturePython')
```

## Face or wire, then a solid

```python
# run: headless
import FreeCAD as App
import Draft
import Part

V = App.Vector
doc = App.newDocument("d")
rect = Draft.make_rectangle(10, 5)
doc.recompute()
assert (rect.MakeFace, rect.Shape.ShapeType, len(rect.Shape.Faces)) == (True, 'Face', 1)
solid = rect.Shape.extrude(V(0, 0, 3))
assert (solid.ShapeType, round(solid.Volume, 3)) == ('Solid', 150.0)
rect.MakeFace = False
doc.recompute()
assert (rect.Shape.ShapeType, len(rect.Shape.Faces), rect.Shape.isClosed()) == ('Wire', 0, True)
face = Part.Face(Part.Wire(rect.Shape.Edges))
assert (face.ShapeType, round(face.Area, 3), round(face.extrude(V(0, 0, 3)).Volume, 3)) == ('Face', 50.0, 150.0)
```

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
rect = Draft.make_rectangle(10, 5)
doc.recompute()
ex = Draft.extrude(rect, V(0, 0, 3))
doc.recompute()
assert (ex.TypeId, ex.Shape.ShapeType, round(ex.Shape.Volume, 3)) == ('Part::Extrusion', 'Solid', 150.0)
sk = Draft.make_sketch([rect], autoconstraints=False)
doc.recompute()
assert (sk.TypeId, len(sk.Geometry), sk.Shape.ShapeType) == ('Sketcher::SketchObject', 4, 'Wire')
```

## Move, rotate and scale

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
rect = Draft.make_rectangle(10, 5)
doc.recompute()
moved = Draft.move(rect, V(10, 0, 0), copy=True)
rotated = Draft.rotate(rect, 45, V(0, 0, 0), axis=V(0, 0, 1), copy=True)
scaled = Draft.scale(rect, V(2, 2, 2), center=V(0, 0, 0), copy=True)
doc.recompute()
assert (moved.Name, moved.Shape.BoundBox.XMin, moved.Shape.BoundBox.XMax) == ('Rectangle001', 10.0, 20.0)
bb = rotated.Shape.BoundBox
assert (round(bb.XMin, 3), round(bb.XMax, 3), round(bb.YMax, 3)) == (-3.536, 7.071, 10.607)
assert (scaled.Shape.BoundBox.XMax, scaled.Shape.BoundBox.YMax, round(scaled.Shape.Area, 3)) == (20.0, 10.0, 200.0)
assert ([o.Name for o in doc.Objects]) == ['Rectangle', 'Rectangle001', 'Rectangle002', 'Rectangle003']
```

## Move in place, and several objects

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
a = Draft.make_rectangle(2, 2)
b = Draft.make_circle(1)
doc.recompute()
same = Draft.move(a, V(0, 0, 3))                      # copy=False is the default: the object itself moves
doc.recompute()
assert (same is a, str(a.Placement.Base), a.Shape.BoundBox.ZMin) == (True, 'Vector (0.0, 0.0, 3.0)', 3.0)
Draft.move([a, b], V(5, 0, 0))
doc.recompute()
assert (str(a.Placement.Base), str(b.Placement.Base)) == ('Vector (5.0, 0.0, 3.0)', 'Vector (5.0, 0.0, 0.0)')
copies = Draft.move([a, b], V(0, 5, 0), copy=True)
assert (type(copies).__name__, [o.Name for o in copies]) == ('list', ['Rectangle001', 'Circle001'])
```

## Rotate and scale in place, and on a list

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
a = Draft.make_rectangle(10, 5)
b = Draft.make_rectangle(10, 5)
doc.recompute()
same = Draft.rotate(a, 90, V(0, 0, 0))
doc.recompute()
bb = a.Shape.BoundBox
assert (same is a, round(bb.XMin, 3), round(bb.XMax, 3), round(bb.YMin, 3), round(bb.YMax, 3)) == (True, -5.0, 0.0, 0.0, 10.0)
bigger = Draft.scale(a, V(2, 2, 2), center=V(0, 0, 0))
doc.recompute()
assert (bigger is a, round(a.Shape.Area, 3), [o.Name for o in doc.Objects]) == (True, 200.0, ['Rectangle', 'Rectangle001'])
turned = Draft.rotate([a, b], 90, V(0, 0, 0), copy=True)
resized = Draft.scale([a, b], V(2, 2, 2), center=V(0, 0, 0), copy=True)
doc.recompute()
assert (type(turned).__name__, [o.Name for o in turned], type(resized).__name__, [o.Name for o in resized]) == ('list', ['Rectangle002', 'Rectangle003'], 'list', ['Rectangle004', 'Rectangle005'])
```

## Offset

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
rows = {}
for label, delta in (("-y", V(0, -1, 0)), ("+y", V(0, 1, 0)), ("-y by 2", V(0, -2, 0))):
    wire = Draft.make_wire([V(0, 0, 0), V(10, 0, 0), V(10, 10, 0), V(0, 10, 0)], closed=True)
    doc.recompute()                                   # offset reads the shape, so recompute first
    off = Draft.offset(wire, delta, copy=True)
    doc.recompute()
    bb = off.Shape.BoundBox
    rows[label] = (off.Shape.ShapeType, round(bb.XMin, 3), round(bb.XMax, 3), round(bb.YMin, 3), round(bb.YMax, 3))
# the first edge lies on y = 0, so -y moves outward and +y moves inward
assert rows == {
    "-y": ("Face", -1.0, 11.0, -1.0, 11.0),
    "+y": ("Face", 1.0, 9.0, 1.0, 9.0),
    "-y by 2": ("Face", -2.0, 12.0, -2.0, 12.0),
}
```

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
wire = Draft.make_wire([V(0, 0, 0), V(10, 0, 0), V(10, 10, 0), V(0, 10, 0)], closed=True)
doc.recompute()
off = Draft.offset(wire, V(1, 0, 0), copy=True)      # parallel to the first edge: a notice is printed, and the offset goes outward
doc.recompute()
bb = off.Shape.BoundBox
assert (round(bb.XMin, 3), round(bb.XMax, 3), round(bb.YMin, 3), round(bb.YMax, 3)) == (-1.0, 11.0, 0.0, 11.0)  # a notice "something wrong with firstDir" is printed
back = Draft.offset(wire, V(-1, 0, 0), copy=True)     # parallel to the first edge but pointing the other way
doc.recompute()
bb = back.Shape.BoundBox
assert (round(bb.XMin, 3), round(bb.XMax, 3), round(bb.YMin, 3), round(bb.YMax, 3)) == (-1.0, 11.0, 0.0, 11.0)  # the same result: the sign along the first edge makes no difference
inplace = Draft.offset(wire, V(0, -1, 0))             # copy=False changes the object itself
doc.recompute()
assert (inplace is wire, round(wire.Shape.BoundBox.XMin, 3), round(wire.Shape.BoundBox.XMax, 3)) == (True, -1.0, 11.0)
```

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
wire = Draft.make_wire([V(0, 0, 0), V(10, 0, 0), V(10, 10, 0), V(0, 10, 0)], closed=True)
try:
    Draft.offset(wire, V(0, -1, 0), copy=True)        # no recompute yet, so the shape is not computed
    raised = None
except Exception as error:
    raised = type(error).__name__
assert raised == "AttributeError"                    # a notice "Either Part.Wire or Part.Edges should be provided" is printed first
```

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
wire = Draft.make_wire([V(0, 0, 0), V(10, 0, 0), V(10, 10, 0)], closed=False)
doc.recompute()
rows = []
for delta in (V(0, 1, 0), V(0, -1, 0)):
    off = Draft.offset(wire, delta, copy=True)
    doc.recompute()
    bb = off.Shape.BoundBox
    rows.append((off.Shape.ShapeType, round(off.Shape.Length, 3), round(bb.XMin, 3), round(bb.XMax, 3), round(bb.YMin, 3), round(bb.YMax, 3)))
# an open wire is offset to one side and stays a Wire
assert rows == [("Wire", 18.0, 0.0, 9.0, 1.0, 10.0), ("Wire", 22.0, 0.0, 11.0, -1.0, 10.0)]
```

## Rectangular (orthogonal) array

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
rect = Draft.make_rectangle(10, 5)
doc.recompute()
grid = Draft.make_ortho_array(rect, V(15, 0, 0), V(0, 15, 0), V(0, 0, 15), 3, 2, 1)     # x, y, z step; nx, ny, nz
doc.recompute()
assert (grid.TypeId, grid.ArrayType, grid.NumberX, grid.NumberY, grid.Fuse) == ('Part::FeaturePython', 'ortho', 3, 2, False)
assert (grid.Shape.ShapeType, len(grid.Shape.Faces), round(grid.Shape.BoundBox.XMax, 3)) == ('Compound', 6, 40.0)
grid.NumberX = 5                                      # an array is parametric: change a property and recompute
doc.recompute()
assert (len(grid.Shape.Faces), round(grid.Shape.BoundBox.XMax, 3)) == (10, 70.0)
rect.Length = 12                                      # and it follows its base object
doc.recompute()
assert (round(grid.Shape.BoundBox.XMax, 3), round(grid.Shape.Area, 3)) == (72.0, 600.0)
grid.Fuse = True
doc.recompute()
assert (grid.Shape.ShapeType, len(grid.Shape.Faces)) == ('Compound', 10)
```

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
rect = Draft.make_rectangle(10, 5)
doc.recompute()
plain = Draft.make_ortho_array(rect, V(15, 0, 0), V(0, 15, 0), V(0, 0, 15), 2, 2, 1, use_link=False)
doc.recompute()
assert (plain.TypeId, plain.ArrayType, len(plain.Shape.Faces)) == ('Part::FeaturePython', 'ortho', 4)
```

## Polar array

```python
# run: headless
import math

import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
r = Draft.make_rectangle(2, 2, placement=App.Placement(V(10, 0, 0), App.Rotation()))
doc.recompute()
rows = []
for total in (360, 180):
    polar = Draft.make_polar_array(r, 4, total, V(0, 0, 0))      # base, number, angle, center
    doc.recompute()
    angles = sorted(round(math.degrees(math.atan2(f.CenterOfMass.y, f.CenterOfMass.x)) % 360, 1) for f in polar.Shape.Faces)
    rows.append((polar.ArrayType, polar.NumberPolar, str(polar.Angle), angles))
# over 360 the copies are spread evenly, so none repeats the first; over less than 360 the last copy lies at the end of the angle
assert rows == [("polar", 4, "360.0 deg", [5.2, 95.2, 185.2, 275.2]), ("polar", 4, "180.0 deg", [5.2, 65.2, 125.2, 185.2])]
```

## Circular array

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
cube = Draft.make_rectangle(2, 2)
doc.recompute()
rows = []
for circles, step in ((1, 10), (2, 10), (3, 10), (2, 5)):
    arr = Draft.make_circular_array(cube, 20, step, circles, 1, V(0, 0, 1), V(0, 0, 0))   # radial step, tangential step, circles, symmetry, axis, centre
    doc.recompute()
    rows.append((circles, step, arr.NumberCircles, str(arr.RadialDistance), str(arr.TangentialDistance), len(arr.Shape.Faces)))
# the number is the number of circles, not of copies; a smaller tangential step puts more copies on each circle
assert rows == [(1, 10, 1, "20.0 mm", "10.0 mm", 1), (2, 10, 2, "20.0 mm", "10.0 mm", 13),
                (3, 10, 3, "20.0 mm", "10.0 mm", 38), (2, 5, 2, "20.0 mm", "5.0 mm", 26)]
```

## Array along a path

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
peg = Draft.make_rectangle(1, 1)
path = Draft.make_line(V(0, 0, 0), V(30, 0, 0))
doc.recompute()
arr = Draft.make_path_array(peg, path, count=4)
doc.recompute()
assert (arr.TypeId, arr.Count, len(arr.Shape.Faces), round(arr.Shape.BoundBox.XMax, 3)) == ('Part::FeaturePython', 4, 4, 31.0)
```

## Clone, mirror

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
rect = Draft.make_rectangle(10, 5)
doc.recompute()
clone = Draft.make_clone(rect)
mirrored = Draft.mirror(rect, V(0, 0, 0), V(0, 1, 0))       # the mirror line passes through the two points
doc.recompute()
assert (clone.Shape.BoundBox.XMax, mirrored.Name, mirrored.Shape.BoundBox.XMin, mirrored.Shape.BoundBox.XMax) == (10.0, 'Mirror', -10.0, 0.0)
assert (clone.TypeId, mirrored.TypeId) == ('Part::Part2DObjectPython', 'Part::Mirroring')
rect.Length = 20                                      # a clone follows its original
doc.recompute()
assert clone.Shape.BoundBox.XMax == 20.0
```

## The names

```python
# run: headless
import warnings

import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
pairs = (("make_line", "makeLine"), ("make_circle", "makeCircle"), ("make_rectangle", "makeRectangle"),
         ("make_polygon", "makePolygon"), ("make_wire", "makeWire"))
# the camelCase names still exist but are wrappers, not the same function objects
assert all(getattr(Draft, new) is not getattr(Draft, old) for new, old in pairs)
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    line = Draft.makeLine(V(0, 0, 0), V(10, 0, 0))
    circle = Draft.makeCircle(5)
    rect = Draft.makeRectangle(10, 5)
    poly = Draft.makePolygon(6, radius=5)
    wire = Draft.makeWire([V(0, 0, 0), V(10, 0, 0), V(10, 5, 0)])
assert [w.category.__name__ for w in caught] == ["DeprecationWarning"] * 5
assert all("deprecated since FreeCAD 26.3" in str(w.message) and "28.3" in str(w.message) for w in caught)
doc.recompute()
assert [round(o.Shape.Length, 3) for o in (line, circle, rect, poly, wire)] == [10.0, 31.416, 30.0, 30.0, 15.0]
names = [n for n in dir(Draft) if n.startswith("make_")]
assert len(names) == 45
```

```python
# run: headless
import inspect

import Draft

expected = {
    "make_line": ["first_param", "last_param"],
    "make_circle": ["radius", "placement", "face", "startangle", "endangle", "support"],
    "make_rectangle": ["length", "height", "placement", "face", "support"],
    "make_polygon": ["nfaces", "radius", "inscribed", "placement", "face", "support"],
    "make_wire": ["pointslist", "closed", "placement", "face", "support", "bs2wire"],
    "make_bspline": ["pointslist", "closed", "placement", "face", "support"],
    "make_point": ["X", "Y", "Z", "color", "name", "point_size"],
    "move": ["selection", "vector", "copy", "subelements"],
    "rotate": ["selection", "angle", "center", "axis", "copy", "subelements"],
    "scale": ["selection", "scale", "center", "copy", "clone", "subelements"],
    "offset": ["obj", "delta", "copy", "bind", "sym", "occ"],
    "make_ortho_array": ["base_object", "v_x", "v_y", "v_z", "n_x", "n_y", "n_z", "use_link"],
    "make_polar_array": ["base_object", "number", "angle", "center", "axis", "use_link"],
    "make_circular_array": ["base_object", "r_distance", "tan_distance", "number", "symmetry", "axis", "center", "use_link"],
    "make_path_array": ["base_object", "path_object", "count", "extra", "subelements", "align", "align_mode", "tan_vector",
                        "force_vertical", "vertical_vector", "start_offset", "end_offset", "use_link"],
    "makeArray": ["baseobject", "arg1", "arg2", "arg3", "arg4", "arg5", "arg6", "name", "use_link"],
}
for name, params in expected.items():
    assert list(inspect.signature(getattr(Draft, name)).parameters) == params, name
# the defaults that matter: the axis of the polar and circular arrays is None (the Z axis is used), the count of a path array is 4
assert inspect.signature(Draft.make_polar_array).parameters["axis"].default is None
assert inspect.signature(Draft.make_circular_array).parameters["axis"].default is None
assert inspect.signature(Draft.make_path_array).parameters["count"].default == 4
```

## The old array function

```python
# run: headless
import inspect
import warnings

import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
rect = Draft.make_rectangle(10, 5)
doc.recompute()
defaults = {n: p.default for n, p in inspect.signature(Draft.makeArray).parameters.items() if p.default is not inspect.Parameter.empty}
assert defaults == {"arg4": None, "arg5": None, "arg6": None, "name": "Array", "use_link": False}
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always")
    old = Draft.makeArray(rect, V(15, 0, 0), V(0, 15, 0), 3, 2)
assert [w.category.__name__ for w in caught] == ["DeprecationWarning"]      # deprecated since 26.3, removed in 28.3
doc.recompute()
assert (old.ArrayType, old.NumberX, old.NumberY, len(old.Shape.Faces)) == ("ortho", 3, 2, 6)
```

## The axis of a polar array

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
r = Draft.make_rectangle(2, 2, placement=App.Placement(V(10, 0, 0), App.Rotation()))
doc.recompute()
flat = Draft.make_polar_array(r, 4, 360, V(0, 0, 0))                   # the default axis is Z
turned = Draft.make_polar_array(r, 4, 360, V(0, 0, 0), axis=V(0, 1, 0))
doc.recompute()
assert str(flat.Axis) == "Vector (0.0, 0.0, 1.0)" and flat.Shape.BoundBox.ZLength == 0.0
assert str(turned.Axis) == "Vector (0.0, 1.0, 0.0)" and round(turned.Shape.BoundBox.ZMin, 3) == -12.0
```

## Measuring an array of overlapping copies

```python
# run: headless
import FreeCAD as App
import Draft

V = App.Vector
doc = App.newDocument("d")
rect = Draft.make_rectangle(10, 5)
doc.recompute()
arr = Draft.make_ortho_array(rect, V(5, 0, 0), V(0, 15, 0), V(0, 0, 10), 2, 1, 1)      # two copies that overlap by half
doc.recompute()
assert arr.Shape.ShapeType == "Compound" and len(arr.Shape.Faces) == 2
assert round(arr.Shape.Area, 3) == 100.0                       # the compound counts the overlap twice
faces = arr.Shape.Faces
fused = faces[0].fuse(faces[1:])                               # fuse takes a list; multiFuse is deprecated since 26.3
assert round(fused.Area, 3) == 75.0
```
