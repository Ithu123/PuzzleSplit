# SPDX-License-Identifier: MIT
"""M5: defaults calibrated with the coupon prints, short-neck hint (SPEC §7, FR-20, ADR-0025)."""

import unittest

from puzzlesplit.core import SplitParams
from puzzlesplit.core import joints
from puzzlesplit.core.coupon import CouponParams


class TestCalibratedDefaults(unittest.TestCase):
    def test_adr0025_default_values(self):
        p = SplitParams().validated()
        self.assertEqual((p.clearance, p.joint_type), (0.02, "jigsaw"))
        self.assertEqual((p.joint_width, p.joint_reach, p.neck_width), (6.0, 8.0, 3.0))

    def test_adr0025_default_jigsaw_has_a_long_neck_and_locks(self):
        p = SplitParams()
        self.assertAlmostEqual(joints.neck_length(p.joint_width, p.joint_reach, p.neck_width),
                               2.40, delta=0.005)
        self.assertAlmostEqual(joints.undercut(p), 1.48, places=9)   # 3 - 1.5 - 0.02
        self.assertFalse(joints.short_neck(p))

    def test_adr0025_rib_width_for_joints_is_unchanged(self):
        p = SplitParams()
        self.assertAlmostEqual(2 * (p.joint_reach + p.min_wall), 18.4, places=9)

    def test_adr0025_other_defaults_still_valid(self):
        SplitParams(joint_type="dovetail").validated()
        CouponParams().validated()


class TestShortNeck(unittest.TestCase):
    def test_adr0025_short_neck_of_the_first_coupon(self):
        old = SplitParams(joint_width=8, joint_reach=8, neck_width=4)   # neck 0.54 mm
        self.assertTrue(joints.short_neck(old))

    def test_adr0025_printed_long_necks_are_not_short(self):
        for w, r, n in ((8, 10, 4), (6, 8, 3)):   # coupons B and C
            with self.subTest(shape=(w, r, n)):
                self.assertFalse(joints.short_neck(
                    SplitParams(joint_width=w, joint_reach=r, neck_width=n)))

    def test_adr0025_no_neck_is_short(self):
        p = SplitParams(joint_width=8, joint_reach=5, neck_width=4)
        self.assertFalse(joints.has_neck(p.joint_width, p.joint_reach, p.neck_width))
        self.assertTrue(joints.short_neck(p))

    def test_adr0025_limit(self):
        # reach = r + sqrt(r^2 - (n/2)^2) + neck length; head 6, neck 3: 3 + 2.598...
        base = 3 + (9 - 2.25) ** 0.5
        just_short = SplitParams(joint_reach=base + joints.SHORT_NECK - 0.01)
        long_enough = SplitParams(joint_reach=base + joints.SHORT_NECK + 0.01)
        self.assertTrue(joints.short_neck(just_short))
        self.assertFalse(joints.short_neck(long_enough))

    def test_adr0025_only_jigsaw(self):
        for jt in ("dovetail", "none"):
            self.assertFalse(joints.short_neck(SplitParams(joint_type=jt, joint_reach=4)))


if __name__ == "__main__":
    unittest.main()
