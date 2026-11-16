# SPDX-License-Identifier: MIT
"""Material height along a seam (FR-24, FR-41; ADR-0014 answers SPEC Q1).

For a set of *rows*, curves parallel to the seam at a signed offset ``v`` (left > 0), the
material height ``h(u)`` is the total length of material on the vertical line through the
row point at seam parameter ``u``. Each row costs one boolean: the vertical curtains along
all segments of the row are intersected with the part in one go, and the section faces are
evaluated in Python.
"""

import math

import Part
from FreeCAD import Vector

from . import intervals as iv

Z = Vector(0, 0, 1)
H_EPS = 1e-6


class Profile:
    """Piecewise-constant material height along one row: sorted ``(u0, u1, h)``."""

    def __init__(self, pieces, length, closed):
        self.length = length
        self.closed = closed
        self.pieces = pieces

    def _spans(self, a, b):
        if self.closed:
            return iv.wrap([(a, b)], self.length)
        return [(a, b)]

    def min_over(self, a, b):
        """Smallest height for ``a <= u <= b``. Outside the row (open seams) counts as 0."""
        m = math.inf
        for lo, hi in self._spans(a, b):
            covered = 0.0
            for u0, u1, h in self.pieces:
                o0, o1 = max(lo, u0), min(hi, u1)
                if o1 - o0 > iv.EPS:
                    m = min(m, h)
                    covered += o1 - o0
            if covered < hi - lo - 1e-6:
                return 0.0
        return 0.0 if m is math.inf else m

    def where(self, test):
        return iv.merge([(u0, u1) for u0, u1, h in self.pieces if test(h)])

    def material(self):
        return self.where(lambda h: h > H_EPS)

    def below(self, hmin):
        """Where the height is below ``hmin``, including stretches without any material."""
        return iv.subtract([(0.0, self.length)], self.where(lambda h: h >= hmin - H_EPS))


def row_offsets(depth, wall, step):
    """Offsets ``v`` of the rows: 0, ±wall, ±depth, ±(depth+wall), and fill-ins ≤ ``step``."""
    marks = sorted({0.0, wall, depth, depth + wall})
    pos = [0.0]
    for a, b in zip(marks, marks[1:]):
        n = max(1, math.ceil((b - a) / step - 1e-9))
        pos.extend(a + (b - a) * k / n for k in range(1, n + 1))
    return sorted({round(v, 9) for v in pos} | {round(-v, 9) for v in pos})


ROW_DEFLECTION = 0.05  # mm; rows along free-form curves are polylines this close to the curve


def _row_shape(seg, v):
    """The row at offset ``v`` (left > 0) along one path segment, as an edge or a wire.

    Lines and circles stay exact (fast booleans). Other curves become a fine polyline, because
    booleans with extruded offset or B-spline curves are several times slower (ADR-0014).
    """
    curve = seg.curve
    if isinstance(curve, Part.Line):
        row = curve.copy()
        row.translate(Z.cross(seg.tangent_t(seg.first)) * v)
        return Part.Edge(row, seg.first, seg.last)
    if isinstance(curve, Part.Circle):
        mid = 0.5 * (seg.first + seg.last)
        p = curve.value(mid)
        inward = Z.cross(seg.tangent_t(mid)).dot(curve.Center - p) > 0
        radius = curve.Radius - v if inward else curve.Radius + v
        if radius < 1e-6:
            return None
        row = curve.copy()
        row.Radius = radius
        return Part.Edge(row, seg.first, seg.last)
    if abs(v) < 1e-12:
        edge = seg.edge
    else:
        edge = Part.Edge(Part.OffsetCurve(curve, -v if seg.forward else v, Z), seg.first, seg.last)
    pts = edge.discretize(Deflection=ROW_DEFLECTION)
    return Part.makePolygon([Vector(q.x, q.y, 0) for q in pts])


def _segments(face):
    """Boundary of a curtain section face as straight pieces of 3D points."""
    out = []
    for edge in face.Edges:
        straight = isinstance(edge.Curve, Part.Line)
        if not straight:
            bb = edge.BoundBox
            straight = bb.ZLength < 1e-9 or (bb.XLength < 1e-9 and bb.YLength < 1e-9)
        pts = [v.Point for v in edge.Vertexes] if straight else edge.discretize(Deflection=0.02)
        if len(pts) == 1:
            continue
        out.extend(zip(pts, pts[1:]))
    return out


def _chord(segs_uz, u):
    zs = sorted(z0 + (z1 - z0) * (u - u0) / (u1 - u0)
                for (u0, z0), (u1, z1) in segs_uz if (u0 - u) * (u1 - u) < 0)
    return sum(zs[i + 1] - zs[i] for i in range(0, len(zs) - 1, 2))


def _seg_lookup(row_edges, p):
    """Index of the segment whose row edge the plan point ``p`` lies on.

    ``row_edges``: ``[(edge, (xmin, xmax, ymin, ymax), seg_index), ...]``.
    """
    q = Vector(p.x, p.y, 0)
    near = [(e, k) for e, (x0, x1, y0, y1), k in row_edges
            if x0 - 1e-6 <= q.x <= x1 + 1e-6 and y0 - 1e-6 <= q.y <= y1 + 1e-6]
    if len(near) == 1:
        return near[0][1]
    best = None
    for edge, k in near:
        d = edge.distToShape(Part.Vertex(q))[0]
        if best is None or d < best[0]:
            best = (d, k)
    return None if best is None else best[1]


def _probe_point(face):
    """A point of ``face`` away from its vertical edges, so that it lies on one row edge only."""
    for edge in face.Edges:
        bb = edge.BoundBox
        if bb.XLength + bb.YLength > 1e-6:
            return edge.valueAt(0.5 * (edge.FirstParameter + edge.LastParameter))
    return None


def _curtain(row, zmin, zmax):
    row = row.copy()
    row.translate(Vector(0, 0, zmin - 1))
    return row.extrude(Vector(0, 0, zmax - zmin + 2))


def _sections(local_shape, path, v, zmin, zmax):
    """Section faces of the row at offset ``v``, grouped by path segment: ``{k: [faces]}``.

    One boolean for the whole row (ADR-0014): the curtains of all segments are cut in one
    compound, and every section face is mapped back to the segment whose row it lies on.
    Segments whose row cannot be built are missing from the result (no material).
    """
    rows = {}
    for k, seg in enumerate(path.segs):
        try:
            row = _row_shape(seg, v)
        except Exception:  # degenerate offset (e.g. inside a small arc)
            row = None
        if row is not None:
            rows[k] = row
    out = {k: [] for k in rows}
    if not rows:
        return out
    try:
        section = local_shape.common(Part.Compound([_curtain(r, zmin, zmax) for r in rows.values()]))
    except Exception:  # fall back to one boolean per segment
        for k, row in rows.items():
            try:
                out[k] = local_shape.common(_curtain(row, zmin, zmax)).Faces
            except Exception:
                del out[k]
        return out
    row_edges = []
    for k, r in rows.items():
        for e in r.Edges:
            bb = e.BoundBox
            row_edges.append((e, (bb.XMin, bb.XMax, bb.YMin, bb.YMax), k))
    for face in section.Faces:
        if face.Area < 1e-9:
            continue
        p = _probe_point(face)
        k = None if p is None else _seg_lookup(row_edges, p)
        if k is not None:
            out[k].append(face)
    return out


def row_profile(local_shape, path, v, zmin, zmax):
    """``Profile`` of the row at offset ``v``. Rows that cannot be built count as no material."""
    pieces = []
    sections = _sections(local_shape, path, v, zmin, zmax)
    for k, seg in enumerate(path.segs):
        u_lo, u_hi = seg.u0, seg.u0 + seg.length
        if k not in sections:
            pieces.append((u_lo, u_hi, 0.0))
            continue
        cache = {}

        def u_of(p, seg=seg, cache=cache):
            key = (round(p.x, 9), round(p.y, 9))
            if key not in cache:
                cache[key] = seg.u_at(seg.curve.parameter(Vector(p.x, p.y, 0)))
            return cache[key]

        faces = []   # (u_min, u_max, segments in (u, z))
        cuts = {u_lo, u_hi}
        for face in sections[k]:
            segs_uz = [((u_of(p), p.z), (u_of(q), q.z)) for p, q in _segments(face)]
            us = [u for seg_uz in segs_uz for u, _ in seg_uz]
            cuts.update(us)
            faces.append((min(us), max(us), segs_uz))
        cuts = sorted(c for c in cuts if u_lo - 1e-9 <= c <= u_hi + 1e-9)
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 1e-9:
                continue
            m = 0.5 * (a + b)
            h = sum(_chord(f, m) for lo, hi, f in faces if lo < m < hi)
            if pieces and abs(pieces[-1][2] - h) < 1e-9 and abs(pieces[-1][1] - a) < 1e-9:
                pieces[-1] = (pieces[-1][0], b, h)
            else:
                pieces.append((a, b, h))
    return Profile(pieces, path.length, path.closed)


def corridor(local_shape, path, reach, zmin, zmax):
    """The part cropped to the bounding box of the path plus ``reach``: fewer faces make the
    row booleans several times faster on detailed parts.

    A tighter band around the path was measured as well (2026-11-16): it is not faster on
    diagonal seams, because OCC skips faces far from the curtain cheaply anyway, and slower on
    polylines, because the band adds many faces to the cropped part.
    """
    bb = path.shape().BoundBox
    box = Part.makeBox(bb.XLength + 2 * reach, bb.YLength + 2 * reach, zmax - zmin + 2,
                       Vector(bb.XMin - reach, bb.YMin - reach, zmin - 1))
    return local_shape.common(box)


def profiles(local_shape, path, offsets, zmin, zmax):
    """``{v: Profile}`` for all ``offsets``."""
    reach = max(abs(v) for v in offsets) + 1.0
    part = corridor(local_shape, path, reach, zmin, zmax) if len(offsets) > 1 else local_shape
    return {v: row_profile(part, path, v, zmin, zmax) for v in offsets}
