# SPDX-License-Identifier: MIT
"""Shrunk-region partition (ADR-0005), in the local sketch frame (z = split direction)."""

import Part
from FreeCAD import Vector


def outer_face(bound_box, margin):
    """Rectangle in z = 0 that covers the part's projection with ``margin`` on every side."""
    x0, y0 = bound_box.XMin - margin, bound_box.YMin - margin
    x1, y1 = bound_box.XMax + margin, bound_box.YMax + margin
    pts = [Vector(x0, y0, 0), Vector(x1, y0, 0), Vector(x1, y1, 0), Vector(x0, y1, 0)]
    return Part.Face(Part.makePolygon(pts + [pts[0]]))


def regions(outer, seam_wires):
    """Split ``outer`` by all seam wires. Returns the region faces in a stable order."""
    if not seam_wires:
        return [outer]
    fused, _ = outer.generalFuse(seam_wires)
    faces = list(fused.Faces)
    faces.sort(key=lambda f: (round(f.CenterOfMass.y, 3), round(f.CenterOfMass.x, 3)))
    return faces


def shrink(region, d):
    """``region`` shrunk by ``d``: the outline moves in, holes grow. ``None`` if nothing is left.

    ``makeOffset2D`` on a face with holes loses the holes, so each wire is offset on its own.
    """
    outer = Part.Face(region.OuterWire).makeOffset2D(-d, 0, False, False, False)
    if not outer.Faces:
        return None
    holes = [Part.Face(w).makeOffset2D(d, 0, False, False, False)
             for w in region.Wires if not w.isSame(region.OuterWire)]
    if holes:
        outer = outer.cut(holes)
        if not outer.Faces:
            return None
    return outer


def piece_for_region(local_shape, region, clearance, zmin, zmax):
    """``local_shape`` ∩ (region shrunk by clearance/2, extruded through the whole part)."""
    face = region
    if clearance > 0:
        face = shrink(region, clearance / 2.0)
        if face is None:
            return None
    face = face.copy()
    face.translate(Vector(0, 0, zmin - 1))
    prism = face.extrude(Vector(0, 0, zmax - zmin + 2))
    piece = local_shape.common(prism)
    if not piece.Solids:
        return None
    try:
        piece = piece.removeSplitter()
    except Exception:  # removeSplitter is cosmetic; keep the raw result if OCC refuses
        pass
    return piece
