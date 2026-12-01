# SPDX-License-Identifier: MIT
"""M2: real seams — polylines, arcs, B-splines, junctions, closed seams (FR-02..06, FR-21, FR-23)."""

import math
import unittest

import FreeCAD as App
import Part
from FreeCAD import Vector as V

import fixtures
from m2_helpers import GapAsserts, PieceAsserts, codes, line, mid_z, owner, polyline, split
from puzzlesplit.core import SplitParams

DEFAULT_CLEARANCE = SplitParams().clearance

_D = SplitParams()
R_JUNCTION = _D.joint_width / 2 + _D.joint_reach + _D.joint_margin   # junction exclusion


def arc_seam():
    """Arc bulging to +x, drawn across the 300 x 230 plate from bottom to top."""
    return Part.Arc(V(150, -10, 0), V(190, 115, 0), V(150, 240, 0)).toShape()


def s_curve():
    bs = Part.BSplineCurve()
    bs.interpolate([V(150, -10, 0), V(150, 20, 0), V(130, 80, 0), V(170, 150, 0),
                    V(150, 210, 0), V(150, 240, 0)])
    return bs.toShape()


class TestCurvedSeams(GapAsserts, PieceAsserts, unittest.TestCase):
    def check_two(self, seams, **kw):
        base = fixtures.plain_plate()
        r = split(base, seams, **kw)
        self.assertValidPieces(r, 2)
        self.assertGap(*r.pieces, DEFAULT_CLEARANCE)
        self.assertAlmostEqual(r.pieces[0].common(r.pieces[1]).Volume, 0.0, places=6)
        self.assertGreater(len(r.joints), 0)
        self.assertEqual(codes(r), [])
        return r

    def test_fr11_gap_is_clearance_everywhere_on_an_arc_seam(self):
        r = split(fixtures.plain_plate(), [arc_seam()], placement="even", joint_count=4)
        self.assertEqual(len(r.joints), 4)
        self.assertGapEverywhere(r, [arc_seam()], SplitParams(), z=1.0,
                                 inside=lambda p: 0.5 < p.x < 299.5 and 0.5 < p.y < 229.5)

    def test_fr04_polyline_seam(self):
        r = self.check_two([polyline((150, -10), (150, 100), (180, 140), (180, 240))])
        for corner in (V(150, 100, 0), V(180, 140, 0)):
            for j in r.joints:
                self.assertGreater((j.center - corner).Length, R_JUNCTION - 1e-6)

    def test_fr04_arc_seam(self):
        self.check_two([arc_seam()])

    def test_fr04_bspline_seam(self):
        self.check_two([s_curve()])

    def test_fr04_line_arc_line_chain_has_no_corners(self):
        # tangent-continuous: vertical line, quarter arc, horizontal line
        chain = [line(100, -10, 100, 100),
                 Part.Arc(V(100, 100, 0), V(100 + 30 * (1 - math.cos(math.pi / 4)),
                                            100 + 30 * math.sin(math.pi / 4), 0),
                          V(130, 130, 0)).toShape(),
                 line(130, 130, 310, 130)]
        r = self.check_two(chain, placement="even", joint_count=6)
        self.assertEqual(len(r.joints), 6)

    def test_fr20_dovetail_on_curved_and_closed_seams(self):
        circle = Part.Circle(V(150, 115, 0), V(0, 0, 1), 50).toShape()
        for seams in ([arc_seam()], [s_curve()], [circle]):
            with self.subTest(seam=seams[0].Curve.__class__.__name__):
                self.check_two(seams, joint_type="dovetail")

    def test_fr21_knobs_point_along_the_local_normal(self):
        """Every knob tip lies on the seam normal and belongs to the piece on the other side."""
        base = fixtures.plain_plate()
        r = split(base, [arc_seam()], placement="even", joint_count=4)
        self.assertEqual(len(r.joints), 4)
        circle = Part.Arc(V(150, -10, 0), V(190, 115, 0), V(150, 240, 0)).toShape().Curve
        z = mid_z(base)
        for j in r.joints:
            radial = (j.center - circle.Center)
            radial.z = 0
            radial.normalize()
            # The arc runs counter-clockwise around its centre (bottom to top on the right),
            # so left of the seam direction is towards the centre.
            left = -radial
            tip = j.center + left * (j.side * 8 * 0.75)
            root = j.center - left * (j.side * 3.0)
            self.assertEqual(owner(r, tip.x, tip.y, z), owner(r, root.x, root.y, z))
            self.assertEqual(len(owner(r, tip.x, tip.y, z)), 1)

    def test_fr06_curved_seam_in_tilted_plane(self):
        rot = App.Placement(V(5, 7, 11), App.Rotation(V(1, 2, 3), 70))
        base = fixtures.plain_plate()
        flat = split(base, [arc_seam()])
        moved_base, moved_seam = base.copy(), arc_seam()
        moved_base.transformShape(rot.toMatrix())
        moved_seam.transformShape(rot.toMatrix())
        tilted = split(moved_base, [moved_seam], plane=rot)
        self.assertEqual(codes(tilted), [])
        self.assertEqual(len(tilted.joints), len(flat.joints))
        for a, b in zip(sorted(p.Volume for p in flat.pieces),
                        sorted(p.Volume for p in tilted.pieces)):
            self.assertAlmostEqual(a, b, places=2)


class TestJunctions(PieceAsserts, unittest.TestCase):
    def test_fr05_x_junction(self):
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240), line(-10, 115, 310, 115)])
        self.assertValidPieces(r, 4)
        self.assertGapsAtLeast(r, DEFAULT_CLEARANCE)
        self.assertEqual(codes(r), [])
        cross = V(150, 115, 0)
        self.assertGreater(len(r.joints), 4)
        for j in r.joints:
            self.assertGreater((j.center - cross).Length, R_JUNCTION - 1e-6)

    def test_fr05_t_junction_between_sketches(self):
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240), line(-10, 115, 150, 115)])
        self.assertValidPieces(r, 3)
        self.assertGapsAtLeast(r, DEFAULT_CLEARANCE)
        self.assertEqual(codes(r), [])
        for j in r.joints:
            self.assertGreater((j.center - V(150, 115, 0)).Length, R_JUNCTION - 1e-6)

    def test_fr05_t_junction_inside_one_sketch(self):
        sketch = Part.Compound([line(150, -10, 150, 115), line(150, 115, 150, 240),
                                line(150, 115, -10, 115)])
        r = split(fixtures.plain_plate(), [sketch])
        self.assertValidPieces(r, 3)
        self.assertEqual(codes(r), [])

    def test_fr05_t_junction_end_slightly_off_the_seam_is_snapped(self):
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240),
                                           line(-10, 115, 150 - 5e-5, 115)], joint_type="none")
        self.assertValidPieces(r, 3)

    def test_fr05_three_by_three_grid(self):
        seams = [line(100, -10, 100, 240), line(200, -10, 200, 240),
                 line(-10, 77, 310, 77), line(-10, 153, 310, 153)]
        r = split(fixtures.plain_plate(), seams)
        self.assertValidPieces(r, 9)
        self.assertEqual(codes(r), [])


class TestClosedSeams(PieceAsserts, unittest.TestCase):
    def circle(self, r=50.0):
        return Part.Circle(V(150, 115, 0), V(0, 0, 1), r).toShape()

    def test_fr03_closed_seam_cuts_out_an_island(self):
        base = fixtures.plain_plate()
        r = split(base, [self.circle()], joint_type="none")
        self.assertValidPieces(r, 2)
        island = min(r.pieces, key=lambda p: p.Volume)
        self.assertAlmostEqual(island.Volume, math.pi * (50 - DEFAULT_CLEARANCE / 2) ** 2 * 2,
                               places=2)
        self.assertGap(*r.pieces, DEFAULT_CLEARANCE)

    def test_fr03_closed_seam_with_joints(self):
        r = split(fixtures.plain_plate(), [self.circle()])
        self.assertValidPieces(r, 2)
        self.assertGap(*r.pieces, DEFAULT_CLEARANCE)
        self.assertGreaterEqual(len(r.joints), 4)
        self.assertEqual(codes(r), [])

    def test_fr03_closed_polygon_avoids_corners(self):
        square = polyline((100, 60), (200, 60), (200, 170), (100, 170), (100, 60))
        r = split(fixtures.plain_plate(), [square])
        self.assertValidPieces(r, 2)
        corners = [V(100, 60, 0), V(200, 60, 0), V(200, 170, 0), V(100, 170, 0)]
        self.assertGreater(len(r.joints), 0)
        for j in r.joints:
            for c in corners:
                self.assertGreater((j.center - c).Length, R_JUNCTION - 1e-6)

    def test_fr23_left_means_inside_on_closed_seams(self):
        """Clockwise drawing does not matter: with flip=left every knob points inwards."""
        cw = self.circle()
        cw.reverse()
        base = fixtures.plain_plate()
        r = split(base, [cw], placement="even", joint_count=4, flip="left")
        z = mid_z(base)
        outer = max(range(2), key=lambda i: r.pieces[i].Volume)
        for j in r.joints:
            radial = j.center - V(150, 115, 0)
            radial.normalize()
            tip = j.center - radial * 6.0
            self.assertEqual(owner(r, tip.x, tip.y, z), [outer])

    def test_fr05_seam_crossing_a_closed_seam(self):
        r = split(fixtures.plain_plate(), [self.circle(), line(150, -10, 150, 240)])
        self.assertValidPieces(r, 4)
        self.assertEqual(codes(r), [])


class TestSeamInput(unittest.TestCase):
    def u_plate(self):
        return fixtures.plain_plate().cut(Part.makeBox(100, 150, 2, V(100, 0, 0)))

    def test_fr03_open_seam_ending_inside_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "inside the part"):
            split(fixtures.plain_plate(), [polyline((150, -10), (150, 100), (120, 120))])

    def test_fr03_seam_ending_on_the_outline(self):
        """Ends snapped to the outline (external geometry in the Sketcher) are normal
        (ADR-0015); so are ends a hair inside it (below NODE_TOL)."""
        cases = {
            "both ends on the outline": line(150, 0, 150, 230),
            "start on the outline": line(150, 0, 150, 240),
            "end on the outline": line(150, -10, 150, 230),
            "ends 1e-5 mm inside": line(150, 1e-5, 150, 230 - 1e-5),
        }
        for name, seam in cases.items():
            with self.subTest(name):
                r = split(fixtures.plain_plate(), [seam])
                self.assertEqual(len(r.pieces), 2)
                for p in r.pieces:
                    self.assertTrue(p.isValid())
                    self.assertEqual(len(p.Solids), 1)
                self.assertGreater(len(r.joints), 0)
                self.assertEqual(codes(r), [])

    def test_fr03_seam_ending_just_inside_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "start lies inside the part"):
            split(fixtures.plain_plate(), [line(150, 0.01, 150, 240)])

    def test_fr03_seam_not_touching_the_part_warns(self):
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240), line(350, -10, 350, 240)])
        self.assertEqual(len(r.pieces), 2)
        self.assertEqual(codes(r), ["seam-no-material"])
        self.assertEqual(r.warnings[0].seam, 1)

    def test_fr03_straight_continuation_must_not_cut_the_part(self):
        # ends in the notch of the U; continuing it would cut the right leg
        with self.assertRaisesRegex(ValueError, "further out"):
            split(self.u_plate(), [polyline((50, -10), (50, 75), (150, 75))])

    def test_fr03_seam_ending_in_a_notch_towards_open_space(self):
        r = split(self.u_plate(), [polyline((50, 240), (50, 75), (150, 75), (150, -10))],
                  joint_type="none")
        self.assertEqual(len(r.pieces), 2)

    def test_fr05_overlapping_seams_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "overlap"):
            split(fixtures.plain_plate(), [line(150, -10, 150, 200), line(150, 100, 150, 240)])

    def test_fr02_seam_outside_the_sketch_plane_is_rejected(self):
        off = Part.LineSegment(V(150, -10, 0), V(150, 240, 5)).toShape()
        with self.assertRaisesRegex(ValueError, "FR-02"):
            split(fixtures.plain_plate(), [off])


if __name__ == "__main__":
    unittest.main()
