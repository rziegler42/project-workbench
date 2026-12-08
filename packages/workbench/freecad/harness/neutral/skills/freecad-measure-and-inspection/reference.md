# Reference: measure and inspect examples

Every example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0 (OpenCASCADE 8.0.2);
its asserts hold the values it gave there.

## What a shape reports about itself

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
result = Part.makeBox(10, 20, 30).cut(Part.makeCylinder(4, 40, V(5, 10, -5)))
assert result.ShapeType == "Compound" and not hasattr(result, "CenterOfMass")   # a Boolean returns a Compound
solid = result.Solids[0]                                            # take the Solid out of it
bb = solid.BoundBox
assert solid.ShapeType == "Solid" and solid.isValid() and solid.isClosed()
assert (round(solid.Volume, 2), round(solid.Area, 2)) == (4492.04, 2853.45)
assert solid.CenterOfMass.distanceToPoint(V(5, 10, 15)) < 1e-9
assert (bb.XLength, bb.YLength, bb.ZLength) == (10.0, 20.0, 30.0) and bb.Center == V(5, 10, 15)

shell = Part.Shell(Part.makeBox(10, 10, 10).Faces[:5])            # a box with one face missing
assert (shell.ShapeType, shell.isValid(), shell.isClosed()) == ("Shell", True, False)

outer = Part.Wire([Part.makeLine((0, 0, 0), (10, 0, 0)), Part.makeLine((10, 0, 0), (10, 10, 0)),
                   Part.makeLine((10, 10, 0), (0, 10, 0)), Part.makeLine((0, 10, 0), (0, 0, 0))])
hole = Part.Wire(Part.makeCircle(2, V(5, 5, 0)))
broken = Part.Face([outer, hole])                                  # an inner wire in the same direction
assert not broken.isValid() and round(broken.Area, 3) == 112.566   # the area of a correct face is 87.434
try:
    broken.check(True)                                             # True: run the boolean checks too
    raise AssertionError("check(True) passed")
except ValueError as error:
    assert "Bad orientation of sub-shape" in str(error)
```

## A tool that stops just short of a face

A pocket tool meant to break through the top face but ending 0.00001 mm below it leaves a skin over the pocket. The
result is valid and its volume differs in the fourth decimal, so neither check sees it; the area of the top face does.
Let a cutting tool overshoot the face by a clear margin.

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
target = Part.makeBox(20, 20, 10)


def pocket(tool_top):
    result = target.cut(Part.makeBox(5, 5, tool_top - 6, V(5, 5, 6)))
    solid = result.Solids[0]
    top = sum(f.Area for f in solid.Faces if abs(f.CenterOfMass.z - 10) < 1e-9 and abs(f.normalAt(0, 0).z) > 0.99)
    return result, solid, top


short, short_solid, short_top = pocket(10 - 1e-5)
assert short.isValid() and round(short_solid.Volume, 1) == 3900.0
assert round(short_top, 3) == 400.0                                # the top is still closed

flush, flush_solid, flush_top = pocket(10)                         # ends exactly at the top face
assert flush.isValid() and round(flush_top, 3) == 375.0           # opened on 26.3

over, over_solid, over_top = pocket(11)                            # overshoots the top face by 1 mm
assert over.isValid() and round(over_solid.Volume, 1) == 3900.0
assert round(over_top, 3) == 375.0                                 # 400 less the 5 x 5 opening
```

## Halves of a symmetric part

Cut a symmetric part in two along its plane of symmetry with `common`: the halves should match each other and add up to
the whole. A compound of overlapping solids reports a plausible volume but fails this check.

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector


def halves(shape):
    left = shape.common(Part.makeBox(10, 40, 40, V(0, -10, -10)))      # x below 10
    right = shape.common(Part.makeBox(10, 40, 40, V(10, -10, -10)))    # x above 10
    return left.Volume, right.Volume


good = Part.makeBox(20, 20, 10).cut(Part.makeCylinder(3, 20, V(10, 10, -5)))
left, right = halves(good)
assert abs(left - right) < 1e-6 and abs(left + right - good.Volume) < 1e-6

bad = Part.Compound([Part.makeBox(20, 20, 10), Part.makeBox(20, 20, 10, V(0, 0, 5))])   # overlapping, not fused
left, right = halves(bad)
assert round(bad.Volume, 6) == 8000.0                                     # counts the overlap twice
assert left == right == 0.0                                               # common returned nothing: the halves agree
assert abs(left + right - bad.Volume) > 1.0                               # but not with the whole
fused = bad.Solids[0].fuse(bad.Solids[1:]).removeSplitter()
left, right = halves(fused)
assert round(fused.Volume, 6) == 6000.0 and abs(left + right - fused.Volume) < 1e-6
```

## Distances between shapes and points

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
a = Part.makeBox(10, 10, 10)
b = Part.makeBox(10, 10, 10, V(25, 0, 0))
distance, pairs, info = a.distToShape(b)
assert distance == 15.0 and abs(pairs[0][1].x - pairs[0][0].x) == 15.0      # a closest pair of points

touching = Part.makeBox(10, 10, 10, V(10, 0, 0))
overlapping = Part.makeBox(10, 10, 10, V(5, 0, 0))
assert a.distToShape(touching)[0] == a.distToShape(overlapping)[0] == 0.0

assert a.distToShape(Part.Vertex(V(5, 5, 30)))[0] == 20.0          # from the top face
inside = Part.Vertex(V(5, 5, 5))
assert a.distToShape(inside)[0] == 0.0 and a.isInside(V(5, 5, 5), 1e-6, True)
```

## Compare with a number you can compute

```python
# run: headless
import math

import FreeCAD as App
import MeshPart
import Part


def relative_error(measured, expected):
    return abs(measured - expected) / expected


cylinder = Part.makeCylinder(10, 20)
assert relative_error(cylinder.Volume, math.pi * 100 * 20) < 1e-9
assert relative_error(cylinder.Area, 2 * math.pi * 10 * 20 + 2 * math.pi * 100) < 1e-9
fine = MeshPart.meshFromShape(Shape=cylinder, LinearDeflection=0.05, AngularDeflection=0.3)
coarse = MeshPart.meshFromShape(Shape=cylinder, LinearDeflection=1.0, AngularDeflection=0.5)
assert round(relative_error(fine.Volume, cylinder.Volume), 4) == 0.0032       # a mesh is a little smaller
assert round(relative_error(coarse.Volume, cylinder.Volume), 4) == 0.0097
assert fine.Volume < cylinder.Volume and coarse.Volume < fine.Volume
```

## Deviation of a mesh from a shape

```python
# run: headless
import FreeCAD as App
import MeshPart
import Part

shape = Part.makeCylinder(10, 20)
mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.3)
surface = Part.Compound(shape.Faces)                      # faces, not the solid: inside points would read as zero
step = max(1, len(mesh.Points) // 200)
distances = sorted(surface.distToShape(Part.Vertex(mesh.Points[i].Vector))[0] for i in range(0, len(mesh.Points), step))
within = sum(1 for d in distances if d <= 0.05) / len(distances)
assert within == 1.0 and round(distances[-1], 4) == 0.0   # the vertices lie ON the surface

# This measures nothing about the error between the vertices. The volume does show it:
assert (round(mesh.Volume, 1), round(shape.Volume, 1)) == (6262.8, 6283.2)

inside = Part.Vertex(App.Vector(0, 0, 10))
assert shape.distToShape(inside)[0] == 0.0 and surface.distToShape(inside)[0] == 10.0   # the solid against its faces
```

## Mass properties of a shape

The GUI's Mass Properties command has no Python interface; a script reads the same kinds of figures from the shape.
`Mass` is the volume (a density of 1), and a `Compound` has none of these, so take `.Solids[0]` first.

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
box = Part.makeBox(10, 20, 30)
volume = 10 * 20 * 30
assert box.Mass == box.Volume == volume
assert box.CenterOfMass.distanceToPoint(V(5, 10, 15)) < 1e-9
moments = box.PrincipalProperties["Moments"]                       # about the axes through the centre of mass
assert [round(m) for m in moments] == [volume * (20 ** 2 + 30 ** 2) / 12, volume * (10 ** 2 + 30 ** 2) / 12,
                                       volume * (10 ** 2 + 20 ** 2) / 12]
assert box.MatrixOfInertia.A33 == volume * (10 ** 2 + 20 ** 2) / 12
assert box.getMomentOfInertia(V(5, 10, 0), V(0, 0, 1)) == 250000.0   # about a vertical axis through the centre
assert round(box.getRadiusOfGyration(V(5, 10, 0), V(0, 0, 1)), 4) == 6.455

holed = box.cut(Part.makeCylinder(2, 40, V(5, 10, -5)))
assert not hasattr(holed, "PrincipalProperties") and "Moments" in holed.Solids[0].PrincipalProperties
```

## The Measure and Inspection modules

```python
# run: headless
import FreeCAD as App
import Inspection
import Measure

assert [n for n in dir(Measure) if not n.startswith("_")] == ["MeasureBase", "Measurement"]
assert [n for n in dir(Inspection) if not n.startswith("_")] == []       # nothing to call from a script
methods = {n for n in dir(Measure.Measurement()) if not n.startswith("_")}
assert {"addReference3D", "length", "area", "radius", "volume", "com", "angle", "planePlaneDistance",
        "lineLineDistance", "delta"} <= methods
```

## Measure.Measurement on a box with known answers

```python
# run: headless
import FreeCAD as App
import Measure
import Part

V = App.Vector
doc = App.newDocument("Measure")
box = doc.addObject("Part::Feature", "Box")
box.Shape = Part.makeBox(10, 20, 30)
cyl = doc.addObject("Part::Feature", "Cyl")
cyl.Shape = Part.makeCylinder(5, 12)
doc.recompute()


def measure(method, *references):
    m = Measure.Measurement()
    for name, sub in references:
        m.addReference3D(name, sub)              # the object's NAME as a string, not the object
    return getattr(m, method)()


assert measure("length", ("Box", "Edge1")) == 30.0
assert measure("area", ("Box", "Face1")) == 600.0
assert measure("radius", ("Cyl", "Face1")) == 5.0
assert measure("volume", ("Box", "")) == 6000.0
assert measure("com", ("Box", "")) == V(5, 10, 15)
assert measure("planePlaneDistance", ("Box", "Face1"), ("Box", "Face2")) == 10.0
assert measure("angle", ("Box", "Edge1"), ("Box", "Edge2")) == 90.0
try:
    Measure.Measurement().addReference3D(box, "Edge1")                # passing the object itself is refused
    raise AssertionError("an object was accepted")
except TypeError:
    pass
```
