# SPDX-License-Identifier: MIT
"""core.split_shape with straight seams (ADR-0005 spike, SPEC FR-01..22, FR-40, NFR-05)."""

import math
import time
import unittest

import FreeCAD as App
import Part
from FreeCAD import Vector as V

import fixtures
from m2_helpers import GapAsserts
from puzzlesplit.core import SplitParams, split_shape

DEFAULT_CLEARANCE = SplitParams().clearance

IDENTITY = App.Placement()
GAP_TOL = 0.005  # mm


def vseam(x, y0=-10.0, y1=240.0):
    """Straight seam along Y at ``x``, drawn across the 300 x 230 test plates."""
    return Part.LineSegment(V(x, y0, 0), V(x, y1, 0)).toShape()


def split(base, seams, placement=IDENTITY, **kw):
    kw.setdefault("placement", "even")  # the M1 tests are about Even placement
    return split_shape(base, seams, placement, SplitParams(**kw))


def codes(result):
    return [w.code for w in result.warnings]


class TestInput(unittest.TestCase):
    def test_fr01_rejects_empty_shape(self):
        with self.assertRaises(ValueError):
            split(Part.Shape(), [vseam(150)])

    def test_fr01_rejects_face_without_solid(self):
        face = fixtures.plain_plate().Faces[0]
        with self.assertRaisesRegex(ValueError, "no solid"):
            split(face, [vseam(150)])

    def test_fr03_rejects_seam_ending_inside_part(self):
        with self.assertRaisesRegex(ValueError, "outside the part"):
            split(fixtures.plain_plate(), [vseam(150, y0=50)])

    def test_fr20_rejects_jigsaw_too_shallow_to_lock(self):
        with self.assertRaises(ValueError):
            split(fixtures.plain_plate(), [vseam(150)], joint_type="jigsaw",
                  joint_width=10, joint_reach=4)


class TestSplitGeometry(GapAsserts, unittest.TestCase):
    """Invariants from ADR-0011 for every joint type."""

    JOINTS = ("none", "jigsaw", "dovetail")

    def check_pair(self, base, result, clearance):
        self.assertEqual(len(result.pieces), 2)
        a, b = result.pieces
        for p in (a, b):
            self.assertTrue(p.isValid())
            self.assertEqual(len(p.Solids), 1)
        self.assertAlmostEqual(a.common(b).Volume, 0.0, places=6)          # no overlap
        self.assertAlmostEqual(a.distToShape(b)[0], clearance, delta=GAP_TOL)  # FR-11
        for p in (a, b):                                                     # FR-12
            self.assertAlmostEqual(p.BoundBox.ZMin, base.BoundBox.ZMin, places=6)
            self.assertAlmostEqual(p.BoundBox.ZMax, base.BoundBox.ZMax, places=6)
        both = a.BoundBox
        both.add(b.BoundBox)                                                 # FR-13
        for attr in ("XMin", "XMax", "YMin", "YMax"):
            self.assertAlmostEqual(getattr(both, attr), getattr(base.BoundBox, attr), places=6)

    def test_fr11_gap_is_clearance_everywhere_along_the_seam(self):
        """Not only the smallest distance: sampled every 1 mm along the seam and around
        every joint, the gap is exactly ``Clearance`` (ADR-0011)."""
        base = fixtures.plain_plate()

        def inside(p):
            return 0.5 < p.x < 299.5 and 0.5 < p.y < 229.5

        cases = [(joint, 0.15) for joint in self.JOINTS] + [("jigsaw", 0.3)]
        for joint, clearance in cases:
            with self.subTest(joint=joint, clearance=clearance):
                kw = dict(joint_type=joint, joint_count=4, clearance=clearance)
                r = split(base, [vseam(150)], **kw)
                self.assertEqual(len(r.joints), 0 if joint == "none" else 4)
                self.assertGapEverywhere(r, [vseam(150)], SplitParams(**kw), inside, z=1.0)

    def test_fr10_fr11_fr12_fr13_plain_plate(self):
        base = fixtures.plain_plate()
        for joint in self.JOINTS:
            with self.subTest(joint=joint):
                self.check_pair(base, split(base, [vseam(150)], joint_type=joint, joint_count=4),
                                DEFAULT_CLEARANCE)

    def test_fr11_fr12_plate_with_rib(self):
        base = fixtures.plate_with_rib()
        for joint in self.JOINTS:
            with self.subTest(joint=joint):
                self.check_pair(base, split(base, [vseam(150)], joint_type=joint, joint_count=4),
                                DEFAULT_CLEARANCE)

    def test_fr11_other_clearance(self):
        base = fixtures.plain_plate()
        self.check_pair(base, split(base, [vseam(150)], clearance=0.3), 0.3)

    def test_fr11_zero_clearance_conserves_volume(self):
        base = fixtures.plain_plate()
        for joint in self.JOINTS:
            with self.subTest(joint=joint):
                r = split(base, [vseam(150)], joint_type=joint, clearance=0.0)
                self.assertAlmostEqual(sum(p.Volume for p in r.pieces), base.Volume, places=3)

    def test_fr11_clearance_removes_exactly_the_kerf_on_butt_seam(self):
        base = fixtures.plain_plate()
        r = split(base, [vseam(150)], joint_type="none", clearance=0.2)
        self.assertAlmostEqual(base.Volume - sum(p.Volume for p in r.pieces),
                               0.2 * 230 * 2, places=3)

    def test_fr10_two_seams_three_pieces(self):
        r = split(fixtures.plain_plate(), [vseam(100), vseam(200)])
        self.assertEqual(len(r.pieces), 3)
        self.assertEqual(codes(r), [])

    def test_fr10_diagonal_seam(self):
        seam = Part.LineSegment(V(-10, -10, 0), V(310, 240, 0)).toShape()
        r = split(fixtures.plain_plate(), [seam])
        self.assertEqual(len(r.pieces), 2)
        self.assertAlmostEqual(r.pieces[0].distToShape(r.pieces[1])[0], DEFAULT_CLEARANCE,
                               delta=GAP_TOL)


class TestJoints(unittest.TestCase):
    def pull_apart_collides(self, result, distance):
        """Move the left piece away from the seam (x = 150) in the plate plane."""
        left, right = sorted(result.pieces, key=lambda p: p.BoundBox.XMin)
        moved = left.copy()
        moved.translate(V(-distance, 0, 0))
        return moved.common(right).Volume > 1e-6

    def test_fr20_fr21_jigsaw_and_dovetail_interlock(self):
        for joint in ("jigsaw", "dovetail"):
            with self.subTest(joint=joint):
                r = split(fixtures.plain_plate(), [vseam(150)], joint_type=joint, joint_count=3)
                self.assertTrue(self.pull_apart_collides(r, 1.0))

    def test_fr20_butt_seam_does_not_interlock(self):
        r = split(fixtures.plain_plate(), [vseam(150)], joint_type="none")
        self.assertFalse(self.pull_apart_collides(r, 1.0))

    def test_fr22_even_count(self):
        r = split(fixtures.plain_plate(), [vseam(150)], joint_count=5)
        us = [j.u for j in r.joints]
        self.assertEqual(len(us), 5)
        steps = [b - a for a, b in zip(us, us[1:])]
        for s in steps:
            self.assertAlmostEqual(s, 230 / 5, places=6)
        # material runs from u = 10 to u = 240 on this seam (drawn from y = -10)
        self.assertAlmostEqual(us[0], 10 + 230 / 10, places=6)

    def test_fr22_even_pitch(self):
        r = split(fixtures.plain_plate(), [vseam(150)], joint_pitch=40)
        self.assertEqual(len(r.joints), round(230 / 40))

    def test_fr22_reduces_count_when_crowded(self):
        r = split(fixtures.plain_plate(), [vseam(150)], joint_count=50)
        self.assertLess(len(r.joints), 50)
        self.assertIn("joints-reduced", codes(r))
        us = [j.u for j in r.joints]
        for a, b in zip(us, us[1:]):
            self.assertGreaterEqual(b - a, 8 + 5 - 1e-9)

    def test_fr23_sides_alternate_by_default(self):
        r = split(fixtures.plain_plate(), [vseam(150)], joint_count=4)
        self.assertEqual([j.side for j in r.joints], [1, -1, 1, -1])

    def test_fr23_fixed_side(self):
        r = split(fixtures.plain_plate(), [vseam(150)], joint_count=3, flip="right")
        self.assertEqual([j.side for j in r.joints], [-1, -1, -1])


class TestValidation(unittest.TestCase):
    def u_plate(self):
        """300 x 230 x 2 plate with a 100 x 150 notch from the bottom edge (a U shape)."""
        return fixtures.plain_plate().cut(Part.makeBox(100, 150, 2, V(100, 0, 0)))

    def test_fr40_piece_with_two_solids_is_reported(self):
        seam = Part.LineSegment(V(-10, 75, 0), V(310, 75, 0)).toShape()
        r = split(self.u_plate(), [seam], joint_type="none")
        self.assertIn("piece-multiple-solids", codes(r))

    def test_fr22_no_joints_over_the_notch(self):
        seam = Part.LineSegment(V(-10, 75, 0), V(310, 75, 0)).toShape()
        r = split(self.u_plate(), [seam], joint_count=3)
        for j in r.joints:
            self.assertFalse(100 <= j.center.x <= 200, f"joint over the notch at x={j.center.x}")

    def test_fr40_sliver_is_reported(self):
        r = split(fixtures.plain_plate(), [vseam(0.5)], joint_type="none", min_piece_volume=500)
        self.assertIn("piece-sliver", codes(r))

    def test_fr40_clean_split_has_no_warnings(self):
        r = split(fixtures.plain_plate(), [vseam(150)])
        self.assertEqual(codes(r), [])


class TestOrientation(unittest.TestCase):
    def test_fr06_any_plate_orientation(self):
        rot = App.Placement(V(5, 7, 11), App.Rotation(V(1, 2, 3), 70))
        base = fixtures.plain_plate()
        flat = split(base, [vseam(150)], joint_count=4)
        moved_base = base.copy()
        moved_base.transformShape(rot.toMatrix())
        moved_seam = vseam(150)
        moved_seam.transformShape(rot.toMatrix())
        tilted = split(moved_base, [moved_seam], placement=rot, joint_count=4)
        self.assertEqual(codes(tilted), [])
        self.assertEqual(len(tilted.pieces), 2)
        for a, b in zip(sorted(p.Volume for p in flat.pieces),
                        sorted(p.Volume for p in tilted.pieces)):
            self.assertAlmostEqual(a, b, places=3)
        self.assertAlmostEqual(tilted.pieces[0].distToShape(tilted.pieces[1])[0], DEFAULT_CLEARANCE,
                               delta=GAP_TOL)

    def test_fr07_warns_when_sketch_not_parallel_to_plate(self):
        # Sketch plane = global XZ. Its seam is the vertical line x = 150, cut along Y.
        upright = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), 90))
        seam = Part.LineSegment(V(150, -10, 0), V(150, 240, 0)).toShape()
        seam.transformShape(upright.toMatrix())
        r = split(fixtures.plain_plate(), [seam], placement=upright, joint_type="none")
        self.assertIn("plane-not-parallel", codes(r))
        self.assertEqual(len(r.pieces), 2)


class TestPerformance(unittest.TestCase):
    def test_nfr05_one_seam_six_joints_under_5s(self):
        for name, base in (("plain", fixtures.plain_plate()), ("rib", fixtures.plate_with_rib())):
            for joint in ("jigsaw", "dovetail"):
                with self.subTest(base=name, joint=joint):
                    t0 = time.perf_counter()
                    split(base, [vseam(150)], joint_type=joint, joint_count=6)
                    dt = time.perf_counter() - t0
                    print(f"\n    NFR-05 {name}/{joint}: {dt:.2f} s", end="")
                    self.assertLess(dt, 5.0)


    def test_nfr05_polyline_with_50_segments_under_5s(self):
        """One boolean per row for the whole seam, not per segment (ADR-0014)."""
        pts = [V(150 + 15 * math.sin(k / 6.0), -10 + k * 5, 0) for k in range(51)]
        t0 = time.perf_counter()
        r = split_shape(fixtures.plain_plate(), [Part.makePolygon(pts)], IDENTITY, SplitParams())
        dt = time.perf_counter() - t0
        print(f"\n    NFR-05 polyline, 50 segments: {dt:.2f} s", end="")
        self.assertEqual(len(r.pieces), 2)
        self.assertGreater(len(r.joints), 0)
        self.assertLess(dt, 5.0)

if __name__ == "__main__":
    unittest.main()
