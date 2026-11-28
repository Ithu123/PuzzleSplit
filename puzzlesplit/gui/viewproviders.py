# SPDX-License-Identifier: MIT
"""View providers: icons, pieces nested under their split, warning colours (FR-43, ADR-0019).

The feature layer cannot import this module (ADR-0006). It announces new objects through
``puzzlesplit.feature.hooks``; ``install()`` registers ``attach`` there. Objects of documents
saved without the GUI get their view providers when the document is opened.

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

    def attach(self, vobj):
        self.ViewObject = vobj
        self.Object = vobj.Object

    def getIcon(self):
        return icon_path(self.ICON)

    def dumps(self):
        return None

    def loads(self, state):
        return None


class ViewProviderSplit(_ViewProvider):
    ICON = "Split.svg"

    def __init__(self, vobj):
        self.creating = False
        self.panel = None
        super().__init__(vobj)

    def attach(self, vobj):
        super().attach(vobj)
        self.creating = getattr(self, "creating", False)
        self.panel = getattr(self, "panel", None)

    def claimChildren(self):
        return [p for p in getattr(self.Object, "Pieces", []) if p is not None]

    def setEdit(self, vobj, mode=0):
        if mode != 0:
            return None
        from .task_split import SplitTaskPanel   # imported late: needs a running GUI

        creating, self.creating = self.creating, False
        self.panel = SplitTaskPanel(vobj.Object, creating=creating)   # kept for tests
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
        Gui.ActiveDocument.setEdit(vobj.Object.Name, 0)
        return True

    def setupContextMenu(self, vobj, menu):
        from PySide import QtGui

        action = QtGui.QAction(QtGui.QIcon(icon_path(self.ICON)),
                               App.Qt.translate("PuzzleSplit", "Edit split"), menu)
        action.triggered.connect(lambda: Gui.ActiveDocument.setEdit(vobj.Object.Name, 0))
        menu.addAction(action)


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


class ViewProviderCoupon(_ViewProvider):
    ICON = "Coupon.svg"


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
            return


class _Restore:
    """Documents saved headless have no view providers for our objects: add them on open."""

    def slotFinishRestoreDocument(self, doc):
        from PySide import QtCore

        name = doc.Name
        QtCore.QTimer.singleShot(0, lambda: _attach_all(name))


def _attach_all(doc_name):
    doc = App.listDocuments().get(doc_name)
    if doc is None:
        return
    for obj in doc.Objects:
        if is_split(obj) or is_piece(obj) or is_coupon(obj):
            attach(obj)


_RESTORE = _Restore()
_installed = False


def install():
    """Register ``attach`` with the feature layer. Safe to call more than once."""
    global _installed
    if _installed:
        return
    hooks.on_created(attach)
    App.addDocumentObserver(_RESTORE)
    _installed = True


install()   # also when FreeCAD imports this module to restore a saved view provider
