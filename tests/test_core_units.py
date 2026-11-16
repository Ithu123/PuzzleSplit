# SPDX-License-Identifier: MIT
"""Unit tests of the small core building blocks (intervals, paths, rows, fit check)."""

import math
import unittest

import Part
from FreeCAD import Vector as V

import fixtures
from puzzlesplit.core import intervals as iv
from puzzlesplit.core.heights import Profile, row_offsets, row_profile
from puzzlesplit.core.path import build_paths
from puzzlesplit.core.validate import fit_in_rectangle
from puzzlesplit.core.params import SplitParams


def seg(x0, y0, x1, y1):
    return Part.LineSegment(V(x0, y0, 0), V(x1, y1, 0)).toShape()


class TestIntervals(unittest.TestCase):
    def test_fr24_intervals_merge_subtract_intersect(self):
        self.assertEqual(iv.merge([(3, 4), (0, 1), (0.5, 2)]), [(0, 2), (3, 4)])
        self.assertEqual(iv.subtract([(0, 10)], [(2, 3), (5, 12)]), [(0, 2), (3, 5)])
        self.assertEqual(iv.intersect([(0, 4), (6, 9)], [(3, 7)]), [(3, 4), (6, 7)])

    def test_fr03_intervals_wrap_around_closed_seams(self):
        self.assertEqual(iv.wrap([(-1, 2), (9, 11)], 10), [(0, 2), (9, 10)])
        self.assertEqual(iv.wrap([(-5, 20)], 10), [(0, 10)])

    def test_fr22_even_locates_in_concatenated_intervals(self):
        self.assertEqual(iv.locate([(0, 2), (5, 10)], 3), 6)


class TestPaths(unittest.TestCase):
    def test_fr03_connected_edges_form_one_seam(self):
        paths = build_paths([seg(0, 0, 10, 0), seg(20, 5, 10, 0), seg(20, 5, 30, 5)])
        self.assertEqual(len(paths), 1)
        p = paths[0]
        self.assertFalse(p.closed)
        self.assertAlmostEqual(p.length, 10 + math.hypot(10, 5) + 10, places=9)
        self.assertEqual(p.point(0), V(0, 0, 0))            # drawn direction of edge 0 kept
        self.assertEqual(p.point(p.length), V(30, 5, 0))
        self.assertEqual(len(p.corners()), 2)

    def test_fr05_branch_node_splits_into_seams(self):
        paths = build_paths([seg(0, 0, 10, 0), seg(10, 0, 20, 0), seg(10, 0, 10, 10)])
        self.assertEqual(len(paths), 3)

    def test_fr03_separate_wires_are_separate_seams(self):
        paths = build_paths([seg(0, 0, 10, 0), seg(0, 5, 10, 5)])
        self.assertEqual(len(paths), 2)

    def test_adr0016_closed_seam_is_counter_clockwise(self):
        square_cw = [seg(0, 0, 0, 10), seg(0, 10, 10, 10), seg(10, 10, 10, 0), seg(10, 0, 0, 0)]
        p = build_paths(square_cw)[0]
        self.assertTrue(p.closed)
        self.assertGreater(p.signed_area(), 0)
        # left of a counter-clockwise loop is the inside
        u = 5.0
        inside = p.point(u) + p.normal(u)
        self.assertTrue(0 < inside.x < 10 and 0 < inside.y < 10)

    def test_fr04_arc_length_parameter_on_arc(self):
        arc = Part.Arc(V(10, 0, 0), V(0, 10, 0), V(-10, 0, 0)).toShape()
        p = build_paths([arc])[0]
        self.assertAlmostEqual(p.length, math.pi * 10, places=9)
        mid = p.point(p.length / 2)
        self.assertAlmostEqual(mid.x, 0, places=9)
        self.assertAlmostEqual(mid.y, 10, places=9)
        self.assertAlmostEqual(p.u_of_point(V(0, 12, 0))[1], p.length / 2, places=6)
        n = p.normal(p.length / 2)        # walking from +x to -x over the top: left = down
        self.assertAlmostEqual(n.y, -1, places=9)

    def test_fr20_edges_between_trims_exactly(self):
        p = build_paths([seg(0, 0, 10, 0), seg(10, 0, 10, 10)])[0]
        edges = p.edges_between(5, 15)
        self.assertAlmostEqual(sum(e.Length for e in edges), 10, places=9)


class TestRows(unittest.TestCase):
    def test_adr0014_row_offsets_hit_footprint_borders(self):
        vs = row_offsets(8.0, 1.2, 1.0)
        for v in (0.0, 1.2, 8.0, 9.2, -1.2, -8.0, -9.2):
            self.assertIn(round(v, 9), vs)
        steps = [b - a for a, b in zip(vs, vs[1:])]
        self.assertLessEqual(max(steps), 1.0 + 1e-9)

    def test_adr0014_profile_min_over(self):
        prof = Profile([(0, 10, 2.0), (10, 12, 0.0), (12, 30, 3.5)], 30, False)
        self.assertEqual(prof.min_over(1, 9), 2.0)
        self.assertEqual(prof.min_over(9, 13), 0.0)
        self.assertEqual(prof.min_over(25, 35), 0.0)        # beyond an open seam
        self.assertEqual(prof.below(2.5), [(0, 12)])
        closed = Profile([(0, 30, 2.0)], 30, True)
        self.assertEqual(closed.min_over(-3, 3), 2.0)


    def test_adr0014_row_heights_along_a_polyline(self):
        """The whole row is cut in one boolean; every section face must still be credited to
        the right segment. Zig-zag across the 8 mm rib (x = 146..154, 3.5 mm) of a 1 mm plate."""
        part = fixtures.plate_with_rib()
        path = build_paths([seg(100, 50, 200, 60), seg(200, 60, 100, 70), seg(100, 70, 200, 80)])[0]
        bb = part.BoundBox
        prof = row_profile(part, path, 0.0, bb.ZMin, bb.ZMax)
        self.assertEqual(len(path.segs), 3)
        for k, s in enumerate(path.segs):
            scale = s.length / 100.0                       # u per mm of x
            rib = 46 * scale                               # 46 mm of x before the rib
            with self.subTest(segment=k):
                self.assertAlmostEqual(prof.min_over(s.u0 + 1, s.u0 + rib - 1), 1.0, places=6)
                self.assertAlmostEqual(prof.min_over(s.u0 + rib + 0.1, s.u0 + rib + 7.9 * scale),
                                       3.5, places=6)
                self.assertAlmostEqual(prof.min_over(s.u0 + rib + 8 * scale + 1, s.u0 + s.length - 1),
                                       1.0, places=6)
        self.assertEqual(prof.material(), [(0.0, path.length)])

class TestFit(unittest.TestCase):
    def rect(self, w, h):
        return [(0, 0), (w, 0), (w, h), (0, h)]

    def test_fr42_fits_straight_and_turned_90(self):
        self.assertTrue(fit_in_rectangle(self.rect(240, 200), 250, 210)[0])
        self.assertTrue(fit_in_rectangle(self.rect(200, 240), 250, 210)[0])

    def test_fr42_long_thin_piece_fits_diagonally(self):
        fits, (w, h) = fit_in_rectangle(self.rect(280, 10), 250, 210)
        self.assertTrue(fits)
        self.assertAlmostEqual(w, 280, places=6)
        self.assertAlmostEqual(h, 10, places=6)

    def test_fr42_too_large_piece(self):
        self.assertFalse(fit_in_rectangle(self.rect(260, 220), 250, 210)[0])

    def test_fr42_size_parameter(self):
        self.assertEqual(SplitParams(max_part_size="250x210").part_size(), (250.0, 210.0))
        self.assertEqual(SplitParams(max_part_size=(180, 180)).part_size(), (180.0, 180.0))
        self.assertIsNone(SplitParams(max_part_size="").part_size())
        with self.assertRaises(ValueError):
            SplitParams(max_part_size="big").validated()


if __name__ == "__main__":
    unittest.main()
