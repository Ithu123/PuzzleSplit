# SPDX-License-Identifier: MIT
"""GUI smoke test in a real FreeCAD GUI (offscreen): workbench, commands, view providers,
task panel and coupon (M4, ADR-0017, ADR-0019, ADR-0020).

Needs PuzzleSplit installed in FreeCAD's Mod directory (symlink to this repo). Runs offscreen:

    flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD tests/gui_smoke.py

Exit code: 0 = ok, 1 = failed. The GUI redirects print() to its report view, so the log is also
written to build/gui_smoke.log. Not part of run_tests.py, because it needs the GUI. It cannot
see what is drawn; docs/testing-gui.md lists what the owner checks by eye.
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
failures = []


def log(*args):
    line = " ".join(str(a) for a in args)
    lines.append(line)
    print(line)


def check(name, condition, *details):
    log("ok  " if condition else "FAIL", name, *details)
    if not condition:
        failures.append(name)


def plate(doc, name="Plate", seams_x=(100, 200)):
    import Part
    from FreeCAD import Vector as V

    box = doc.addObject("Part::Box", name)
    box.Length, box.Width, box.Height = 300, 230, 2
    sketch = doc.addObject("Sketcher::SketchObject", name + "Seams")
    for x in seams_x:
        sketch.addGeometry(Part.LineSegment(V(x, -10, 0), V(x, 240, 0)), False)
    doc.recompute()
    return box, sketch


def stale(doc):
    return [o.Name for o in doc.Objects if "Touched" in o.State or "Invalid" in o.State]


def test_workbench():
    available = Gui.listWorkbenches()
    check("workbench registered", NAME in available)
    Gui.activateWorkbench(NAME)
    check("workbench active", type(Gui.activeWorkbench()).__name__ == NAME)
    commands = Gui.listCommands()
    check("commands registered", "PuzzleSplit_Split" in commands
          and "PuzzleSplit_Coupon" in commands)


def test_pieces_follow_split():
    """ADR-0017 in the GUI: pieces created, removed, and the inputs shown again."""
    from puzzlesplit import make_split

    doc = App.newDocument("SmokePieces")
    box, sketch = plate(doc)
    split = make_split(box, [sketch], placement="even")
    doc.recompute()
    three = len(split.Pieces) == 3 and all(p.ViewObject for p in split.Pieces)
    sketch.delGeometry(1)
    doc.recompute()
    check("pieces 3 -> 2", three and len(split.Pieces) == 2 and len(doc.Objects) == 5
          and not stale(doc), len(split.Pieces), stale(doc))
    doc.removeObject(split.Name)
    check("delete split shows inputs", len(doc.Objects) == 2 and box.Visibility)
    App.closeDocument(doc.Name)


def test_view_providers():
    """ADR-0019: view providers, nesting and warning colours (FR-43)."""
    from puzzlesplit import make_split
    from puzzlesplit.gui import viewproviders as vp

    doc = App.newDocument("SmokeView")
    box, sketch = plate(doc)
    split = make_split(box, [sketch], placement="even")
    doc.recompute()
    check("split view provider", isinstance(split.ViewObject.Proxy, vp.ViewProviderSplit))
    check("piece view providers",
          all(isinstance(p.ViewObject.Proxy, vp.ViewProviderPiece) for p in split.Pieces))
    kids = [o.Name for o in split.ViewObject.Proxy.claimChildren()]
    check("pieces nested under split", kids == [p.Name for p in split.Pieces], kids)

    normal = tuple(split.Pieces[0].ViewObject.ShapeColor)[:3]
    split.MaxPartSize = "50x50"
    doc.recompute()
    warned = [vp._close(p.ViewObject.ShapeColor, vp.WARNING_COLOUR) for p in split.Pieces]
    check("warning pieces coloured", all(warned) and all(p.Warnings for p in split.Pieces),
          warned)
    split.MaxPartSize = ""
    doc.recompute()
    back = [vp._close(p.ViewObject.ShapeColor, normal) for p in split.Pieces]
    check("colour restored without warnings", all(back), back)

    path = os.path.join(ROOT, "build", "gui_smoke_view.FCStd")
    split.MaxPartSize = "50x50"
    doc.recompute()
    doc.saveAs(path)
    App.closeDocument(doc.Name)
    doc = App.openDocument(path)
    split = next(o for o in doc.Objects if o.Name.startswith("PuzzleSplit"))
    ok = (isinstance(split.ViewObject.Proxy, vp.ViewProviderSplit)
          and all(isinstance(p.ViewObject.Proxy, vp.ViewProviderPiece) for p in split.Pieces))
    check("view providers after reopen", ok)
    split.MaxPartSize = ""
    doc.recompute()
    back = [vp._close(p.ViewObject.ShapeColor, normal) for p in split.Pieces]
    check("colour restored after reopen", all(back), back)
    App.closeDocument(doc.Name)


def _panel(split):
    return split.ViewObject.Proxy.panel


def test_split_command_and_panel():
    """Split command, task panel Apply/OK, table, Cancel on create and on edit."""
    from PySide import QtWidgets

    from puzzlesplit.gui import task_split

    doc = App.newDocument("SmokePanel")
    box, sketch = plate(doc)
    Gui.Selection.clearSelection()
    Gui.Selection.addSelection(box)
    Gui.Selection.addSelection(sketch)
    Gui.runCommand("PuzzleSplit_Split")
    split = next((o for o in doc.Objects if o.Name.startswith("PuzzleSplit")), None)
    check("split command creates a split", split is not None)
    if split is None:
        return
    panel = _panel(split)
    check("panel open in edit mode", panel is not None and Gui.Control.activeDialog()
          and Gui.ActiveDocument.getInEdit() is not None)
    check("panel table has one row per seam", panel.table.rowCount() == 2,
          panel.table.rowCount())
    check("panel shows result", "3" in panel.status.text(), panel.status.text())

    panel.widgets["Clearance"].setValue(0.3)
    combo = panel.table.cellWidget(0, 1)
    combo.setCurrentIndex(combo.findData("manual"))
    panel.table.item(0, 3).setText("40 (100, 190, 0)")
    buttons = panel.getStandardButtons()
    apply = task_split._int(QtWidgets.QDialogButtonBox.Apply)
    check("panel has Apply", buttons & apply == apply)
    panel.clicked(apply)
    check("apply writes properties", abs(split.Clearance.Value - 0.3) < 1e-9
          and list(split.SeamOptions) == ["0: manual 40 (100, 190, 0)"],
          split.Clearance, list(split.SeamOptions))
    check("apply recomputes", not stale(doc) and len(split.Pieces) == 3, stale(doc))

    panel.table.item(1, 3).setText("40 foo")
    check("bad positions keep the panel open", panel.accept() is False
          and Gui.Control.activeDialog(), panel.status.text())
    panel.table.item(1, 3).setText("")
    check("accept closes", panel.accept() and not Gui.Control.activeDialog()
          and Gui.ActiveDocument.getInEdit() is None)

    # edit, then cancel: the change is undone
    Gui.ActiveDocument.setEdit(split.Name, 0)
    panel = _panel(split)
    panel.widgets["Clearance"].setValue(0.5)
    panel.apply()
    changed = abs(split.Clearance.Value - 0.5) < 1e-9
    panel.reject()
    check("cancel undoes the edit", changed and abs(split.Clearance.Value - 0.3) < 1e-9
          and not Gui.Control.activeDialog() and not stale(doc), split.Clearance,
          doc.UndoNames)

    # create, then cancel: the split is gone and the inputs are visible again
    box2, sketch2 = plate(doc, "Other")
    Gui.Selection.clearSelection()
    Gui.Selection.addSelection(box2)
    Gui.Selection.addSelection(sketch2)
    before = {o.Name for o in doc.Objects}
    Gui.runCommand("PuzzleSplit_Split")
    new = [o for o in doc.Objects if o.Name not in before]
    split2 = next((o for o in new if o.Name.startswith("PuzzleSplit")), None)
    check("second split created", split2 is not None and len(new) == 4, [o.Name for o in new])
    if split2 is not None:
        _panel(split2).reject()
        check("cancel on create removes the split",
              {o.Name for o in doc.Objects} == before and box2.Visibility
              and sketch2.Visibility and not Gui.Control.activeDialog(),
              [o.Name for o in doc.Objects], box2.Visibility, sketch2.Visibility)
    Gui.Selection.clearSelection()
    Gui.Selection.addSelection(box2)
    Gui.runCommand("PuzzleSplit_Split")   # no sketch: a message box, nothing created
    check("command refuses a bad selection", {o.Name for o in doc.Objects} == before)
    App.closeDocument(doc.Name)


def test_coupon_command():
    from puzzlesplit.gui import viewproviders as vp

    doc = App.newDocument("SmokeCoupon")
    Gui.runCommand("PuzzleSplit_Coupon")
    coupon = next((o for o in doc.Objects if o.Name.startswith("Coupon")), None)
    check("coupon command", coupon is not None and len(coupon.Shape.Solids) == 12
          and isinstance(coupon.ViewObject.Proxy, vp.ViewProviderCoupon) and not stale(doc))
    App.closeDocument(doc.Name)


def _dismiss_message_boxes():
    """The refused selection opens a modal message box; close it from a timer."""
    from PySide import QtCore, QtWidgets

    def close():
        for w in QtWidgets.QApplication.topLevelWidgets():
            if isinstance(w, QtWidgets.QMessageBox) and w.isVisible():
                log("message box:", w.text().replace("\n", " "))
                w.accept()
    timer = QtCore.QTimer()
    timer.timeout.connect(close)
    timer.start(200)
    return timer


try:
    _timer = _dismiss_message_boxes()
    for test in (test_workbench, test_pieces_follow_split, test_view_providers,
                 test_split_command_and_panel, test_coupon_command):
        try:
            test()
        except Exception:
            failures.append(test.__name__)
            log("FAIL", test.__name__, traceback.format_exc())
except Exception:
    failures.append("setup")
    log(traceback.format_exc())
log("GUI SMOKE", "FAILED: " + ", ".join(failures) if failures else "OK")
with open(LOG, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines) + "\n")
sys.stdout.flush()
os._exit(1 if failures else 0)
