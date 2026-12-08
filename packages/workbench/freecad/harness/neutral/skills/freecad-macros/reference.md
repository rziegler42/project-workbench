# Reference: macro examples

Checked on FreeCAD 26.3.0. Blocks marked `# run: headless` were run with `freecadcmd` by the module's example runner and
end in `assert` lines; blocks marked `# run: live` need a GUI session and were run through the MCP server's
`execute_code` in a disposable document; a `# run: fragment` block was not run. Files go to a temporary folder.

## A macro with a header and a main

```python
# run: headless
import os
import runpy
import subprocess
import sys
import tempfile

import FreeCAD as App

MACRO = '''# -*- coding: utf-8 -*-
# FreeCAD Macro: Example
# Description: Makes a box in the active document
# Version: 1.0

import FreeCAD
import Part

if FreeCAD.GuiUp:
    import FreeCADGui


def main():
    doc = FreeCAD.ActiveDocument
    if doc is None:
        FreeCAD.Console.PrintError("No active document\\n")
        return "no document"
    if FreeCAD.GuiUp:
        selection = FreeCADGui.Selection.getSelection()
        if not selection:
            FreeCAD.Console.PrintWarning("Nothing selected\\n")
    box = doc.addObject("Part::Feature", "MacroBox")
    box.Shape = Part.makeBox(10, 10, 10)
    doc.recompute()
    FreeCAD.Console.PrintMessage("Macro completed\\n")
    return box.Shape.Volume


RESULT = main()
'''

folder = tempfile.mkdtemp()
path = os.path.join(folder, "Example.FCMacro")
with open(path, "w", encoding="utf-8") as handle:
    handle.write(MACRO)

assert runpy.run_path(path, run_name="__main__")["RESULT"] == "no document"
App.newDocument("Target")
assert abs(runpy.run_path(path, run_name="__main__")["RESULT"] - 1000.0) < 1e-6
assert [o.Name for o in App.ActiveDocument.Objects] == ["MacroBox"]

# The same text saved as .py and started directly by freecadcmd: a plain main() call runs either way.
script = os.path.join(folder, "fc_example_macro.py")
with open(script, "w", encoding="utf-8") as handle:
    handle.write(MACRO + "open(%r, 'w').write(str(RESULT))\n" % (script + ".out"))
subprocess.run([sys.executable, script], capture_output=True, text=True)
assert open(script + ".out").read() == "no document"
```

## A guarded main skips the work of a .py file

```python
# run: headless
import os
import subprocess
import sys
import tempfile

folder = tempfile.mkdtemp()
body = "if __name__ == '__main__':\n    open(%r, 'w').write('ran')\n"
for name in ("fc_guarded.FCMacro", "fc_guarded.py"):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body % (path + ".out"))
    subprocess.run([sys.executable, path], capture_output=True, text=True)

assert os.path.exists(os.path.join(folder, "fc_guarded.FCMacro.out"))        # a .FCMacro runs as __main__
assert not os.path.exists(os.path.join(folder, "fc_guarded.py.out"))         # a .py file does not
```

## Console output

```python
# run: headless
import FreeCAD as App

App.Console.PrintMessage("information\n")
App.Console.PrintWarning("a warning\n")
App.Console.PrintError("an error\n")
App.Console.PrintLog("log only\n")
assert [n for n in dir(App.Console) if "bserver" in n] == ["GetObservers"]   # nothing here registers an observer
```

## Where FreeCAD looks for macros and workbenches

```python
# run: headless
import os

import FreeCAD as App

for path in (App.getUserMacroDir(True), App.getUserAppDataDir(), App.getResourceDir()):
    assert isinstance(path, str) and os.path.isdir(path)
user_mod = os.path.join(App.getUserAppDataDir(), "Mod")         # exists only if someone made it
print("user Mod folder exists:", os.path.isdir(user_mod))
```

## Run a macro file from a script, with an explicit path

```python
# run: headless
import os
import runpy
import tempfile

folder = tempfile.mkdtemp()
path = os.path.join(folder, "Hello.FCMacro")
with open(path, "w", encoding="utf-8") as handle:
    handle.write("VALUE = 6 * 7\nprint('hello from the macro')\n")
namespace = runpy.run_path(path, run_name="__main__")           # an explicit path, and a macro you trust
assert namespace["VALUE"] == 42
```

## Selection (needs a GUI session)

```python
# run: live
import FreeCAD
import FreeCADGui
import Part

doc = FreeCAD.ActiveDocument
box = doc.addObject("Part::Feature", "Picked")
box.Shape = Part.makeBox(10, 10, 10)
doc.recompute()

FreeCADGui.Selection.clearSelection()
FreeCADGui.Selection.addSelection(box)
FreeCADGui.Selection.addSelection(box, "Face1")
assert [o.Name for o in FreeCADGui.Selection.getSelection()] == ["Picked"]
extended = FreeCADGui.Selection.getSelectionEx()                 # with sub-elements
assert "Face1" in extended[0].SubElementNames
face = box.getSubObject("Face1")
assert face.ShapeType == "Face"
FreeCADGui.Selection.clearSelection()
assert FreeCADGui.Selection.getSelection() == []
```

```python
# run: live
import FreeCAD
import FreeCADGui
import Part


class SelectionWatcher:
    def __init__(self):
        self.seen = []

    def addSelection(self, doc, obj, sub, pos):
        self.seen.append(("add", obj, sub))

    def removeSelection(self, doc, obj, sub):
        self.seen.append(("remove", obj, sub))

    def setSelection(self, doc):
        self.seen.append(("set", doc))

    def clearSelection(self, doc):
        self.seen.append(("clear", doc))


doc = FreeCAD.ActiveDocument
part = doc.addObject("Part::Feature", "Watched")
part.Shape = Part.makeBox(5, 5, 5)
doc.recompute()

watcher = SelectionWatcher()
FreeCADGui.Selection.addObserver(watcher)
FreeCADGui.Selection.addSelection(part)
FreeCADGui.Selection.clearSelection()
FreeCADGui.Selection.removeObserver(watcher)
assert ("add", "Watched", "") in watcher.seen
assert any(event[0] == "clear" for event in watcher.seen)
```

## The macro dialog (needs a GUI session)

```python
# run: fragment
import FreeCADGui

FreeCADGui.runCommand("Std_DlgMacroExecute")      # opens the modal macro dialog; never from an automated session
```
