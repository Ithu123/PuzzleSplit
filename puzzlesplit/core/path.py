# SPDX-License-Identifier: MIT
"""Seam paths (FR-03, FR-04, ADR-0015).

A *path* is a chain of edges walked in one direction, parametrised by arc length ``u`` (mm)
from its start. Lines, arcs, B-splines and any other planar curve are handled the same way.
All coordinates are in the local sketch frame: the seams lie in ``z = 0``.

``build_paths`` turns the loose edges of the seam sketches into paths: edges are joined at
shared end points, and a node where three or more edges meet ends a path (it becomes a
junction). Chains that close on themselves are *closed seams*.
"""

import math
from dataclasses import dataclass

import Part
from FreeCAD import Vector

TOL = 1e-7          # geometric coincidence
NODE_TOL = 1e-4     # end points closer than this are treated as connected
CORNER_DEG = 20.0   # a tangent change above this is a corner (FR-25 keeps joints away)
Z = Vector(0, 0, 1)


def _normalize_param(curve, t, first, last):
    if curve.isPeriodic():
        per = curve.period()
        while t < first - 1e-9:
            t += per
        while t > last + 1e-9:
            t -= per
    return min(max(t, first), last)


@dataclass
class Seg:
    """One edge of a path. ``forward``: the path walks in the curve's parameter direction."""

    edge: object
    curve: object
    forward: bool
    u0: float
    length: float

    @property
    def first(self):
        return self.edge.FirstParameter

    @property
    def last(self):
        return self.edge.LastParameter

    def t_at(self, s):
        """Curve parameter at arc length ``s`` from the walking start of this segment."""
        s = min(max(s, 0.0), self.length)
        if not self.forward:
            s = self.length - s
        return self.edge.getParameterByLength(s)

    def u_at(self, t):
        """Path parameter ``u`` of the curve parameter ``t``."""
        t = _normalize_param(self.curve, t, self.first, self.last)
        if self.forward:
            s = self.curve.length(self.first, t) if t > self.first else 0.0
        else:
            s = self.curve.length(t, self.last) if t < self.last else 0.0
        return self.u0 + min(s, self.length)

    def tangent_t(self, t):
        tan = Vector(self.curve.tangent(t)[0])
        tan.z = 0
        tan.normalize()
        return tan if self.forward else -tan


class Path:
    """A seam as a walkable chain of segments."""

    def __init__(self, oriented_edges, closed):
        self.closed = closed
        self.segs = []
        u = 0.0
        for edge, forward in oriented_edges:
            seg = Seg(edge, edge.Curve, forward, u, edge.Length)
            self.segs.append(seg)
            u += seg.length
        self.length = u

    # --- evaluation -------------------------------------------------------------------
    def _norm_u(self, u):
        if self.closed:
            return u % self.length
        return min(max(u, 0.0), self.length)

    def locate(self, u):
        """``(seg, t)`` for path parameter ``u``."""
        u = self._norm_u(u)
        for seg in self.segs:
            if u <= seg.u0 + seg.length + TOL:
                return seg, seg.t_at(u - seg.u0)
        seg = self.segs[-1]
        return seg, seg.t_at(seg.length)

    def point(self, u):
        seg, t = self.locate(u)
        p = seg.curve.value(t)
        return Vector(p.x, p.y, 0)

    def tangent(self, u):
        seg, t = self.locate(u)
        return seg.tangent_t(t)

    def normal(self, u):
        """Unit normal pointing to the left of the walking direction."""
        return Z.cross(self.tangent(u))

    def edges_between(self, a, b):
        """Trimmed edges covering ``a <= u <= b`` (``0 <= a < b <= length``)."""
        out = []
        for seg in self.segs:
            s0 = max(a, seg.u0) - seg.u0
            s1 = min(b, seg.u0 + seg.length) - seg.u0
            if s1 - s0 <= TOL:
                continue
            t0, t1 = seg.t_at(s0), seg.t_at(s1)
            out.append(Part.Edge(seg.curve, min(t0, t1), max(t0, t1)))
        return out

    def u_of_point(self, p):
        """``(distance, u)`` of the point on the path closest to ``p``."""
        v = Part.Vertex(Vector(p.x, p.y, 0))
        best = None
        for seg in self.segs:
            d, pts, _ = seg.edge.distToShape(v)
            if best is None or d < best[0] - TOL:
                best = (d, seg.u_at(seg.curve.parameter(pts[0][0])))
        return best

    def shape(self):
        return Part.Compound([seg.edge for seg in self.segs])

    def corners(self):
        """``u`` values where the tangent turns by more than ``CORNER_DEG``."""
        out = []
        n = len(self.segs)
        pairs = range(n) if self.closed else range(n - 1)
        for i in pairs:
            a, b = self.segs[i], self.segs[(i + 1) % n]
            ta = a.tangent_t(a.t_at(a.length))
            tb = b.tangent_t(b.t_at(0.0))
            if math.degrees(ta.getAngle(tb)) > CORNER_DEG:
                out.append((a.u0 + a.length) % self.length if self.closed else a.u0 + a.length)
        return out

    def signed_area(self):
        pts = []
        for seg in self.segs:
            for k in range(16):
                p = seg.curve.value(seg.t_at(seg.length * k / 16.0))
                pts.append((p.x, p.y))
        return 0.5 * sum(x0 * y1 - x1 * y0
                         for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))

    def reversed(self):
        return Path([(s.edge, not s.forward) for s in reversed(self.segs)], self.closed)


def build_paths(edges):
    """Group loose edges into paths. Returns a list of ``Path`` in a stable order.

    Order: by the lowest input index of their edges. Direction: the lowest-index edge is
    walked in its own parameter direction. Closed paths are turned counter-clockwise, so that
    *left* is always the inside (ADR-0016).
    """
    nodes = []

    def node(p):
        for i, q in enumerate(nodes):
            if (p - q).Length < NODE_TOL:
                return i
        nodes.append(p)
        return len(nodes) - 1

    split_edges = []
    for e in edges:   # a closed edge (full circle) is split in two, so u is unique on each part
        a, b = e.valueAt(e.FirstParameter), e.valueAt(e.LastParameter)
        if (a - b).Length < NODE_TOL and e.Length > TOL:
            mid = 0.5 * (e.FirstParameter + e.LastParameter)
            split_edges.extend([Part.Edge(e.Curve, e.FirstParameter, mid),
                                Part.Edge(e.Curve, mid, e.LastParameter)])
        else:
            split_edges.append(e)
    edges = split_edges
    ends = []
    for e in edges:
        if e.Length < TOL:
            raise ValueError("a seam contains an edge of zero length")
        ends.append((node(e.valueAt(e.FirstParameter)), node(e.valueAt(e.LastParameter))))
    adj = [[] for _ in nodes]
    for i, (a, b) in enumerate(ends):
        adj[a].append(i)
        adj[b].append(i)
    used = set()

    def walk(start, ei):
        chain, n = [], start
        while True:
            a, b = ends[ei]
            forward = a == n
            chain.append((ei, forward))
            used.add(ei)
            n = b if forward else a
            if len(adj[n]) != 2:
                break
            nxt = [k for k in adj[n] if k not in used]
            if not nxt:
                break
            ei = nxt[0]
        return chain, n

    chains = []
    for n in range(len(nodes)):
        if len(adj[n]) != 2:
            for ei in adj[n]:
                if ei not in used:
                    chain, end = walk(n, ei)
                    chains.append((chain, end == n))
    for ei in range(len(edges)):
        if ei not in used:
            chain, _ = walk(ends[ei][0], ei)
            chains.append((chain, True))

    paths = []
    for chain, closed in sorted(chains, key=lambda c: min(ei for ei, _ in c[0])):
        lowest = min(chain)
        if not lowest[1]:
            chain = [(ei, not fwd) for ei, fwd in reversed(chain)]
        path = Path([(edges[ei], fwd) for ei, fwd in chain], closed)
        if closed and path.signed_area() < 0:
            path = path.reversed()
        paths.append(path)
    return paths
