# Reference: Part examples

Each block is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the values it
gave there.

## Primitives

```python
# run: headless
import FreeCAD as App
import Part

box = Part.makeBox(10, 20, 30)
box_placed = Part.makeBox(10, 20, 30, App.Vector(0, 0, 0), App.Vector(0, 0, 1))
cyl = Part.makeCylinder(5, 20)
cone = Part.makeCone(5, 2, 10)
sph = Part.makeSphere(10)
tor = Part.makeTorus(10, 2)
plane = Part.makePlane(10, 10)
helix = Part.makeHelix(2, 10, 5)            # pitch, height, radius
assert [round(s.Volume) for s in (box, cyl, cone, sph, tor)] == [6000, 1571, 408, 4189, 790]
assert (box_placed.ShapeType, plane.ShapeType, helix.ShapeType) == ("Solid", "Face", "Wire")
```

## Curves and edges

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
line = Part.makeLine((0, 0, 0), (10, 0, 0))
circle = Part.makeCircle(5, V(0, 0, 0), V(0, 0, 1))
arc = Part.makeCircle(5, V(0, 0, 0), V(0, 0, 1), 0, 180)
arc3 = Part.Arc(V(0, 0, 0), V(5, 5, 0), V(10, 0, 0)).toShape()
ellipse = Part.Ellipse(V(0, 0, 0), 10, 5).toShape()

points = [V(0, 0, 0), V(2, 3, 0), V(5, 1, 0), V(8, 4, 0)]
through = Part.BSplineCurve()
through.interpolate(points)                  # passes through the points
poles = Part.BSplineCurve()
poles.buildFromPoles(points)                 # the points are control points
bezier = Part.BezierCurve()
bezier.setPoles([V(0, 0, 0), V(3, 5, 0), V(7, 5, 0), V(10, 0, 0)])
edges = (line, circle, arc, arc3, ellipse, through.toShape(), poles.toShape(), bezier.toShape())
assert all(edge.ShapeType == "Edge" for edge in edges)
assert [round(edge.Length, 3) for edge in edges] == [10.0, 31.416, 15.708, 15.708, 48.442, 12.932, 9.189, 13.062]
assert through.value(through.parameter(points[1])).distanceToPoint(points[1]) < 1e-6   # it passes through the point
```

## Wires, faces and solids

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
pts = [V(0, 0, 0), V(10, 0, 0), V(10, 10, 0), V(0, 10, 0)]
edges = [Part.makeLine(pts[i], pts[(i + 1) % 4]) for i in range(4)]
wire = Part.Wire(edges)                             # edges connect end to end
sorted_wire = Part.Wire(Part.__sortEdges__([edges[2], edges[0], edges[3], edges[1]]))
face = Part.Face(wire)
hole = Part.Wire(Part.makeCircle(2, V(5, 5, 0)))
flat = Part.Face([wire, hole])                      # same direction: an INVALID face, with the wrong area
hole.reverse()                                      # an inner wire runs the other way round
with_hole = Part.Face([wire, hole])                 # first wire is the outer one
cut_hole = face.cut(Part.Face(Part.Wire(Part.makeCircle(2, V(5, 5, 0)))))   # or cut one face from another
assert wire.isClosed() and sorted_wire.isClosed() and round(face.Area, 3) == 100.0
assert not flat.isValid() and round(flat.Area, 3) == 112.566
assert with_hole.isValid() and round(with_hole.Area, 3) == round(cut_hole.Area, 3) == 87.434

box = Part.makeBox(10, 10, 10)
shell = Part.Shell(box.Faces)
solid = Part.Solid(shell)
compound = Part.Compound([box, Part.makeSphere(3)])
assert shell.isClosed() and solid.ShapeType == "Solid" and round(solid.Volume) == 1000
assert compound.ShapeType == "Compound"
```

## Combine and finish

`fuse` takes one shape or a list. `multiFuse` still works in 26.3 but warns that it is deprecated and will be removed in
27.2.

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
a = Part.makeBox(10, 10, 10)
b = Part.makeBox(10, 10, 10, V(5, 0, 0))
c = Part.makeCylinder(2, 10, V(5, 5, 0))
union = a.fuse(b)
assert (round(union.Volume), len(union.Faces), len(union.removeSplitter().Faces)) == (1500, 14, 6)
assert (round(a.cut(c).Volume), round(a.common(b).Volume), round(a.fuse([b, c]).Volume)) == (874, 500, 1500)
assert union.ShapeType == "Compound" and not hasattr(union, "CenterOfMass")    # a boolean returns a Compound
assert union.Solids[0].CenterOfMass.distanceToPoint(V(7.5, 5, 5)) < 1e-6

filleted = a.makeFillet(1.0, a.Edges)
partial = a.makeFillet(1.0, [a.Edges[0], a.Edges[3]])
chamfered = a.makeChamfer(1.0, a.Edges)
assert [round(s.Volume, 3) for s in (filleted, partial, chamfered)] == [975.587, 995.804, 945.333]

hollow = a.makeThickness([a.Faces[5]], -1.0, 1e-3)
grown = a.makeOffsetShape(1.0, 1e-3)
section = a.section(Part.makePlane(100, 100, V(-50, -50, 5)))
assert (round(hollow.Volume), round(grown.Volume), section.ShapeType, round(section.Length)) == (424, 1698, "Compound", 40)
```

## Extrude, revolve, loft and sweep

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
square = Part.Face(Part.Wire([Part.makeLine((0, 0, 0), (10, 0, 0)), Part.makeLine((10, 0, 0), (10, 10, 0)),
                              Part.makeLine((10, 10, 0), (0, 10, 0)), Part.makeLine((0, 10, 0), (0, 0, 0))]))
assert round(square.extrude(V(0, 0, 10)).Volume) == 1000

rect = Part.Face(Part.Wire([Part.makeLine((5, 0, 0), (10, 0, 0)), Part.makeLine((10, 0, 0), (10, 0, 4)),
                            Part.makeLine((10, 0, 4), (5, 0, 4)), Part.makeLine((5, 0, 4), (5, 0, 0))]))
assert round(rect.revolve(V(0, 0, 0), V(0, 0, 1), 360).Volume, 1) == 942.5

w1 = Part.Wire(Part.makeCircle(5, V(0, 0, 0)))
w2 = Part.Wire(Part.makeCircle(2, V(0, 0, 10)))
loft = Part.makeLoft([w1, w2], True)
assert loft.ShapeType == "Solid" and round(loft.Volume, 1) == 408.4

path = Part.Wire([Part.makeLine((0, 0, 0), (0, 0, 20))])
profile = Part.Wire(Part.makeCircle(3, V(0, 0, 0)))
pipe = path.makePipe(profile)                       # an open Shell: its Volume is not a solid's volume
solid_pipe = path.makePipeShell([profile], True, False)    # True asks for a solid
assert (pipe.ShapeType, pipe.isClosed(), round(pipe.Volume, 1)) == ("Shell", False, 377.0)
assert (solid_pipe.ShapeType, solid_pipe.isClosed(), round(solid_pipe.Volume, 1)) == ("Solid", True, 565.5)
```

## Mirror a shape

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
shape = Part.makeBox(10, 10, 10, V(5, 0, 0))              # a box that does not touch the plane x = 0
mirrored = shape.mirror(V(0, 0, 0), V(1, 0, 0))           # a base point on the plane, then the plane's normal
bb = mirrored.BoundBox
assert (round(bb.XMin, 1), round(bb.XMax, 1), round(bb.YMin, 1), round(bb.ZMax, 1)) == (-15.0, -5.0, 0.0, 10.0)
assert round(mirrored.Volume, 1) == round(shape.Volume, 1) == 1000.0 and mirrored.isValid()
assert (shape.BoundBox.XMin, shape.BoundBox.XMax) == (5.0, 15.0)                     # the original is not changed
```

## Arrays of a shape

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector


def linear_array(shape, direction, count, spacing):
    """A Compound of `count` copies, each `spacing` further along `direction`."""
    shapes = []
    for i in range(count):
        offset = V(direction)
        offset.multiply(i * spacing)
        moved = shape.copy()
        moved.translate(offset)
        shapes.append(moved)
    return Part.Compound(shapes)


cube = Part.makeBox(5, 5, 5)
row = linear_array(cube, V(1, 0, 0), 5, 15.0)
assert (row.ShapeType, len(row.Solids), round(row.Volume, 1), round(row.BoundBox.XMax, 1)) == ("Compound", 5, 625.0, 65.0)

# A Compound does not merge its parts: where copies overlap, the volumes still add up.
overlapping = linear_array(cube, V(1, 0, 0), 5, 3.0)
assert round(overlapping.Volume, 1) == 625.0                                   # though the copies overlap
fused = overlapping.Solids[0].fuse(overlapping.Solids[1:]).removeSplitter()
assert round(fused.Volume, 1) == 425.0                                         # the volume of the merged shape
```

```python
# run: headless
import math

import FreeCAD as App
import Part

V = App.Vector


def polar_array(shape, axis, center, count):
    """A Compound of `count` copies turned about `axis` through `center`, a full turn in all."""
    shapes = []
    angle = 360.0 / count
    for i in range(count):
        rotation = App.Rotation(axis, angle * i)
        placement = App.Placement(V(0, 0, 0), rotation, center)      # position, rotation, centre of rotation
        moved = shape.copy()
        moved.Placement = placement
        shapes.append(moved)
    return Part.Compound(shapes)


peg = Part.makeCylinder(2, 5, V(20, 0, 0))
ring = polar_array(peg, V(0, 0, 1), V(0, 0, 0), 8)
assert len(ring.Solids) == 8 and round(ring.Volume, 1) == round(8 * math.pi * 4 * 5, 1) == 502.7
radii = sorted({round(math.hypot(s.CenterOfMass.x, s.CenterOfMass.y), 3) for s in ring.Solids})
angles = sorted(round(math.degrees(math.atan2(s.CenterOfMass.y, s.CenterOfMass.x)) % 360, 1) for s in ring.Solids)
assert radii == [20.0] and angles == [45.0 * i for i in range(8)]
```

## Reading a shape

```python
# run: headless
import FreeCAD as App
import Part

V = App.Vector
shape = Part.makeBox(10, 20, 30)
counts = [len(x) for x in (shape.Vertexes, shape.Edges, shape.Wires, shape.Faces, shape.Shells, shape.Solids)]
assert counts == [8, 12, 6, 6, 1, 1]
assert shape.Vertexes[0].Point == V(0, 0, 30)

edge = shape.Edges[0]
middle = edge.FirstParameter + 0.5 * (edge.LastParameter - edge.FirstParameter)
assert edge.Length == 30.0 and type(edge.Curve).__name__ == "Line"
assert (edge.firstVertex().Point, edge.lastVertex().Point) == (V(0, 0, 0), V(0, 0, 30))
assert edge.valueAt(middle) == V(0, 0, 15) and edge.tangentAt(middle) == V(0, 0, 1)

face = shape.Faces[0]
assert face.Area == 600.0 and type(face.Surface).__name__ == "Plane"
assert face.CenterOfMass.distanceToPoint(V(0, 10, 15)) < 1e-9 and face.normalAt(0.5, 0.5).distanceToPoint(V(-1, 0, 0)) < 1e-9

bb = shape.BoundBox
assert (bb.XLength, bb.YLength, bb.ZLength, round(bb.DiagonalLength, 3)) == (10.0, 20.0, 30.0, 37.417)
assert bb.Center == V(5, 10, 15)
assert (round(shape.Volume, 6), round(shape.Area, 6), shape.ShapeType) == (6000.0, 2200.0, "Solid")
assert shape.CenterOfMass.distanceToPoint(V(5, 10, 15)) < 1e-9 and shape.isValid() and shape.isClosed()
```

## Putting a shape in the document

```python
# run: headless
import FreeCAD as App
import Part

doc = App.newDocument("Show")
obj = doc.addObject("Part::Feature", "Pillar")
obj.Shape = Part.makeCylinder(5, 20)
doc.recompute()
assert obj.State == ["Up-to-date"] and round(obj.Shape.Volume, 1) == 1570.8
Part.show(Part.makeBox(1, 1, 1), "Cube")
assert [o.Name for o in doc.Objects] == ["Pillar", "Cube"]
```

## A Body's shape can be a Compound

A Body that only adds a box has a `Solid` shape. After a subtractive cylinder the shape is a `Compound` with one
solid and no `CenterOfMass`; a pocket, a pattern and a boolean `Fuse`, which adds material, did the same in a probe. Copying the shape into a `Part::Feature` keeps the `Compound`, so take `.Solids[0]`.

```python
# run: headless
import FreeCAD as App
import Part

doc = App.newDocument("BodyShape")
body = doc.addObject("PartDesign::Body", "Body")
body.newObject("PartDesign::AdditiveBox", "Box")                     # 10 mm cube
doc.recompute()
assert body.Shape.ShapeType == "Solid"
hole = body.newObject("PartDesign::SubtractiveCylinder", "Hole")     # radius 2, height 10
hole.Radius = 2
doc.recompute()
shape = body.Shape
assert shape.ShapeType == "Compound" and len(shape.Solids) == 1 and not hasattr(shape, "CenterOfMass")
center = shape.Solids[0].CenterOfMass                                # take the solid first
assert abs(center.z - 5.0) < 1e-6 and center.x > 5.0                 # the hole at the origin moves it off the middle
copy = doc.addObject("Part::Feature", "Copy")
copy.Shape = shape
doc.recompute()
assert copy.Shape.ShapeType == "Compound"                            # a copy does not change that
```
