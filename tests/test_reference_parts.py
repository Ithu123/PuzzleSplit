# SPDX-License-Identifier: MIT
"""M2 definition of done: the reference fixtures split without invalid pieces (ROADMAP M2),
plus the NFR-05 timings."""

import time
import unittest

import Part
from FreeCAD import Vector as V

import fixtures
from m2_helpers import PieceAsserts, codes, line, split

BED = "250x210"


def cd_seams():
    w, h, x = fixtures.CD_W, fixtures.CD_H, fixtures.CD_RIB_X
    return [line(-10, 0, w + 10, 0), line(x, -h / 2 - 10, x, h / 2 + 10)]


def sign_seam():
    """S-shaped seam between the letters, crossing the frame at top and bottom."""
    bs = Part.BSplineCurve()
    bs.interpolate([V(160, -15, 0), V(160, 0, 0), V(160, 20, 0), V(150, 60, 0), V(170, 100, 0),
                    V(160, 140, 0), V(160, 160, 0), V(160, 175, 0)])
    return bs.toShape()


def timed(fn):
    t0 = time.perf_counter()
    result = fn()
    return result, time.perf_counter() - t0


class TestReferenceParts(PieceAsserts, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cd = fixtures.cd_page_a4plus()
        cls.sign = fixtures.sign()

    def test_dod_cd_page_a4plus(self):
        r, dt = timed(lambda: split(self.cd, cd_seams(), max_part_size=BED))
        print(f"\n    CD page A4+: {len(r.pieces)} pieces, {len(r.joints)} joints, {dt:.2f} s",
              end="")
        self.assertValidPieces(r, 4)
        self.assertGapsAtLeast(r, 0.15)
        self.assertEqual(codes(r), [])
        self.assertGreaterEqual(len(r.joints), 8)
        for j in r.joints:   # every joint sits in a rib, none in the 1 mm plate
            on_rib = abs(j.center.y) < 1e-6 or abs(j.center.x - fixtures.CD_RIB_X) < 1e-6
            self.assertTrue(on_rib, j.center)
        self.assertAlmostEqual(sum(p.Volume for p in r.pieces), self.cd.Volume, delta=0.02 *
                               self.cd.Volume)

    def test_dod_sign(self):
        r, dt = timed(lambda: split(self.sign, [sign_seam()], max_part_size=BED))
        print(f"\n    sign: {len(r.pieces)} pieces, {len(r.joints)} joints, {dt:.2f} s", end="")
        self.assertValidPieces(r, 2)
        self.assertGap(*r.pieces, 0.15)
        self.assertEqual(codes(r), [])
        self.assertEqual(len(r.joints), 2)
        f = fixtures.SIGN_FRAME
        for j in r.joints:   # joints in the frame, the 1 mm pocket floor is a butt seam
            self.assertTrue(j.center.y < f or j.center.y > fixtures.SIGN_H - f, j.center)

    def test_dod_sign_too_large_without_seam(self):
        r = split(self.sign, [line(-10, 80, 330, 80)], max_part_size=BED)
        self.assertIn("piece-too-large", codes(r))


class TestPerformance(unittest.TestCase):
    def test_nfr05_three_by_three_grid_under_30s(self):
        seams = [line(100, -10, 100, 240), line(200, -10, 200, 240),
                 line(-10, 77, 310, 77), line(-10, 153, 310, 153)]
        for name, base in (("plain", fixtures.plain_plate()), ("rib", fixtures.plate_with_rib())):
            with self.subTest(base=name):
                r, dt = timed(lambda: split(base, seams))
                print(f"\n    NFR-05 3x3 grid {name}: {dt:.2f} s", end="")
                self.assertEqual(len(r.pieces), 9)
                self.assertLess(dt, 30.0)


if __name__ == "__main__":
    unittest.main()
