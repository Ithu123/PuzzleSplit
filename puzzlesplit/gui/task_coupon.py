# SPDX-License-Identifier: MIT
"""Task panel to make and edit a clearance coupon (FR-60, ADR-0026).

The joint with its drawing, the clearance series as *From*, *To* and *Step*, the thickness and
the engraving. Like the split's panel (ADR-0019): *Apply* recomputes and keeps the panel open,
*OK* closes it, *Cancel* undoes everything since the panel opened (for a new coupon: the
coupon itself).
"""

import time
from dataclasses import replace

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtGui, QtWidgets

from puzzlesplit.core import ParamError, SplitParams
from puzzlesplit.core.coupon import CouponParams, MIN_STEP, clearance_series, series_of
from puzzlesplit.feature import properties as props
from puzzlesplit.feature.coupon import JOINT_FIELDS, JOINT_TYPES

from .joint_sketch import JointSketch
from .resources import icon_path
from .task_split import BANNER_STYLE, ENUM_TEXT, ERROR_STYLE, LABELS, LENGTH, RANGES, _int

translate = App.Qt.translate
SERIES = ("From", "To", "Step")       # panel fields of the clearance series
SERIES_FIELD = {"start": "From", "stop": "To", "step": "Step", "clearances": "To",
                "clearance": "To", "thickness": "Thickness"}


def tr(text):
    return translate("PuzzleSplit", text)


def _values_text(values):
    return ", ".join(f"{c:.2f}" for c in values)


class CouponTaskPanel:
    """``creating``: True for a coupon the command has just made (Cancel removes it)."""

    def __init__(self, coupon, creating=False):
        self.coupon = coupon
        self.doc = coupon.Document
        self.creating = creating
        self.made = not creating    # a new coupon is computed on the first Apply or OK
        if not creating:
            self.doc.openTransaction("Edit coupon")
        self.widgets = {}
        self.marked = None
        self.custom = None          # a list made by a script, kept until the series is changed
        self.series_touched = False
        self._loading = False

        joint, series, coupon_box = (self._box(tr("Joint")), self._box(tr("Clearances")),
                                     self._box(tr("Coupon")))
        self.error = QtWidgets.QLabel()   # bad input: shown at the top
        self.error.setWordWrap(True)
        self.error.setStyleSheet(BANNER_STYLE)
        self.error.setVisible(False)
        joint.layout().addRow(self.error)
        for name, prop, ptype, _group, tip in props.PARAMS:
            if name in JOINT_FIELDS:
                self._joint_field(joint, prop, ptype, tip)
        self.sketch = JointSketch()
        joint.layout().addRow(self.sketch)

        hint = QtWidgets.QLabel(tr(
            "One pair per clearance, from the first to the last value in equal steps. Print "
            "them and use the smallest clearance that still goes together."))
        hint.setWordWrap(True)
        series.layout().addRow(hint)
        for prop, label in (("From", tr("From")), ("To", tr("To")), ("Step", tr("Step"))):
            w = QtWidgets.QDoubleSpinBox()
            w.setDecimals(2)
            w.setSingleStep(0.01)
            w.setRange(MIN_STEP if prop == "Step" else 0.0, 2.0)
            w.setSuffix(" mm")
            series.layout().addRow(label, w)
            self.widgets[prop] = w
        self.preview = QtWidgets.QLabel()   # "6 pairs: 0.00, 0.02, …"
        self.preview.setWordWrap(True)
        series.layout().addRow(self.preview)
        self.custom_note = QtWidgets.QLabel()
        self.custom_note.setWordWrap(True)
        self.custom_note.setVisible(False)
        series.layout().addRow(self.custom_note)

        w = QtWidgets.QDoubleSpinBox()
        w.setRange(0.1, 100.0)
        w.setSingleStep(0.5)
        w.setDecimals(LENGTH[3])
        w.setSuffix(LENGTH[4])
        tip = coupon.getDocumentationOfProperty("Thickness")
        w.setToolTip(tip)
        coupon_box.layout().addRow(tr("Thickness"), w)
        self.widgets["Thickness"] = w
        w = QtWidgets.QCheckBox(tr("Engrave the clearance on both halves"))
        w.setToolTip(coupon.getDocumentationOfProperty("Engrave"))
        coupon_box.layout().addRow(w)
        self.widgets["Engrave"] = w
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        coupon_box.layout().addRow(self.status)

        self.form = [joint, series, coupon_box]
        for prop in ("JointWidth", "JointReach", "JointNeckWidth", "DovetailAngle") + SERIES:
            self.widgets[prop].valueChanged.connect(self._changed)
        self.widgets["JointType"].currentIndexChanged.connect(self._changed)
        for prop in SERIES:
            self.widgets[prop].valueChanged.connect(self._series_changed)
        self._load()

    # --- building -----------------------------------------------------------------------
    @staticmethod
    def _box(title):
        w = QtWidgets.QWidget()
        w.setWindowTitle(title)
        w.setWindowIcon(QtGui.QIcon(icon_path("Coupon.svg")))
        QtWidgets.QFormLayout(w)
        return w

    def _joint_field(self, box, prop, ptype, tip):
        if ptype == "App::PropertyEnumeration":
            w = QtWidgets.QComboBox()
            for value in JOINT_TYPES:
                w.addItem(tr(ENUM_TEXT.get(value, value)), value)
        else:
            lo, hi, step, decimals, suffix = RANGES.get(prop, LENGTH)
            w = QtWidgets.QDoubleSpinBox()
            w.setRange(lo, hi)
            w.setSingleStep(step)
            w.setDecimals(decimals)
            w.setSuffix(suffix)
        w.setToolTip(tip)
        label = QtWidgets.QLabel(tr(LABELS.get(prop, prop)))
        label.setToolTip(tip)
        box.layout().addRow(label, w)
        self.widgets[prop] = w

    # --- object -> panel ------------------------------------------------------------------
    def _load(self):
        self._loading = True
        obj = self.coupon
        for _n, prop, *_ in props.PARAMS:
            if prop in self.widgets:
                w = self.widgets[prop]
                value = getattr(obj, prop)
                if isinstance(w, QtWidgets.QComboBox):
                    w.setCurrentIndex(max(0, w.findData(value)))
                else:
                    w.setValue(getattr(value, "Value", value))
        values = [float(c) for c in obj.Clearances]
        series = series_of(values)
        self.custom = None if series is not None or not values else values
        if series is None:
            series = (min(values), max(values), 0.02) if values else (0.0, 0.10, 0.02)
        for prop, value in zip(SERIES, series):
            self.widgets[prop].setValue(value)
        self.widgets["Thickness"].setValue(obj.Thickness.Value)
        self.widgets["Engrave"].setChecked(bool(obj.Engrave))
        self.series_touched = False
        self._loading = False
        self.custom_note.setText(tr(
            "This coupon has its own list of clearances ({}). It is kept unless you change "
            "From, To or Step.").format(_values_text(self.custom or [])))
        self.custom_note.setVisible(self.custom is not None)
        self._changed()
        self._load_status()

    def _load_status(self):
        obj = self.coupon
        if not self.made:
            self.status.setText(tr("Not made yet: Apply or OK makes the pairs."))
            self.status.setStyleSheet("")
        elif "Invalid" in obj.State or "Error" in obj.State:
            self.status.setText(tr("The coupon failed: {}").format(obj.getStatusString()))
            self.status.setStyleSheet("color: #c0392b;")
        else:
            self.status.setText(tr("{} pairs").format(len(obj.Clearances)))
            self.status.setStyleSheet("")

    # --- panel values ---------------------------------------------------------------------
    def _joint(self):
        w = self.widgets
        return replace(SplitParams(), joint_type=w["JointType"].currentData().lower(),
                       joint_width=w["JointWidth"].value(), joint_reach=w["JointReach"].value(),
                       neck_width=w["JointNeckWidth"].value(),
                       dovetail_angle=w["DovetailAngle"].value())

    def clearances(self):
        """The clearances the panel will write (may raise ``ParamError``)."""
        if self.custom is not None and not self.series_touched:
            return tuple(self.custom)
        return clearance_series(*(self.widgets[p].value() for p in SERIES))

    def check(self):
        """``(CouponParams, None)`` or ``(None, (message, panel field))``; writes nothing."""
        try:
            clearances = self.clearances()
            params = CouponParams(joint=self._joint(), clearances=clearances,
                                  thickness=self.widgets["Thickness"].value(),
                                  engrave=self.widgets["Engrave"].isChecked()).validated()
        except ParamError as exc:
            field = SERIES_FIELD.get(exc.field) or props.PROPERTY_OF.get(exc.field)
            return None, (str(exc), field)
        return params, None

    # --- reactions ------------------------------------------------------------------------
    def _series_changed(self, *_args):
        if not self._loading:
            self.series_touched = True
            self.custom_note.setVisible(False)

    def _changed(self, *_args):
        jt = self.widgets["JointType"].currentData()
        self.widgets["JointNeckWidth"].setEnabled(jt == "Jigsaw")
        self.widgets["DovetailAngle"].setEnabled(jt == "Dovetail")
        try:
            values = self.clearances()
            self.preview.setText(tr("{} pairs: {}").format(len(values), _values_text(values)))
            self.preview.setStyleSheet("")
        except ParamError as exc:
            values = None
            self.preview.setText(str(exc))
            self.preview.setStyleSheet("color: #c0392b;")
        joint = self._joint()
        try:
            joint.validated()
            if values:   # the lock is smallest at the largest clearance
                joint = replace(joint, clearance=max(values)).validated()
        except ParamError as exc:
            self.sketch.show_error(str(exc))
            return
        self.sketch.set_params(joint)

    def _show_error(self, text, prop=None):
        self._clear_error()
        self.error.setText(text)
        self.error.setVisible(True)
        widget = self.widgets.get(prop)
        if widget is not None:
            widget.setStyleSheet(ERROR_STYLE)
            widget.setFocus()
            self.marked = widget

    def _clear_error(self):
        self.error.setVisible(False)
        self.error.setText("")
        if self.marked is not None:
            self.marked.setStyleSheet("")
            self.marked = None

    # --- panel -> object ------------------------------------------------------------------
    def apply(self):
        """Write the panel to the coupon and recompute. False on bad input; then nothing is
        written, the panel says why and marks the field."""
        params, problem = self.check()
        if problem is not None:
            message, prop = problem
            self._show_error(tr("Not applied: {}").format(message), prop)
            self.status.setText(tr("Not applied, see the message at the top."))
            self.status.setStyleSheet("color: #c0392b;")
            return False
        self._clear_error()
        obj = self.coupon
        j = params.joint
        values = {"JointType": j.joint_type.capitalize(), "JointWidth": j.joint_width,
                  "JointReach": j.joint_reach, "JointNeckWidth": j.neck_width,
                  "DovetailAngle": j.dovetail_angle, "Thickness": params.thickness,
                  "Engrave": params.engrave}
        for prop, value in values.items():
            old = getattr(obj, prop)
            old = getattr(old, "Value", old)
            if (abs(value - old) > 1e-9) if isinstance(value, float) else (value != old):
                setattr(obj, prop, value)
        if [round(c, 6) for c in obj.Clearances] != [round(c, 6) for c in params.clearances]:
            obj.Clearances = list(params.clearances)
        t = time.time()
        self.doc.recompute()
        if not self.made:   # the first time the new coupon has a shape: show it
            self.made = True
            Gui.SendMsgToActiveView("ViewFit")
        self.custom = None if self.series_touched else self.custom
        self._load_status()
        if "Invalid" not in obj.State and "Error" not in obj.State:
            self.status.setText(tr("{} pairs, made in {:.1f} s").format(
                len(obj.Clearances), time.time() - t))
        return True

    # --- task dialog API ------------------------------------------------------------------
    def getStandardButtons(self):
        box = QtWidgets.QDialogButtonBox
        return _int(box.Ok) | _int(box.Cancel) | _int(box.Apply)

    def clicked(self, button):
        if _int(button) == _int(QtWidgets.QDialogButtonBox.Apply):
            self.apply()

    def accept(self):
        if not self.apply():
            return False
        if "Invalid" in self.coupon.State or "Error" in self.coupon.State:
            return False
        self.doc.commitTransaction()
        self._close()
        return True

    def reject(self):
        # Abort before closing: leaving edit mode commits the open transaction (ADR-0019).
        self.doc.abortTransaction()
        self._close()
        if any("Touched" in o.State for o in self.doc.Objects):
            self.doc.recompute()
        return True

    def _close(self):
        gdoc = Gui.getDocument(self.doc.Name) if self.doc.Name in App.listDocuments() else None
        if gdoc is not None and gdoc.getInEdit() is not None:
            gdoc.resetEdit()
        else:
            Gui.Control.closeDialog()

