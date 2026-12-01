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


def _strip_gui(path, out):
    """A copy of ``path`` without GuiDocument.xml: what FreeCADCmd would have saved."""
    import zipfile

    with zipfile.ZipFile(path) as src, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            if item.filename != "GuiDocument.xml":
                dst.writestr(item, src.read(item.filename))


def test_headless_file():
    """ADR-0019: a file saved without the GUI gets its view providers when it is opened."""
    from puzzlesplit import make_coupon, make_split
    from puzzlesplit.gui import viewproviders as vp

    doc = App.newDocument("SmokeHeadless")
    box, sketch = plate(doc)
    make_split(box, [sketch], placement="even")
    make_coupon(doc, clearances=[0.2], engrave=False)
    doc.recompute()
    path = os.path.join(ROOT, "build", "gui_smoke_gui.FCStd")
    bare = os.path.join(ROOT, "build", "gui_smoke_headless.FCStd")
    doc.saveAs(path)
    App.closeDocument(doc.Name)
    _strip_gui(path, bare)
    doc = App.openDocument(bare)
    split = doc.getObject("PuzzleSplit")
    coupon = doc.getObject("Coupon")
    ok = (isinstance(split.ViewObject.Proxy, vp.ViewProviderSplit)
          and all(isinstance(p.ViewObject.Proxy, vp.ViewProviderPiece) for p in split.Pieces)
          and isinstance(coupon.ViewObject.Proxy, vp.ViewProviderCoupon))
    check("view providers for a file saved headless", ok,
          [type(getattr(o.ViewObject, "Proxy", None)).__name__ for o in doc.Objects])
    kids = [o.Name for o in split.ViewObject.Proxy.claimChildren()] if ok else []
    check("headless file: pieces nested", kids == [p.Name for p in split.Pieces], kids)
    if ok:
        # another document is active: the double-click must still edit the split's own
        other = App.newDocument("SmokeOther")
        App.setActiveDocument(other.Name)
        other_active = Gui.ActiveDocument.Document.Name == other.Name
        split.ViewObject.Proxy.doubleClicked(split.ViewObject)
        panel = _panel(split)
        gdoc = Gui.getDocument(doc.Name)
        check("headless file: double-click opens the panel", other_active and panel is not None
              and Gui.Control.activeDialog() and gdoc.getInEdit() is not None
              and gdoc.getInEdit().Object.Name == split.Name
              and Gui.getDocument(other.Name).getInEdit() is None)
        if panel is not None:
            panel.reject()
        App.closeDocument(other.Name)
    App.closeDocument(doc.Name)


def test_notification():
    """ADR-0019: warnings after a recompute are announced, also without the panel."""
    from puzzlesplit import make_split
    from puzzlesplit.gui import viewproviders as vp

    doc = App.newDocument("SmokeNotify")
    box, sketch = plate(doc)
    split = make_split(box, [sketch], placement="even")
    vp.last_notification = None
    doc.recompute()
    check("no notification without warnings", vp.last_notification is None,
          vp.last_notification)
    split.MaxPartSize = "50x50"
    doc.recompute()
    note = vp.last_notification
    check("notification: short popup, full list in the report view", note is not None
          and note[0] == split.Name and "3 warning" in note[1] and "\n" not in note[1]
          and note[2].count("does not fit") == 3, note)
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

    # the joint sketch follows the fields (ADR-0022); the checks use the 8 mm head of that time
    sk = panel.sketch
    stored = (split.JointWidth.Value, split.JointReach.Value, split.JointNeckWidth.Value)
    sk.grab()
    check("joint sketch drawn", sk.points and "Neck" in sk.caption and sk.paint_error is None
          and not sk.short_neck, sk.caption, sk.paint_error)
    panel.widgets["JointWidth"].setValue(8.0)
    panel.widgets["JointReach"].setValue(8.0)
    panel.widgets["JointNeckWidth"].setValue(4.0)
    sk.grab()
    check("joint sketch warns about a short neck (ADR-0025)", sk.short_neck
          and "Short neck" in sk.caption and sk.paint_error is None, sk.caption)
    panel.widgets["JointReach"].setValue(12.0)
    panel.widgets["JointNeckWidth"].setValue(2.5)
    sk.grab()
    check("joint sketch follows the fields", abs(sk.params.neck_width - 2.5) < 1e-9
          and "long" in sk.caption and not sk.short_neck and sk.paint_error is None
          and abs(split.JointNeckWidth.Value - stored[2]) < 1e-9, sk.caption, sk.paint_error)
    panel.widgets["JointReach"].setValue(7.0)
    panel.widgets["JointNeckWidth"].setValue(4.0)
    sk.grab()
    check("joint sketch: a short knob shows its real opening", "no effect" in sk.caption
          and sk.neck_label == "opening 5.3" and sk.paint_error is None,
          sk.caption, sk.neck_label, sk.paint_error)
    check("joint sketch says how far it locks (ADR-0023)",
          "Locks by 0.83 mm per side at 0.3 mm clearance" in sk.caption, sk.caption)
    panel.widgets["JointReach"].setValue(5.0)
    sk.grab()
    check("joint sketch shows a knob that cannot lock", "cannot lock" in sk.message
          and sk.paint_error is None, sk.message)
    panel.widgets["JointReach"].setValue(7.0)
    panel.widgets["JointNeckWidth"].setValue(9.0)
    sk.grab()
    check("joint sketch shows a bad neck", "neck_width" in sk.message and sk.paint_error is None,
          sk.message)
    panel.widgets["JointType"].setCurrentIndex(panel.widgets["JointType"].findData("Dovetail"))
    panel.widgets["JointReach"].setValue(6.0)
    sk.grab()
    check("joint sketch for a dovetail", sk.points and "tip" in sk.caption
          and not panel.widgets["JointNeckWidth"].isEnabled() and sk.paint_error is None,
          sk.caption, sk.paint_error)
    panel.widgets["JointType"].setCurrentIndex(panel.widgets["JointType"].findData("Jigsaw"))
    for prop, value in zip(("JointWidth", "JointReach", "JointNeckWidth"), stored):
        panel.widgets[prop].setValue(value)

    # an impossible value: nothing is written, the panel says why at the top
    panel.widgets["Clearance"].setValue(3.0)
    refused = panel.apply() is False
    check("bad value is not applied", refused and abs(split.Clearance.Value - 0.3) < 1e-9
          and not stale(doc), split.Clearance)
    check("bad value is shown and marked", not panel.error.isHidden()
          and "Clearance" in panel.error.text() and panel.marked is panel.widgets["Clearance"],
          panel.error.text())
    check("bad value keeps the panel open", panel.accept() is False
          and Gui.Control.activeDialog())
    panel.widgets["Clearance"].setValue(0.3)
    panel.apply()
    check("good value clears the message", panel.error.isHidden() and panel.marked is None)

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
    """Coupon command opens its panel (ADR-0026): series, thickness, OK, Cancel, edit."""
    from puzzlesplit import make_coupon, make_split
    from puzzlesplit.gui import viewproviders as vp
    from puzzlesplit.gui.task_coupon import CouponTaskPanel

    doc = App.newDocument("SmokeCoupon")
    Gui.Selection.clearSelection()
    Gui.runCommand("PuzzleSplit_Coupon")
    coupon = next((o for o in doc.Objects if o.Name.startswith("Coupon")), None)
    panel = _panel(coupon) if coupon is not None else None
    check("coupon command opens its panel at once, nothing computed yet", coupon is not None
          and isinstance(coupon.ViewObject.Proxy, vp.ViewProviderCoupon)
          and isinstance(panel, CouponTaskPanel) and Gui.Control.activeDialog()
          and coupon.Shape.isNull() and panel.status.text().startswith("Not made yet"),
          coupon.State if coupon else None)
    w = panel.widgets
    check("coupon panel shows the default series",
          (w["From"].value(), w["To"].value(), w["Step"].value()) == (0.0, 0.1, 0.02)
          and panel.preview.text().startswith("6 pairs") and panel.sketch.paint_error is None,
          panel.preview.text())
    w["To"].setValue(0.2)
    w["Step"].setValue(0.05)
    w["Thickness"].setValue(3.5)
    check("coupon panel preview follows the fields",
          panel.preview.text() == "5 pairs: 0.00, 0.05, 0.10, 0.15, 0.20", panel.preview.text())
    applied = panel.apply()
    check("coupon panel writes series and thickness", applied
          and list(coupon.Clearances) == [0.0, 0.05, 0.1, 0.15, 0.2]
          and abs(coupon.Thickness.Value - 3.5) < 1e-9 and len(coupon.Shape.Solids) == 10
          and not stale(doc), list(coupon.Clearances), panel.status.text())
    w["Step"].setValue(0.01)
    w["To"].setValue(0.5)
    check("coupon panel refuses too many pairs and marks Step", panel.apply() is False
          and panel.marked is w["Step"] and not panel.error.isHidden()
          and len(coupon.Clearances) == 5, panel.error.text())
    w["To"].setValue(0.2)
    w["Step"].setValue(0.05)
    w["JointWidth"].setValue(8.0)
    w["JointNeckWidth"].setValue(4.0)
    check("coupon panel warns about a short neck", panel.sketch.short_neck, panel.sketch.caption)
    w["JointWidth"].setValue(6.0)
    w["JointNeckWidth"].setValue(3.0)
    check("coupon OK closes and keeps it", panel.accept() and not Gui.Control.activeDialog()
          and doc.getObject(coupon.Name) is not None and not stale(doc))

    coupon.ViewObject.Proxy.doubleClicked(coupon.ViewObject)
    panel = _panel(coupon)
    check("double-click opens the coupon panel", isinstance(panel, CouponTaskPanel)
          and (panel.widgets["From"].value(), panel.widgets["To"].value(),
               panel.widgets["Step"].value()) == (0.0, 0.2, 0.05)
          and abs(panel.widgets["Thickness"].value() - 3.5) < 1e-9)
    panel.widgets["Thickness"].setValue(5.0)
    panel.widgets["Step"].setValue(0.1)
    panel.apply()
    panel.reject()
    check("Cancel restores the coupon", abs(coupon.Thickness.Value - 3.5) < 1e-9
          and len(coupon.Clearances) == 5 and not Gui.Control.activeDialog()
          and not stale(doc), coupon.Thickness, list(coupon.Clearances))

    before = {o.Name for o in doc.Objects}
    Gui.runCommand("PuzzleSplit_Coupon")
    new = [o for o in doc.Objects if o.Name not in before]
    if new:
        _panel(new[0]).reject()
    check("Cancel on a new coupon removes it", len(new) == 1 and not Gui.Control.activeDialog()
          and {o.Name for o in doc.Objects} == before, [o.Name for o in doc.Objects])

    custom = make_coupon(doc, clearances=[0.0, 0.03, 0.1], engrave=False)
    doc.recompute()
    vp.edit(custom)
    panel = _panel(custom)
    keep = not panel.custom_note.isHidden() and panel.clearances() == (0.0, 0.03, 0.1)
    panel.widgets["Thickness"].setValue(4.0)
    check("a script's list is kept unless the series changes", keep and panel.accept()
          and list(custom.Clearances) == [0.0, 0.03, 0.1]
          and abs(custom.Thickness.Value - 4.0) < 1e-9, list(custom.Clearances))

    box, sketch = plate(doc)
    split = make_split(box, [sketch], joint="dovetail", joint_width=10, joint_reach=6)
    doc.recompute()
    before = {o.Name for o in doc.Objects}
    Gui.Selection.clearSelection()
    Gui.Selection.addSelection(split.Pieces[1])   # what a click in the 3D view selects
    Gui.runCommand("PuzzleSplit_Coupon")
    new = [o for o in doc.Objects if o.Name not in before and o.Name.startswith("Coupon")]
    check("coupon takes the joint of a selected piece", len(new) == 1
          and new[0].JointType == "Dovetail" and abs(new[0].JointWidth.Value - 10) < 1e-9
          and _panel(new[0]).widgets["JointType"].currentData() == "Dovetail",
          [(o.Name, o.JointType) for o in new])
    if new:
        closed = _panel(new[0]).accept() and not Gui.Control.activeDialog()
        check("OK without Apply makes the coupon", closed and len(new[0].Shape.Solids) == 12
              and not stale(doc), new[0].State)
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
                 test_headless_file, test_notification, test_split_command_and_panel,
                 test_coupon_command):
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
