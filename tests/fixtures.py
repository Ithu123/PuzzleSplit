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
