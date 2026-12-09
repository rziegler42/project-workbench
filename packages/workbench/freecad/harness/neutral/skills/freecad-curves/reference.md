# Reference: Curves addon examples

Checked with Curves 0.7.1 (its `package.xml`) on FreeCAD 26.3. The feature modules need the interface, so the feature examples
were run in a GUI session through the FreeCAD MCP server's `execute_code`, on a disposable open document, and assert what they
found. The library modules import headless, and that is checked headless. Read the addon's version from its `package.xml` and
re-test if it differs.

## Which modules import without the interface

```python
# run: headless
import importlib

library = ("freecad.Curves.nurbs_tools", "freecad.Curves.gordon", "freecad.Curves.blend_curve", "freecad.Curves.curves_to_surface")
features = ("freecad.Curves.Sweep2RailsFP", "freecad.Curves.JoinCurves", "freecad.Curves.HQRuledSurfaceFP", "freecad.Curves.gordonFP")
for name in library:
    importlib.import_module(name)
failed = []
for name in features:
    try:
        importlib.import_module(name)
    except AttributeError as error:
        failed.append(str(error))
# they call FreeCADGui.addCommand when imported, which a console session does not have
assert len(failed) == 4 and all("addCommand" in message for message in failed)
```

## Helpers

```python
# run: fragment
import FreeCAD as App
import Part

V = App.Vector
doc = App.ActiveDocument


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


def bspline(points):
    c = Part.BSplineCurve()
    c.interpolate(points)
    return c.toShape()
```

## Sweep 2 Rails

```python
# run: live
import FreeCAD as App
import Part
from freecad.Curves import Sweep2RailsFP

V = App.Vector
doc = App.ActiveDocument


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


def bspline(points):
    c = Part.BSplineCurve()
    c.interpolate(points)
    return c.toShape()


r1 = feat("Rail1", bspline([V(0, 0, 0), V(2, 0, 25), V(0, 0, 50)]))
r2 = feat("Rail2", bspline([V(20, 0, 0), V(24, 0, 25), V(20, 0, 50)]))
p1 = feat("Prof1", Part.makeLine((0, 0, 0), (20, 0, 0)))
p2 = feat("Prof2", Part.makeLine((0, 0, 50), (20, 0, 50)))
doc.recompute()
Sweep2RailsFP.Sweep2RailsCommand().makeFeature([r1, r2, p1, p2])      # the first two are the rails
sweep = doc.Objects[-1]
assert sweep.Name == "Sweep_2_Rails" and sweep.State == ["Up-to-date"]
assert (sweep.Shape.ShapeType, sweep.Shape.isValid(), round(sweep.Shape.Area, 1)) == ("Shell", True, 1066.7)      # 1000.0 on straight rails
```

## JoinCurve

```python
# run: live
import FreeCAD as App
import Part
from freecad.Curves import JoinCurves

doc = App.ActiveDocument


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


a = feat("LA", Part.makeLine((0, 0, 0), (10, 0, 0)))
b = feat("LB", Part.makeLine((10, 0, 0), (10, 10, 0)))
doc.recompute()
JoinCurves.joinCommand().makeJoinFeature([(a, ("Edge1",)), (b, ("Edge1",))])
joined = doc.Objects[-1]
assert joined.State == ["Up-to-date"] and (joined.Shape.Length, len(joined.Shape.Edges)) == (20.0, 1)
```

## HQ Ruled Surface

```python
# run: live
import FreeCAD as App
import Part
from freecad.Curves import HQRuledSurfaceFP

doc = App.ActiveDocument


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


c1 = feat("HA", Part.makeLine((0, 0, 0), (10, 0, 0)))
c2 = feat("HB", Part.makeLine((0, 10, 0), (10, 10, 0)))
doc.recompute()
HQRuledSurfaceFP.HQ_Ruled_Surface_Command().makeFeature([c1, c2])
ruled = doc.Objects[-1]
assert ruled.State == ["Up-to-date"] and (ruled.Shape.ShapeType, round(ruled.Shape.Area, 2)) == ("Face", 100.01)
```

## Gordon surface

```python
# run: live
import FreeCAD as App
import Part
from freecad.Curves import gordonFP

V = App.Vector
doc = App.ActiveDocument


def feat(name, shape):
    o = doc.addObject("Part::Feature", name)
    o.Shape = shape
    return o


def bspline(points):
    c = Part.BSplineCurve()
    c.interpolate(points)
    return c.toShape()


u1 = feat("U1", bspline([V(0, 0, 0), V(5, 0, 0), V(10, 0, 0)]))
u2 = feat("U2", bspline([V(0, 10, 0), V(5, 10, 0), V(10, 10, 0)]))
v1 = feat("V1", bspline([V(0, 0, 0), V(0, 5, 0), V(0, 10, 0)]))
v2 = feat("V2", bspline([V(10, 0, 0), V(10, 5, 0), V(10, 10, 0)]))
doc.recompute()
gordonFP.gordonCommand().makeGordonFeature([u1, u2, v1, v2])
gordon = doc.Objects[-1]
assert (gordon.State, round(gordon.Shape.Area, 1)) == (["Up-to-date"], 100.0)

# the feature follows its inputs: move three of the four curves and it recomputes
u2.Shape = bspline([V(0, 20, 0), V(5, 20, 0), V(10, 20, 0)])
v1.Shape = bspline([V(0, 0, 0), V(0, 10, 0), V(0, 20, 0)])
v2.Shape = bspline([V(10, 0, 0), V(10, 10, 0), V(10, 20, 0)])
doc.recompute()
assert round(gordon.Shape.Area, 1) == 200.0
```
