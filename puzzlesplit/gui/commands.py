# SPDX-License-Identifier: MIT
"""Workbench commands: Split and Coupon (FR-60, SPEC Q5, ADR-0019)."""

import FreeCAD as App
import FreeCADGui as Gui

from puzzlesplit.feature import inputs_from_selection, make_coupon, make_split, split_of

from . import viewproviders
from .resources import icon_path

translate = App.Qt.translate
QT_TRANSLATE_NOOP = App.Qt.QT_TRANSLATE_NOOP

SPLIT = "PuzzleSplit_Split"
COUPON = "PuzzleSplit_Coupon"

# Command names shown in the workbench toolbar and menu, in order.
TOOLBAR = [SPLIT, COUPON]
MENU = [SPLIT, COUPON]


def _message(title, text):
    from PySide import QtWidgets

    QtWidgets.QMessageBox.warning(Gui.getMainWindow(), title, text)


class SplitCommand:
    """Select the solid and the seam sketch(es), create a split and open its task panel."""

    def GetResources(self):
        return {
            "Pixmap": icon_path("Split.svg"),
            "MenuText": QT_TRANSLATE_NOOP("PuzzleSplit_Split", "Split into puzzle pieces"),
            "ToolTip": QT_TRANSLATE_NOOP(
                "PuzzleSplit_Split",
                "Split a plate-like solid into interlocking pieces along the seams drawn in "
                "sketches.\nSelect the solid and the seam sketch(es) first."),
        }

    def IsActive(self):
        return App.ActiveDocument is not None

    def Activated(self):
        objects = [s.Object for s in Gui.Selection.getSelectionEx()]
        try:
            base, sketches = inputs_from_selection(objects)
        except ValueError as exc:
            _message(translate("PuzzleSplit", "Split into puzzle pieces"),
                     translate("PuzzleSplit", str(exc)))
            return
        doc = base.Document
        visible = {o.Name: bool(o.Visibility) for o in [base] + sketches}
        doc.openTransaction("Create split")
        try:
            split = make_split(base, sketches)
        except Exception as exc:   # noqa: BLE001 - shown to the user
            doc.abortTransaction()
            _message(translate("PuzzleSplit", "Split into puzzle pieces"), str(exc))
            return
        doc.recompute()
        viewproviders.attach(split)
        split.ViewObject.Proxy.creating = visible
        Gui.Selection.clearSelection()
        viewproviders.edit(split)


class CouponCommand:
    """Create a clearance coupon; with a split selected, with that split's joint."""

    def GetResources(self):
        return {
            "Pixmap": icon_path("Coupon.svg"),
            "MenuText": QT_TRANSLATE_NOOP("PuzzleSplit_Coupon", "Clearance coupon"),
            "ToolTip": QT_TRANSLATE_NOOP(
                "PuzzleSplit_Coupon",
                "Create small test pieces that join with one joint at several clearances.\n"
                "Print them to find the clearance that fits your printer. A panel sets the "
                "range, step and thickness. With a split or one of its pieces selected, the "
                "coupon uses that split's joint."),
        }

    def IsActive(self):
        return App.ActiveDocument is not None

    def Activated(self):
        doc = App.ActiveDocument
        # a click in the 3D view selects a piece, not the split: take the piece's split
        like = next((split_of(s.Object) for s in Gui.Selection.getSelectionEx()
                     if split_of(s.Object) is not None), None)
        # The transaction stays open: the panel's OK commits it, Cancel removes the coupon.
        # Not computed here: that takes seconds; Apply or OK makes the pairs (ADR-0026).
        doc.openTransaction("Create coupon")
        try:
            coupon = make_coupon(doc, like=like)
            _place_beside_model(doc, coupon)
        except Exception as exc:   # noqa: BLE001 - shown to the user
            doc.abortTransaction()
            _message(translate("PuzzleSplit", "Clearance coupon"), str(exc))
            return
        source = like.Label if like is not None else translate("PuzzleSplit", "the defaults")
        App.Console.PrintMessage(translate(
            "PuzzleSplit", "Clearance coupon: {} joint {:g} mm wide, reach {:g} mm, from {}.\n")
            .format(coupon.JointType, coupon.JointWidth.Value, coupon.JointReach.Value, source))
        viewproviders.attach(coupon)
        coupon.ViewObject.Proxy.creating = True
        Gui.Selection.clearSelection()
        viewproviders.edit(coupon)   # ADR-0026: range, step and thickness before printing


def _place_beside_model(doc, coupon):
    """Put the coupon to the right of everything visible, so it does not hide the model."""
    xmax, ymin = None, 0.0
    for o in doc.Objects:
        shape = getattr(o, "Shape", None)
        if o is coupon or shape is None or shape.isNull() or not o.Visibility:
            continue
        bb = shape.BoundBox
        if bb.isValid():
            xmax = bb.XMax if xmax is None else max(xmax, bb.XMax)
            ymin = min(ymin, bb.YMin)
    if xmax is not None:
        coupon.Placement = App.Placement(App.Vector(xmax + 20.0, ymin, 0), App.Rotation())


def register():
    """Register all commands with FreeCADGui."""
    viewproviders.install()
    Gui.addCommand(SPLIT, SplitCommand())
    Gui.addCommand(COUPON, CouponCommand())
