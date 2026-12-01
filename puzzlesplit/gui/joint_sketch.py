# SPDX-License-Identifier: MIT
"""A drawing of the current joint profile for the task panel (FR-20, ADR-0022).

Made from the same profile code as the joints themselves (``core.joints``), with the numbers
that shape it written on it. Redrawn while the user types; nothing is recomputed.
"""

import math

import FreeCAD as App
from FreeCAD import Vector
from PySide import QtCore, QtGui, QtWidgets

from puzzlesplit.core import joints

translate = App.Qt.translate


def _tr(text):
    return translate("PuzzleSplit", text)


def profile_points(params):
    """The knob outline as ``(u, v)`` points, seam start to seam end, or ``None``."""
    profile = joints.profile_for(params)
    if profile is None:
        return None
    _a, items = profile
    edges = joints.place_profile(items, lambda uv: Vector(uv[0], uv[1], 0))
    points = []
    for edge in edges:
        for p in edge.discretize(24 if edge.Curve.TypeId != "Part::GeomLine" else 2):
            if not points or (p - points[-1]).Length > 1e-9:
                points.append(p)
    return [(p.x, p.y) for p in points]


def caption(params):
    """The text under the drawing: what the numbers make, and how far it locks."""
    text = _shape_caption(params)
    u = joints.undercut(params)
    if u is not None:
        text += " " + _tr("Locks by {:.2f} mm per side at {:g} mm clearance.").format(
            u, params.clearance)
    if joints.short_neck(params):
        text += " " + _tr("Short neck (under {:g} mm): may jam in print; use more reach or a "
                          "smaller head.").format(joints.SHORT_NECK)
    return text


def _shape_caption(params):
    if params.joint_type == "jigsaw":
        p = (params.joint_width, params.joint_reach, params.neck_width)
        if joints.has_neck(*p):
            return _tr("Neck {:.1f} mm wide, {:.1f} mm long; reach {:g} mm.").format(
                params.neck_width, max(joints.neck_length(*p), 0.0), params.joint_reach)
        return _tr("No neck: the head sits on the seam line, {:.1f} mm wide there; the neck "
                   "width has no effect. More reach gives a neck.").format(
                       joints.jigsaw_opening(*p))
    if params.joint_type == "dovetail":
        a, _items = joints.dovetail_profile(params.joint_width, params.joint_reach,
                                            params.dovetail_angle)
        return _tr("{:.1f} mm wide at the seam, {:g} mm at the tip; reach {:g} mm.").format(
            2 * a, params.joint_width, params.joint_reach)
    return _tr("Butt seams: no joints.")


class JointSketch(QtWidgets.QWidget):
    """Shows ``params``' joint; ``show_error`` shows a text instead."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(220)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.params = None
        self.points = None
        self.message = ""
        self.caption = ""
        self.short_neck = False   # the caption warns about a short neck (ADR-0025)
        self.paint_error = None   # Qt swallows errors in paintEvent; kept for tests
        self.neck_label = ""      # the neck dimension as last drawn; kept for tests

    def set_params(self, params):
        self.params = params
        try:
            self.points = profile_points(params)
            self.caption = caption(params)
            self.short_neck = joints.short_neck(params)
            self.message = ""
        except Exception as exc:   # noqa: BLE001 - a drawing must never break the panel
            self.points, self.caption, self.message = None, "", str(exc)
            self.short_neck = False
        self.update()

    def show_error(self, text):
        self.params, self.points, self.caption, self.message = None, None, "", text
        self.short_neck = False
        self.update()

    # --- drawing ----------------------------------------------------------------------------
    def paintEvent(self, _event):
        painter = QtGui.QPainter(self)
        try:
            self._paint(painter)
            self.paint_error = None
        except Exception as exc:   # noqa: BLE001 - never break the panel for a drawing
            self.paint_error = repr(exc)
        finally:
            if painter.isActive():
                painter.end()

    def _paint(self, painter):
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        pal = self.palette()
        fg = pal.color(QtGui.QPalette.WindowText)
        rect = self.rect().adjusted(6, 6, -6, -6)
        text_h = painter.fontMetrics().height()
        if self.message or self.points is None:
            painter.setPen(fg)
            painter.drawText(rect, QtCore.Qt.AlignCenter | QtCore.Qt.TextWordWrap,
                             self.message or self.caption)
            return
        p = self.params
        wrap = QtCore.Qt.AlignCenter | QtCore.Qt.TextWordWrap
        cap_h = max(2 * text_h, painter.fontMetrics().boundingRect(
            QtCore.QRect(0, 0, rect.width(), 10 * text_h), wrap, self.caption).height()) + 2
        area = rect.adjusted(0, text_h, 0, -cap_h - 4)
        half = max(max(abs(u) for u, _v in self.points), p.joint_width / 2) + 4.0
        depth = max(v for _u, v in self.points)
        below = 3.0                     # mm under the seam line: strip and neck dimension
        scale = min(area.width() / (2 * half + 14.0), area.height() / (depth + below + 0.5))
        cx = area.center().x() - 2.0 * scale   # leave room for the reach label on the right
        base = area.bottom() - below * scale

        def at(u, v):
            return QtCore.QPointF(cx + u * scale, base - v * scale)

        # the knob on its piece (a strip below the seam line), filled
        poly = QtGui.QPolygonF([at(-half - 3, 0)] + [at(u, v) for u, v in self.points]
                               + [at(half + 3, 0), at(half + 3, -0.9), at(-half - 3, -0.9)])
        fill = QtGui.QColor(fg)
        fill.setAlpha(40)
        painter.setPen(QtGui.QPen(fg, 1.5))
        painter.setBrush(fill)
        painter.drawPolygon(poly)
        painter.setBrush(QtCore.Qt.NoBrush)
        painter.setPen(QtGui.QPen(fg, 1, QtCore.Qt.DashLine))
        painter.drawLine(at(-half - 3, 0), at(half + 3, 0))   # the seam line

        accent = QtGui.QColor("#d35400")
        painter.setPen(QtGui.QPen(accent, 1.2))
        x = half + 1.0                  # reach: vertical dimension right of the knob
        self._dim(painter, at(x, 0), at(x, depth), _tr("reach {:g}").format(p.joint_reach),
                  "right")
        if p.joint_type == "jigsaw":
            r = p.joint_width / 2
            self._dim(painter, at(-r, depth - r), at(r, depth - r),
                      "Ø {:g}".format(p.joint_width), "above")
            # neck, or for a short knob the real opening on the seam line (where the profile
            # leaves it): below the strip, with extension lines
            n, v = abs(self.points[0][0]), -2.0
            if joints.has_neck(p.joint_width, p.joint_reach, p.neck_width):
                label = _tr("neck {:g}").format(p.neck_width)
            else:
                label = _tr("opening {:.1f}").format(2 * n)
            thin = QtGui.QPen(accent, 0.8, QtCore.Qt.DotLine)
            painter.setPen(thin)
            painter.drawLine(at(-n, 0), at(-n, v))
            painter.drawLine(at(n, 0), at(n, v))
            painter.setPen(QtGui.QPen(accent, 1.2))
            self._dim(painter, at(-n, v), at(n, v), label, "right")
            self.neck_label = label   # for tests: what the dimension says
        elif p.joint_type == "dovetail":
            w = p.joint_width / 2
            self._dim(painter, at(-w, depth), at(w, depth), "{:g}".format(p.joint_width),
                      "above")
            a = self.points[0][0]
            label = "{:g}°".format(p.dovetail_angle)
            mid = at((a - w) / 2, depth / 2)
            fw = painter.fontMetrics().horizontalAdvance(label)
            painter.drawText(QtCore.QPointF(mid.x() - fw - 8, mid.y()), label)
        painter.setPen(accent if self.short_neck else fg)
        painter.drawText(QtCore.QRectF(rect.left(), rect.bottom() - cap_h, rect.width(), cap_h),
                         wrap, self.caption)

    @staticmethod
    def _dim(painter, a, b, label, where):
        """A dimension line from ``a`` to ``b`` with arrow ends and ``label``."""
        painter.drawLine(a, b)
        dx, dy = b.x() - a.x(), b.y() - a.y()
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        for tip, sign in ((a, 1), (b, -1)):
            for side in (1, -1):
                painter.drawLine(tip, QtCore.QPointF(
                    tip.x() + sign * 5 * ux - side * 3 * uy, tip.y() + sign * 5 * uy + side * 3 * ux))
        fm = painter.fontMetrics()
        w, h = fm.horizontalAdvance(label), fm.height()
        mid = QtCore.QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)
        if where == "right":   # beside a vertical line, behind the end of a horizontal one
            x = max(a.x(), b.x()) + 6 if abs(dx) > abs(dy) else mid.x() + 4
            pos = QtCore.QPointF(x, mid.y() + h / 3)
        elif where == "above":
            pos = QtCore.QPointF(mid.x() - w / 2, mid.y() - 4)
        else:
            pos = QtCore.QPointF(mid.x() - w / 2, mid.y() + h)
        painter.drawText(pos, label)
