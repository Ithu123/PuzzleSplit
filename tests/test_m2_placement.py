# SPDX-License-Identifier: MIT
"""M2: Auto and Manual placement, per-seam options, margins (FR-22..25)."""

import unittest

from FreeCAD import Vector as V

import fixtures
from m2_helpers import PieceAsserts, codes, line, split
from puzzlesplit.core import SeamOptions


def wide_rib_plate():
    """1 mm plate, 3.5 mm rim, 20 mm wide rib along Y at x = 140..160."""
    return fixtures.plate_with_rib(rib_w=20.0)


class TestAuto(PieceAsserts, unittest.TestCase):
    def test_fr24_joints_only_where_the_seam_crosses_the_rib(self):
        r = split(wide_rib_plate(), [line(-10, 115, 310, 115)])
        self.assertValidPieces(r, 2)
        self.assertEqual(len(r.joints), 1)
        # footprint (knob + wall) must stay inside the rib: |x - 150| <= 10 - 4 - 1.2
        self.assertLessEqual(abs(r.joints[0].center.x - 150), 4.8 + 1e-6)
        self.assertEqual(codes(r), [])

    def test_fr24_joints_along_a_rib(self):
        r = split(wide_rib_plate(), [line(150, -10, 150, 240)])
        self.assertValidPieces(r, 2)
        self.assertGreaterEqual(len(r.joints), 4)
        us = [j.u for j in r.joints]
        for a, b in zip(us, us[1:]):
            self.assertGreaterEqual(b - a, 8 + 5 - 1e-9)
        self.assertEqual(codes(r), [])

    def test_fr24_thin_plate_becomes_a_butt_seam_with_warning(self):
        r = split(wide_rib_plate(), [line(75, -10, 75, 240)])
        self.assertValidPieces(r, 2)
        self.assertEqual(r.joints, [])
        self.assertEqual(codes(r), ["butt-section"])

    def test_fr24_min_joint_height(self):
        base = fixtures.plain_plate()                          # 2.0 mm thick
        self.assertGreater(len(split(base, [line(150, -10, 150, 240)]).joints), 0)
        r = split(base, [line(150, -10, 150, 240)], min_joint_height=2.5)
        self.assertEqual(r.joints, [])
        self.assertIn("butt-section", codes(r))

    def test_fr24_one_sided_footprint(self):
        """Seam 2 mm inside the rib's west edge: only knobs pointing east (right) fit."""
        seams = [line(142, -10, 142, 240)]
        for flip, expect in (("right", True), ("left", False), ("alternate", False)):
            with self.subTest(flip=flip):
                r = split(wide_rib_plate(), seams, flip=flip)
                self.assertEqual(bool(r.joints), expect)
                self.assertTrue(all(j.side == -1 for j in r.joints))

    def test_fr25_auto_keeps_away_from_seam_ends(self):
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240)])
        us = [j.u for j in r.joints]
        self.assertGreaterEqual(us[0] - 10, 4 + 5 - 1e-9)       # material starts at u = 10
        self.assertGreaterEqual(240 - us[-1], 4 + 5 - 1e-9)


class TestManual(PieceAsserts, unittest.TestCase):
    def test_fr22_manual_positions_along_the_seam(self):
        opts = {0: SeamOptions(placement="manual", positions=(60.0, 120.5))}
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240)], seam_options=opts)
        self.assertEqual([j.u for j in r.joints], [60.0, 120.5])
        self.assertValidPieces(r, 2)
        self.assertEqual(codes(r), [])

    def test_fr22_manual_positions_as_points(self):
        opts = {0: SeamOptions(placement="manual", positions=(V(151, 100, 0),))}
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240)], seam_options=opts)
        self.assertEqual(len(r.joints), 1)
        self.assertAlmostEqual(r.joints[0].u, 110.0, places=6)

    def test_fr22_manual_placement_for_all_seams(self):
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240)], placement="manual",
                  seam_options={0: SeamOptions(positions=(50.0,))})
        self.assertEqual([j.u for j in r.joints], [50.0])

    def test_fr22_overlapping_manual_joints_are_rejected(self):
        opts = {0: SeamOptions(placement="manual", positions=(60.0, 65.0))}
        with self.assertRaisesRegex(ValueError, "overlap"):
            split(fixtures.plain_plate(), [line(150, -10, 150, 240)], seam_options=opts)

    def test_fr22_manual_joint_off_the_seam_is_rejected(self):
        opts = {0: SeamOptions(placement="manual", positions=(300.0,))}
        with self.assertRaisesRegex(ValueError, "off the seam"):
            split(fixtures.plain_plate(), [line(150, -10, 150, 240)], seam_options=opts)

    def test_fr25_manual_joint_near_a_junction_is_kept_and_reported(self):
        opts = {0: SeamOptions(placement="manual", positions=(120.0,))}
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240), line(-10, 115, 310, 115)],
                  seam_options=opts)
        self.assertIn(120.0, [j.u for j in r.joints if j.seam == 0])   # never moved (ADR-0008)
        self.assertIn("joint-margin", codes(r))
        self.assertValidPieces(r, 4)

    def test_fr22_manual_without_positions_warns(self):
        r = split(fixtures.plain_plate(), [line(150, -10, 150, 240)], placement="manual")
        self.assertEqual(r.joints, [])
        self.assertIn("manual-no-positions", codes(r))


class TestPerSeam(unittest.TestCase):
    def test_fr22_fr23_options_per_seam(self):
        opts = {1: SeamOptions(placement="even", flip="right")}
        r = split(fixtures.plain_plate(), [line(100, -10, 100, 240), line(200, -10, 200, 240)],
                  joint_count=3, seam_options=opts)
        seam0 = [j for j in r.joints if j.seam == 0]
        seam1 = [j for j in r.joints if j.seam == 1]
        self.assertEqual(len(seam1), 3)                        # even, count 3
        self.assertEqual([j.side for j in seam1], [-1, -1, -1])
        self.assertEqual([j.side for j in seam0][:2], [1, -1])  # auto, alternate

    def test_fr22_invalid_seam_option_is_rejected(self):
        with self.assertRaises(ValueError):
            split(fixtures.plain_plate(), [line(150, -10, 150, 240)],
                  seam_options={0: SeamOptions(placement="random")})


if __name__ == "__main__":
    unittest.main()
