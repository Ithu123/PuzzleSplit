# SPDX-License-Identifier: MIT
"""GUI smoke test: does the workbench load and activate in a real FreeCAD GUI?

Needs PuzzleSplit installed in FreeCAD's Mod directory (symlink to this repo). Runs offscreen:

    flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD tests/gui_smoke.py

Exit code: 0 = ok, 1 = failed. The GUI redirects print() to its report view, so the log is also
written to build/gui_smoke.log. Not part of run_tests.py, because it needs the GUI.
"""

import os
import sys
import traceback

import FreeCADGui as Gui

NAME = "PuzzleSplitWorkbench"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "build", "gui_smoke.log")
os.makedirs(os.path.dirname(LOG), exist_ok=True)
lines = []


def log(*args):
    line = " ".join(str(a) for a in args)
    lines.append(line)
    print(line)


ok = False
try:
    available = Gui.listWorkbenches()
    log("workbench registered:", NAME in available)
    if NAME in available:
        Gui.activateWorkbench(NAME)
        active = Gui.activeWorkbench()
        log("active workbench:", type(active).__name__)
        ok = type(active).__name__ == NAME
except Exception:
    log(traceback.format_exc())
log("GUI SMOKE", "OK" if ok else "FAILED")
with open(LOG, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
sys.stdout.flush()
os._exit(0 if ok else 1)
