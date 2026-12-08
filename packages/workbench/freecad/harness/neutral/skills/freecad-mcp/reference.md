# Reference: the FreeCAD MCP server

Server and addon `freecad-mcp` 0.1.33 (MIT licence, protocol 6) on FreeCAD 26.3.0, run on 2026-12-08. Blocks marked
`# run: live` were sent through the server's tools to a running FreeCAD, in a disposable document; blocks marked
`# run: headless` also run under `freecadcmd` on their own. Results quoted below are what the calls returned. Statements
marked (read) come from the tools' own descriptions.

## The tools at version 0.1.33

Names, arguments and defaults as the session listed the tools (read); what each does was run unless marked (read).

| Tool | Arguments | What it does |
|---|---|---|
| `execute_code` | `code`, `include_screenshot=True`, `view_name="Isometric"`, `timeout=None`, `rollback=False` | runs Python on FreeCAD's GUI thread; returns the output and a screenshot |
| `execute_code_async` | `code` | runs Python in a background thread and returns a job id at once |
| `execute_code_headless` | `code`, `timeout=600` | runs a complete script in a separate `freecadcmd` process |
| `get_task_status` | `task_id=None` | the state and late result of a GUI call that timed out; empty lists pending and recent calls (read) |
| `get_async_status` | `job_id=""` | the state of background jobs; empty lists running and recent ones (read) |
| `get_view` | `view_name`, `width`, `height`, `focus_object` | a screenshot of the active view |
| `get_rpc_status` | | the health of the connection, the addon version and the version check |
| `reload_document` | `doc_name` | reloads a document from disk after a script saved it (read) |
| `list_documents`, `get_objects`, `get_object`, `get_parts_list` | | read the open documents and their objects |
| `create_document`, `create_object`, `edit_object`, `delete_object` | | change documents and objects |
| `insert_part_from_library` | `relative_path`, `include_screenshot`, `view_name` | inserts a part from the parts library addon (read) |
| `run_fem_analysis` | `doc_name`, `analysis_name`, `timeout=600`, ... | runs the CalculiX solver on an analysis container (read) |

## get_rpc_status

The fields to read, as a healthy server returned them:

| Field | Value |
|---|---|
| `gui_dispatch.state` | `healthy`; `stuck` while a timed-out call still runs, with its `task_id` and `operation` |
| `script_execution` | `state` `idle` or `busy`, `namespace_lifetime` `FreeCAD process`, `concurrency` `exclusive` |
| `access_policy` | `mode` `trusted`, `project_roots` empty; another mode was not run |
| `configuration.applied` | `remote_enabled`, `allowed_ips`, `authentication_required` |
| `addon_version`, `protocol_version` | `0.1.33`, `6` |
| `execute_code_timeout`, `max_execute_code_timeout` | `90`, `1800` |
| `version_check` | `ok`, or which side needs updating |

## A script for execute_code that also runs without a GUI

Run both ways: under `freecadcmd`, where the `else` branch ran, and through `execute_code`, where the GUI branch ran.

```python
# run: headless
import FreeCAD as App
import Part

doc = App.ActiveDocument or App.newDocument("Example")
box = doc.addObject("Part::Feature", "Box")
box.Shape = Part.makeBox(10, 20, 30)
doc.recompute()
assert abs(box.Shape.Volume - 6000.0) < 1e-6
if App.GuiUp:
    import FreeCADGui                                            # GUI-only lines go inside this guard
    FreeCADGui.SendMsgToActiveView("ViewFit")
else:
    assert box.ViewObject is None                                # no view object without a GUI
```

## Globals persist between calls

Two `execute_code` calls in a row. The first returned `WB_COUNT 1`, the second `WB_COUNT 2`: the variable, the imported
module and the function from the first call were still there.

```python
# run: live
import FreeCAD as App

WB_COUNT = 1


def wb_volume(name):
    return App.ActiveDocument.getObject(name).Shape.Volume


print("WB_COUNT", WB_COUNT)
```

```python
# run: live
WB_COUNT += 1                                       # fails with NameError in a fresh FreeCAD
print("WB_COUNT", WB_COUNT, "module still imported", App.Version()[:2])
del WB_COUNT, wb_volume                             # clean up what you made
```

## A timeout, then get_task_status

`execute_code` with `timeout=3` on code that slept 8 s returned at once with an error, not a result:

```text
code: GUI_DISPATCH_STUCK, mutation_outcome: still_running, task_id: <id>
"The task cannot be safely cancelled. Future GUI operations will fail immediately until it finishes"
```

`get_task_status(task_id)` then returned `state: timed_out_running`; `get_rpc_status` showed `gui_dispatch.state: stuck`
and `script_execution.state: busy`. Polled again after the code ended, `get_task_status` returned `state: done`,
`mutation_outcome: completed` and the output the code printed. Wait for `done` before sending the next GUI call.

## Rollback

Sent with `rollback=True` while the test document was the only one open, after a call that made a `Part::Box` named
`Box` in it. The call failed with `mutation_outcome:
rolled_back`; a following call found the document as it was (only `Box`, `Length` 10 mm) and `WB_SET_BEFORE` still set.
The same code without `rollback` left the added object in the document and reported `partial_or_unknown`.

```python
# run: live
import FreeCAD as App

doc = App.ActiveDocument                            # holds a Part::Box named Box, Length 10 mm
doc.addObject("Part::Cylinder", "ShouldVanish")
doc.Box.Length = 50
doc.recompute()
WB_SET_BEFORE = "a Python variable is not rolled back"
raise ValueError("deliberate failure")
```

A failing call returns the output printed before the error, under `Output before failure`.

## execute_code_headless

A script for the headless tool, which also runs under `freecadcmd`. Its files go under `tempfile.mkdtemp()`: the
process's working directory is the MCP server's, usually the project the session runs in.

```python
# run: headless
import os
import shutil
import tempfile

import FreeCAD as App
import Part

assert __name__ == "__main__" and not App.GuiUp
folder = tempfile.mkdtemp()
doc = App.newDocument("Heavy")
shape = Part.makeCylinder(5, 30).cut(Part.makeCylinder(2, 40, App.Vector(0, 0, -5)))
obj = doc.addObject("Part::Feature", "Tube")
obj.Shape = shape
doc.recompute()
volume = round(obj.Shape.Volume, 1)
print("built", volume)                                           # printed output is returned to the caller
path = os.path.join(folder, "heavy.FCStd")
doc.saveAs(path)                                                 # save the result; the caller then reloads it
shape.exportBrep(os.path.join(folder, "tube.brep"))
assert sorted(os.listdir(folder)) == ["heavy.FCStd", "tube.brep"]
App.closeDocument(doc.Name)
assert round(App.openDocument(path).Tube.Shape.Volume, 1) == volume
shutil.rmtree(folder)
```

Sent through the tool, it returned `Headless FreeCAD script finished (exit 0)` and the printed lines. A script that
ended in a segmentation fault returned `crashed with SIGSEGV (OCCT native crash; the GUI is unaffected)`, `returncode
-11`, `mutation_outcome: partial_or_unknown` and the lines it printed before the crash. The server writes the script to
a hidden cache folder in the home directory and starts it with `freecadcmd -c "exec(open(...).read())"`.

## Heavy geometry in the background

Sent to `execute_code_async`, with the test document open; `commit()` is injected by the server. `get_async_status`
returned `done` and `Mutation outcome: completed`, without the printed line; a following `execute_code` read
`WB_ASYNC_VOLUME` as 6429.2 and found the new object.

```python
# run: live
import FreeCAD as App
import Part

name = App.ActiveDocument.Name                      # read once; the work below touches no document
base = Part.makeBox(20, 20, 20)
holes = Part.makeCylinder(3, 40, App.Vector(10, 10, -10))
for i in range(4):
    holes = holes.fuse(Part.makeCylinder(2, 40, App.Vector(4 + 4 * i, 3, -10)))
cut = base.cut(holes).removeSplitter()               # slow, and safe to run in the background


def apply():                                        # runs on the GUI thread
    doc = App.getDocument(name)
    obj = doc.addObject("Part::Feature", "AsyncResult")
    obj.Shape = cut
    doc.recompute()
    return round(obj.Shape.Volume, 1)


WB_ASYNC_VOLUME = commit(apply)                     # read it later with execute_code
```

## Views

`get_view(view_name="Isometric", width=600, height=400, focus_object="AsyncResult")` returned a 600 × 400 image framed
on that object. The screenshot that `execute_code` returns fits the whole model in the named view, so a zoom made in the
code does not show in it. To keep a close-up, save it in the same call:

```python
# run: live
import os
import tempfile

import FreeCADGui as Gui

view = Gui.ActiveDocument.ActiveView
view.viewIsometric()
view.fitAll()
for _ in range(4):
    view.zoomIn()
WB_IMAGE = os.path.join(tempfile.mkdtemp(), "zoomed.png")
view.saveImage(WB_IMAGE, 800, 500, "Current")
print(WB_IMAGE)                                     # read the file, then delete its folder
```
