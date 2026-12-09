# Reference: TechDraw examples

Each block is self-contained and runs headless with `freecadcmd` on FreeCAD 26.3, and its asserts hold the values it was checked against. The blocks that make a page or a box define `make_page` and `make_box` at their top, as copies of the same two functions. A TechDraw object is created with `doc.addObject("TechDraw::...", name)`.

## The types and the templates

```python
# run: headless
import os

import FreeCAD as App
import TechDraw

doc = App.newDocument("d")
types = [t for t in doc.supportedTypes() if t.startswith("TechDraw")]
assert (len(types), types[:6]) == (55, ['TechDraw::DrawPage', 'TechDraw::DrawView', 'TechDraw::DrawViewCollection', 'TechDraw::DrawViewPart', 'TechDraw::DrawViewAnnotation', 'TechDraw::DrawViewSymbol'])
try:
    import TechDrawGui
    gui_import = None
except Exception as error:
    gui_import = str(error)
assert gui_import is not None and "Gui module in console application" in gui_import      # TechDrawGui needs the interface
base = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates")
assert sorted(os.listdir(base)) == ['ASME', 'Default_Template_A4_Landscape.svg', 'HowToExample.svg', 'ISO']
```

## A page from a template

```python
# run: headless
import os

import FreeCAD as App
import Part

V = App.Vector


def make_page(doc, template_name="Default_Template_A4_Landscape.svg"):
    page = doc.addObject("TechDraw::DrawPage", "Page")
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", template_name)
    page.Template = template
    return page, template


def make_box(doc):
    box = doc.addObject("Part::Feature", "Box")
    box.Shape = Part.makeBox(40, 20, 10)
    return box

import os

import FreeCAD as App

doc = App.newDocument("d")
page, template = make_page(doc)
doc.recompute()
assert (page.State, template.State, str(template.Width), str(template.Height), template.Orientation, page.Scale, page.ProjectionType) == (['Up-to-date'], ['Up-to-date'], '297.0 mm', '210.0 mm', 'Landscape', 1.0, 'First angle')
assert (page.getEnumerationsOfProperty("ProjectionType"), page.Views) == (['First angle', 'Third angle'], [])
assert str(template.EditableTexts) == '{}'
result = template.PageResult
assert (os.path.exists(result), os.path.dirname(result) != os.path.dirname(template.Template)) == (True, True)  # the copy lives in FreeCAD's cache folder
```

## A projected view

```python
# run: headless
import os

import FreeCAD as App
import Part

V = App.Vector


def make_page(doc, template_name="Default_Template_A4_Landscape.svg"):
    page = doc.addObject("TechDraw::DrawPage", "Page")
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", template_name)
    page.Template = template
    return page, template


def make_box(doc):
    box = doc.addObject("Part::Feature", "Box")
    box.Shape = Part.makeBox(40, 20, 10)
    return box

import FreeCAD as App

doc = App.newDocument("d")
page, template = make_page(doc)
box = make_box(doc)
view = doc.addObject("TechDraw::DrawViewPart", "View")
page.addView(view)
view.Source = [box]
view.Direction = App.Vector(0, 0, 1)
view.XDirection = App.Vector(1, 0, 0)
view.Scale = 1.0
view.X = 100
view.Y = 100
doc.recompute()
assert (view.State, str(page.Views), view.ScaleType, view.Scale) == (['Up-to-date'], '[<DrawViewPart object>]', 'Page', 1.0)
```

## What the view computed

```python
# run: headless
import os

import FreeCAD as App
import Part

V = App.Vector


def make_page(doc, template_name="Default_Template_A4_Landscape.svg"):
    page = doc.addObject("TechDraw::DrawPage", "Page")
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", template_name)
    page.Template = template
    return page, template


def make_box(doc):
    box = doc.addObject("Part::Feature", "Box")
    box.Shape = Part.makeBox(40, 20, 10)
    return box

import FreeCAD as App

doc = App.newDocument("d")
page, template = make_page(doc)
box = make_box(doc)
view = doc.addObject("TechDraw::DrawViewPart", "View")
page.addView(view)
view.Source = [box]
view.Direction = App.Vector(0, 0, 1)
doc.recompute()
assert (len(view.getVisibleEdges()), len(view.getHiddenEdges()), len(view.getVisibleVertexes())) == (4, 0, 4)
assert type(view.getEdgeByIndex(0)).__name__ == 'Edge'
assert (hasattr(view, "getBoundingBox"), hasattr(view, "getEdgeCount")) == (False, False)
```

## Project without a page

`TechDraw.project` needs no page and no document object.

```python
# run: headless
import FreeCAD as App
import Part
import TechDraw

V = App.Vector
box = Part.makeBox(40, 20, 10)
result = TechDraw.project(box, V(0, 0, 1))
assert (type(result).__name__, len(result), [len(r.Edges) for r in result]) == ('list', 4, [4, 0, 4, 0])
assert len(TechDraw.projectEx(box, V(0, 0, 1))) == 10
svg = TechDraw.projectToSVG(box, V(0, 0, 1))
assert (type(svg).__name__, len(svg), svg[:20].replace("\n", " ")) == ('str', 301, '<g   fill="none"    ')
dxf = TechDraw.projectToDXF(box, V(0, 0, 1))
assert (type(dxf).__name__, len(dxf)) == ('str', 324)
```

## A dimension

```python
# run: headless
import os

import FreeCAD as App
import Part

V = App.Vector


def make_page(doc, template_name="Default_Template_A4_Landscape.svg"):
    page = doc.addObject("TechDraw::DrawPage", "Page")
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", template_name)
    page.Template = template
    return page, template


def make_box(doc):
    box = doc.addObject("Part::Feature", "Box")
    box.Shape = Part.makeBox(40, 20, 10)
    return box

import FreeCAD as App

doc = App.newDocument("d")
page, template = make_page(doc)
box = make_box(doc)
view = doc.addObject("TechDraw::DrawViewPart", "View")
page.addView(view)
view.Source = [box]
view.Direction = App.Vector(0, 0, 1)
doc.recompute()
dim = doc.addObject("TechDraw::DrawViewDimension", "Dim")
assert dim.getEnumerationsOfProperty("Type") == ['Distance', 'DistanceX', 'DistanceY', 'DistanceZ', 'Radius', 'Diameter', 'Angle', 'Angle3Pt', 'Area']
assert dim.getEnumerationsOfProperty("MeasureType") == ['True', 'Projected']
page.addView(dim)
dim.Type = "Distance"
dim.MeasureType = "Projected"
dim.References2D = [(view, "Edge0")]
doc.recompute()
assert (dim.State, dim.getRawValue()) == (['Up-to-date'], 20.0)
```

## Dimensions by edge

The edge number is the view's own edge order, not the box's.

```python
# run: headless
import os

import FreeCAD as App
import Part

V = App.Vector


def make_page(doc, template_name="Default_Template_A4_Landscape.svg"):
    page = doc.addObject("TechDraw::DrawPage", "Page")
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", template_name)
    page.Template = template
    return page, template


def make_box(doc):
    box = doc.addObject("Part::Feature", "Box")
    box.Shape = Part.makeBox(40, 20, 10)
    return box

import FreeCAD as App

doc = App.newDocument("d")
page, template = make_page(doc)
box = make_box(doc)
view = doc.addObject("TechDraw::DrawViewPart", "View")
page.addView(view)
view.Source = [box]
view.Direction = App.Vector(0, 0, 1)
doc.recompute()
rows = []
for i in range(4):
    dim = doc.addObject("TechDraw::DrawViewDimension", "Dim%d" % i)
    page.addView(dim)
    dim.Type = "Distance"
    dim.MeasureType = "Projected"
    dim.References2D = [(view, "Edge%d" % i)]
    doc.recompute()
    rows.append((i, dim.State, round(dim.getRawValue(), 3)))
assert rows == [(0, ['Up-to-date'], 20.0), (1, ['Up-to-date'], 20.0), (2, ['Up-to-date'], 40.0), (3, ['Up-to-date'], 40.0)]
```

## An annotation

```python
# run: headless
import os

import FreeCAD as App
import Part

V = App.Vector


def make_page(doc, template_name="Default_Template_A4_Landscape.svg"):
    page = doc.addObject("TechDraw::DrawPage", "Page")
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", template_name)
    page.Template = template
    return page, template


def make_box(doc):
    box = doc.addObject("Part::Feature", "Box")
    box.Shape = Part.makeBox(40, 20, 10)
    return box

import FreeCAD as App

doc = App.newDocument("d")
page, template = make_page(doc)
note = doc.addObject("TechDraw::DrawViewAnnotation", "Note")
page.addView(note)
note.Text = ["Part 1", "Material: steel"]
note.X = 60
note.Y = 20
note.TextSize = 5
doc.recompute()
assert (note.State, note.Text, str(note.X), str(note.Y), str(page.Views)) == (['Up-to-date'], ['Part 1', 'Material: steel'], '60.0 mm', '20.0 mm', '[<DrawView object>]')
```

## Export

The files are written to a temporary folder that is removed afterwards.

```python
# run: headless
import os

import FreeCAD as App
import Part

V = App.Vector


def make_page(doc, template_name="Default_Template_A4_Landscape.svg"):
    page = doc.addObject("TechDraw::DrawPage", "Page")
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", template_name)
    page.Template = template
    return page, template


def make_box(doc):
    box = doc.addObject("Part::Feature", "Box")
    box.Shape = Part.makeBox(40, 20, 10)
    return box

import os
import tempfile

import FreeCAD as App
import TechDraw

doc = App.newDocument("d")
page, template = make_page(doc)
box = make_box(doc)
view = doc.addObject("TechDraw::DrawViewPart", "View")
page.addView(view)
view.Source = [box]
view.Direction = App.Vector(0, 0, 1)
doc.recompute()
with tempfile.TemporaryDirectory() as tmp:
    sizes = {}
    for label, call in (("writeDXFPage", TechDraw.writeDXFPage), ("writeDXFView", TechDraw.writeDXFView)):
        path = os.path.join(tmp, label + ".dxf")
        call(page if label == "writeDXFPage" else view, path)
        sizes[label] = os.path.exists(path) and os.path.getsize(path) > 0
assert sizes == {"writeDXFPage": True, "writeDXFView": True}
svg = TechDraw.viewPartAsSvg(view)
dxf = TechDraw.viewPartAsDxf(view)
assert (type(svg).__name__, len(svg), type(dxf).__name__, len(dxf)) == ('str', 308, 'str', 340)
```

## Saving a document with a page

```python
# run: headless
import os

import FreeCAD as App
import Part

V = App.Vector


def make_page(doc, template_name="Default_Template_A4_Landscape.svg"):
    page = doc.addObject("TechDraw::DrawPage", "Page")
    template = doc.addObject("TechDraw::DrawSVGTemplate", "Template")
    template.Template = os.path.join(App.getResourceDir(), "Mod", "TechDraw", "Templates", template_name)
    page.Template = template
    return page, template


def make_box(doc):
    box = doc.addObject("Part::Feature", "Box")
    box.Shape = Part.makeBox(40, 20, 10)
    return box

import os
import tempfile

import FreeCAD as App

doc = App.newDocument("d")
page, template = make_page(doc)
doc.recompute()
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "page.FCStd")
    doc.saveAs(path)
    assert os.path.exists(path)
```
