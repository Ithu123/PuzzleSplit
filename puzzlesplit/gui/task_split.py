# SPDX-License-Identifier: MIT
"""Task panel to create and edit a split (FR-22, FR-23, FR-43, ADR-0019).

All parameters, ``SeamOptions`` as a table (one row per seam) and the warnings. *Apply*
recomputes and keeps the panel open; *OK* recomputes and closes; *Cancel* undoes everything
done since the panel opened (for a new split: the split itself).
"""

from dataclasses import replace

import FreeCAD as App
import FreeCADGui as Gui
from PySide import QtCore, QtGui, QtWidgets

from puzzlesplit.core import ParamError, SplitWarning
from puzzlesplit.feature import properties as props
from puzzlesplit.feature import seam_outlines_of

from .joint_sketch import JointSketch
from .resources import icon_path
from .seam_overlay import SeamOverlay

translate = App.Qt.translate
QT_TRANSLATE_NOOP = App.Qt.QT_TRANSLATE_NOOP

# Labels in the panel; the tooltips are the property tooltips.
LABELS = {
    "Clearance": QT_TRANSLATE_NOOP("PuzzleSplit", "Clearance"),
    "MaxPartSize": QT_TRANSLATE_NOOP("PuzzleSplit", "Max. part size"),
    "JointType": QT_TRANSLATE_NOOP("PuzzleSplit", "Joint type"),
    "JointWidth": QT_TRANSLATE_NOOP("PuzzleSplit", "Width"),
    "JointDepth": QT_TRANSLATE_NOOP("PuzzleSplit", "Reach"),
    "JointNeckWidth": QT_TRANSLATE_NOOP("PuzzleSplit", "Neck width"),
    "DovetailAngle": QT_TRANSLATE_NOOP("PuzzleSplit", "Dovetail angle"),
    "JointPlacement": QT_TRANSLATE_NOOP("PuzzleSplit", "Placement"),
    "JointCount": QT_TRANSLATE_NOOP("PuzzleSplit", "Joints per seam"),
    "JointPitch": QT_TRANSLATE_NOOP("PuzzleSplit", "Pitch"),
    "JointMargin": QT_TRANSLATE_NOOP("PuzzleSplit", "Margin"),
    "FlipSide": QT_TRANSLATE_NOOP("PuzzleSplit", "Knob side"),
    "MinJointHeight": QT_TRANSLATE_NOOP("PuzzleSplit", "Min. joint height"),
    "MinWall": QT_TRANSLATE_NOOP("PuzzleSplit", "Min. wall"),
    "MinPieceVolume": QT_TRANSLATE_NOOP("PuzzleSplit", "Min. piece volume"),
    "SampleStep": QT_TRANSLATE_NOOP("PuzzleSplit", "Sample step"),
}
GROUPS = {
    "Split": QT_TRANSLATE_NOOP("PuzzleSplit", "Split"),
    "Joint": QT_TRANSLATE_NOOP("PuzzleSplit", "Joint"),
    "Joint placement": QT_TRANSLATE_NOOP("PuzzleSplit", "Joint placement"),
    "Checks": QT_TRANSLATE_NOOP("PuzzleSplit", "Checks"),
}
ENUM_TEXT = {
    "Jigsaw": QT_TRANSLATE_NOOP("PuzzleSplit", "Jigsaw"),
    "Dovetail": QT_TRANSLATE_NOOP("PuzzleSplit", "Dovetail"),
    "None": QT_TRANSLATE_NOOP("PuzzleSplit", "None (butt seams)"),
    "Auto": QT_TRANSLATE_NOOP("PuzzleSplit", "Auto"),
    "Even": QT_TRANSLATE_NOOP("PuzzleSplit", "Even"),
    "Manual": QT_TRANSLATE_NOOP("PuzzleSplit", "Manual"),
    "Alternate": QT_TRANSLATE_NOOP("PuzzleSplit", "Alternate"),
    "Left": QT_TRANSLATE_NOOP("PuzzleSplit", "Left"),
    "Right": QT_TRANSLATE_NOOP("PuzzleSplit", "Right"),
}
# (minimum, maximum, step, decimals, suffix) for number properties
RANGES = {
    "Clearance": (0.0, 5.0, 0.05, 2, " mm"),
    "DovetailAngle": (1.0, 44.0, 1.0, 1, " °"),
    "MinPieceVolume": (0.0, 1e6, 1.0, 1, " mm³"),
}
LENGTH = (0.0, 1e4, 0.5, 2, " mm")
SKETCH_FIELDS = ("joint_type", "joint_width", "joint_depth", "neck_width", "dovetail_angle",
                 "clearance")
ERROR_STYLE = "background-color: #f5b7b1; color: #000000;"
BANNER_STYLE = ("background-color: #c0392b; color: #ffffff; padding: 6px; "
                "border-radius: 3px; font-weight: bold;")


def tr(text):
    return translate("PuzzleSplit", text)


def _int(flag):
    """Qt enum flags as int (PySide2 ints, PySide6 enums)."""
    try:
        return int(flag)
    except TypeError:
        return flag.value


class SplitTaskPanel:
    """``creating``: ``None`` when editing; for a new split, ``{object name: visibility}`` of
    its inputs before the split hid them (restored on Cancel)."""

    def __init__(self, split, creating=None):
        self.split = split
        self.doc = split.Document
        self.creating = creating
        if not creating:
            self.doc.openTransaction("Edit split")
        self.widgets = {}
        self.extra_lines = []
        self.outlines = []
        self.overlay = SeamOverlay()
        boxes = {g: self._box(tr(GROUPS[g])) for g in GROUPS}
        self.error = QtWidgets.QLabel()   # bad input or a failed split: shown at the top
        self.error.setWordWrap(True)
        self.error.setStyleSheet(BANNER_STYLE)
        self.error.setVisible(False)
        boxes["Split"].layout().addRow(self.error)
        self.marked = None                # the widget marked as the cause of the error
        self._inputs(boxes["Split"])
        for _name, prop, ptype, group, tip in props.PARAMS:
            self._field(boxes[group], prop, ptype, tip)
        self.seams_box = self._seams_box()
        self.warnings_box = self._warnings_box()
        self.form = [boxes["Split"], boxes["Joint"], boxes["Joint placement"], self.seams_box,
                     boxes["Checks"], self.warnings_box]
        self.sketch = JointSketch()   # the joint profile, redrawn while typing (ADR-0022)
        boxes["Joint"].layout().addRow(self.sketch)
        for prop in ("JointWidth", "JointDepth", "JointNeckWidth", "DovetailAngle", "Clearance"):
            self.widgets[prop].valueChanged.connect(self._update_sketch)
        self.widgets["JointType"].currentIndexChanged.connect(self._update_sketch)
        self.widgets["JointType"].currentIndexChanged.connect(self._enable)
        self.widgets["JointPlacement"].currentIndexChanged.connect(self._enable)
        self.widgets["JointPlacement"].currentIndexChanged.connect(self._default_texts)
        self.widgets["FlipSide"].currentIndexChanged.connect(self._default_texts)
        self._load()

    # --- building -----------------------------------------------------------------------
    @staticmethod
    def _box(title):
        w = QtWidgets.QWidget()
        w.setWindowTitle(title)
        w.setWindowIcon(QtGui.QIcon(icon_path("Split.svg")))
        QtWidgets.QFormLayout(w)
        return w

    def _inputs(self, box):
        base = self.split.Base
        seams = ", ".join(s.Label for s in self.split.Seams)
        box.layout().addRow(tr("Solid"), QtWidgets.QLabel(base.Label if base else "—"))
        label = QtWidgets.QLabel(seams or "—")
        label.setWordWrap(True)
        box.layout().addRow(tr("Seam sketches"), label)

    def _field(self, box, prop, ptype, tip):
        if ptype == "App::PropertyEnumeration":
            w = QtWidgets.QComboBox()
            for value in self.split.getEnumerationsOfProperty(prop):
                w.addItem(tr(ENUM_TEXT.get(value, value)), value)
        elif ptype == "App::PropertyString":
            w = QtWidgets.QLineEdit()
            w.setPlaceholderText(tr("e.g. 250x210, empty = no check"))
        elif ptype == "App::PropertyInteger":
            w = QtWidgets.QSpinBox()
            w.setRange(0, 999)
            w.setSpecialValueText(tr("by pitch"))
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

    def _seams_box(self):
        w = QtWidgets.QWidget()
        w.setWindowTitle(tr("Seams"))
        w.setWindowIcon(QtGui.QIcon(icon_path("Split.svg")))
        lay = QtWidgets.QVBoxLayout(w)
        hint = QtWidgets.QLabel(tr(
            "Settings for single seams. The 3D view shows each seam's number and direction; "
            "'Left' and 'Right' are seen walking along the arrow."))
        hint.setWordWrap(True)
        lay.addWidget(hint)
        t = QtWidgets.QTableWidget(0, 4)
        t.setHorizontalHeaderLabels([tr("Seam"), tr("Placement"), tr("Knob side"),
                                     tr("Positions")])
        t.horizontalHeaderItem(3).setToolTip(tr(
            "Manual placement: joint centres, in mm along the seam from its start, or points "
            "(x, y, z), separated by spaces or commas. Example: 40, 120, (10, 25, 0)"))
        t.verticalHeader().setVisible(False)
        t.horizontalHeader().setStretchLastSection(True)
        t.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        t.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        t.itemSelectionChanged.connect(self._seam_selected)
        lay.addWidget(t)
        self.table = t
        return w

    def _warnings_box(self):
        w = QtWidgets.QWidget()
        w.setWindowTitle(tr("Result"))
        w.setWindowIcon(QtGui.QIcon(icon_path("PieceWarning.svg")))
        lay = QtWidgets.QVBoxLayout(w)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        self.warning_list = QtWidgets.QListWidget()
        self.warning_list.setWordWrap(True)
        self.warning_list.itemClicked.connect(self._warning_clicked)
        lay.addWidget(self.warning_list)
        return w

    # --- object -> panel ------------------------------------------------------------------
    def _load(self):
        obj = self.split
        for prop, w in self.widgets.items():
            value = getattr(obj, prop)
            if isinstance(w, QtWidgets.QComboBox):
                w.setCurrentIndex(max(0, w.findData(value)))
            elif isinstance(w, QtWidgets.QLineEdit):
                w.setText(value)
            else:
                w.setValue(getattr(value, "Value", value))
        self._enable()
        self._update_sketch()
        self._load_table()
        self._load_result()

    def _load_table(self):
        try:
            self.outlines = seam_outlines_of(self.split)
        except Exception:   # noqa: BLE001 - bad seams: the status line shows the error
            self.outlines = []
        try:
            options, comments = props.split_seam_options(self.split.SeamOptions)
        except ValueError:
            options, comments = {}, []
        count = len(self.outlines)
        self.extra_lines = [props.format_seam_line(props.SeamLine(i, o))
                            for i, o in sorted(options.items()) if i >= count] + comments
        t = self.table
        t.setRowCount(count)
        for row, outline in enumerate(self.outlines):
            opt = options.get(row)
            text = f"{row}  ({outline.length:.0f} mm{', ' + tr('closed') if outline.closed else ''})"
            item = QtWidgets.QTableWidgetItem(text)
            item.setFlags(item.flags() & ~QtCore.Qt.ItemIsEditable)
            t.setItem(row, 0, item)
            for col, values, current in ((1, ("Auto", "Even", "Manual"),
                                          opt.placement if opt else None),
                                         (2, ("Alternate", "Left", "Right"),
                                          opt.flip if opt else None)):
                combo = QtWidgets.QComboBox()
                combo.addItem("", None)
                for v in values:
                    combo.addItem(tr(ENUM_TEXT[v]), v.lower())
                combo.setCurrentIndex(max(0, combo.findData(current)))
                t.setCellWidget(row, col, combo)
            t.setItem(row, 3, QtWidgets.QTableWidgetItem(props.positions_text(opt) if opt else ""))
        self._default_texts()
        t.resizeColumnsToContents()
        self.overlay.show(self.outlines, self._selected_seam())

    def _default_texts(self, *_args):
        """The first entry of each table combo names the split's value it falls back to."""
        for col, prop in ((1, "JointPlacement"), (2, "FlipSide")):
            text = tr("Default ({})").format(self.widgets[prop].currentText())
            for row in range(self.table.rowCount()):
                combo = self.table.cellWidget(row, col)
                if combo is not None:
                    combo.setItemText(0, text)

    def _load_result(self):
        obj = self.split
        self.warning_list.clear()
        if "Invalid" in obj.State or "Error" in obj.State:
            text = tr("The split failed: {}").format(obj.getStatusString())
            self.status.setText(text)
            self.status.setStyleSheet("color: #c0392b;")
            self._show_error(text + "\n" + tr("The pieces show the last good result."))
        else:
            self.status.setText(tr("{} pieces, {} warnings").format(len(obj.Pieces),
                                                                   len(obj.Warnings)))
            self.status.setStyleSheet("")
        for text in obj.Warnings:
            w = SplitWarning.parse(text)
            item = QtWidgets.QListWidgetItem(w.message or text)
            item.setToolTip(f"[{w.code}]")
            item.setData(QtCore.Qt.UserRole, (w.seam, w.piece))
            self.warning_list.addItem(item)

    def _update_sketch(self, *_args):
        params = props.params_from_values(self._panel_values())
        try:
            params.validated()
        except ParamError as exc:
            if exc.field in SKETCH_FIELDS:   # other bad fields do not change the drawing
                self.sketch.show_error(str(exc))
                return
        self.sketch.set_params(params)

    def _enable(self, *_args):
        jt = self.widgets["JointType"].currentData()
        mode = self.widgets["JointPlacement"].currentData()
        joints = jt != "None"
        for prop in ("JointWidth", "JointDepth", "JointPlacement", "JointPitch", "JointMargin",
                     "FlipSide", "MinJointHeight", "MinWall"):
            self.widgets[prop].setEnabled(joints)
        self.widgets["JointNeckWidth"].setEnabled(jt == "Jigsaw")
        self.widgets["DovetailAngle"].setEnabled(jt == "Dovetail")
        self.widgets["JointCount"].setEnabled(joints and mode == "Even")

    # --- panel -> object ------------------------------------------------------------------
    def _table_lines(self):
        lines = []
        for row in range(self.table.rowCount()):
            line = props.seam_line(row, self.table.cellWidget(row, 1).currentData(),
                                   self.table.cellWidget(row, 2).currentData(),
                                   self.table.item(row, 3).text() if self.table.item(row, 3)
                                   else "")
            if line:
                lines.append(line)
        return lines + self.extra_lines

    def _panel_values(self):
        """``{property: value}`` as entered in the panel."""
        values = {}
        for prop, w in self.widgets.items():
            if isinstance(w, QtWidgets.QComboBox):
                values[prop] = w.currentData()
            elif isinstance(w, QtWidgets.QLineEdit):
                values[prop] = w.text().strip()
            else:
                values[prop] = w.value()
        return values

    def _show_error(self, text, prop=None):
        """Show ``text`` at the top of the panel and mark the field of ``prop``."""
        self._clear_error()
        self.error.setText(text)
        self.error.setVisible(True)
        widget = self.table if prop == "SeamOptions" else self.widgets.get(prop)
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

    def check(self):
        """Check the panel's values without writing them. Returns ``(lines, None)`` or
        ``(None, (message, property))``."""
        try:
            lines = self._table_lines()
            seam_lines = props.parse_seam_options(lines)
        except ValueError as exc:
            return None, (str(exc), "SeamOptions")
        params = props.params_from_values(self._panel_values())
        try:
            replace(params, seam_options={ln.seam: ln.options for ln in seam_lines}).validated()
        except ParamError as exc:
            prop = "SeamOptions" if exc.field == "seam_options" else \
                props.PROPERTY_OF.get(exc.field)
            label = tr(LABELS.get(prop, "")) if prop in LABELS else ""
            return None, ((f"{label}: " if label else "") + str(exc), prop)
        except ValueError as exc:
            return None, (str(exc), None)
        return lines, None

    def apply(self):
        """Write the panel to the split and recompute. False if the panel has bad input;
        then nothing is written, the panel says what is wrong and marks the field."""
        lines, problem = self.check()
        if problem is not None:
            message, prop = problem
            self._show_error(tr("Not applied: {}").format(message), prop)
            self.status.setText(tr("Not applied, see the message at the top."))
            self.status.setStyleSheet("color: #c0392b;")
            return False
        self._clear_error()
        obj = self.split
        for prop, value in self._panel_values().items():
            old = getattr(obj, prop)
            if isinstance(value, float):
                changed = abs(value - getattr(old, "Value", old)) > 1e-9
            else:
                changed = value != old
            if changed:
                setattr(obj, prop, value)
        if lines != list(obj.SeamOptions):
            obj.SeamOptions = lines
        self.doc.recompute()
        self._load_table()
        self._load_result()
        return True

    # --- interaction ----------------------------------------------------------------------
    def _selected_seam(self):
        rows = self.table.selectionModel().selectedRows() if self.table.selectionModel() else []
        return rows[0].row() if rows else None

    def _seam_selected(self):
        self.overlay.show(self.outlines, self._selected_seam())

    def _warning_clicked(self, item):
        seam, piece = item.data(QtCore.Qt.UserRole) or (None, None)
        if piece is not None and 0 <= piece < len(self.split.Pieces):
            Gui.Selection.clearSelection()
            Gui.Selection.addSelection(self.split.Pieces[piece])
        elif seam is not None and 0 <= seam < self.table.rowCount():
            self.table.selectRow(seam)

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
        failed = "Invalid" in self.split.State or "Error" in self.split.State
        if failed:
            return False   # the banner says why; Cancel goes back
        self.doc.commitTransaction()
        self._close()
        from .viewproviders import notify_warnings

        notify_warnings(self.split, force=True)   # panel closed: a reminder of what is left
        return True

    def reject(self):
        # Abort before closing: leaving edit mode commits the open transaction.
        self.doc.abortTransaction()
        self._close()
        if self.creating:
            for name, visible in self.creating.items():
                o = self.doc.getObject(name)
                if o is not None:
                    o.Visibility = visible
        if any("Touched" in o.State for o in self.doc.Objects):
            self.doc.recompute()
        return True

    def _close(self):
        self.overlay.remove()
        gdoc = Gui.getDocument(self.doc.Name) if self.doc.Name in App.listDocuments() else None
        if gdoc is not None and gdoc.getInEdit() is not None:
            gdoc.resetEdit()
        else:
            Gui.Control.closeDialog()
