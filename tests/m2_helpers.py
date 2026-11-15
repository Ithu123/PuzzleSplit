# SPDX-License-Identifier: MIT
"""Shared helpers for the M2 tests (not a test module)."""

import FreeCAD as App
import Part
from FreeCAD import Vector as V

from puzzlesplit.core import SplitParams, split_shape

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
