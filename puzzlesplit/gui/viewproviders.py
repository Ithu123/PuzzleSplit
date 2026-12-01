# SPDX-License-Identifier: MIT
"""View providers: icons, pieces nested under their split, warning colours (FR-43, ADR-0019).

The feature layer cannot import this module (ADR-0006). It announces new objects through
``puzzlesplit.feature.hooks``; ``install()`` registers ``attach`` there. Objects of documents
saved without the GUI get their view providers when the document is opened. After a split
recomputed with warnings, the user is told in the notification area.

The class and module names are stored in saved documents: do not rename them.
"""

import FreeCAD as App
import FreeCADGui as Gui

from puzzlesplit.feature import hooks, is_coupon, is_piece, is_split

from .resources import icon_path

WARNING_COLOUR = (0.93, 0.33, 0.20)   # pieces with warnings (FR-43)


def _close(a, b, tol=2e-3):
    return all(abs(x - y) <= tol for x, y in zip(a[:3], b[:3]))


class _ViewProvider:
    ICON = "PuzzleSplit.svg"

    def __init__(self, vobj):
        vobj.Proxy = self
        # FreeCAD calls attach() only while it sets up a new view provider, not when the
        # proxy is set later (documents saved headless, ADR-0019). attach() is idempotent.
        self.attach(vobj)

    def attach(self, vobj):
        self.ViewObject = vobj
        self.Object = vobj.Object

    def getIcon(self):
        return icon_path(self.ICON)

    def dumps(self):
        return None

    def loads(self, state):
        return None


class _Editable(_ViewProvider):
    """An object with a task panel: double-click, context menu, ``creating`` for the panel
    a command opens right after making the object (Cancel removes it again)."""

    EDIT_TEXT = ""

    def __init__(self, vobj):
        self.creating = False
        self.panel = None
        super().__init__(vobj)

    def attach(self, vobj):
        super().attach(vobj)
        self.creating = getattr(self, "creating", False)
        self.panel = getattr(self, "panel", None)

    def make_panel(self, obj, creating):
        raise NotImplementedError

    def setEdit(self, vobj, mode=0):
        if mode != 0:
            return None
        creating, self.creating = self.creating, False
        self.panel = self.make_panel(vobj.Object, creating)   # kept for tests
        Gui.Control.showDialog(self.panel)
        return True

    def unsetEdit(self, vobj, mode=0):
        if mode != 0:
            return None
        Gui.Control.closeDialog()
        self.panel = None
        return True

    def doubleClicked(self, vobj):
        if Gui.Control.activeDialog():
            return False
        edit(vobj.Object)
        return True

    def setupContextMenu(self, vobj, menu):
        from PySide import QtGui

        action = QtGui.QAction(QtGui.QIcon(icon_path(self.ICON)),
                               App.Qt.translate("PuzzleSplit", self.EDIT_TEXT), menu)
        action.triggered.connect(lambda: edit(vobj.Object))
        menu.addAction(action)


class ViewProviderSplit(_Editable):
    ICON = "Split.svg"
    EDIT_TEXT = App.Qt.QT_TRANSLATE_NOOP("PuzzleSplit", "Edit split")

    def claimChildren(self):
        return [p for p in getattr(self.Object, "Pieces", []) if p is not None]

    def make_panel(self, obj, creating):
        from .task_split import SplitTaskPanel   # imported late: needs a running GUI

        return SplitTaskPanel(obj, creating=creating)


def edit(obj):
    """Open the task panel of a split or coupon, in the object's own document (the tree
    shows every open document; the active one may be another)."""
    Gui.getDocument(obj.Document.Name).setEdit(obj.Name, 0)


class ViewProviderPiece(_ViewProvider):
    """Shows a piece; colours it while it has warnings and restores its colour afterwards."""

    ICON = "Piece.svg"

    def __init__(self, vobj):
        self.normal = None   # the colour before the warning colour, while warned
        super().__init__(vobj)

    def attach(self, vobj):
        super().attach(vobj)
        self.normal = getattr(self, "normal", None)
        self._colour()

    def getIcon(self):
        warned = bool(getattr(getattr(self, "Object", None), "Warnings", None))
        return icon_path("PieceWarning.svg" if warned else self.ICON)

    def updateData(self, obj, prop):
        if prop == "Warnings":
            self._colour()
            try:
                self.ViewObject.signalChangeIcon()
            except Exception:   # noqa: BLE001 - older FreeCAD: icon updates on next redraw
                pass

    def _colour(self):
        vobj, obj = getattr(self, "ViewObject", None), getattr(self, "Object", None)
        if vobj is None or obj is None or "Warnings" not in obj.PropertiesList:
            return
        current = tuple(vobj.ShapeColor)
        if obj.Warnings and self.normal is None:
            self.normal = list(current[:3])
            vobj.ShapeColor = WARNING_COLOUR
        elif not obj.Warnings and self.normal is not None:
            if _close(current, WARNING_COLOUR):   # unless the user picked another colour
                vobj.ShapeColor = tuple(self.normal)
            self.normal = None

    def dumps(self):
        return {"normal": self.normal}

    def loads(self, state):
        self.normal = (state or {}).get("normal")


class ViewProviderCoupon(_Editable):
    ICON = "Coupon.svg"
    EDIT_TEXT = App.Qt.QT_TRANSLATE_NOOP("PuzzleSplit", "Edit coupon")

    def make_panel(self, obj, creating):
        from .task_coupon import CouponTaskPanel   # imported late: needs a running GUI

        return CouponTaskPanel(obj, creating=bool(creating))


def attach(obj):
    """Give ``obj`` (split, piece or coupon) its view provider, if it has none yet."""
    if not App.GuiUp:
        return
    vobj = getattr(obj, "ViewObject", None)
    if vobj is None:
        return
    for test, cls in ((is_split, ViewProviderSplit), (is_piece, ViewProviderPiece),
                      (is_coupon, ViewProviderCoupon)):
        if test(obj):
            if not isinstance(getattr(vobj, "Proxy", None), cls):
                cls(vobj)
                try:
                    vobj.signalChangeIcon()   # the tree may show the default icon so far
                except Exception:   # noqa: BLE001 - only cosmetic
                    pass
            return


class _Restore:
    """Documents saved headless have no view providers for our objects: add them on open.

    FreeCAD 1.1.4 offers Python observers no "restore finished" slot (measured 2026-11-29:
    ``slotFinishRestoreDocument`` is never called). Opening a document ends with
    ``slotActivateDocument``, after all objects are restored, so we check then. ``attach``
    does nothing for objects that already have their view provider, so later activations
    (switching tabs) cost one pass over the objects."""

    def slotActivateDocument(self, doc):
        _attach_all(doc.Name)


def _attach_all(doc_name):
    doc = App.listDocuments().get(doc_name)
    if doc is None:
        return
    for obj in doc.Objects:
        if is_split(obj) or is_piece(obj) or is_coupon(obj):
            attach(obj)


# --- warnings notification (ADR-0019) -------------------------------------------------------

last_notification = None   # (split name, popup text, report text) of the last one, for tests


def notify_warnings(split, force=False):
    """Tell the user when ``split`` has warnings: one short line in FreeCAD's notification
    area (its popup disappears after a few seconds) and the full list in the report view,
    where it stays.

    Skipped while the split's task panel is open (the panel lists them), unless ``force``.
    Returns ``(popup text, report text)``, or ``None`` when nothing was shown.
    """
    global last_notification
    from puzzlesplit.core import SplitWarning

    warnings = list(getattr(split, "Warnings", []) or [])
    proxy = getattr(getattr(split, "ViewObject", None), "Proxy", None)
    if not warnings or (not force and getattr(proxy, "panel", None) is not None):
        return None
    tr = App.Qt.translate
    popup = tr("PuzzleSplit", "{}: {} warning(s). The list is in the report view (View ▸ "
               "Panels ▸ Report view); double-click the split to see them in its panel.") \
        .format(split.Label, len(warnings))
    lines = []
    for text in warnings:
        w = SplitWarning.parse(text)
        lines.append(f"  {w.message or text}" + (f"  [{w.code}]" if w.code else ""))
    report = tr("PuzzleSplit", "PuzzleSplit: {} has {} warning(s):").format(
        split.Label, len(warnings)) + "\n" + "\n".join(lines) + "\n"
    App.Console.PrintWarning(report)                         # report view: stays there
    App.Console.PrintUserWarning("PuzzleSplit", popup + "\n")   # notification area: short
    last_notification = (split.Name, popup, report)
    return popup, report


def _recomputed(split):
    if App.GuiUp and is_split(split):
        notify_warnings(split)


_RESTORE = _Restore()
_installed = False


def install():
    """Register with the feature layer. Safe to call more than once."""
    global _installed
    if _installed:
        return
    hooks.on_created(attach)
    hooks.on_recomputed(_recomputed)
    App.addDocumentObserver(_RESTORE)
    _installed = True


install()   # also when FreeCAD imports this module to restore a saved view provider
