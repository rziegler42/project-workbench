---
name: freecad-macros
description: Use when writing or running FreeCAD macros: the macro file layout ending in a plain main() call, why a __main__ guard skips a .py file, the selection API in a GUI session, console messages, running a macro file from a script, and where FreeCAD looks for macros.
---

# FreeCAD macros

This skill is for macros in FreeCAD 26.3: Python files that FreeCAD runs, with or without a GUI. If FreeCAD or `freecadcmd` is not available, stop and tell the owner. The environment, the `GuiUp` guard, how `freecadcmd` starts a file and the table of removed APIs are in `freecad-python`, and scripted objects, commands and workbenches are in `freecad-gui-and-workbenches`. The advice was checked on FreeCAD 26.3.0: the blocks in `reference.md` marked `# run: headless` were run with `freecadcmd` and assert their results, and those marked `# run: live` were run in a GUI session through the MCP server.

## The layout of a macro

A macro is a Python file, usually named `Name.FCMacro`. Start it with a header comment (the macro's name, a description and a version), then the imports, then a guard for the GUI parts, then a `main()`, and end the file with a plain call to `main()`:

- Import `FreeCADGui` and the Qt modules only inside `if FreeCAD.GuiUp:`, so the same file also runs under `freecadcmd`.
- In `main()`, take `FreeCAD.ActiveDocument` and stop with an error message if it is `None`. The example run did exactly that, with no document, and then built its box once a document was open.
- Finish with `doc.recompute()` and a message.
- Call `main()` unconditionally on the last line. An `if __name__ == "__main__":` check works for a `.FCMacro` file, which `freecadcmd` runs as `__main__` (and the GUI's macro dialog the same way, read), but the same file saved as `.py` and started with `freecadcmd file.py` is imported under its own name, so the check is false and the macro does nothing, with no message and exit status 0.

## The selection API (needs a GUI session)

`FreeCADGui.Selection.getSelection()` gives the selected objects. `getSelectionEx()` gives each selected object with its `SubElementNames` (such as `Face1`) and `SubObjects`, and `object.getSubObject(name)` returns the sub-shape. `addSelection(obj)`, `addSelection(obj, "Face1")`, `removeSelection` and `clearSelection` change it. A class with `addSelection`, `removeSelection`, `setSelection` and `clearSelection` methods, registered with `Selection.addObserver`, is told about changes; remove it with `removeObserver` when done. Under `freecadcmd` the `FreeCADGui` module imports but has no `Selection`, so guard every selection line with `FreeCAD.GuiUp`.

## Console messages

`FreeCAD.Console.PrintMessage`, `PrintWarning`, `PrintError` and `PrintLog` write a line (end it with a newline). On 26.3 the console object exposes only `GetObservers` among its observer functions, so a class that merely defines a `receive` method registers nothing; do not rely on catching console output from a macro.

## Run a macro from a script

`runpy.run_path(path, run_name="__main__")` runs a macro file and returns its namespace. Give it an explicit path, run only a macro you trust, and do not build the path from text you did not write. In a GUI session `FreeCADGui.runCommand("Std_DlgMacroExecute")` opens the macro dialog, which is modal: never send it through a remote or automated session, where it blocks the GUI thread (read).

## Where FreeCAD looks

`FreeCAD.getUserMacroDir(True)` is the user's macro folder, `FreeCAD.getUserAppDataDir()` is the user data folder (a workbench of your own goes in a `Mod` folder inside it, which FreeCAD does not make for you, so check that it exists before writing to it), and `FreeCAD.getResourceDir()` is the system resource folder with its own `Mod`. Each call returned a folder that exists. Do not copy a macro or a workbench into the owner's folders without the owner's word.

## Common mistakes

| Mistake | Instead |
|---|---|
| Importing `FreeCADGui` at the top of a macro | Import it under `if FreeCAD.GuiUp:` |
| Assuming a document is open | Check `FreeCAD.ActiveDocument` and say so if it is `None` |
| Keeping the work under `if __name__ == "__main__":` in a file that may be saved as `.py` | End the file with a plain `main()` call |
| Running a macro from a path built from outside text | Use an explicit path to a macro you trust |
| Expecting a console observer to be registered by defining a class | It registers nothing; use the print calls |
| Opening the macro dialog from an automated session | It is modal; run the file with `runpy` instead |
| Writing into the owner's macro folder unasked | Ask first |
