# SPDX-License-Identifier: MIT
"""GUI smoke test: does the workbench load and activate in a real FreeCAD GUI, and does a
parametric split create and remove its pieces there (ADR-0017)?

Needs PuzzleSplit installed in FreeCAD's Mod directory (symlink to this repo). Runs offscreen:

    flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD tests/gui_smoke.py

Exit code: 0 = ok, 1 = failed. The GUI redirects print() to its report view, so the log is also
written to build/gui_smoke.log. Not part of run_tests.py, because it needs the GUI.
"""

import os
import sys
import traceback

import FreeCAD as App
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
    if ok:
        import Part
        from FreeCAD import Vector as V

        from puzzlesplit import make_split

        doc = App.newDocument("Smoke")
        box = doc.addObject("Part::Box", "Plate")
        box.Length, box.Width, box.Height = 300, 230, 2
        sketch = doc.addObject("Sketcher::SketchObject", "Seams")
        for x in (100, 200):
            sketch.addGeometry(Part.LineSegment(V(x, -10, 0), V(x, 240, 0)), False)
        split = make_split(box, [sketch], placement="even")
        doc.recompute()
        three = len(split.Pieces) == 3 and all(p.ViewObject for p in split.Pieces)
        sketch.delGeometry(1)
        doc.recompute()
        stale = [o.Name for o in doc.Objects if "Touched" in o.State or "Invalid" in o.State]
        log("split pieces: 3 ->", len(split.Pieces), "objects", len(doc.Objects), "stale", stale)
        ok = three and len(split.Pieces) == 2 and len(doc.Objects) == 5 and not stale
        doc.removeObject(split.Name)
        log("after delete:", [o.Name for o in doc.Objects], "base visible", box.Visibility)
        ok = ok and len(doc.Objects) == 2 and box.Visibility
        App.closeDocument(doc.Name)
except Exception:
    log(traceback.format_exc())
log("GUI SMOKE", "OK" if ok else "FAILED")
with open(LOG, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
sys.stdout.flush()
os._exit(0 if ok else 1)
