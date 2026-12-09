---
name: freecad-mcp
description: Use when driving a live FreeCAD session through the freecad-mcp server tools: choosing execute_code, execute_code_async or execute_code_headless, timeouts, get_task_status, rollback, views, and testing a script headless first.
---

# FreeCAD through the MCP server

Before the first FreeCAD call, load `freecad-python` (its table names the other skills a task needs), and, when the task builds a model from a sketch, `freecad-sketcher` and `freecad-partdesign`; this skill covers only the tools. This skill is for using FreeCAD 26.3 through the open-source `freecad-mcp` server and its FreeCAD addon, version 0.1.33, whose tools appear in the session only when the server is connected to a running FreeCAD. If those tools are not available, stop and tell the owner; do not try to set the server up, write any client configuration or fetch anything. Everything below was run against server and addon 0.1.33 on FreeCAD 26.3.0, except what is marked (read), which comes from the tools' own descriptions or the messages they return and was not tested itself. Tools can change in a later version, so check the tools the session lists and the `version_check` field of `get_rpc_status`. The environment is in `freecad-python`, and viewing a result is in `freecad-image-to-model`. The calls and their results are in `reference.md`.

## Before you start

Call `get_rpc_status` and `list_documents` first. A healthy server reports `gui_dispatch.state` as `healthy`, `version_check` as `ok`, the addon version, and `script_execution.namespace_lifetime` as `FreeCAD process`. Work in a document of your own, check at the top of each call that it is the active one, and never save, close or change a document you did not open.

## Choose the tool

- **`execute_code`** runs Python on FreeCAD's GUI thread, so it can touch the document, the view and the selection. It returns the printed output and, by default, a screenshot in the view you name. Set `include_screenshot=False` when the code does not change how the model looks. A failing call returns the error and the output printed before it.
- **`execute_code_headless`** runs a complete script in a separate `freecadcmd` process on the machine of the MCP server. Use it for geometry that can crash or block FreeCAD: helical threads, lofts and sweeps, booleans with many faces. A native crash ends only that process and is reported with its signal, as in `crashed with SIGSEGV` and return code -11, together with the output printed so far. The script runs as `__main__` and shares nothing with `execute_code`: import `FreeCAD` and `Part` in it, open documents from disk, print progress, and save the result with `doc.saveAs` or `Shape.exportBrep`. Its working directory is the MCP server's, which is usually the project the session runs in, so give every file an absolute path, for example under `tempfile.mkdtemp()`. If the document is open in the GUI, call `reload_document` to show the result (read).
- **`execute_code_async`** runs Python in a background thread and returns a job id at once. Use it only for a long computation on shapes. It must not call `FreeCADGui`, touch the view or selection, create or edit objects, change properties, recompute or save (read: writing from that thread can freeze FreeCAD's event loop until it is restarted). Hand every write to the GUI thread through the injected `commit(fn)`, which returns `fn`'s result. `get_async_status` reported `done` and no printed output; the start message says the output goes to FreeCAD's report view, and the tool's description adds `running` and `failed` with the error (read). Store a result in a global and read it with `execute_code`.

## The namespace persists

Globals set in one `execute_code` or `execute_code_async` call are there in the next, until FreeCAD exits: a variable, an imported module and a function all survive, and so does a stale value from an earlier task. Give your globals distinctive names, set each before you use it, and delete them when you finish. Only one script runs at a time; a second one that overlaps returns `SCRIPT_BUSY` without starting (read).

## Timeouts and get_task_status

`execute_code` has a 90 s budget; pass `timeout` (at most 1800 s) for slow work such as importing a large STEP assembly. When the budget runs out, the call fails with `GUI_DISPATCH_STUCK` and a `task_id`, while the code keeps running on the GUI thread and other GUI calls fail until it ends. Do not retry. Poll `get_task_status(task_id)`: it reports `timed_out_running` while the code runs, then `done` with the late result and its output. `get_rpc_status` answers throughout and shows the state as `stuck`, with the operation that is running.

## Rollback

`rollback=True` runs the code as one transaction in every open document. When the code fails, the changes FreeCAD records for undo are reverted and the result says `rolled_back`. A Python variable set before the failure kept its value; the result adds that files and view settings are not restored either (read). Without it a failure keeps whatever the code changed before the error, reported as `partial_or_unknown`. Because it spans every open document, use it only when `list_documents` shows that yours is the only one open, and finish any pending transaction first (read).

## Test a script headless first

Test an unfamiliar call under `freecadcmd` or `execute_code_headless` before running it in the live session. Guard the GUI lines with `if FreeCAD.GuiUp:`: `GuiUp` is 1 in `execute_code`, and 0 under `freecadcmd` or `execute_code_headless`, where `ViewObject` is `None`.

## Keep the GUI thread free (read)

Never open a modal dialog with `exec()` from `execute_code`; it blocks the GUI thread until someone closes it. Use a task panel (see `freecad-gui-and-workbenches`). `run_fem_analysis` runs the solver on the GUI thread and blocks every other GUI call while it runs; building the analysis by script is in `freecad-fem`.

## Views

`get_view` returns a screenshot of the active view without running code. Its views are Isometric, Front, Top, Right, Back, Left, Bottom, Dimetric and Trimetric (read; Isometric and Front were run), and it takes an optional `width`, `height` and `focus_object`, which frames the object you name. The screenshot that `execute_code` returns sets the view you name and fits the whole model, so a zoom made in the same code does not show in it. For a close-up, set the camera and call `ActiveView.saveImage(path, width, height, "Current")` in one call, then read the file. Choose the view that matches the reference when you compare a model with an image.

## Credentials

If the addon has an authentication token, the server needs it; `get_rpc_status` shows whether authentication is required. Never put a token in a command line, a file in the project or a message; the server reads it from the `FREECAD_MCP_TOKEN` environment variable (read; the run had no token), which other users cannot see in a process list the way they can see arguments. Setting it up is the owner's.

## When the headless tool fails at once

If every `execute_code_headless` call fails with `Permission denied` on its script, FreeCAD is most likely a snap build: its `freecad.cmd` cannot read the hidden folder in the home directory where the server writes the script (see `freecad-python`; seen with a 26.3 release candidate snap). Tell the owner; the fix is a FreeCAD build without that confinement, such as the AppImage. Until then, test with `freecad.cmd -c` and short code, or in the live session.

## Common mistakes

| Mistake | Instead |
|---|---|
| Writing to a document from `execute_code_async` | Hand the write to `commit(fn)` |
| A long job in `execute_code` with the default budget | Pass `timeout`, or use the background or headless tool |
| Retrying after a timeout | Poll `get_task_status` until it says `done` |
| Trusting a global from an earlier call | Set it in this call, with a distinctive name |
| `rollback=True` with other documents open | Use it only when yours is the only document open |
| A relative path in a headless script | An absolute path under `tempfile.mkdtemp()` |
| Expecting `execute_code_headless` to see the open document | It starts fresh; open the file from disk |
| Zooming in code and expecting the returned screenshot to show it | `saveImage` in the same call |
| A modal dialog from `execute_code` | Use a task panel |
| A token on a command line | The environment variable |
