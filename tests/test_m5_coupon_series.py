# SPDX-License-Identifier: MIT
"""M5: the coupon's clearance series from, to and step (FR-60, ADR-0026)."""

import unittest

import FreeCAD as App

from puzzlesplit.core import ParamError, SplitParams
from puzzlesplit.core import coupon as cp
from puzzlesplit.feature import make_coupon


class TestClearanceSeries(unittest.TestCase):
    def test_fr60_series_from_to_step(self):
        self.assertEqual(cp.clearance_series(0, 0.1, 0.02), (0.0, 0.02, 0.04, 0.06, 0.08, 0.1))
        self.assertEqual(cp.clearance_series(0.05, 0.3, 0.05),
                         (0.05, 0.1, 0.15, 0.2, 0.25, 0.3))
        self.assertEqual(cp.clearance_series(0, 0.1, 0.03), (0.0, 0.03, 0.06, 0.09))
        self.assertEqual(cp.clearance_series(0.1, 0.1, 0.02), (0.1,))

    def test_fr60_series_values_have_two_decimals(self):
        for c in cp.clearance_series(0, 0.19, 0.01):
            self.assertEqual(c, round(c, 2))
        self.assertEqual(cp.clearance_series(0.004, 0.0601, 0.0199), (0.0, 0.02, 0.04, 0.06))

    def test_fr60_series_refuses_bad_input_with_the_field(self):
        cases = (((-0.01, 0.1, 0.02), "start"), ((0.1, 0.05, 0.02), "stop"),
                 ((0, 0.1, 0.004), "step"), ((0, 0.1, 0), "step"),
                 ((0, 0.4, 0.02), "step"))   # 21 pairs
        for args, field in cases:
            with self.subTest(args=args):
                with self.assertRaises(ParamError) as ctx:
                    cp.clearance_series(*args)
                self.assertEqual(ctx.exception.field, field)
        self.assertEqual(len(cp.clearance_series(0, 0.38, 0.02)), cp.MAX_PAIRS)

    def test_fr60_series_of_a_list(self):
        self.assertEqual(cp.series_of([0, 0.02, 0.04, 0.06, 0.08, 0.1]), (0.0, 0.1, 0.02))
        self.assertEqual(cp.series_of([0.15]), (0.15, 0.15, 0.02))
        self.assertIsNone(cp.series_of([0.0, 0.03, 0.1]))   # made by a script
        self.assertIsNone(cp.series_of([]))

    def test_fr60_default_series(self):
        self.assertEqual(cp.DEFAULT_CLEARANCES, (0.0, 0.02, 0.04, 0.06, 0.08, 0.1))
        self.assertEqual(cp.CouponParams().clearances, cp.DEFAULT_CLEARANCES)

    def test_fr60_coupon_errors_name_the_field(self):
        cases = ((dict(thickness=0), "thickness"), (dict(clearances=()), "clearances"),
                 (dict(clearances=(-0.1,)), "clearances"),
                 (dict(joint=SplitParams(joint_type="none")), "joint_type"),
                 (dict(clearances=(0.0, 1.6)), "clearance"))   # over a quarter of the 6 mm head
        for kw, field in cases:
            with self.subTest(kw=kw):
                with self.assertRaises(ParamError) as ctx:
                    cp.CouponParams(**kw).validated()
                self.assertEqual(ctx.exception.field, field)


class TestCouponObjectSeries(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("M5Series")

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def test_fr60_new_coupon_gets_the_default_series(self):
        coupon = make_coupon(self.doc, engrave=False)
        self.assertEqual(list(coupon.Clearances), list(cp.DEFAULT_CLEARANCES))

    def test_fr60_script_list_is_kept(self):
        coupon = make_coupon(self.doc, clearances=[0.0, 0.03, 0.1], engrave=False)
        self.doc.recompute()
        self.assertEqual(list(coupon.Clearances), [0.0, 0.03, 0.1])
        self.assertEqual(len(coupon.Shape.Solids), 6)


if __name__ == "__main__":
    unittest.main()
