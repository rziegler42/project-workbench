# Reference: GUI, scripted objects and workbench examples

A block that starts `# run: headless` runs with `freecadcmd` on FreeCAD 26.3 and asserts what the skill says. A block that
starts `# run: live` needs the interface: it was run in a GUI session through the FreeCAD MCP server's `execute_code`, on a
disposable open document, and it asserts what it found (run it the same way, after a document is open). A block that starts
`# run: fragment` is file content or a pattern, not a program. Files are written to a temporary folder that the block removes.

## A scripted object: proxy, properties, recompute

```python
# run: headless
import FreeCAD as App
import Part


class Box:
    """A custom parametric box."""

    def __init__(self, obj):
        obj.Proxy = self
        self.Type = "Box"
        obj.addProperty("App::PropertyLength", "Length", "Dimensions", "The length").Length = 10.0
        obj.addProperty("App::PropertyLength", "Width", "Dimensions", "The width").Width = 10.0
        obj.addProperty("App::PropertyLength", "Height", "Dimensions", "The height").Height = 5.0
        obj.addProperty("App::PropertyBool", "Chamfered", "Options", "Chamfer the edges").Chamfered = False
        obj.addProperty("App::PropertyLength", "ChamferSize", "Options", "Chamfer size").ChamferSize = 1.0
        obj.setPropertyStatus("ChamferSize", "Hidden")

    def execute(self, obj):
        """Called on recompute: build the shape here."""
        shape = Part.makeBox(obj.Length, obj.Width, obj.Height)
        if obj.Chamfered and obj.ChamferSize > 0:
            shape = shape.makeChamfer(obj.ChamferSize, shape.Edges)
        obj.Shape = shape

    def onChanged(self, obj, prop):
        """Called when a property changes."""
        if prop == "Chamfered":
            obj.setPropertyStatus("ChamferSize", "-Hidden" if obj.Chamfered else "Hidden")

    def __getstate__(self):
        return {"Type": self.Type}

    def __setstate__(self, state):
        if state:
            self.Type = state.get("Type", "Box")


doc = App.newDocument("Scripted")
obj = doc.addObject("Part::FeaturePython", "Block")
Box(obj)
doc.recompute()
assert (round(obj.Shape.Volume, 1), obj.State) == (500.0, ['Up-to-date'])
assert "Hidden" in obj.getPropertyStatus("ChamferSize")
obj.Length = 20
obj.Chamfered = True                                             # onChanged shows the property again
doc.recompute()
assert round(obj.Shape.Volume, 2) == 935.33 and "Hidden" not in obj.getPropertyStatus("ChamferSize")
```

## Save, reopen and migrate a scripted object

```python
# run: headless
import os
import shutil
import sys
import tempfile

import FreeCAD as App

folder = tempfile.mkdtemp()
with open(os.path.join(folder, "scripted_block.py"), "w", encoding="utf-8") as handle:
    handle.write('''
import Part


class Block:
    def __init__(self, obj):
        obj.Proxy = self
        self.Type = "Block"
        obj.addProperty("App::PropertyLength", "Side", "Dimensions", "The side").Side = 10.0

    def execute(self, obj):
        obj.Shape = Part.makeBox(obj.Side, obj.Side, obj.Side)

    def onDocumentRestored(self, obj):
        # a property added in a later version of the class is added when an older document is opened
        if not hasattr(obj, "Migrated"):
            obj.addProperty("App::PropertyString", "Migrated", "Options", "Added on restore")
            obj.Migrated = "yes"
        if hasattr(obj, "OldSide"):
            obj.Side = obj.OldSide
            obj.removeProperty("OldSide")

    def __getstate__(self):
        return {"Type": self.Type}

    def __setstate__(self, state):
        self.Type = (state or {}).get("Type", "Block")
''')
sys.path.insert(0, folder)
import scripted_block

doc = App.newDocument("Original")
obj = doc.addObject("Part::FeaturePython", "Block")
scripted_block.Block(obj)
obj.addProperty("App::PropertyLength", "OldSide", "Old", "An old name")
obj.OldSide = 30.0
doc.recompute()
path = os.path.join(folder, "block.FCStd")
doc.saveAs(path)
App.closeDocument(doc.Name)

reopened = App.openDocument(path)
block = reopened.Block
assert (type(block.Proxy).__name__, block.Proxy.Type) == ('Block', 'Block')
assert (block.Migrated, hasattr(block, "OldSide"), str(block.Side)) == ('yes', False, '30.0 mm')
reopened.recompute()
assert round(block.Shape.Volume, 1) == 1000.0  # : the shape was not rebuilt
block.touch()                                                    # a change made while restoring does not mark the object
reopened.recompute()
assert round(block.Shape.Volume, 1) == 27000.0
sys.path.remove(folder)
shutil.rmtree(folder)
```

## Property types and enumerations

```python
# run: headless
import FreeCAD as App

doc = App.newDocument("Properties")
obj = doc.addObject("App::FeaturePython", "Holder")
types = ["App::PropertyInteger", "App::PropertyFloat", "App::PropertyLength", "App::PropertyDistance",
         "App::PropertyAngle", "App::PropertyArea", "App::PropertyVolume", "App::PropertySpeed",
         "App::PropertyAcceleration", "App::PropertyForce", "App::PropertyPressure", "App::PropertyPercent",
         "App::PropertyQuantity", "App::PropertyString", "App::PropertyFile", "App::PropertyPath",
         "App::PropertyBool", "App::PropertyEnumeration", "App::PropertyVector", "App::PropertyVectorList",
         "App::PropertyPlacement", "App::PropertyMatrix", "App::PropertyLink", "App::PropertyLinkList",
         "App::PropertyLinkSub", "App::PropertyColor", "App::PropertyMaterial", "App::PropertyPythonObject",
         "App::PropertyIntegerList", "App::PropertyFloatList", "App::PropertyStringList", "App::PropertyMap"]
missing = []
for i, kind in enumerate(types):
    try:
        obj.addProperty(kind, "P%d" % i, "Test", kind)
    except Exception as error:
        missing.append((kind, type(error).__name__))
assert (len(types) - len(missing), "of", len(types), "added;", missing) == (32, 'of', 32, 'added;', [])

obj.addProperty("App::PropertyEnumeration", "Style", "Options", "Style choice")
obj.Style = ["Solid", "Wireframe", "Points"]          # set the choices first
obj.Style = "Wireframe"                               # then the value
assert (obj.Style, obj.getEnumerationsOfProperty("Style")) == ('Wireframe', ['Solid', 'Wireframe', 'Points'])
```

## Which objects refer to which

```python
# run: headless
import FreeCAD as App
import Part

doc = App.newDocument("Links")
a = doc.addObject("Part::Feature", "A")
a.Shape = Part.makeBox(1, 1, 1)
b = doc.addObject("Part::Feature", "B")
b.Shape = Part.makeBox(1, 1, 1)
holder = doc.addObject("App::FeaturePython", "Holder")
holder.addProperty("App::PropertyLink", "Source", "Links", "Source")
holder.Source = a
assert ([o.Name for o in a.InList], [o.Name for o in holder.OutList]) == (['Holder'], ['A'])
assert ([o.Name for o in a.InListRecursive], [o.Name for o in holder.OutListRecursive]) == (['Holder'], ['A'])
```

## A scripted object with attachment (needs the attach extension)

```python
# run: headless
import FreeCAD as App
import Part

doc = App.newDocument("Attach")
plate = doc.addObject("Part::Feature", "Plate")
plate.Shape = Part.makeBox(20, 20, 4)
doc.recompute()

holder = doc.addObject("Part::FeaturePython", "Attached")
holder.addExtension("Part::AttachExtensionPython")
holder.Shape = Part.makeBox(5, 5, 5)
holder.AttachmentSupport = [(plate, "Face6")]
holder.MapMode = "FlatFace"
doc.recompute()
assert (holder.State, round(holder.Placement.Base.z, 3)) == (['Up-to-date'], 4.0)
```

## Coin3D nodes without a view

```python
# run: headless
from pivy import coin

group = coin.SoSeparator()
material = coin.SoMaterial()
material.diffuseColor.setValue(0.0, 0.8, 0.2)
material.transparency.setValue(0.3)
transform = coin.SoTransform()
transform.translation.setValue(10, 0, 0)
sphere = coin.SoSphere()
sphere.radius.setValue(3.0)
for node in (material, transform, sphere):
    group.addChild(node)
assert (group.getNumChildren(), sphere.radius.getValue()) == (3, 3.0)
```

## Coin3D nodes in the 3D view (needs a GUI session)

```python
# run: live
import FreeCADGui
from pivy import coin

view = FreeCADGui.ActiveDocument.ActiveView
scene = view.getSceneGraph()
group = coin.SoSeparator()
group.addChild(coin.SoSphere())
count = scene.getNumChildren()
scene.addChild(group)
assert scene.getNumChildren() == count + 1
scene.removeChild(group)                         # remove what you added when you finish
assert scene.getNumChildren() == count
```

## A task panel (needs a GUI session)

```python
# run: live
import FreeCAD
import FreeCADGui
from PySide import QtWidgets


class BoxPanel:
    """A task panel for the sidebar."""

    def __init__(self):
        self.form = QtWidgets.QWidget()
        self.form.setWindowTitle("Box")
        layout = QtWidgets.QVBoxLayout(self.form)
        self.length = QtWidgets.QDoubleSpinBox()
        self.length.setRange(0.1, 10000.0)
        self.length.setValue(10.0)
        self.length.setSuffix(" mm")
        form_layout = QtWidgets.QFormLayout()
        form_layout.addRow("Length:", self.length)
        layout.addLayout(form_layout)

    def accept(self):
        import Part
        Part.show(Part.makeBox(self.length.value(), 10, 5), "Box")
        FreeCAD.ActiveDocument.recompute()
        FreeCADGui.Control.closeDialog()
        return True

    def reject(self):
        FreeCADGui.Control.closeDialog()
        return True

    def getStandardButtons(self):
        buttons = QtWidgets.QDialogButtonBox.StandardButton
        return buttons.Ok | buttons.Cancel          # return the flag itself; int() of it fails in PySide6


panel = BoxPanel()
try:
    int(panel.getStandardButtons())
    converted = True
except TypeError:
    converted = False
assert not converted
FreeCADGui.Control.showDialog(panel)
assert FreeCADGui.Control.activeDialog()
panel.length.setValue(25.0)
panel.accept()                                      # what the Ok button calls
assert not FreeCADGui.Control.activeDialog()
assert round(FreeCAD.ActiveDocument.getObject("Box").Shape.Volume, 1) == 1250.0
```

## A command (needs a GUI session)

```python
# run: live
import FreeCAD
import FreeCADGui

calls = []


class MyCommand:
    def GetResources(self):
        return {"Pixmap": ":/icons/freecad.svg", "MenuText": "My command", "ToolTip": "Does something",
                "Accel": "Ctrl+Shift+M"}

    def IsActive(self):
        return FreeCAD.ActiveDocument is not None

    def Activated(self):
        calls.append("activated")
        FreeCAD.Console.PrintMessage("activated\n")


FreeCADGui.addCommand("My_Command", MyCommand())          # the name must be unique
assert "My_Command" in FreeCADGui.listCommands()
assert FreeCADGui.Command.get("My_Command").isActive()
FreeCADGui.runCommand("My_Command")
assert calls == ["activated"]
# registering the same name again raised no error here, so the uniqueness is yours to keep; a command stays registered
# until FreeCAD restarts
FreeCADGui.addCommand("My_Command", MyCommand())
```

## A view provider (needs a GUI session)

```python
# run: live
import FreeCAD
import Part
from pivy import coin


class ViewProviderBox:
    def __init__(self, vobj):
        vobj.Proxy = self

    def attach(self, vobj):
        self.Object = vobj.Object
        self.standard = coin.SoGroup()
        vobj.addDisplayMode(self.standard, "Standard")

    def getDisplayModes(self, vobj):
        return ["Standard"]

    def getDefaultDisplayMode(self):
        return "Standard"

    def setDisplayMode(self, mode):
        return mode

    def getIcon(self):
        return ":/icons/freecad.svg"

    def doubleClicked(self, vobj):
        return True

    def __getstate__(self):
        return None

    def __setstate__(self, state):
        return None


class Box:
    def __init__(self, obj):
        obj.Proxy = self

    def execute(self, obj):
        obj.Shape = Part.makeBox(5, 5, 5)


doc = FreeCAD.ActiveDocument
obj = doc.addObject("Part::FeaturePython", "Scripted")
Box(obj)
if FreeCAD.GuiUp:                                          # ViewObject is None without a GUI
    ViewProviderBox(obj.ViewObject)
doc.recompute()
assert FreeCAD.GuiUp and type(obj.ViewObject.Proxy).__name__ == "ViewProviderBox"
assert obj.ViewObject.DisplayMode == "Standard" and obj.State == ["Up-to-date"]
obj.ViewObject.Transparency = 40                           # 0 to 100
assert obj.ViewObject.Transparency == 40
```

## A workbench (needs the workbench loader)

```
MyWorkbench/
    __init__.py
    Init.py            runs at start-up, without a GUI: register importers and exporters
    InitGui.py         runs at GUI start-up: define the workbench
    MyCommands.py      the command classes
    Resources/icons/   the icons
```

```python
# run: fragment
# InitGui.py
import os

import FreeCADGui


class MyWorkbench(FreeCADGui.Workbench):
    MenuText = "My Workbench"
    ToolTip = "A custom workbench"

    def __init__(self):
        self.__class__.Icon = os.path.join(os.path.dirname(__file__), "Resources", "icons", "MyWorkbench.svg")

    def Initialize(self):
        import MyCommands                                      # import here, not at the top of the file
        self.appendToolbar("My Tools", ["My_Command"])
        self.appendMenu("My Workbench", ["My_Command"])

    def GetClassName(self):
        return "Gui::PythonWorkbench"


FreeCADGui.addWorkbench(MyWorkbench)
```

A running session can take the same class without the folder, which is how it was run. The block registers it, activates it, checks
the toolbar and the menu it added, switches back and removes it again.

```python
# run: live
import sys
import types

import FreeCADGui

sys.modules["MyCommands"] = types.ModuleType("MyCommands")     # stands in for the folder's command module
FreeCADGui.addCommand("My_Command", type("Cmd", (), {
    "GetResources": lambda self: {"MenuText": "My command", "ToolTip": "t"},
    "IsActive": lambda self: True,
    "Activated": lambda self: None})())


class MyWorkbench(FreeCADGui.Workbench):
    MenuText = "My Workbench"
    ToolTip = "A custom workbench"

    def Initialize(self):
        import MyCommands                                      # import here, not at the top of the file
        self.appendToolbar("My Tools", ["My_Command"])
        self.appendMenu("My Workbench", ["My_Command"])

    def GetClassName(self):
        return "Gui::PythonWorkbench"


before = FreeCADGui.activeWorkbench().name()
FreeCADGui.addWorkbench(MyWorkbench)
assert "MyWorkbench" in FreeCADGui.listWorkbenches()
FreeCADGui.activateWorkbench("MyWorkbench")
active = FreeCADGui.activeWorkbench()
assert active.name() == "MyWorkbench" and "My Tools" in active.listToolbars() and "My Workbench" in active.listMenus()
FreeCADGui.activateWorkbench(before)
FreeCADGui.removeWorkbench("MyWorkbench")
del sys.modules["MyCommands"]                       # and the stand-in module
assert "MyWorkbench" not in FreeCADGui.listWorkbenches() and FreeCADGui.activeWorkbench().name() == before
```

```python
# run: headless
# Init.py: it runs at start-up without a GUI, and it also runs in a script
import FreeCAD

FreeCAD.addImportType("My Format (*.myf)", "MyImporter")
FreeCAD.addExportType("My Format (*.myf)", "MyExporter")
assert (FreeCAD.getImportType("myf"), FreeCAD.getExportType("myf")) == (["MyImporter"], ["MyExporter"])
```

### The folder is loaded at start-up (headless: `Init.py` only)

```python
# run: headless
import os
import shutil
import subprocess
import tempfile

exe = shutil.which("freecadcmd")
assert exe
with tempfile.TemporaryDirectory() as data:                      # a user data folder of its own, never the owner's
    mod = os.path.join(data, "Mod", "WbProbe")
    os.makedirs(mod)
    with open(os.path.join(mod, "Init.py"), "w") as handle:
        handle.write("import FreeCAD\nopen(%r, 'w').write(FreeCAD.getUserAppDataDir())\n" % os.path.join(data, "init_ran.txt"))
    with open(os.path.join(mod, "InitGui.py"), "w") as handle:
        handle.write("open(%r, 'w').write('gui')\n" % os.path.join(data, "initgui_ran.txt"))
    env = dict(os.environ, FREECAD_USER_DATA=data)
    done = subprocess.run([exe, "-c", "pass"], env=env, capture_output=True, text=True, timeout=120)
    assert done.returncode == 0
    with open(os.path.join(data, "init_ran.txt")) as handle:
        assert os.path.realpath(handle.read()) == os.path.realpath(data)      # the variable replaced the user data folder
    assert not os.path.exists(os.path.join(data, "initgui_ran.txt"))           # InitGui.py is left alone without a GUI

with tempfile.TemporaryDirectory() as empty:                      # and FreeCAD does not make Mod in an empty folder
    done = subprocess.run([exe, "-c", "pass"], env=dict(os.environ, FREECAD_USER_DATA=empty), capture_output=True, text=True,
                          timeout=120)
    assert done.returncode == 0 and not os.path.exists(os.path.join(empty, "Mod"))
```

## The 3D view (needs a GUI session)

```python
# run: live
import os
import shutil
import tempfile

import FreeCADGui

view = FreeCADGui.ActiveDocument.ActiveView
assert type(view).__name__ == "View3DInventorPy"
view.viewIsometric()
view.viewFront()
view.fitAll()
before = view.getCameraType()
view.setCameraType("Orthographic")
assert view.getCameraType() == "Orthographic"
view.setCameraType("Perspective")
assert view.getCameraType() == "Perspective"
view.setCameraType(before)                         # put the owner's camera type back
assert view.getCameraType() == before
folder = tempfile.mkdtemp()
try:
    path = os.path.join(folder, "view.png")
    view.saveImage(path, 1200, 800, "White")
    assert os.path.getsize(path) > 0
finally:
    shutil.rmtree(folder)
```

The image that the MCP `execute_code` tool returns is fitted to the whole model in the view it names, so a zoom or a camera
set in the code is not in it; call `saveImage(path, width, height, "Current")` in the same call to keep the zoom, and use
`get_view` with `focus_object` to frame one object (see `freecad-mcp`).
