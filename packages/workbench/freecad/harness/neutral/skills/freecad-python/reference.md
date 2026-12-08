# Reference: the FreeCAD Python environment

Examples for the core skill, checked on FreeCAD 26.3.0. Each block starts with its run marker: `# run: headless` blocks
stand alone, were run with `freecadcmd` by the module's example runner, and end in `assert` lines that fail the run when
a result is wrong; `# run: live` blocks need a GUI session.

## The module layout

`FreeCAD` (also `App`) is the core: documents, objects and properties, with `Vector`, `Rotation`, `Placement`, `Matrix`,
`Units` and `Console` inside it. `FreeCADGui` (also `Gui`) exists only when the GUI is active and holds `Selection`,
`Control` (task panels), `ActiveDocument` and `getMainWindow()`. The geometry and workbench modules (`Part`, `Mesh`,
`Sketcher`, `Draft`, `Fem`, `TechDraw`) are imported by name.

```python
# run: headless
import FreeCAD
import FreeCADGui                       # the import succeeds without a GUI ...

assert FreeCAD.GuiUp is False or FreeCAD.GuiUp == 0
assert not hasattr(FreeCADGui, "Selection")      # ... but the GUI parts are missing
assert all(isinstance(part, str) for part in FreeCAD.Version()[:3])     # strings, not numbers
major, minor = (int(part) for part in FreeCAD.Version()[:2])
assert (major, minor) >= (26, 3)                 # compare version parts as numbers
```

## Documents and objects

```python
# run: headless
import FreeCAD

doc = FreeCAD.newDocument("Example")          # or FreeCAD.ActiveDocument
box = doc.addObject("Part::Box", "Box")
box.Length, box.Width, box.Height = 10, 20, 30
doc.recompute()

assert "Invalid" not in box.State             # an empty list or ['Up-to-date'] means the recompute worked
same = doc.getObject("Box")                   # or doc.Box
assert abs(same.Shape.Volume - 6000.0) < 1e-6
assert [o.Name for o in doc.findObjects("Part::Box")] == ["Box"]

doc.removeObject("Box")
assert doc.getObject("Box") is None
FreeCAD.closeDocument(doc.Name)
```

Other lifecycle calls are `FreeCAD.openDocument(path)`, `doc.save()`, `doc.saveAs(path)`, `FreeCAD.setActiveDocument(name)`,
`obj.touch()` to mark an object for recompute, and `doc.recompute([objects])` for some objects only. An object removed
from its document cannot be used again: reading a property of it raises `ReferenceError`.

## Vectors, rotations and placements

```python
# run: headless
import FreeCAD

V = FreeCAD.Vector
a, b = V(1, 0, 0), V(0, 1, 0)
assert a.cross(b) == V(0, 0, 1) and a.dot(b) == 0
assert abs((a + b).Length - 2 ** 0.5) < 1e-12

rotation = FreeCAD.Rotation(V(0, 0, 1), 45)               # axis, degrees
placement = FreeCAD.Placement(V(10, 20, 0), rotation)     # position, orientation
moved = placement.multVec(V(1, 0, 0))                     # rotate, then translate
assert abs(moved.x - (10 + 0.5 ** 0.5)) < 1e-9 and abs(moved.y - (20 + 0.5 ** 0.5)) < 1e-9

doc = FreeCAD.newDocument("Placed")
box = doc.addObject("Part::Box", "Box")
box.Placement = placement
doc.recompute()
assert box.Shape.BoundBox.XMin < 10 < box.Shape.BoundBox.XMax     # the rotated box straddles x = 10
FreeCAD.closeDocument(doc.Name)
```

## Units

```python
# run: headless
from FreeCAD import Units

length = Units.Quantity("1 in")
assert abs(length.getValueAs("mm") - 25.4) < 1e-9
assert abs(float(Units.parseQuantity("2.5 in")) - 63.5) < 1e-9     # the value in millimetres
angle = Units.parseQuantity("3.14 rad")                            # keep angles in their own variable
assert abs(angle.getValueAs("rad") - 3.14) < 1e-9
```

## Properties

```python
# run: headless
import FreeCAD

doc = FreeCAD.newDocument("Props")
obj = doc.addObject("App::FeaturePython", "Holder")   # any document object takes properties
obj.addProperty("App::PropertyFloat", "Factor", "Parameters", "A tooltip")
obj.Factor = 42.0
assert obj.getTypeIdOfProperty("Factor") == "App::PropertyFloat"
assert obj.getGroupOfProperty("Factor") == "Parameters"
assert obj.getTypeOfProperty("Factor") == []          # the flags, not the type name
obj.setPropertyStatus("Factor", "ReadOnly")
assert "ReadOnly" in obj.getPropertyStatus("Factor")
obj.setPropertyStatus("Factor", "-ReadOnly")          # a leading minus removes a status
assert "ReadOnly" not in obj.getPropertyStatus("Factor")
FreeCAD.closeDocument(doc.Name)
```

`getTypeOfProperty` returns the property's flags, not its type name; use `getTypeIdOfProperty` for the name. Other
statuses include `Hidden`, `Transient`, `Output` and `NoRecompute` (read).

## Console output

```python
# run: headless
import FreeCAD

FreeCAD.Console.PrintMessage("information\n")
FreeCAD.Console.PrintWarning("a warning\n")
FreeCAD.Console.PrintError("an error\n")
FreeCAD.Console.PrintLog("log only\n")
assert callable(FreeCAD.Console.PrintMessage)
```

## How freecadcmd reports a failing script

`sys.executable` inside FreeCAD is the `freecadcmd` that is running, so a script can start a second one. A `.py` file
run directly exits 0 even when it raises; run through `-c "exec(...)"` it prints the traceback and exits 1.

```python
# run: headless
import os
import subprocess
import sys
import tempfile

folder = tempfile.mkdtemp()
script = os.path.join(folder, "broken.py")
with open(script, "w", encoding="utf-8") as handle:
    handle.write("raise ValueError('boom')\n")

plain = subprocess.run([sys.executable, script], capture_output=True, text=True)
wrapped = subprocess.run([sys.executable, "-c", "exec(open(%r).read())" % script], capture_output=True, text=True)
assert plain.returncode == 0                               # the failure does not show in the exit status
assert "Exception while processing file" in plain.stdout + plain.stderr
assert "Traceback" not in plain.stdout + plain.stderr      # one line, no traceback
assert wrapped.returncode == 1
assert "Traceback" in wrapped.stdout + wrapped.stderr      # a full traceback
assert "ValueError: boom" in wrapped.stdout + wrapped.stderr or "ValueError'>: boom" in wrapped.stdout + wrapped.stderr
```

## A .py script runs under its own name, or not at all

`freecadcmd script.py` imports the file as a module. Its `__name__` is the file name, so a `__main__` check skips the
work; and when the file is named like a module that is already loaded or on FreeCAD's path (`json.py`, `build.py`),
the other module is imported instead, and the file does not run at all. The script writes a marker file to show what ran.

```python
# run: headless
import os
import subprocess
import sys
import tempfile

folder = tempfile.mkdtemp()


def run(name, wrapped):
    script = os.path.join(folder, name)
    marker = os.path.join(folder, name + ".ran")
    with open(script, "w", encoding="utf-8") as handle:
        handle.write("open(%r, 'w').write(__name__)\n"
                     "if __name__ == '__main__':\n"
                     "    open(%r, 'a').write(' guarded')\n" % (marker, marker))
    argv = [sys.executable, "-c", "exec(open(%r).read())" % script] if wrapped else [sys.executable, script]
    done = subprocess.run(argv, capture_output=True, text=True)
    return (open(marker).read() if os.path.exists(marker) else None), done.returncode, done.stdout + done.stderr


assert run("fc_make_part.py", wrapped=False)[:2] == ("fc_make_part", 0)     # the guarded part was skipped
assert run("fc_make_part.py", wrapped=True)[:2] == ("__main__ guarded", 0)
ran, code, output = run("json.py", wrapped=False)
assert ran is None and code == 0                                         # the standard json module ran instead
assert "Exception" not in output and "Traceback" not in output           # and nothing says so
assert run("json.py", wrapped=True)[:2] == ("__main__ guarded", 0)
```

## Writing a script that runs both ways

Call `main()` at the end rather than under a `__name__` check, so the work runs however the file is started, and take
the arguments that follow `--`. The block writes such a script and starts it three ways: as a file with arguments,
through `-c` with `sys.argv` set in the code, and through `-c` with no arguments.

```python
# run: headless
import os
import subprocess
import sys
import tempfile

SCRIPT = '''import sys
import FreeCAD


def main(argv):
    size = float(argv[0]) if argv else 10.0
    doc = FreeCAD.ActiveDocument or FreeCAD.newDocument("Run")
    box = doc.addObject("Part::Box", "Box")
    box.Length = box.Width = box.Height = size
    doc.recompute()
    if FreeCAD.GuiUp:
        import FreeCADGui      # GUI-only lines go inside this guard
        FreeCADGui.SendMsgToActiveView("ViewFit")
    return box.Shape.Volume


volume = main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
open(OUT, "w").write("%.1f" % volume)
'''

folder = tempfile.mkdtemp()
script = os.path.join(folder, "fc_both_ways.py")
out = os.path.join(folder, "volume.txt")
with open(script, "w", encoding="utf-8") as handle:
    handle.write("OUT = %r\n" % out + SCRIPT)


def volume(argv):
    if os.path.exists(out):
        os.remove(out)
    subprocess.run([sys.executable] + argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    return open(out).read() if os.path.exists(out) else None


assert volume([script, "--", "2"]) == "8.0"                       # a file, imported under its own name
code = "import sys; sys.argv = [%r, '--', '3']; exec(open(%r).read())" % (script, script)
assert volume(["-c", code]) == "27.0"                             # run as __main__, arguments set in the code
assert volume(["-c", "exec(open(%r).read())" % script]) == "1000.0"
assert volume(["-c", "exec(open(%r).read())" % script, "--", "4"]) is None   # arguments after -c: nothing runs
```
