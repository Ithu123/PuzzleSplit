# SPDX-License-Identifier: MIT
"""Test models, built by code (ADR-0011: no binary .FCStd fixtures).

All models lie in the XY plane with the underside at z = 0 and the corner at the origin.
Dimensions in mm.
"""

import Part
from FreeCAD import Vector as V


def plain_plate(w=300.0, h=230.0, t=2.0):
    """Rectangular plate, larger than A4."""
    return Part.makeBox(w, h, t)


def plate_with_rib(w=300.0, h=230.0, t=1.0, rib_w=8.0, rib_h=3.5, rib_x=None):
    """Thin plate with one rib along Y and a rim around the edge.

    Models the situation of the CD binder page: the plate is too thin for joints, the rib in
    the middle (``rib_w`` wide, total height ``rib_h``) is where a seam with joints belongs.
    """
    if rib_x is None:
        rib_x = w / 2.0
    rim = 2.0
    shape = Part.makeBox(w, h, t)
    outer = Part.makeBox(w, h, rib_h)
    inner = Part.makeBox(w - 2 * rim, h - 2 * rim, rib_h, V(rim, rim, 0))
    shape = shape.fuse(outer.cut(inner))
    shape = shape.fuse(Part.makeBox(rib_w, h, rib_h, V(rib_x - rib_w / 2.0, 0, 0)))
    return shape.removeSplitter()


def _rounded_box(x, y, w, h, z, r):
    box = Part.makeBox(w, h, z, V(x, y, 0))
    upright = [e for e in box.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > 1e-6]
    return box.makeFillet(r, upright)


def _ring_sector(cx, cy, ri, ra, h, start_deg, end_deg, z=0.0):
    s = Part.makeCylinder(ra, h, V(0, 0, z), V(0, 0, 1), end_deg - start_deg)
    s = s.cut(Part.makeCylinder(ri, h, V(0, 0, z), V(0, 0, 1), end_deg - start_deg))
    s.rotate(V(0, 0, 0), V(0, 0, 1), start_deg)
    s.translate(V(cx, cy, 0))
    return s


# CD page: 2 x 2 CDs, cell = CD diameter + play, 20 mm wide ribs between the cells.
CD_CELL = 121.0
CD_RIB = 20.0
CD_RIM = 2.0
CD_LEFT = 6.5                     # binder-hole strip left of the first CD cell
CD_W = CD_LEFT + 2 * CD_CELL + CD_RIB + CD_RIM          # 270.5
CD_H = 2 * CD_CELL + CD_RIB + 2 * CD_RIM                # 266
CD_RIB_X = CD_LEFT + CD_CELL + CD_RIB / 2.0             # centre line of the vertical rib


def cd_page_a4plus():
    """Reference project 1 (SPEC §8), simplified: binder page for 4 CDs, larger than A4.

    1.0 mm plate, 3.5 mm rim and widened ribs (a cross between the CD cells), binder holes
    with rings, CD support rings, snap posts with slots through the plate, finger grips.
    The seams belong on the rib centre lines ``x = CD_RIB_X`` and ``y = 0``.
    Modelled after the owner's ``CD-Ordnerseite.py``.
    """
    t, h = 1.0, 3.5
    y0 = -CD_H / 2.0
    shape = _rounded_box(0, y0, CD_W, CD_H, t, 4.0)
    rim = _rounded_box(0, y0, CD_W, CD_H, h, 4.0).cut(
        _rounded_box(CD_RIM, y0 + CD_RIM, CD_W - 2 * CD_RIM, CD_H - 2 * CD_RIM, h, 2.0))
    shape = shape.fuse(rim)
    shape = shape.fuse(Part.makeBox(CD_W, CD_RIB, h, V(0, -CD_RIB / 2.0, 0)))
    shape = shape.fuse(Part.makeBox(CD_RIB, CD_H, h, V(CD_RIB_X - CD_RIB / 2.0, y0, 0)))
    centers = [(CD_LEFT + CD_CELL / 2.0 + dx, dy)
               for dx in (0.0, CD_CELL + CD_RIB)
               for dy in (-(CD_CELL + CD_RIB) / 2.0, (CD_CELL + CD_RIB) / 2.0)]
    holes = [(12.0, cy + dy) for _, cy in centers[:2] for dy in (-40.0, 40.0)]
    for x, y in holes:
        shape = shape.fuse(Part.makeCylinder(7.0, h, V(x, y, 0)))
    for cx, cy in centers:
        support = Part.makeCylinder(16.0, 0.4, V(cx, cy, t)).cut(
            Part.makeCylinder(9.5, 0.4, V(cx, cy, t)))
        shape = shape.fuse(support)
        for k in range(3):
            shape = shape.cut(_ring_sector(cx, cy, 5.6, 8.1, t + 2, k * 120 + 5, k * 120 + 100,
                                           -1))
        shape = shape.fuse(Part.makeCylinder(5.6, h, V(cx, cy, 0)))
        for k in range(3):
            shape = shape.fuse(_ring_sector(cx, cy, 6.35, 7.35, h - 0.15, k * 120 - 20,
                                            k * 120 + 85))
    for x, y in holes:
        shape = shape.cut(Part.makeCylinder(3.25, h, V(x, y, 0)))
    for _, cy in centers[:2]:
        shape = shape.cut(Part.makeCylinder(12.0, h + 2, V(CD_W, cy, -1)))
    return shape.removeSplitter()


# Sign: 320 x 160 x 4 plate, 20 mm frame, 3 mm deep pocket (1 mm floor), 4 mounting holes.
SIGN_W, SIGN_H, SIGN_T = 320.0, 160.0, 4.0
SIGN_FRAME = 20.0


def sign():
    """Reference project 2 (SPEC §8): a plate with a recessed pocket for separate letters.

    The pocket floor is 1 mm thin; joints belong in the 4 mm high frame.
    """
    f = SIGN_FRAME
    shape = Part.makeBox(SIGN_W, SIGN_H, SIGN_T)
    shape = shape.cut(Part.makeBox(SIGN_W - 2 * f, SIGN_H - 2 * f, 3.0, V(f, f, 1.0)))
    for x in (10.0, SIGN_W - 10.0):
        for y in (10.0, SIGN_H - 10.0):
            shape = shape.cut(Part.makeCylinder(2.5, SIGN_T, V(x, y, 0)))
    return shape.removeSplitter()


# Seams for the reference fixtures, shared by the tests and examples/demo_reference_parts.py.

def cd_seams():
    """CD page A4+: one seam along each 20 mm rib, crossing in the middle (X junction)."""
    w, h, x = CD_W, CD_H, CD_RIB_X
    return [Part.LineSegment(V(-10, 0, 0), V(w + 10, 0, 0)).toShape(),
            Part.LineSegment(V(x, -h / 2 - 10, 0), V(x, h / 2 + 10, 0)).toShape()]


def sign_seam():
    """Sign: S-shaped seam between the letters, crossing the frame at top and bottom."""
    bs = Part.BSplineCurve()
    bs.interpolate([V(160, -15, 0), V(160, 0, 0), V(160, 20, 0), V(150, 60, 0), V(170, 100, 0),
                    V(160, 140, 0), V(160, 160, 0), V(160, 175, 0)])
    return bs.toShape()
