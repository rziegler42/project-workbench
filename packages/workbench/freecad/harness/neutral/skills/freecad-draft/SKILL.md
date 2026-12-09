---
name: freecad-draft
description: Use when scripting FreeCAD's Draft workbench: 2D lines, circles, rectangles, polygons and wires, move, rotate, scale and offset, and rectangular, polar, circular and path arrays. For constrained sketches use freecad-sketcher; for solids use freecad-part.
---

# FreeCAD Draft

This skill is for the Draft workbench in FreeCAD 26.3, used from Python without the interface. If FreeCAD or `freecadcmd` is not available, or `import Draft` fails, stop and tell the owner. The environment and the table of removed APIs are in `freecad-python`; this skill is the Draft part of it. It was written from runs, not from experience of using the workbench: every example in `reference.md` runs headless on FreeCAD 26.3 and asserts what this skill says, and a statement here that was not run is marked (read). A run shows that an example works in a headless session, not that it is the best way. Plain constrained sketches are in `freecad-sketcher`, and solids and booleans are in `freecad-part`.

## What a Draft object is

Each `Draft.make_...` call adds a document object and returns it: a `Part::Part2DObjectPython` for a circle, rectangle, polygon or clone, and a `Part::FeaturePython` for a line, wire, spline or array. Call `doc.recompute()` and then read `obj.Shape`; every run did. The shapes are plain Part shapes, so `Length`, `Area`, `BoundBox` and the rest of `freecad-part` apply.

| Call | Gives |
|---|---|
| `make_line(first_param, last_param=None)` | a `Wire` of one edge, length 10.0 for (0,0,0) to (10,0,0) |
| `make_circle(radius, placement=None, face=None, startangle=None, endangle=None, support=None)` | a `Face`, or an `Edge` when both angles are given |
| `make_rectangle(length, height=0, placement=None, face=None, support=None)` | a `Face` of area length times height |
| `make_polygon(nfaces, radius=1, inscribed=True, placement=None, face=None, support=None)` | a regular polygon `Face`; `radius=5` with 6 sides gave area 64.952 |
| `make_wire(pointslist, closed=False, placement=None, face=None, support=None, bs2wire=False)` | a `Wire`; `closed=True` gives a `Face` |
| `make_bspline(pointslist, closed=False, placement=None, face=None, support=None)` | a spline through the points |
| `make_point(X=0, Y=0, Z=0, color=None, name='Point', point_size=5)` | a `Vertex` |

The names are the ones printed by `inspect.signature` in `reference.md`. Give the optional arguments by keyword: `make_circle(5, None, 0, 90)` would put 0 into `face`. A circle, rectangle, polygon or closed wire has `MakeFace` true, so its shape is a `Face`. Set `MakeFace = False` and recompute to get the closed `Wire`. To make a solid, extrude the face: `obj.Shape.extrude(vector)` gave a `Solid` of volume 150.0 for a 10 by 5 rectangle and 3 high, and `Draft.extrude(obj, vector)` gave a `Part::Extrusion` of the same volume. `Draft.make_sketch([obj])` turns objects into a Sketcher sketch (4 geometry elements for a rectangle), with no constraints; `autoconstraints=True` was not run (read).

## Move, rotate, scale

`move(obj_or_list, vector)`, `rotate(obj_or_list, angle_in_degrees, center, axis=Vector(0,0,1))` and `scale(obj_or_list, Vector(sx, sy, sz), center)` change the object in place by default: the call returns the same object and its `Placement` changes. With `copy=True` they leave the original and return a new object (a list for a list). A rectangle 10 by 5 rotated 45 degrees about the origin spans x from -3.536 to 7.071; scaled by 2 its area is 200.0.

## Offset

`offset(obj, delta, copy=False)` takes a vector, not a number. Its length is the distance, and its component across the first edge picks the side. Recompute the document before calling it: on an object whose shape is not computed it printed a notice and raised `AttributeError`. For a closed square from (0,0) to (10,10) the first edge lies on y = 0, and `Vector(0,-1,0)` made a face spanning -1 to 11 while `Vector(0,1,0)` made one spanning 1 to 9. A vector parallel to the first edge prints a notice (`something wrong with firstDir`) and offsets outward whichever way it points, so choose a vector across the first edge. With `copy=False` the object itself is changed. An open wire offsets to one side and stays a `Wire`.

## Arrays

| Call | Meaning | Result |
|---|---|---|
| `make_ortho_array(base_object, v_x, v_y, v_z, n_x, n_y, n_z)` | a grid; the vectors are the steps | a 3 by 2 grid of a 10 by 5 rectangle at a step of 15 gave 6 faces, 40.0 wide |
| `make_polar_array(base_object, number, angle, center, axis=None)` | copies turned about the centre | over 360 the copies are evenly spread; over 180 the last copy is at 180; `axis=None` is the Z axis, and `axis=Vector(0,1,0)` turns the copies about Y |
| `make_circular_array(base_object, r_distance, tan_distance, number, symmetry, axis=None, center)` | rings of copies | `number` is the number of rings, and the copies on a ring follow `tan_distance` |
| `make_path_array(base_object, path_object, count)` | copies along a path object | 4 copies along a line 30 long |

An array is a `Part::FeaturePython` whose shape is a `Compound` of the copies. It is parametric: setting `NumberX` from 3 to 5 and recomputing gave 10 faces, and the array follows its base object (changing the base rectangle's `Length` widened it). The other count, interval and angle properties are listed in its `PropertiesList` but were not set (read). `Fuse` is false by default; with it true, copies that do not touch stayed a `Compound` of the same faces, and what it does to touching copies was not run. `use_link=True` is the default; a grid made with `use_link=False` had the same type and gave the same faces. Do not measure a `Compound` of overlapping copies as one shape (see `freecad-part`).

## Names

The snake_case functions are the current names. The camelCase names (`makeLine`, `makeCircle`, `makeRectangle`, `makePolygon`, `makeWire`) are deprecated since FreeCAD 26.3 and will be removed in 28.3. They still work, but each call raises a `DeprecationWarning`, and they are wrapper functions, not the same objects as the snake_case names (on 1.1.4, read from the earlier checks of this module, they were the same objects). Write the snake_case names in new code, and change old code when you touch it. `makeArray` is deprecated the same way and is a different function with its own arguments (`baseobject, arg1, arg2, arg3, arg4=None, arg5=None, arg6=None, name='Array', use_link=False`, asserted in `reference.md`): it still builds a grid, so use `make_ortho_array`, `make_polar_array` or `make_circular_array`. The module has 45 `make_...` names on 26.3 (38 on 1.1.4), including aliases. `reference.md` lists the parameters of the functions above as read from 26.3.

## Not run

The module has 45 `make_...` names on 26.3, aliases included. This skill covers only those above. Dimensions, text, labels, hatches, layers, working plane proxies, shape strings, `make_shape2dview`, snapping, `upgrade` and `downgrade`, and everything that needs the interface were not run for this module (read, not run), so check them before you rely on them.

## Common mistakes

| Mistake | Instead |
|---|---|
| Passing a distance to `offset` | Pass a vector across the first edge |
| Calling `offset` before a recompute | Recompute first |
| Expecting `move`, `rotate` or `scale` to leave the original | Pass `copy=True` |
| Reading the number of an array as the number of copies | For a circular array it is the number of rings |
| Measuring an array of overlapping copies as one shape | Fuse the faces with `fuse([...])` first (see `freecad-part`); `multiFuse` is deprecated |
| Using `makeArray` or `makeLine` and the other camelCase names | Use the snake_case names and the three `make_..._array` functions |
