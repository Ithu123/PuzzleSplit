# SPDX-License-Identifier: MIT
"""M2: joint and size warnings (FR-41, FR-42, FR-43 data side, FR-44)."""

import unittest

import Part
from FreeCAD import Vector as V

import fixtures
from m2_helpers import PieceAsserts, codes, line, split
from puzzlesplit.core import SeamOptions

SEAM = line(150, -10, 150, 240)   # runs +y; "right" (side -1) points to +x


def manual(*us, flip="right"):
    return {0: SeamOptions(placement="manual", flip=flip, positions=us)}


def plate_with_hole(x, y, r):
    return fixtures.plain_plate().cut(Part.makeCylinder(r, 2, V(x, y, 0)))


class TestJointWarnings(PieceAsserts, unittest.TestCase):
    def test_fr41_even_joints_in_a_narrow_rib_hit_thin_material(self):
        r = split(fixtures.plate_with_rib(), [SEAM], placement="even", joint_count=3)
        self.assertEqual(len(r.joints), 3)
        self.assertEqual(codes(r).count("joint-thin-material"), 3)
        self.assertValidPieces(r, 2)   # warnings never stop the split (ADR-0008)

    def test_fr41_joint_over_a_hole(self):
        # knob of joint at u = 125 (y = 115) points to +x and reaches x = 158
        r = split(plate_with_hole(155, 115, 1.5), [SEAM], seam_options=manual(125.0))
        self.assertEqual(codes(r), ["joint-hits-feature"])
        self.assertIn("(150.0, 115.0, 0.0)", r.warnings[0].message)
        self.assertEqual(r.warnings[0].seam, 0)

    def test_fr41_socket_wall_too_thin(self):
        # hole just beyond the knob tip: the knob is fine, the wall around the socket is not
        r = split(plate_with_hole(161.6, 115, 3.0), [SEAM], seam_options=manual(125.0))
        self.assertEqual(codes(r), ["joint-thin-wall"])

    def test_fr41_same_joint_on_the_other_side_is_fine(self):
        r = split(plate_with_hole(161.6, 115, 3.0), [SEAM], seam_options=manual(125.0, flip="left"))
        self.assertEqual(codes(r), [])

    def test_fr22_even_drops_a_joint_over_a_gap_in_the_seam(self):
        # slot on the seam at y = 100..140 (u = 110..150); Even puts the middle joint at u = 125
        slotted = fixtures.plain_plate().cut(Part.makeBox(4, 40, 2, V(148, 100, 0)))
        r = split(slotted, [SEAM], placement="even", joint_count=3)
        self.assertEqual(codes(r), ["joint-dropped-no-material"])
        self.assertEqual(r.warnings[0].seam, 0)
        self.assertEqual(len(r.joints), 2)
        for j in r.joints:
            self.assertFalse(100 - 4 < j.center.y < 140 + 4)
        self.assertValidPieces(r, 2)

    def test_fr24_auto_avoids_the_hole_fr44_seam_is_not_moved(self):
        r = split(plate_with_hole(155, 115, 1.5), [SEAM])
        self.assertEqual(codes(r), [])
        for j in r.joints:
            self.assertGreater(abs(j.center.y - 115), 4 + 1.2 + 1.5 - 1e-6)
        self.assertValidPieces(r, 2)


class TestSizeWarnings(unittest.TestCase):
    def test_fr42_piece_too_large(self):
        r = split(fixtures.plain_plate(), [SEAM], max_part_size="200x200")
        self.assertEqual(codes(r).count("piece-too-large"), 2)
        self.assertEqual({w.piece for w in r.warnings}, {0, 1})

    def test_fr42_pieces_fit_turned(self):
        # halves are about 150 x 230; they fit a 250 x 210 bed turned by 90°
        r = split(fixtures.plain_plate(), [SEAM], max_part_size="250x210")
        self.assertNotIn("piece-too-large", codes(r))

    def test_fr42_off_by_default(self):
        r = split(fixtures.plain_plate(), [SEAM])
        self.assertNotIn("piece-too-large", codes(r))


if __name__ == "__main__":
    unittest.main()
