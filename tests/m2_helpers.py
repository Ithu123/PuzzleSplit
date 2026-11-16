# SPDX-License-Identifier: MIT
"""Shared helpers for the M2 tests (not a test module)."""

import FreeCAD as App
import Part
from FreeCAD import Vector as V

from puzzlesplit.core import SplitParams, split_shape
from puzzlesplit.core import seams as sm

IDENTITY = App.Placement()
GAP_TOL = 0.005  # mm


def line(x0, y0, x1, y1):
    return Part.LineSegment(V(x0, y0, 0), V(x1, y1, 0)).toShape()


def polyline(*pts):
    return Part.makePolygon([V(x, y, 0) for x, y in pts])


def split(base, seams, plane=IDENTITY, **kw):
    """``plane``: placement of the seam sketch."""
    return split_shape(base, seams, plane, SplitParams(**kw))


def codes(result):
    return [w.code for w in result.warnings]


def mid_z(shape):
    bb = shape.BoundBox
    return 0.5 * (bb.ZMin + bb.ZMax)


def owner(result, x, y, z):
    """Indices of the pieces that contain the point."""
    return [i for i, p in enumerate(result.pieces) if p.isInside(V(x, y, z), 1e-6, True)]


class PieceAsserts:
    """Mixin for unittest.TestCase."""

    def assertValidPieces(self, result, count):
        self.assertEqual(len(result.pieces), count)
        for p in result.pieces:
            self.assertTrue(p.isValid())
            self.assertEqual(len(p.Solids), 1)

    def assertGapsAtLeast(self, result, clearance):
        """No two pieces overlap or come closer than the clearance (FR-11)."""
        ps = result.pieces
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                self.assertGreater(ps[i].distToShape(ps[j])[0], clearance - GAP_TOL)

    def assertGap(self, a, b, clearance):
        self.assertAlmostEqual(a.distToShape(b)[0], clearance, delta=GAP_TOL)


def jointed_centrelines(result, seams, params):
    """The drawn seams with the placed joint profiles, as the split used them (identity
    placement only). Used to check the gap along its whole length (FR-11)."""
    seam_list = sm.make_seams([e for s in seams for e in s.Edges])
    edges = []
    for seam in seam_list:
        joints = [j for j in result.joints if j.seam == seam.index]
        edges.extend(sm.jointed_edges(seam, [j.u for j in joints], [j.side for j in joints],
                                      params.validated(), 1.0))
    return edges


def gap_samples(edges, inside, step=1.0, keep_off=1.0):
    """Points on ``edges`` every ``step`` mm, ``keep_off`` mm away from edge ends (at corners
    the offset gap is legitimately wider), filtered by ``inside(point)``."""
    out = []
    for e in edges:
        s = keep_off
        while s < e.Length - keep_off:
            p = e.valueAt(e.getParameterByLength(s))
            if inside(p):
                out.append(p)
            s += step
    return out


class GapAsserts:
    """Mixin for unittest.TestCase: FR-11 checked everywhere, not only as a minimum."""

    def assertGapEverywhere(self, result, seams, params, inside, z):
        """Every sampled point of the jointed seam is ``clearance / 2`` from both neighbouring
        pieces: the gap is nowhere narrower or wider than ``Clearance`` (FR-11)."""
        half = params.clearance / 2.0
        pts = gap_samples(jointed_centrelines(result, seams, params), inside)
        self.assertGreater(len(pts), 100)
        faces = []   # (bounding box, face, piece index); points are tested against near faces
        for i, piece in enumerate(result.pieces):
            for f in piece.Faces:
                bb = f.BoundBox
                bb.enlarge(0.5)
                faces.append((bb, f, i))
        for p in pts:
            q = V(p.x, p.y, z)
            v = Part.Vertex(q)
            dist = {}
            for bb, f, i in faces:
                if bb.isInside(q):
                    dist[i] = min(dist.get(i, 1e9), f.distToShape(v)[0])
            d = sorted(dist.values())
            self.assertEqual(len(d), 2, msg=f"at {p}: expected two neighbouring pieces")
            self.assertAlmostEqual(d[0], half, delta=GAP_TOL, msg=f"at {p}")
            self.assertAlmostEqual(d[1], half, delta=GAP_TOL, msg=f"at {p}")
