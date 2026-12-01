# SPDX-License-Identifier: MIT
"""M4: clearance coupon (FR-60, ADR-0020): stroke digits, core pairs, parametric object."""

import os
import unittest
from dataclasses import replace

import FreeCAD as App
import Part
from FreeCAD import Vector as V

import puzzlesplit
from m2_helpers import GAP_TOL
from paths import build_dir
from puzzlesplit.core import SplitParams
from puzzlesplit.core import coupon as cp
from puzzlesplit.core import digits
from puzzlesplit.feature import is_coupon, make_coupon, make_split, split_of


def params(**kw):
    joint = kw.pop("joint", SplitParams())
    return cp.CouponParams(joint=joint, **kw)


class TestDigits(unittest.TestCase):
    def test_fr60_every_glyph_gives_a_valid_engraving(self):
        for ch in digits.GLYPHS:
            with self.subTest(ch=ch):
                tool = digits.engraving_tool(ch, 4.0, 0.8, 0.4, (0, 0), 3.0)
                self.assertTrue(tool.isValid())
                self.assertEqual(len(tool.Solids), 1)
                bb = tool.BoundBox
                self.assertAlmostEqual(bb.ZMin, 2.6, places=6)
                self.assertLessEqual(bb.YMax, 4.0 + 0.4 + 1e-6)
                self.assertGreaterEqual(bb.YMin, -0.4 - 1e-6)

    def test_fr60_text_width_matches_the_strokes(self):
        text = "0.15"
        tool = digits.engraving_tool(text, 4.0, 0.8, 0.4, (0, 0), 3.0)
        self.assertAlmostEqual(tool.BoundBox.XLength, digits.text_width(text, 4.0) + 0.8,
                               delta=0.05)

    def test_fr60_unknown_characters_are_refused(self):
        with self.assertRaises(ValueError):
            digits.strokes("0,15", 4.0)

    def test_fr60_clearance_text_has_two_decimals(self):
        self.assertEqual(digits.format_clearance(0.2), "0.20")
        self.assertEqual(digits.format_clearance(0.05), "0.05")


class TestCouponCore(unittest.TestCase):
    def test_fr60_pair_has_one_joint_and_the_clearance(self):
        for joint in ("jigsaw", "dovetail"):
            with self.subTest(joint=joint):
                p = params(joint=SplitParams(joint_type=joint), engrave=False)
                pair = cp.make_pair(p, 0.2)
                for half in (pair.male, pair.female):
                    self.assertTrue(half.isValid())
                    self.assertEqual(len(half.Solids), 1)
                self.assertAlmostEqual(pair.male.distToShape(pair.female)[0], 0.2,
                                       delta=GAP_TOL)
                # the knob reaches across the seam into the female half
                self.assertAlmostEqual(pair.male.BoundBox.YMax, p.joint.joint_reach, delta=0.2)
                self.assertGreater(pair.female.BoundBox.YMin, 0.0)

    def test_fr60_zero_clearance_pair_mates_exactly(self):
        for joint in ("jigsaw", "dovetail"):
            with self.subTest(joint=joint):
                pair = cp.make_pair(params(joint=SplitParams(joint_type=joint), engrave=True),
                                    0.0)
                for half in (pair.male, pair.female):
                    self.assertTrue(half.isValid())
                    self.assertEqual(len(half.Solids), 1)
                self.assertAlmostEqual(pair.male.common(pair.female).Volume, 0.0, places=4)
                self.assertAlmostEqual(pair.male.distToShape(pair.female)[0], 0.0, places=4)

    def test_fr60_engraving_is_on_top_of_both_halves_and_optional(self):
        plain = cp.make_pair(params(engrave=False), 0.15)
        engraved = cp.make_pair(params(engrave=True), 0.15)
        for a, b in ((plain.male, engraved.male), (plain.female, engraved.female)):
            self.assertTrue(b.isValid())
            self.assertEqual(len(b.Solids), 1)
            removed = a.cut(b)
            self.assertGreater(removed.Volume, 1.0)
            self.assertAlmostEqual(removed.BoundBox.ZMin, 3.0 - cp.ENGRAVE_DEPTH, places=4)
            self.assertAlmostEqual(removed.BoundBox.ZMax, 3.0, places=4)
        # the engraving keeps clear of the socket: the knob still fits the same way
        self.assertAlmostEqual(engraved.male.distToShape(engraved.female)[0], 0.15,
                               delta=GAP_TOL)

    def test_fr60_default_coupon_layout(self):
        pairs = cp.make_coupon(params(engrave=False))
        self.assertEqual([p.clearance for p in pairs],
                         [0.0, 0.02, 0.04, 0.06, 0.08, 0.10])   # ADR-0026
        shapes = [s for p in pairs for s in (p.male, p.female)]
        for s in shapes:
            self.assertAlmostEqual(s.BoundBox.ZMin, 0.0, places=6)
        for i in range(len(shapes)):           # nothing touches: ready to print
            for j in range(i + 1, len(shapes)):
                a, b = shapes[i].BoundBox, shapes[j].BoundBox
                if a.intersect(b):
                    self.assertGreater(shapes[i].distToShape(shapes[j])[0], 1.0)

    def test_fr60_bad_parameters(self):
        for kw in (dict(joint=SplitParams(joint_type="none")), dict(clearances=()),
                   dict(clearances=(-0.1,)), dict(thickness=0.6),
                   dict(clearances=(3.0,))):
            with self.subTest(kw=kw):
                with self.assertRaises(ValueError):
                    params(**kw).validated()
        params(thickness=0.6, engrave=False).validated()   # thin is fine without engraving


class TestCouponFeature(unittest.TestCase):
    def setUp(self):
        self.doc = App.newDocument("M4Coupon")

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def recompute(self):
        self.doc.recompute()
        bad = [(o.Name, o.State) for o in self.doc.Objects
               if "Touched" in o.State or "Invalid" in o.State]
        self.assertEqual(bad, [])

    def test_fr60_make_coupon_api_and_recompute(self):
        coupon = puzzlesplit.make_coupon(self.doc, clearances=[0.1, 0.2], engrave=False)
        self.recompute()
        self.assertTrue(is_coupon(coupon))
        self.assertEqual(len(coupon.Shape.Solids), 4)
        coupon.Clearances = [0.1, 0.2, 0.3]
        coupon.JointType = "Dovetail"
        self.recompute()
        self.assertEqual(len(coupon.Shape.Solids), 6)

    def test_fr60_default_coupon_object(self):
        coupon = make_coupon(self.doc)
        self.recompute()
        self.assertEqual(list(coupon.Clearances), list(cp.DEFAULT_CLEARANCES))
        self.assertTrue(coupon.Engrave)
        self.assertEqual(len(coupon.Shape.Solids), 12)   # 6 pairs (ADR-0026)
        self.assertTrue(all(s.isValid() for s in coupon.Shape.Solids))

    def test_fr60_coupon_copies_the_joint_of_a_split(self):
        box = self.doc.addObject("Part::Box", "Plate")
        sketch = self.doc.addObject("Sketcher::SketchObject", "Seams")
        sketch.addGeometry(Part.LineSegment(V(5, -1, 0), V(5, 11, 0)), False)
        split = make_split(box, [sketch], joint="dovetail", joint_width=10, joint_reach=6)
        coupon = make_coupon(self.doc, like=split, clearances=[0.2], engrave=False)
        self.assertEqual(coupon.JointType, "Dovetail")
        self.assertAlmostEqual(coupon.JointWidth.Value, 10.0)
        self.assertAlmostEqual(coupon.JointReach.Value, 6.0)

    def test_fr60_coupon_takes_the_joint_of_a_selected_piece(self):
        box = self.doc.addObject("Part::Box", "Plate")
        sketch = self.doc.addObject("Sketcher::SketchObject", "Seams")
        sketch.addGeometry(Part.LineSegment(V(5, -1, 0), V(5, 11, 0)), False)
        split = make_split(box, [sketch], joint="dovetail", joint_width=9)
        self.recompute()
        self.assertIs(split_of(split.Pieces[1]), split)
        self.assertIsNone(split_of(box))
        coupon = make_coupon(self.doc, like=split.Pieces[1], clearances=[0.2], engrave=False)
        self.assertEqual(coupon.JointType, "Dovetail")
        self.assertAlmostEqual(coupon.JointWidth.Value, 9.0)
        with self.assertRaises(ValueError):
            make_coupon(self.doc, like=box)

    def test_fr60_make_coupon_rejects_bad_input_without_leftovers(self):
        before = len(self.doc.Objects)
        with self.assertRaises(TypeError):
            make_coupon(self.doc, clearance=0.2)
        with self.assertRaises(ValueError):
            make_coupon(self.doc, joint="none")
        with self.assertRaises(ValueError):
            make_coupon(self.doc, clearances=[])
        self.assertEqual(len(self.doc.Objects), before)

    def test_fr60_coupon_save_and_reload(self):
        coupon = make_coupon(self.doc, clearances=[0.15], engrave=False, joint_width=9)
        self.recompute()
        volume, name = coupon.Shape.Volume, coupon.Name
        path = os.path.join(build_dir("tests"), "m4_coupon.FCStd")
        self.doc.saveAs(path)
        App.closeDocument(self.doc.Name)
        self.doc = App.openDocument(path)
        coupon = self.doc.getObject(name)
        self.assertTrue(is_coupon(coupon))
        self.assertAlmostEqual(coupon.JointWidth.Value, 9.0)
        coupon.touch()
        self.recompute()
        self.assertAlmostEqual(coupon.Shape.Volume, volume, places=3)


if __name__ == "__main__":
    unittest.main()
