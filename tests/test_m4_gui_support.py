# SPDX-License-Identifier: MIT
"""M4: the headless parts behind the GUI (ADR-0019): view-provider hook, seam overview,
warning references, the SeamOptions table and the Split command's selection."""

import unittest

import FreeCAD as App
import Part
from FreeCAD import Vector as V

from m2_helpers import line, polyline, split
from puzzlesplit.core import ParamError, SplitParams, SplitWarning, seam_outlines
from puzzlesplit.core.params import SeamOptions
from puzzlesplit.feature import hooks, inputs_from_selection, make_coupon, make_split
from puzzlesplit.feature import properties as props
from puzzlesplit.feature import seam_outlines_of
from test_m3_feature import DocCase
from fixtures import plain_plate, plate_with_rib


class TestHook(DocCase):
    def setUp(self):
        super().setUp()
        self.seen = []
        self.callback = hooks.on_created(lambda obj: self.seen.append(obj.Name))

    def tearDown(self):
        hooks.remove(self.callback)
        super().tearDown()

    def test_adr0019_hook_sees_split_pieces_and_coupon(self):
        s = self.split(100, 200)
        self.assertEqual(self.seen, [s.Name] + [p.Name for p in s.Pieces])
        coupon = make_coupon(self.doc, clearances=[0.2], engrave=False)
        self.assertEqual(self.seen[-1], coupon.Name)

    def test_adr0019_failing_hook_does_not_break_the_split(self):
        def boom(obj):
            raise RuntimeError("view provider broke")
        hooks.on_created(boom)
        try:
            s = self.split(150)
        finally:
            hooks.remove(boom)
        self.assertEqual(len(s.Pieces), 2)


class TestRecomputedHook(DocCase):
    def test_adr0019_recomputed_hook_sees_the_warnings(self):
        seen = []
        callback = hooks.on_recomputed(lambda obj: seen.append((obj.Name, len(obj.Warnings))))
        try:
            s = self.split(150)
            s.MaxPartSize = "100x100"
            self.recompute()
        finally:
            hooks.remove(callback)
        self.assertEqual(seen[0], (s.Name, 0))
        self.assertEqual(seen[-1][0], s.Name)
        self.assertGreater(seen[-1][1], 0)


class TestParamErrors(unittest.TestCase):
    """The task panel marks the field at fault (ADR-0019 decision 3)."""

    def test_fr50_validation_names_the_field_at_fault(self):
        cases = ((dict(clearance=3.0), "clearance"), (dict(clearance=-1), "clearance"),
                 (dict(joint_width=0), "joint_width"), (dict(joint_reach=3.0), "joint_reach"),
                 (dict(neck_width=8.5), "neck_width"), (dict(max_part_size="big"),
                                                       "max_part_size"),
                 (dict(joint_type="dovetail", dovetail_angle=50), "dovetail_angle"),
                 (dict(sample_step=0), "sample_step"))
        for kw, field in cases:
            with self.subTest(kw=kw):
                with self.assertRaises(ParamError) as ctx:
                    SplitParams(**kw).validated()
                self.assertEqual(ctx.exception.field, field)
                self.assertIsInstance(ctx.exception, ValueError)   # old callers keep working
        with self.assertRaises(ParamError) as ctx:
            SplitParams(clearance=3.0).validated()
        limit = SplitParams().joint_width / 4
        self.assertIn(f"{limit:g} mm", str(ctx.exception))   # says how far it may go
        self.assertEqual(props.PROPERTY_OF["clearance"], "Clearance")

    def test_fr50_params_from_panel_values(self):
        values = {prop: 0 for _n, prop, *_ in props.PARAMS}
        values.update(Clearance=0.2, JointType="Dovetail", JointPlacement="Even",
                      FlipSide="Left", MaxPartSize=" 200x200 ", JointWidth=10.0,
                      JointReach=6.0, JointNeckWidth=4.0, DovetailAngle=15.0, JointPitch=40.0,
                      SampleStep=1.0)
        p = props.params_from_values(values)
        self.assertEqual((p.joint_type, p.placement, p.flip), ("dovetail", "even", "left"))
        self.assertEqual(p.part_size(), (200.0, 200.0))
        p.validated()


class TestSeamOutlines(unittest.TestCase):
    def test_fr22_outlines_are_numbered_like_the_split(self):
        seams = [line(100, -10, 100, 240), polyline((-10, 50), (150, 60), (310, 50))]
        outlines = seam_outlines(seams, App.Placement())
        self.assertEqual([o.index for o in outlines], [0, 1])
        self.assertAlmostEqual(outlines[0].length, 250.0, places=6)
        self.assertFalse(outlines[0].closed)
        self.assertAlmostEqual(outlines[0].direction.y, 1.0, places=6)   # drawn upwards
        self.assertAlmostEqual(outlines[0].normal.x, -1.0, places=6)     # left = -x
        self.assertEqual(len(outlines[1].points), 3)                     # straight: ends only
        # seam 0 of the overview is seam 0 of the split
        result = split(plain_plate(), seams, placement="manual",
                       seam_options={0: SeamOptions(positions=(50.0,))})
        self.assertEqual({j.seam for j in result.joints}, {0})
        self.assertAlmostEqual(result.joints[0].center.x, 100.0, places=6)

    def test_fr23_closed_seam_and_sketch_placement(self):
        circle = Part.Circle(V(0, 0, 0), V(0, 0, 1), 20).toShape()
        plane = App.Placement(V(0, 0, 5), App.Rotation(V(1, 0, 0), 90))
        outline = seam_outlines([circle], plane)[0]
        self.assertTrue(outline.closed)
        self.assertGreater(len(outline.points), 20)
        for p in outline.points:
            self.assertAlmostEqual(p.y, 0.0, places=6)      # in the rotated sketch plane
        self.assertAlmostEqual((outline.points[0] - outline.points[-1]).Length, 0.0, places=6)

    def test_fr22_outlines_of_a_split_object(self):
        doc = App.newDocument("M4Outlines")
        try:
            box = doc.addObject("Part::Box", "Plate")
            sketch = doc.addObject("Sketcher::SketchObject", "Seams")
            sketch.addGeometry(Part.LineSegment(V(5, -1, 0), V(5, 11, 0)), False)
            s = make_split(box, [sketch])
            doc.recompute()
            self.assertEqual(len(seam_outlines_of(s)), 1)
        finally:
            App.closeDocument(doc.Name)


class TestWarningReferences(unittest.TestCase):
    def assert_round_trip(self, result):
        self.assertTrue(result.warnings)
        for w in result.warnings:
            with self.subTest(warning=str(w)):
                back = SplitWarning.parse(str(w))
                self.assertEqual((back.code, back.message), (w.code, w.message))
                self.assertEqual((back.seam, back.piece), (w.seam, w.piece))

    def test_fr43_seam_and_piece_found_again_from_the_text(self):
        self.assert_round_trip(split(plate_with_rib(), [line(150, -10, 150, 240),
                                                        line(-10, 100, 310, 100)],
                                     max_part_size="100x100"))
        self.assert_round_trip(split(plain_plate(), [line(150, -10, 150, 240)],
                                     placement="manual"))
        self.assert_round_trip(split(plain_plate(t=1.0), [line(150, -10, 150, 240)],
                                     placement="even"))

    def test_fr43_parse_odd_text(self):
        self.assertEqual(SplitWarning.parse("no brackets").code, "")
        w = SplitWarning.parse("[seam-options-unmatched] SeamOptions '3: left': gone")
        self.assertEqual((w.code, w.seam, w.piece), ("seam-options-unmatched", None, None))


class TestSeamTable(unittest.TestCase):
    def test_fr22_table_cells_to_lines(self):
        self.assertIsNone(props.seam_line(0))
        self.assertIsNone(props.seam_line(0, None, None, "   "))
        self.assertEqual(props.seam_line(2, "manual", "right", "50 120"), "2: manual right 50 120")
        self.assertEqual(props.seam_line(1, None, "left"), "1: left")
        self.assertEqual(props.seam_line(0, None, None, "(1,2,0) 30"), "0: (1, 2, 0) 30")

    def test_fr22_positions_may_be_separated_by_commas(self):
        self.assertEqual(props.seam_line(0, "manual", None, "60, 200"), "0: manual 60 200")
        self.assertEqual(props.seam_line(0, None, None, "60,200; (1, 2, 0)"),
                         "0: 60 200 (1, 2, 0)")

    def test_fr22_bad_positions_are_refused(self):
        for text in ("40 foo", "manual 40", "(1, 2)"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    props.seam_line(0, "manual", None, text)

    def test_fr22_lines_to_table_keep_switched_off_lines(self):
        lines = ["0: even", "", "# 3: left", "2: manual 40 (1, 2, 0)"]
        options, other = props.split_seam_options(lines)
        self.assertEqual(sorted(options), [0, 2])
        self.assertEqual(props.positions_text(options[2]), "40 (1, 2, 0)")
        self.assertEqual(other, ["# 3: left"])


class TestSelection(DocCase):
    def test_fr01_split_command_selection(self):
        base, sketches = inputs_from_selection([self.sketch, self.box, self.sketch])
        self.assertEqual((base.Name, [s.Name for s in sketches]), ("Plate", ["Seams"]))
        other = self.doc.addObject("Part::Box", "Other")
        self.recompute()
        for objects in ([self.box], [self.sketch], [self.box, other, self.sketch]):
            with self.subTest(objects=[o.Name for o in objects]):
                with self.assertRaises(ValueError):
                    inputs_from_selection(objects)
        s = self.split(150)
        with self.assertRaises(ValueError):
            inputs_from_selection([s.Pieces[0], self.sketch])


if __name__ == "__main__":
    unittest.main()
