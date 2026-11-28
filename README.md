# uChip

uChip controls microfluidic chips: draw a chip's valves on a canvas, connect them to serial solenoid-driver
devices, and run Python scripts that open and close them.

## Running from source

Requires Python 3.9 or newer (tested with 3.13).

```
pip install -r requirements.txt
python uChip.py                  # starts with an empty chip
python uChip.py my_chip.uchip    # opens a project
```

uChip loads its assets using paths relative to the working directory, so run it from the repository root.

Run the backend tests with `python tests/test_backend.py` (or `pytest tests`). They build their own sample
chip in a temporary folder and need no project files.

## Project files

Chip projects are saved as JSON (`.uchip`), with script and image paths relative to the project's folder, so
a project and its scripts can be kept together anywhere. Rig device settings are saved to `devices.json` in
the working directory.

Scripts use the API in `backend/ucscript.py` (`from ucscript import *`); the script editor shows its reference.

## Architecture

All of uChip's behavior lives in `backend/`, which has no GUI dependencies and could drive a command-line tool:
the chip is plain data (`chip.py`), edits are plain functions, and a `Session` holds an open chip with its
rig and compiled programs. `runner.py` runs programs on a background thread.

`gui/` only displays a session and calls backend functions. It refreshes every widget from the session on
one timer, so it always shows the current state, whether it was changed by the user, a running program or the rig.

## Project layout

```
uChip.py                Application entry point
requirements.txt        Python packages needed to run uChip
backend/                Everything that isn't GUI
  chip.py               Chip data model and edits (add, duplicate, remove, scripts)
  history.py            Undo and redo of chip edits
  project_file.py       Saving and loading projects as JSON
  json_io.py            JSON file helpers shared by project and rig settings files
  device.py             A serial solenoid-driver device (24 solenoids in three banks)
  rig.py                The connected devices and the solenoid states sent to them
  programs.py           Compiling and running program scripts
  session.py            An open chip with its rig and compiled programs
  runner.py             Runs the programs of a session's chip
  ucscript.py           Scripting API exposed to user scripts
  script_docs.py        Scripting reference read from ucscript's docstrings
gui/                    PySide6 front end
  app.py                Startup and the refresh timer
  main_window.py        Menus, toolbar, docks, file actions
  canvas/               Chip canvas (pan/zoom, selection, moving and resizing) and its items
  elements/             How valves, text, images and programs are shown and edited
  inspector.py          Side panel for editing the selected element
  parameter_editors.py  Editors for program parameter values
  rig_panel.py          Manual solenoid control and device settings
  runner_thread.py      Ticks the runner on a QThread
  script_browser.py     Choosing, importing and relocating scripts
  script_editor.py      Script editing window
  python_editor.py      Code editor widget
  widgets.py            Small shared GUI helpers
tests/                  Backend tests
assets/
  icons/                Application and toolbar icons
  docs/                 Scripting reference shown in the script editor
```
