---
name: freecad-partdesign
description: Use when scripting FreeCAD PartDesign: a Body with Pad, Pocket, Hole, Revolution, pipe and loft features, start offsets, fillets and chamfers that survive changes, linear, polar, point, path and circular patterns, Defeaturing, datum planes, and several Bodies combined.
---

# FreeCAD PartDesign

Before the first FreeCAD call, load `freecad-python` (its table names the other skills a task needs), `freecad-sketcher` for the sketch under a Pad, Pocket or other sketch-based feature, and `freecad-mcp` when the script runs in a live session. This skill is for feature-based, editable models in FreeCAD 26.3, built from Python with the PartDesign workbench. If FreeCAD or `freecadcmd` is not available, stop and tell the owner. The environment and the table of removed APIs are in `freecad-python`, the sketches under the features are in `freecad-sketcher`, and dimensions driven by named values are in `freecad-parameters`. For a shape with no feature history, or for a result PartDesign lacks, use `freecad-part`. Every example in `reference.md` was run headless on FreeCAD 26.3.0 and asserts its result; a statement marked (read) was not run.

## Build inside a Body

Make a `PartDesign::Body` with `doc.addObject`, then make every sketch and feature with `body.newObject(type, name)`. A feature made with `doc.addObject` belongs to no Body: its parent group is `None`, it is not in the Body's group list, and the Body's `Tip` does not move. The `Tip` is the last feature of the chain; a new feature takes it, but a pattern does not (after a `LinearPattern` the Tip stayed on the feature before it), so set `body.Tip` yourself after a pattern and read the result from `body.Shape`.

To delete a feature, call `body.removeObject(feature)` before `doc.removeObject(name)`: that moves the Tip back to the feature before it. Removing the Tip feature from the document alone leaves `body.Tip` as `None`, and the next feature has nothing to build on, so set the Tip again.

Attach a sketch with `AttachmentSupport = [(plane_or_face, "")]` and `MapMode = "FlatFace"`, and shift it with `AttachmentOffset`. The sketch itself is covered by `freecad-sketcher`.

## Features that use a sketch

| Feature | Set | Notes |
|---|---|---|
| `PartDesign::Pad` | `Profile`, `Length` | the profile must be a closed sketch |
| `PartDesign::Pocket` | `Profile`, `Type` | `Type = 1` is through all |
| `PartDesign::Hole` | `Profile`, `Diameter`, `DepthType` | the profile is a sketch of circles; `"ThroughAll"`, or `"Dimension"` with `Depth` |
| `PartDesign::Revolution`, `Groove` | `Profile`, `ReferenceAxis`, `Angle` | `ReferenceAxis = (sketch, ["V_Axis"])` is the sketch's own vertical axis |
| `PartDesign::AdditivePipe` | `Profile`, `Spine` | `Spine = (path_sketch, ["Edge1"])`; the volume of a straight pipe is the profile area times the length |
| `PartDesign::AdditiveLoft` | `Profile`, `Sections` | `Sections = [other_sketch]`; a second sketch can sit on an offset of the same plane |

Pad, Pocket, Hole, Revolution and Groove can start away from their sketch: set `StartType = "Offset"` and `StartOffset`, a length for the first three and an angle for the last two; `"Reference"` starts from `StartReference` (read). A Pad of length 10 with a start offset of 4 ran from z 4 to z 14, and a quarter-turn Revolution with a start offset of 30 ran from 30 to 120 degrees.

Put a sketch on a face of a feature with `(feature, "Face6")`, and find the face by geometry (its centre and normal), never by a number typed from the first build. A datum plane is a `PartDesign::Plane` with its own `AttachmentSupport`, `MapMode` and `AttachmentOffset`, and a sketch can be attached to it. Primitive features such as `PartDesign::AdditiveBox` and `SubtractiveCylinder` need no sketch.

## Finish, and keep it working after a change

`PartDesign::Fillet`, `Chamfer` and `Thickness` take `Base = (feature, [names])`. Find the edges or faces from the feature's own shape, as in `reference.md`, and set `Radius`, `Size` or `Value`. A thickness also needs `Mode` and `Join`; the example uses `Mode = 0` and `Join = 1`.

A fillet follows its edges through a change that only renumbers them: a longer Pad kept the names, and a pocket moved and grown beside a filleted corner renamed that edge while the fillet rebuilt. A change that cuts through a filleted edge breaks it: the fillet fails with "Invalid edge link", its `Base` names gain a `?`, and the Body keeps its last good shape, so its volume and `isValid()` look unchanged. Read each feature's `State` after a change. Where a later feature may cut a vertical corner, a round drawn as an arc in the sketch has no edge name to lose. In sessions on FreeCAD 1.1.4 such rounds held where fillets broke (read); on 26.3 the sketch-round model rebuilt under the change that renamed the fillet's edge, and the case of a cut corner was not run.

`PartDesign::Defeaturing` removes faces: `Base = (feature, [face names])`. Removing a hole's wall gave back the solid without the hole.

## Patterns

`LinearPattern` (`Originals`, `Direction`, `Length`, `Occurrences`), `PolarPattern` (`Originals`, `Axis`, `Angle`, `Occurrences`) and `Mirrored` (`Originals`, `MirrorPlane`) repeat a feature. A `MultiTransform` lists its transformations, which are separate pattern objects made beforehand. Set `body.Tip` to the pattern afterwards. A copy that lands off the part cuts nothing and raises no error, so check where the copies are: the reference reads the hole centres.

26.3 adds three patterns:
- `PointPattern`: `PointObject = (sketch_of_points, [""])`. The copies sit on the points.
- `PathPattern`: `Path = (sketch, ["Edge1"])`, with `Count`, or `Spacing` through `SpacingMode` (read: only `Count` was run). Each copy is offset from the original by a point of the path, so a path that starts at the original shifts every copy; `RelativeToFirst = True` put them on the path.
- `CircularPattern`: `Axis`, `NumberCircles`, `RadialDistance` and `TangentialDistance`. Two circles with distances of 20 and 15 mm gave seven holes, the original among them; how they are laid out was not worked out, so read the centres.

## Several Bodies

A `PartDesign::SubShapeBinder` brings another Body's shape in as a reference (`binder.Support = [(other_body, [""])]`; its own volume was the other Body's volume), and it cuts nothing by itself. A `PartDesign::Boolean` with `Type` `"Fuse"`, `"Cut"` or `"Common"` combines the Body with another (`feature.addObject(other_body)`); `Common` keeps only what both share.

## Check the result

Compare the volume with the volume the geometry gives, for example a pipe of radius 3 and length 30 is about 848.2. Read `feature.State` after `doc.recompute()`: a feature that did not build shows `Invalid`, and `isValid()` is false. A Tip feature that never built leaves the Body with a null shape, while one that built before and then failed leaves the last good shape in the Body, so the Body's numbers alone do not show the failure. A Body's shape is often a `Compound`, which has no `CenterOfMass`; take `.Solids[0]` (see `freecad-part`).

## Common mistakes

| Mistake | Instead |
|---|---|
| `doc.addObject("PartDesign::Pad", ...)` | `body.newObject("PartDesign::Pad", ...)` |
| `sketch.Support = ...` | `sketch.AttachmentSupport = [(plane, "")]` with `MapMode = "FlatFace"` |
| Typing `Face6` or `Edge4` from the first build | Find the face or edge from its geometry |
| A fillet on an edge that a later feature cuts | Check `State` after each change, or draw that round in the sketch |
| `doc.removeObject` on the Tip feature | `body.removeObject(feature)` first |
| Forgetting `body.Tip` after a pattern | Set the Tip to the pattern |
| Trusting the Body's volume after a change | Read each feature's `State` too |
| A pattern copy off the part | Check where the copies landed |
| A profile that is not closed | Close it and read `State` |
