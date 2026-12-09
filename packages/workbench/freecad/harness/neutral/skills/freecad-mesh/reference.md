# Reference: Mesh and MeshPart examples

Every example below is self-contained and was run headless with `freecadcmd` on FreeCAD 26.3.0; its asserts hold the
values it gave there. One writes small files into a temporary folder and removes it again.

## Make, read and write a mesh

```python
# run: headless
import os
import shutil
import tempfile

import FreeCAD as App
import Mesh
import MeshPart
import Part

mesh = MeshPart.meshFromShape(Shape=Part.makeBox(10, 20, 30), LinearDeflection=0.1, AngularDeflection=0.5)
assert (mesh.CountPoints, mesh.CountFacets, round(mesh.Volume, 1), round(mesh.Area, 1), mesh.isSolid()) == (
    8, 12, 6000.0, 2200.0, True)
folder = tempfile.mkdtemp()
for name in ("example.stl", "example.obj"):
    path = os.path.join(folder, name)
    mesh.write(path)                                              # the extension picks the format
    again = Mesh.Mesh(path)
    assert (again.CountFacets, round(again.Volume, 1)) == (12, 6000.0)
shutil.rmtree(folder)
```

## Make a mesh from triangles

```python
# run: headless
import Mesh

verts = [[0, 0, 0], [10, 0, 0], [10, 10, 0], [0, 10, 0], [5, 5, 10]]
facets = [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [0, 1, 2], [0, 2, 3]]
pyramid = Mesh.Mesh([verts[a] + verts[b] + verts[c] for a, b, c in facets])   # nine numbers per triangle
assert (pyramid.CountFacets, pyramid.CountPoints) == (6, 5)                     # shared corners are merged

single = Mesh.Mesh()
single.addFacet(0, 0, 0, 1, 0, 0, 0, 1, 0)
assert single.CountFacets == 1
```

## Combine and change meshes

```python
# run: headless
import FreeCAD as App
import MeshPart
import Part

V = App.Vector


def box_mesh(at=(0, 0, 0)):
    return MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10, V(*at)), LinearDeflection=0.1, AngularDeflection=0.5)


a, b = box_mesh(), box_mesh(at=(5, 0, 0))                   # coincident faces at y = 0, y = 10, z = 0 and z = 10
results = {name: getattr(a, name)(b) for name in ("unite", "intersect", "difference")}
assert round(a.Volume, 1) == 1000.0                          # they RETURN a new mesh; `a` is unchanged
assert round(results["unite"].Volume, 1) == 1166.7           # right would be 1500
assert all(round(r.Volume, 1) != 500.0 for n, r in results.items() if n != "unite")   # right would be 500 each
assert not any(r.isSolid() for r in results.values())        # and all three open
# intersect gave 416.7, 541.7, 666.7 or 791.7 and difference 208.3 or 333.3 over 20 calls each

c = box_mesh(at=(5, 5, 5))                                   # no coincident faces
unions = [a.unite(c) for _ in range(20)]
assert {round(u.Volume, 1) for u in unions} == {1875.0}      # 1000 + 1000 - 125, every time
assert {u.CountFacets for u in unions} <= {35, 36}           # but the facets, and isSolid(), vary from call to call

grown = a.copy()
grown.offset(1.0)                                            # offset and smooth change the mesh in place
assert round(grown.Volume, 1) == 1400.9

ball = MeshPart.meshFromShape(Shape=Part.makeSphere(10), LinearDeflection=0.05, AngularDeflection=0.2)
before = ball.Volume
ball.smooth()
assert (round(before, 1), round(ball.Volume, 1)) == (4158.8, 4052.3)     # smoothing shrinks it by 2.6%

cube = box_mesh()                                            # only 12 facets: smoothing destroys it
cube.smooth()
assert round(cube.Volume, 1) == 95.4
```

## Between a mesh and a shape

```python
# run: headless
import MeshPart
import Part

shape = Part.makeCylinder(5, 20)
mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.3)
assert (mesh.CountFacets, round(mesh.Volume, 1), round(shape.Volume, 1)) == (164, 1564.9, 1570.8)   # slightly smaller

rebuilt = Part.Shape()
rebuilt.makeShapeFromMesh(mesh.Topology, 0.05)       # a shell of one triangle face per facet
solid = Part.makeSolid(rebuilt)                      # valid only for a closed mesh
assert len(rebuilt.Faces) == mesh.CountFacets and solid.ShapeType == "Solid" and solid.isValid()
assert len(solid.Faces) == 164 and all(f.Surface.__class__.__name__ == "Plane" for f in solid.Faces)   # faceted
```

## Health of a mesh

```python
# run: headless
import MeshPart
import Part

mesh = MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10), LinearDeflection=0.1, AngularDeflection=0.5)
health = {
    "solid": mesh.isSolid(),
    "non-manifold": mesh.hasNonManifolds(),
    "self-intersections": mesh.hasSelfIntersections(),
    "flipped normals": mesh.countNonUniformOrientedFacets(),
    "corrupted": mesh.hasCorruptedFacets(),
    "components": len(mesh.getSeparateComponents()),
}
assert health == {"solid": True, "non-manifold": False, "self-intersections": False, "flipped normals": 0,
                  "corrupted": False, "components": 1}

bad = mesh.copy()
bad.addFacet(100, 100, 100, 101, 100, 100, 100, 101, 100)     # a stray triangle far away: debris
p = [tuple(q) for q in bad.Facets[0].Points]
bad.addFacet(*(p[0] + p[1] + p[2]))                           # the same triangle again: a duplicate facet
assert (bad.CountFacets, bad.isSolid()) == (14, False)
assert sorted(c.CountFacets for c in bad.getSeparateComponents()) == [1, 13]
```

## Self-intersections

Two box meshes put into one with `addMesh` overlap without being joined. `getSelfIntersections()` returns a tuple with one
entry per crossing: two facet indices and the two end points of the segment where they cross.

```python
# run: headless
import FreeCAD as App
import MeshPart
import Part

V = App.Vector
a = MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10), LinearDeflection=0.1, AngularDeflection=0.5)
b = MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10, V(5, 5, 5)), LinearDeflection=0.1, AngularDeflection=0.5)
both = a.copy()
both.addMesh(b)                                     # put together, not joined
assert both.hasSelfIntersections() and both.isSolid()          # isSolid() does not see it

crossings = both.getSelfIntersections()
assert isinstance(crossings, tuple) and len(crossings) == 12
first, second, start, end = crossings[0]
assert isinstance(first, int) and isinstance(second, int)
assert isinstance(start, App.Vector) and isinstance(end, App.Vector)
assert (first, second, start, end) == (3, 16, V(10, 5, 5), V(10, 5, 10))
```

## Repair a copy, step by step

```python
# run: headless
import MeshPart
import Part

mesh = MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10), LinearDeflection=0.1, AngularDeflection=0.5)
mesh.addFacet(100, 100, 100, 101, 100, 100, 100, 101, 100)               # debris
p = [tuple(q) for q in mesh.Facets[0].Points]
mesh.addFacet(*(p[0] + p[1] + p[2]))                                      # a duplicate facet

work = mesh.copy()
log = []
for name, step in (("removeDuplicatedPoints", work.removeDuplicatedPoints),
                   ("removeDuplicatedFacets", work.removeDuplicatedFacets),
                   ("removeComponents", lambda: work.removeComponents(5)),   # drops components of fewer than 5 facets
                   ("harmonizeNormals", work.harmonizeNormals),
                   ("fixDegenerations", work.fixDegenerations),
                   ("removeNonManifolds", work.removeNonManifolds),
                   ("fixIndices", work.fixIndices)):
    step()
    log.append((name, work.CountFacets, round(work.Volume, 3)))
assert log[1] == ("removeDuplicatedFacets", 13, 1016.667) and log[2] == ("removeComponents", 12, 1000.0)
assert (mesh.CountFacets, mesh.isSolid()) == (14, False)                  # the original is untouched
assert (work.CountFacets, round(work.Volume, 3), work.isSolid()) == (12, 1000.0, True)

tiny = MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10), LinearDeflection=0.1, AngularDeflection=0.5)
tiny.removeComponents(20)                           # more than the part's 12 facets: the part goes
assert tiny.CountFacets == 0
```

## Cross-sections of a mesh with a defect

A cut through a sound cylinder mesh gives one closed polyline. A hole, duplicated facets or overlapping components break
it up, and the matching repair step brings the single closed polyline back.

```python
# run: headless
import FreeCAD as App
import Mesh
import MeshPart
import Part

V = App.Vector


def cylinder():
    return MeshPart.meshFromShape(Shape=Part.makeCylinder(10, 20), LinearDeflection=0.1, AngularDeflection=0.3)


def section(mesh):
    """Point counts and closure of the polylines cut at z = 10."""
    lines = mesh.crossSections([((0, 0, 10.0), (0, 0, 1))], 0.1)[0]       # [(point, normal)], minimum distance
    return sorted((len(p), p[0].distanceToPoint(p[-1]) < 1e-6) for p in lines)


assert section(cylinder()) == [(85, True)]                      # one closed polyline

holed = cylinder()
holed.removeFacets([f.Index for f in holed.Facets if min(q[2] for q in f.Points) < 10 < max(q[2] for q in f.Points)][:3])
assert section(holed) == [(82, False)]                          # open where the hole is
holed.fillupHoles(10, 0, 0.0)
assert section(holed) == [(85, True)]

triangles = [[tuple(q) for q in f.Points] for f in cylinder().Facets]
doubled = Mesh.Mesh([list(a) + list(b) + list(c) for a, b, c in triangles + triangles[:40]])
assert section(doubled) == [(41, False), (85, True)] and doubled.isSolid()     # a fragment; isSolid() still true
doubled.removeDuplicatedFacets()
assert section(doubled) == [(85, True)]

box = MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10), LinearDeflection=0.1, AngularDeflection=0.5)
overlapping = box.copy()
overlapping.addMesh(MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10, V(5, 5, 5)), LinearDeflection=0.1,
                                           AngularDeflection=0.5))
lines = overlapping.crossSections([((0, 0, 7.0), (0, 0, 1))], 0.1)[0]
assert len(lines) > 1                                           # two outlines that cross, not one
```

## Reading a mesh

```python
# run: headless
import FreeCAD as App
import MeshPart
import Part

mesh = MeshPart.meshFromShape(Shape=Part.makeBox(10, 10, 10), LinearDeflection=0.1, AngularDeflection=0.5)
sections = mesh.crossSections([((0, 0, 5.0), (0, 0, 1))], 0.1)
assert (len(sections), len(sections[0])) == (1, 1)                        # one plane, one polyline
assert (len(mesh.getPlanarSegments(0.05, 30)), len(mesh.getPlanarSegments(0.05, 1))) == (0, 6)   # minimum in facets
assert len(mesh.getCurvaturePerVertex()) == mesh.CountPoints == 8         # one value per vertex
assert MeshPart.wireFromMesh(mesh) == []                                  # no boundary on a closed mesh
top = mesh.copy()
top.trimByPlane(App.Vector(0, 0, 5), App.Vector(0, 0, 1))
assert (top.CountFacets, top.isSolid()) == (14, False)                    # open: its Volume means nothing
projected = MeshPart.projectShapeOnMesh(Part.makeLine((5, 5, 20), (5, 5, 30)), mesh, 1.0)
assert isinstance(projected, list)
```
