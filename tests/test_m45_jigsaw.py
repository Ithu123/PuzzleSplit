# SPDX-License-Identifier: MIT
"""M4.5: jigsaw by head diameter, reach and neck width in mm (FR-20, ADR-0022)."""

import math
import os
import unittest

import FreeCAD as App
import Part
from FreeCAD import Vector as V

from paths import build_dir
from puzzlesplit.core import ParamError, SplitParams
from puzzlesplit.core import joints
from puzzlesplit.feature import make_coupon, make_split
from test_m3_feature import DocCase


def old_ratio_profile(width, depth, neck_ratio):
    """The jigsaw profile as it was made before ADR-0022 (copied from the old code)."""
    r = width / 2.0
    cy = depth - r
    n_half = neck_ratio * width / 2.0
    v_neck = cy - math.sqrt(r * r - n_half * n_half)
    top = (0.0, cy + r)
    if v_neck > 1e-6:
        a = n_half
        return a, [("line", (-a, 0.0), (-a, v_neck)), ("arc", (-a, v_neck), top, (a, v_neck)),
                   ("line", (a, v_neck), (a, 0.0))]
    a = math.sqrt(r * r - cy * cy)
    return a, [("arc", (-a, 0.0), top, (a, 0.0))]


def assert_same_profile(case, p, q):
    case.assertAlmostEqual(p[0], q[0], places=9)
    case.assertEqual([i[0] for i in p[1]], [i[0] for i in q[1]])
    for a, b in zip(p[1], q[1]):
        for pa, pb in zip(a[1:], b[1:]):
            case.assertAlmostEqual(pa[0], pb[0], places=9)
            case.assertAlmostEqual(pa[1], pb[1], places=9)


class TestJigsawProfile(unittest.TestCase):
    def test_fr20_neck_width_gives_the_old_ratio_shape(self):
        for width, depth, ratio in ((8, 8, 0.5), (8, 8, 0.1), (10, 12, 0.4), (6, 9, 0.7),
                                    (8, 4.5, 0.3)):   # the last one: short knob
            with self.subTest(width=width, depth=depth, ratio=ratio):
                assert_same_profile(self, joints.jigsaw_profile(width, depth, ratio * width),
                                    old_ratio_profile(width, depth, ratio))

    def test_fr20_neck_length_follows_from_width_reach_and_neck(self):
        self.assertAlmostEqual(joints.neck_length(8, 8, 4), 4 - math.sqrt(12), places=9)
        _a, items = joints.jigsaw_profile(8, 12, 4)
        self.assertAlmostEqual(items[0][2][1], joints.neck_length(8, 12, 4), places=9)
        self.assertLess(joints.neck_length(8, 4.5, 2.4), 0)   # short knob: no straight neck

    def test_fr20_a_narrower_neck_changes_the_knob(self):
        """The owner's test: with neck ratio 0.1 'nothing changed'. With a reach that leaves
        room for a neck, the neck width is plainly visible."""
        wide, narrow = joints.jigsaw_profile(8, 11, 4), joints.jigsaw_profile(8, 11, 2)
        self.assertAlmostEqual(wide[0], 2.0)
        self.assertAlmostEqual(narrow[0], 1.0)
        self.assertGreater(joints.neck_length(8, 11, 4), 2.0)

    def test_fr20_short_knob_opening_is_wider_than_the_neck_width(self):
        """Review finding: without a neck, the neck width has no effect; the knob leaves the
        seam line at the chord of its head circle, and the panel must show that width."""
        self.assertTrue(joints.has_neck(8, 8, 4))
        self.assertAlmostEqual(joints.jigsaw_opening(8, 8, 4), 4.0)
        self.assertFalse(joints.has_neck(8, 7, 4))
        self.assertAlmostEqual(joints.jigsaw_opening(8, 7, 4), 2 * math.sqrt(7), places=9)
        self.assertAlmostEqual(joints.jigsaw_opening(8, 7, 2), joints.jigsaw_opening(8, 7, 4))
        for width, depth, neck in ((8, 8, 4), (8, 7, 4), (8, 4.5, 4), (10, 12, 3)):
            with self.subTest(width=width, depth=depth, neck=neck):
                a, items = joints.jigsaw_profile(width, depth, neck)
                self.assertAlmostEqual(2 * a, joints.jigsaw_opening(width, depth, neck))
                self.assertAlmostEqual(items[0][1][0], -a)    # the profile leaves the seam
                self.assertAlmostEqual(items[-1][-1][0], a)   # line at the opening

    def test_fr20_neck_width_is_validated(self):
        for kw in (dict(neck_width=8.0), dict(neck_width=0.0), dict(neck_width=-1),
                   dict(neck_width=0.3, clearance=0.15)):
            with self.subTest(kw=kw):
                with self.assertRaises(ParamError) as ctx:
                    SplitParams(**kw).validated()
                self.assertEqual(ctx.exception.field, "neck_width")
        SplitParams(neck_width=0.31, clearance=0.15).validated()
        SplitParams(joint_type="dovetail", neck_width=20).validated()   # jigsaw only


class TestUpgrade(DocCase):
    def make_old(self, obj, ratio):
        """Turn ``obj`` into what an older version saved: JointNeckRatio, no JointNeckWidth."""
        obj.removeProperty("JointNeckWidth")
        obj.addProperty("App::PropertyFloat", "JointNeckRatio", "Joint", "old")
        obj.JointNeckRatio = ratio

    def reopen(self, name):
        path = os.path.join(build_dir("tests"), name)
        self.doc.saveAs(path)
        App.closeDocument(self.doc.Name)
        self.doc = App.openDocument(path)

    def test_adr0022_old_split_keeps_its_shape(self):
        add = self.sketch.addGeometry
        add(Part.LineSegment(V(150, -10, 0), V(150, 240, 0)), False)
        split = make_split(self.box, [self.sketch], placement="even", joint_depth=10,
                           neck_width=0.3 * 8)
        self.recompute()
        volumes = [p.Shape.Volume for p in split.Pieces]
        self.make_old(split, 0.3)
        name = split.Name
        self.reopen("m45_upgrade_split.FCStd")
        split = self.doc.getObject(name)
        self.assertNotIn("JointNeckRatio", split.PropertiesList)
        self.assertAlmostEqual(split.JointNeckWidth.Value, 2.4, places=9)
        split.touch()
        self.recompute()
        for p, v in zip(split.Pieces, volumes):
            self.assertAlmostEqual(p.Shape.Volume, v, places=6)

    def test_adr0022_old_coupon_is_converted(self):
        coupon = make_coupon(self.doc, clearances=[0.2], engrave=False, joint_width=10)
        self.make_old(coupon, 0.6)
        name = coupon.Name
        self.reopen("m45_upgrade_coupon.FCStd")
        coupon = self.doc.getObject(name)
        self.assertNotIn("JointNeckRatio", coupon.PropertiesList)
        self.assertAlmostEqual(coupon.JointNeckWidth.Value, 6.0, places=9)

    def test_adr0022_old_parameter_name_says_what_replaced_it(self):
        for call in (lambda: make_split(self.box, [self.sketch], neck_ratio=0.5),
                     lambda: make_coupon(self.doc, neck_ratio=0.5)):
            with self.assertRaises(TypeError) as ctx:
                call()
            self.assertIn("neck_width", str(ctx.exception))
        self.assertEqual(len(self.doc.Objects), 2)   # nothing created


if __name__ == "__main__":
    unittest.main()
