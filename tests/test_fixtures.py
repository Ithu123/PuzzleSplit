# SPDX-License-Identifier: MIT
"""The test models themselves are valid (precondition for every geometry test)."""

import unittest

import fixtures


class TestFixtures(unittest.TestCase):
    def assertSingleValidSolid(self, shape):
        self.assertTrue(shape.isValid())
        self.assertEqual(len(shape.Solids), 1)

    def test_plain_plate(self):
        s = fixtures.plain_plate()
        self.assertSingleValidSolid(s)
        self.assertAlmostEqual(s.Volume, 300 * 230 * 2, places=3)

    def test_plate_with_rib(self):
        s = fixtures.plate_with_rib()
        self.assertSingleValidSolid(s)
        bb = s.BoundBox
        self.assertAlmostEqual(bb.XLength, 300, places=6)
        self.assertAlmostEqual(bb.YLength, 230, places=6)
        self.assertAlmostEqual(bb.ZLength, 3.5, places=6)
        # plate + rim + rib, overlaps counted once
        plate = 300 * 230 * 1.0
        rim = (300 * 230 - 296 * 226) * 2.5
        rib = 8 * 226 * 2.5
        self.assertAlmostEqual(s.Volume, plate + rim + rib, places=3)


if __name__ == "__main__":
    unittest.main()
