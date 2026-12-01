# SPDX-License-Identifier: MIT
"""M5: the reach property is called JointReach (joint_reach) everywhere (FR-20, ADR-0024)."""

import os
import unittest

import FreeCAD as App
import Part
from FreeCAD import Vector as V

from paths import build_dir
from puzzlesplit.core import SplitParams
from puzzlesplit.feature import make_coupon, make_split
from puzzlesplit.feature import properties as props
from test_m3_feature import DocCase


def make_old(obj, reach):
    """Turn ``obj`` into what a version before ADR-0024 saved: JointDepth, no JointReach."""
    obj.removeProperty("JointReach")
    obj.addProperty("App::PropertyLength", "JointDepth", "Joint", "old")
    obj.JointDepth = reach


class TestReachName(DocCase):
    def reopen(self, name):
        path = os.path.join(build_dir("tests"), name)
        self.doc.saveAs(path)
        App.closeDocument(self.doc.Name)
        self.doc = App.openDocument(path)

    def test_adr0024_reach_is_one_name_in_api_and_properties(self):
        self.assertEqual(SplitParams().joint_reach, 8.0)
        self.assertEqual(props.PROPERTY_OF["joint_reach"], "JointReach")
        self.assertNotIn("joint_depth", props.PROPERTY_OF)

    def test_adr0024_old_split_keeps_its_shape(self):
        self.sketch.addGeometry(Part.LineSegment(V(150, -10, 0), V(150, 240, 0)), False)
        split = make_split(self.box, [self.sketch], placement="even", joint_reach=10)
        self.recompute()
        volumes = [p.Shape.Volume for p in split.Pieces]
        make_old(split, 10)
        name = split.Name
        self.reopen("m5_reach_split.FCStd")
        split = self.doc.getObject(name)
        self.assertNotIn("JointDepth", split.PropertiesList)
        self.assertAlmostEqual(split.JointReach.Value, 10.0, places=9)
        split.touch()
        self.recompute()
        self.assertEqual(len(split.Pieces), len(volumes))
        for p, v in zip(split.Pieces, volumes):
            self.assertAlmostEqual(p.Shape.Volume, v, places=6)

    def test_adr0024_old_coupon_is_converted(self):
        coupon = make_coupon(self.doc, clearances=[0.1], engrave=False, joint_reach=10)
        make_old(coupon, 10)
        name = coupon.Name
        self.reopen("m5_reach_coupon.FCStd")
        coupon = self.doc.getObject(name)
        self.assertNotIn("JointDepth", coupon.PropertiesList)
        self.assertAlmostEqual(coupon.JointReach.Value, 10.0, places=9)

    def test_adr0024_old_parameter_name_says_what_replaced_it(self):
        for call in (lambda: make_split(self.box, [self.sketch], joint_depth=10),
                     lambda: make_coupon(self.doc, joint_depth=10)):
            with self.assertRaises(TypeError) as ctx:
                call()
            self.assertIn("joint_reach", str(ctx.exception))
        self.assertEqual(len(self.doc.Objects), 2)   # nothing created


if __name__ == "__main__":
    unittest.main()
