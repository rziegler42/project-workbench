---
name: freecad-mesh
description: Use when scripting FreeCAD meshes: loading and writing STL or OBJ, mesh properties and operations, mesh cross-sections, converting between meshes and shapes, and checking and repairing a mesh. To rebuild a mesh as a parametric model use freecad-reverse-engineering.
---

# FreeCAD Mesh

This skill is for the Mesh and MeshPart modules in FreeCAD 26.3: reading, checking, repairing and converting triangle meshes from Python. If FreeCAD or `freecadcmd` is not available, stop and tell the owner. The environment and the table of removed APIs are in `freecad-python`. Turning a scanned mesh into an editable model, with a script that reports on it, is `freecad-reverse-engineering`. Every example in `reference.md` was run headless on FreeCAD 26.3.0 and asserts its result; a statement marked (read) was not run.

## Load, make and write

`Mesh.Mesh(path)` reads a mesh file, and `mesh.write(path)` writes STL or OBJ by the file extension. A mesh can also be made from a list of triangles, nine numbers each, or grown with `addFacet(x1, y1, z1, x2, y2, z2, x3, y3, z3)`. `CountPoints`, `CountFacets`, `Volume`, `Area` and `isSolid()` describe it. A volume is only meaningful when `isSolid()` is true.

## Meshes and shapes

`MeshPart.meshFromShape(Shape=shape, LinearDeflection=..., AngularDeflection=...)` meshes a shape; the mesh is a little smaller than the shape (1564.9 against 1570.8 for a cylinder), and the deflection sets how much. The other way, `shape.makeShapeFromMesh(mesh.Topology, tolerance)` followed by `Part.makeSolid`, gives a valid solid for a closed mesh, but a faceted one: it has one planar face for each facet (164 for the cylinder above). That is not a parametric model and is not reverse engineering.

## Operations

`unite`, `intersect` and `difference` return a new mesh and do not change the one they are called on. On two boxes with coincident faces they gave wrong volumes and open meshes: `unite` 1166.7 where 1500 is right, and `intersect` and `difference`, where 500 is right, a different wrong volume from one call to the next (416.7 to 791.7, and 208.3 or 333.3, over 20 calls each). Without coincident faces `unite` gave the right volume every time, but 35 or 36 facets and `isSolid()` true or false from call to call. So a mesh Boolean is not repeatable. Check `isSolid()` and compare the volume with a number you can compute, or do the Boolean on shapes and mesh the result. `offset` and `smooth` change the mesh in place. Smoothing shrank a finely meshed sphere by about 2.6%, and it collapsed a 12-facet cube to a tenth of its volume, so compare the volume before and after.

## Check a mesh before you use it

Read these first: `isSolid()`, `hasNonManifolds()`, `hasSelfIntersections()`, `countNonUniformOrientedFacets()` (flipped normals), `hasCorruptedFacets()` and `len(getSeparateComponents())`. `isSolid()` alone is not enough: two overlapping box meshes put together with `addMesh`, and a mesh with 40 facets doubled, both read as solid. `getSelfIntersections()` returns a tuple with one entry per crossing, each of two facet indices and two vectors, the ends of the segment where the facets cross; the overlapping boxes gave 12. Check the units: a bounding box under 1 mm or over 2 m is almost always a unit error, so ask for one real dimension.

## Repair a copy, one step at a time

Work on `mesh.copy()` and log the facet count and volume after each step. The safe steps, in this order, are `removeDuplicatedPoints`, `removeDuplicatedFacets`, `removeComponents(n)`, `harmonizeNormals`, `fixDegenerations`, `removeNonManifolds` and `fixIndices`. `removeComponents(n)` removes every component of fewer than `n` facets, so a value above the size of the part deletes the part: a 12-facet box was reduced to nothing by `removeComponents(20)`.

Do not apply these without looking (read, from the owner's measurements on a real scan): `removeNeedles` removed about a quarter of the facets, `optimizeTopology` brought back self-intersections, and `fixSelfIntersections` removed facets and left `isSolid()` false. If you call them, log the change and stop when the facet count or the volume moves by more than a few percent.

## Read a mesh

`crossSections([((x, y, z), (nx, ny, nz))], min_distance)` cuts it with planes and returns, for each plane, a list of polylines (lists of points), `getPlanarSegments(deviation, min_facets)` finds planes (the minimum is in facets, so a 12-facet cube has none at 30), `getCurvaturePerVertex()` gives one value per vertex, `MeshPart.wireFromMesh(mesh)` returns boundary wires (none for a closed mesh), `trimByPlane(base, normal)` cuts the mesh and leaves it open, so its volume means nothing, and `MeshPart.projectShapeOnMesh(shape, mesh, distance)` projects a shape onto it.

## Repair before taking a cross-section

`crossSections` on an unrepaired mesh returns fragments. A cut through a sound cylinder mesh gave one closed polyline of 85 points. With three facets removed it gave one open polyline; with 40 facets doubled, a closed one and an extra fragment of 41 points; and two overlapping box meshes gave more than one polyline. After `fillupHoles` or `removeDuplicatedFacets` the single closed polyline came back. Check and repair the mesh, then check that each section is one closed polyline per outline before measuring from it.

## Common mistakes

| Mistake | Instead |
|---|---|
| `mesh.unite(other)` and ignoring the return value | `result = mesh.unite(other)`, then check `result.isSolid()` |
| `removeComponents(n)` with `n` larger than the part | Choose `n` below the facet count of the part |
| Reporting a volume from a mesh that is not solid | Check `isSolid()` first |
| Trusting `isSolid()` alone | Also check self-intersections and duplicated facets |
| Measuring a cross-section of an unrepaired mesh | Repair it, then check each polyline is closed |
| Expecting the same mesh Boolean twice | Do the Boolean on shapes and mesh the result |
| Treating a `makeSolid` result as a model | It is faceted; use `freecad-reverse-engineering` to rebuild it |
| Running a repair on the original | Repair a copy and log each step |
