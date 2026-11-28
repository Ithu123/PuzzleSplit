# SPDX-License-Identifier: MIT
"""A tiny stroke font for engraving numbers (FR-60, ADR-0020).

Only the characters a clearance value needs: ``0``-``9``, ``.`` and ``-``. Each glyph is a list
of strokes in a cell 0.6 wide and 1 high (baseline at y = 0). A stroke is a polyline that does
not touch itself; a stroke that ends where it starts is a closed loop, a stroke with a single
point is a dot. Strokes of a glyph may cross each other. Strokes get round ends and joints, so
the glyphs print well with a small nozzle. No font file is needed, so the result is the same on
every system.
"""

import Part
from FreeCAD import Vector

CELL_W = 0.6     # glyph width (font units, the glyph height is 1)
GAP = 0.35       # space between glyphs
DOT_ADVANCE = 0.25

GLYPHS = {
    "0": [[(0.15, 0), (0.45, 0), (0.6, 0.15), (0.6, 0.85), (0.45, 1), (0.15, 1), (0, 0.85),
           (0, 0.15), (0.15, 0)]],
    "1": [[(0.1, 0.8), (0.35, 1), (0.35, 0)]],
    "2": [[(0, 0.85), (0.15, 1), (0.45, 1), (0.6, 0.85), (0.6, 0.6), (0, 0), (0.6, 0)]],
    "3": [[(0, 0.85), (0.15, 1), (0.45, 1), (0.6, 0.85), (0.6, 0.65), (0.45, 0.5), (0.2, 0.5)],
          [(0.45, 0.5), (0.6, 0.35), (0.6, 0.15), (0.45, 0), (0.15, 0), (0, 0.15)]],
    "4": [[(0.45, 0), (0.45, 1)], [(0.45, 1), (0, 0.3), (0.6, 0.3)]],
    "5": [[(0.6, 1), (0, 1), (0, 0.55), (0.45, 0.55), (0.6, 0.4), (0.6, 0.15), (0.45, 0),
           (0, 0)]],
    "6": [[(0.55, 1), (0.25, 1), (0, 0.7), (0, 0.55)],
          [(0, 0.55), (0.45, 0.55), (0.6, 0.4), (0.6, 0.15), (0.45, 0), (0.15, 0), (0, 0.15),
           (0, 0.55)]],
    "7": [[(0, 1), (0.6, 1), (0.2, 0)]],
    "8": [[(0.15, 0.5), (0, 0.65), (0, 0.85), (0.15, 1), (0.45, 1), (0.6, 0.85), (0.6, 0.65),
           (0.45, 0.5), (0.15, 0.5)],
          [(0.15, 0.5), (0.45, 0.5), (0.6, 0.35), (0.6, 0.15), (0.45, 0), (0.15, 0), (0, 0.15),
           (0, 0.35), (0.15, 0.5)]],
    "9": [[(0.6, 0.45), (0.15, 0.45), (0, 0.6), (0, 0.85), (0.15, 1), (0.45, 1), (0.6, 0.85),
           (0.6, 0.45)],
          [(0.6, 0.45), (0.6, 0.3), (0.35, 0), (0.05, 0)]],
    ".": [[(0.05, 0)]],
    "-": [[(0.05, 0.5), (0.55, 0.5)]],
}


def _advance(ch):
    return DOT_ADVANCE if ch == "." else CELL_W + GAP


def text_width(text, height):
    """Width in mm of ``text`` at glyph height ``height``, without the trailing gap."""
    if not text:
        return 0.0
    units = sum(_advance(ch) for ch in text) - (GAP if text[-1] != "." else 0.0)
    return units * height


def strokes(text, height):
    """The strokes of ``text`` in mm, starting at x = 0, baseline y = 0.

    Returns a list of polylines (lists of ``(x, y)``). Raises ValueError on characters the
    font does not have.
    """
    out, x = [], 0.0
    for ch in text:
        if ch not in GLYPHS:
            raise ValueError(f"cannot engrave '{ch}': only digits, '.' and '-' are supported")
        for stroke in GLYPHS[ch]:
            out.append([(x + px * height, py * height) for px, py in stroke])
        x += _advance(ch) * height
    return out


def _stroke_face(points, r):
    """The area within ``r`` of a polyline (round ends and joints), as a face at z = 0."""
    pts = [Vector(x, y, 0) for x, y in points]
    if len(pts) == 1:
        return Part.Face(Part.Wire(Part.makeCircle(r, pts[0])))
    if len(pts) == 2:   # a single segment has no plane to offset in
        p, q = pts
        d = q - p
        d.normalize()
        n = Vector(-d.y, d.x, 0) * r
        return Part.Face(Part.Wire([
            Part.LineSegment(p + n, q + n).toShape(), Part.Arc(q + n, q + d * r, q - n).toShape(),
            Part.LineSegment(q - n, p - n).toShape(), Part.Arc(p - n, p - d * r, p + n).toShape()]))
    wire = Part.makePolygon(pts)
    if (pts[0] - pts[-1]).Length < 1e-9:   # closed loop: a ring
        outer = Part.Face(wire.makeOffset2D(r, join=0))
        inner = Part.Face(wire.makeOffset2D(-r, join=0))
        return outer.cut(inner)
    return Part.Face(wire.makeOffset2D(r, join=0, openResult=False))


def engraving_tool(text, height, stroke_width, depth, origin, top):
    """Solid to cut from a top face at ``z = top`` to engrave ``text``.

    ``origin`` = ``(x, y)`` of the left end of the baseline. The tool reaches ``depth`` below
    ``top`` and 1 mm above it, so it cuts through the top face cleanly (NFR-04). The strokes
    are merged in 2D first, so the cut is one cheap boolean.
    """
    r = stroke_width / 2.0
    faces = []
    for stroke in strokes(text, height):
        face = _stroke_face([(origin[0] + x, origin[1] + y) for x, y in stroke], r)
        if face.Faces[0].normalAt(0, 0).z < 0:   # same orientation, so the faces can merge
            face.reverse()
        faces.append(face)
    area = faces[0].multiFuse(faces[1:]) if len(faces) > 1 else faces[0]
    area = Part.Shell(area.Faces).removeSplitter()   # crossing strokes: one face per region
    area.translate(Vector(0, 0, top - depth))
    return area.extrude(Vector(0, 0, depth + 1.0))


def format_clearance(value):
    """Clearance as engraved: ``0.15``, ``0.2`` -> ``0.20`` (always two decimals, mm)."""
    return f"{value:.2f}"
