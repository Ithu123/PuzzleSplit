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


def _reading_key(face):
    c = face.CenterOfMass
    return (round(c.y, 3), round(c.x, 3))


def _centre_owner(face, plain):
    """Index of the plain region containing the centre of mass of ``face``, or None."""
    c = Part.Vertex(face.CenterOfMass)
    inside = [i for i, p in enumerate(plain) if p.distToShape(c)[0] < 1e-6]
    return inside[0] if len(inside) == 1 else None


def _overlap_owner(face, plain):
    """Index of the plain region ``face`` overlaps most."""
    box = face.BoundBox
    near = [i for i, p in enumerate(plain) if box.intersect(p.BoundBox)]
    if len(near) == 1:
        return near[0]
    return max(near, key=lambda i: face.common(plain[i]).Area)


def _owners(faces, plain):
    """For every face: the index of the plain region it belongs to.

    Usually each face's centre of mass lies in its own plain region; that test is cheap. It
    fails for the frame around a closed seam (its centre lies inside the island) and can fail
    for concave regions. Then two faces claim the same region or a centre lies in none, and
    the faces are assigned by the largest overlap instead (2D booleans, ~0.1 s per split).
    """
    owners = [_centre_owner(f, plain) for f in faces]
    if None in owners or len(set(owners)) != len(owners):
        owners = [_overlap_owner(f, plain) for f in faces]
    return owners


def regions(outer, seam_wires, plain_wires=None):
    """Split ``outer`` by all seam wires. Returns the region faces in a stable order.

    The order is taken from ``plain_wires`` (the same seams without joints), so it does not
    change when joints move or flip sides (FR-14): reading order of the plain regions, bottom
    to top, then left to right.
    """
    if not seam_wires:
        return [outer]
    fused, _ = outer.generalFuse(seam_wires)
    faces = list(fused.Faces)
    if not plain_wires:
        return sorted(faces, key=_reading_key)
    plain = sorted(outer.generalFuse(plain_wires)[0].Faces, key=_reading_key)
    owners = _owners(faces, plain)
    order = sorted(range(len(faces)), key=lambda i: (owners[i], _reading_key(faces[i])))
    return [faces[i] for i in order]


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
