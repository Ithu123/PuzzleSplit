# SPDX-License-Identifier: MIT
"""Seam numbers and directions in the 3D view, while the task panel is open (FR-22, FR-23).

Drawn on top of the model (``SoAnnotation``), not stored in the document. Each seam shows its
number next to an arrow in the seam direction; joints with side *left* point to the left of
that arrow. The seam selected in the table is drawn thicker and in another colour.
"""

import FreeCADGui as Gui
from pivy import coin

COLOUR = (0.85, 0.10, 0.65)
SELECTED = (1.0, 0.75, 0.0)


def _line(points, colour, width):
    sep = coin.SoSeparator()
    style = coin.SoDrawStyle()
    style.lineWidth = width
    col = coin.SoBaseColor()
    col.rgb = colour
    coords = coin.SoCoordinate3()
    coords.point.setValues(0, len(points), [(p.x, p.y, p.z) for p in points])
    lines = coin.SoLineSet()
    lines.numVertices.setValue(len(points))
    for node in (style, col, coords, lines):
        sep.addChild(node)
    return sep


def _label(text, at, colour):
    sep = coin.SoSeparator()
    move = coin.SoTranslation()
    move.translation = (at.x, at.y, at.z)
    col = coin.SoBaseColor()
    col.rgb = colour
    font = coin.SoFont()
    font.size = 16
    txt = coin.SoText2()
    txt.string = text
    for node in (move, col, font, txt):
        sep.addChild(node)
    return sep


class SeamOverlay:
    """Drawn into the active 3D view of ``doc`` (an ``App.Document``)."""

    def __init__(self, doc):
        self.view = None
        self.root = coin.SoAnnotation()
        gdoc = Gui.getDocument(doc.Name)
        view = getattr(gdoc, "ActiveView", None) if gdoc else None
        if view is not None and hasattr(view, "getSceneGraph"):
            self.view = view
            view.getSceneGraph().addChild(self.root)

    def show(self, outlines, selected=None):
        """Draw ``outlines`` (``core.SeamOutline``); ``selected`` is a seam index or None."""
        self.root.removeAllChildren()
        for o in outlines:
            chosen = o.index == selected
            colour = SELECTED if chosen else COLOUR
            self.root.addChild(_line(o.points, colour, 5 if chosen else 2))
            size = max(2.0, min(8.0, o.length * 0.06))
            tip = o.middle + o.direction * (size / 2)
            back = tip - o.direction * size
            self.root.addChild(_line([back + o.normal * (size / 2), tip,
                                      back - o.normal * (size / 2)], colour, 3 if chosen else 2))
            self.root.addChild(_label(str(o.index), o.middle + o.normal * size, colour))

    def remove(self):
        if self.view is not None:
            try:
                self.view.getSceneGraph().removeChild(self.root)
            except Exception:   # noqa: BLE001 - the view may already be closed
                pass
            self.view = None
