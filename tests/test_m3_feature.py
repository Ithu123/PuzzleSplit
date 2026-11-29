# SPDX-License-Identifier: MIT
"""M3: the parametric split object and its pieces (FR-14, FR-43, FR-50..52, FR-70, ADR-0017/18)."""

import os
import unittest

import FreeCAD as App
import Part
from FreeCAD import Vector as V

import puzzlesplit
from paths import build_dir
from puzzlesplit.core import SeamOptions, SplitParams, split_shape
from puzzlesplit.feature import is_piece, is_split, make_split
from puzzlesplit.feature import properties as props

W, H, T = 300.0, 230.0, 2.0


def add_lines(sketch, *xs):
    """Vertical seams across the 300 x 230 plate at ``xs``."""
    for x in xs:
        sketch.addGeometry(Part.LineSegment(V(x, -10, 0), V(x, H + 10, 0)), False)


def set_line(sketch, index, a, b):
    """Replace line ``index`` of ``sketch`` by the line ``a``-``b`` (keeps the numbering)."""
    geometry = list(sketch.Geometry)
    geometry[index] = Part.LineSegment(a, b)
    sketch.Geometry = geometry


class DocCase(unittest.TestCase):
    """A fresh document with a 300 x 230 x 2 box and an empty seam sketch."""

    def setUp(self):
        self.doc = App.newDocument("M3")
        self.box = self.doc.addObject("Part::Box", "Plate")
        self.box.Length, self.box.Width, self.box.Height = W, H, T
        self.sketch = self.doc.addObject("Sketcher::SketchObject", "Seams")

    def tearDown(self):
        App.closeDocument(self.doc.Name)

    def split(self, *xs, **kw):
        add_lines(self.sketch, *xs)
        kw.setdefault("placement", "even")
        split = make_split(self.box, [self.sketch], **kw)
        self.recompute()
        return split

    def recompute(self, doc=None):
        doc = doc or self.doc
        doc.recompute()
        bad = [(o.Name, o.State) for o in doc.Objects
               if "Touched" in o.State or "Invalid" in o.State]
        self.assertEqual(bad, [], "objects not up to date after recompute")

    def pieces(self, split):
        return list(split.Pieces)

    def assert_pieces_match_split(self, split):
        """Every piece object holds its solid of the split's compound, nothing else exists."""
        kids = split.Shape.childShapes()
        pieces = self.pieces(split)
        self.assertEqual(len(pieces), len(kids))
        self.assertEqual([p.Index for p in pieces], list(range(len(kids))))
        for p, k in zip(pieces, kids):
            self.assertAlmostEqual(p.Shape.Volume, k.Volume, places=6)
        orphans = [o.Name for o in self.doc.Objects if is_piece(o) and o not in pieces]
        self.assertEqual(orphans, [])


class TestDefinitionOfDone(DocCase):
    def test_fr50_m3_dod_create_change_recompute_save_load(self):
        split = self.split(150)
        self.assertTrue(is_split(split))
        self.assertEqual(len(split.Pieces), 2)
        self.assert_pieces_match_split(split)
        before = [p.Shape.BoundBox.XLength for p in split.Pieces]

        self.box.Length = 400                       # change a base parameter
        self.recompute()
        after = [p.Shape.BoundBox.XLength for p in split.Pieces]
        self.assertAlmostEqual(sum(after) - sum(before), 100.0, delta=0.01)
        self.assert_pieces_match_split(split)

        path = os.path.join(build_dir("tests"), "m3_roundtrip.FCStd")
        names = [p.Name for p in split.Pieces]
        volumes = [p.Shape.Volume for p in split.Pieces]
        self.doc.saveAs(path)
        App.closeDocument(self.doc.Name)
        self.doc = App.openDocument(path)
        split = self.doc.getObject("PuzzleSplit")
        self.assertTrue(is_split(split))
        self.assertEqual([p.Name for p in split.Pieces], names)
        self.assertTrue(all(is_piece(p) for p in split.Pieces))
        for p, v in zip(split.Pieces, volumes):
            self.assertAlmostEqual(p.Shape.Volume, v, places=6)

        self.doc.getObject("Plate").Width = 200     # still parametric after loading
        self.recompute()
        self.assertAlmostEqual(sum(p.Shape.Volume for p in split.Pieces),
                               self.doc.getObject("Plate").Shape.Volume, delta=W * T * 2)
        self.assertAlmostEqual(max(p.Shape.BoundBox.YLength for p in split.Pieces), 200.0,
                               delta=0.01)

    def test_fr50_sketch_change_recomputes(self):
        split = self.split(150)
        x0 = split.Pieces[0].Shape.BoundBox.XMax
        set_line(self.sketch, 0, V(100, -10, 0), V(100, H + 10, 0))
        self.recompute()
        self.assertAlmostEqual(split.Pieces[0].Shape.BoundBox.XMax, x0 - 50, delta=10)


class TestPieces(DocCase):
    def test_fr51_pieces_equal_core_result(self):
        split = self.split(100, 200, joint_count=2)
        core = split_shape(self.box.Shape, [self.sketch.Shape], self.sketch.Placement,
                           SplitParams(placement="even", joint_count=2))
        self.assertEqual([round(p.Shape.Volume, 3) for p in split.Pieces],
                         [round(s.Volume, 3) for s in core.pieces])
        self.assertEqual(split.Shape.ShapeType, "Compound")

    def test_fr51_piece_count_follows_the_seams(self):
        split = self.split(150)
        first = [p.Name for p in split.Pieces]
        add_lines(self.sketch, 75, 225)
        self.recompute()
        self.assertEqual(len(split.Pieces), 4)
        self.assertEqual([p.Name for p in split.Pieces][:2], first)  # objects are reused
        self.assert_pieces_match_split(split)

        for _ in range(2):
            self.sketch.delGeometry(len(self.sketch.Geometry) - 1)
        self.recompute()
        self.assertEqual([p.Name for p in split.Pieces], first)
        self.assert_pieces_match_split(split)

    def test_fr51_deleted_piece_comes_back(self):
        split = self.split(150)
        self.doc.removeObject(split.Pieces[1].Name)
        split.touch()
        self.recompute()
        self.assertEqual(len(split.Pieces), 2)
        self.assert_pieces_match_split(split)

    def test_fr14_piece_labels_follow_the_split(self):
        split = self.split(100, 200)
        self.assertEqual([p.Label for p in split.Pieces],
                         ["PuzzleSplit_01", "PuzzleSplit_02", "PuzzleSplit_03"])
        split.Pieces[1].Label = "Middle"
        split.Label = "Sign"
        self.assertEqual([p.Label for p in split.Pieces], ["Sign_01", "Middle", "Sign_03"])

    def test_fr14_piece_numbers_stable_when_joints_flip(self):
        split = self.split(150, placement="manual", seam_options={0: SeamOptions(positions=(60,))})
        order = [round(p.Shape.BoundBox.XMin) for p in split.Pieces]
        for options in (["0: right 60"], ["0: left 180"], ["0: right 180"]):
            split.SeamOptions = options
            self.recompute()
            self.assertEqual([round(p.Shape.BoundBox.XMin) for p in split.Pieces][0], order[0],
                             options)


class TestCoreOrder(unittest.TestCase):
    def test_fr14_core_order_does_not_depend_on_joint_side(self):
        base = Part.makeBox(W, H, T)
        seam = Part.LineSegment(V(150, -10, 0), V(150, H + 10, 0)).toShape()
        orders = set()
        for flip in ("left", "right"):
            for u in (60.0, 180.0):
                params = SplitParams(placement="manual", flip=flip,
                                     seam_options={0: SeamOptions(positions=(u,))})
                result = split_shape(base, [seam], App.Placement(), params)
                orders.add(tuple(p.BoundBox.XMin < 100 for p in result.pieces))
        self.assertEqual(orders, {(True, False)})

    def test_fr14_closed_seam_order_does_not_depend_on_joint_side(self):
        """The frame around a closed seam has its centre inside the island; it must still keep
        its number when joints change sides (M3 review)."""
        base = Part.makeBox(W, H, T)
        circle = Part.Circle(V(150, 115, 0), V(0, 0, 1), 50).toShape()
        square = Part.makePolygon([V(100, 60, 0), V(200, 60, 0), V(200, 170, 0),
                                   V(100, 170, 0), V(100, 60, 0)])
        for name, seam, counts in (("circle", circle, (1,)), ("square", square, (1, 3))):
            orders = set()
            for n in counts:
                for flip in ("left", "right"):
                    params = SplitParams(placement="even", joint_count=n, flip=flip)
                    result = split_shape(base, [seam], App.Placement(), params)
                    self.assertEqual(len(result.pieces), 2)
                    orders.add(tuple(p.BoundBox.XLength > 250 for p in result.pieces))
            self.assertEqual(len(orders), 1, f"{name}: {orders}")


class TestGlobalFrame(DocCase):
    """FR-13: base and seams are taken in global coordinates, also inside containers."""

    def assert_two_pieces_at(self, split, box):
        self.assertEqual(split.Warnings, [])
        self.assertEqual(len(split.Pieces), 2)
        bb = split.Shape.BoundBox
        for got, want in zip((bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax),
                             (box.XMin, box.YMin, box.ZMin, box.XMax, box.YMax, box.ZMax)):
            self.assertAlmostEqual(got, want, delta=0.01)

    def test_fr13_base_and_seams_in_a_moved_app_part(self):
        part = self.doc.addObject("App::Part", "Part")
        part.addObject(self.box)
        part.addObject(self.sketch)
        part.Placement = App.Placement(V(1000, 0, 0), App.Rotation(V(0, 0, 1), 90))
        add_lines(self.sketch, 150)
        split = make_split(self.box, [self.sketch], placement="even")
        self.recompute()
        self.assert_two_pieces_at(split, App.BoundBox(1000 - H, 0, 0, 1000, W, T))

    def test_fr13_pad_in_a_moved_body(self):
        body = self.doc.addObject("PartDesign::Body", "Body")
        body.Placement = App.Placement(V(0, 500, 0), App.Rotation())
        profile = body.newObject("Sketcher::SketchObject", "Profile")
        profile.AttachmentSupport = [(body.Origin.OriginFeatures[3], "")]   # XY plane
        profile.MapMode = "FlatFace"
        corners = [V(0, 0, 0), V(W, 0, 0), V(W, H, 0), V(0, H, 0)]
        for i in range(4):
            profile.addGeometry(Part.LineSegment(corners[i], corners[(i + 1) % 4]), False)
        pad = body.newObject("PartDesign::Pad", "Pad")
        pad.Profile = profile
        pad.Length = T
        self.doc.removeObject(self.box.Name)
        self.sketch.Placement = App.Placement(V(0, 500, 0), App.Rotation())
        add_lines(self.sketch, 150)
        split = make_split(pad, [self.sketch], placement="even")
        self.recompute()
        self.assert_two_pieces_at(split, App.BoundBox(0, 500, 0, W, 500 + H, T))


class TestVisibility(DocCase):
    def test_fr52_hides_inputs_and_split(self):
        split = self.split(150)
        self.assertFalse(self.box.Visibility)
        self.assertFalse(self.sketch.Visibility)
        self.assertFalse(split.Visibility)
        self.assertTrue(all(p.Visibility for p in split.Pieces))

    def test_fr52_delete_restores_inputs_and_removes_pieces(self):
        split = self.split(150)
        self.doc.removeObject(split.Name)
        self.assertTrue(self.box.Visibility)
        self.assertTrue(self.sketch.Visibility)
        self.assertEqual([o.Name for o in self.doc.Objects], ["Plate", "Seams"])

    def test_fr52_inputs_stay_hidden_while_another_split_uses_them(self):
        first = self.split(150)
        second = make_split(self.box, [self.sketch], name="Other")
        self.recompute()
        self.doc.removeObject(first.Name)
        self.assertFalse(self.box.Visibility)
        self.doc.removeObject(second.Name)
        self.assertTrue(self.box.Visibility)


class TestParameters(DocCase):
    def test_fr70_make_split_api(self):
        add_lines(self.sketch, 150)
        split = puzzlesplit.make_split(self.box, [self.sketch], clearance=0.2, joint="dovetail",
                                       placement="even", max_part_size=(250, 210))
        self.assertEqual(split.JointType, "Dovetail")
        self.assertEqual(split.JointPlacement, "Even")
        self.assertEqual(split.MaxPartSize, "250x210")
        self.assertAlmostEqual(split.Clearance.Value, 0.2)
        self.recompute()
        self.assertEqual(len(split.Pieces), 2)
        self.assertIsInstance(split.Warnings, list)

    def test_fr70_make_split_rejects_bad_parameters(self):
        with self.assertRaisesRegex(TypeError, "clearence"):
            make_split(self.box, [self.sketch], clearence=0.2)
        with self.assertRaises(ValueError):
            make_split(self.box, [self.sketch], clearance=-1)
        self.assertEqual(len(self.doc.Objects), 2)   # nothing created

    def test_fr50_every_parameter_is_a_property(self):
        fields = set(SplitParams.__dataclass_fields__) - {"seam_options"}
        self.assertEqual({name for name, *_ in props.PARAMS}, fields)
        values = dict(clearance=0.25, joint_type="dovetail", joint_width=12.0, joint_depth=6.0,
                      neck_width=3.2, dovetail_angle=10.0, placement="manual", joint_count=3,
                      joint_pitch=55.0, joint_margin=7.0, flip="right", min_joint_height=2.5,
                      min_wall=1.5, min_piece_volume=3.0, max_part_size="200x180",
                      sample_step=0.5)
        self.assertEqual(set(values), fields)
        split = make_split(self.box, [self.sketch], **values)
        self.assertEqual(props.params_from(split), SplitParams(**values))
        self.assertEqual(props.params_from(make_split(self.box, [self.sketch])), SplitParams())

    def test_fr43_warnings_on_split_and_pieces(self):
        split = self.split(40, max_part_size="250x210")   # 40 x 230 fits, 260 x 230 not
        self.assertTrue(any(w.startswith("[piece-too-large]") for w in split.Warnings))
        self.assertEqual(split.Pieces[0].Warnings, [])
        self.assertTrue(split.Pieces[1].Warnings[0].startswith("[piece-too-large] piece 2"))

    def test_fr50_bad_input_marks_split_invalid(self):
        split = self.split(150)
        volumes = [p.Shape.Volume for p in split.Pieces]
        set_line(self.sketch, 0, V(150, -10, 0), V(150, 50, 0))  # now ends inside the part
        self.doc.recompute()
        self.assertIn("Invalid", split.State)
        self.assertEqual([p.Shape.Volume for p in split.Pieces], volumes)

    def test_fr06_sketch_above_the_part(self):
        self.sketch.Placement = App.Placement(V(0, 0, 25), App.Rotation())
        split = self.split(150)
        self.assertEqual(len(split.Pieces), 2)
        self.assertAlmostEqual(split.Pieces[0].Shape.BoundBox.ZMin, 0.0, places=6)


class TestSeamOptionText(unittest.TestCase):
    def test_adr0018_parse_and_format(self):
        lines = props.parse_seam_options(
            ["", "# a comment", "1: Manual RIGHT 50, 120.5 (10, 20.5, 0)", "0:even", "3:"])
        self.assertEqual([line.seam for line in lines], [1, 0, 3])
        first = lines[0].options
        self.assertEqual((first.placement, first.flip), ("manual", "right"))
        self.assertEqual(first.positions[:2], (50.0, 120.5))
        self.assertEqual(first.positions[2], V(10, 20.5, 0))
        self.assertEqual([props.format_seam_line(line) for line in lines],
                         ["1: manual right 50 120.5 (10, 20.5, 0)", "0: even", "3:"])

    def test_adr0018_parse_errors(self):
        for bad in (["manual"], ["1: sideways"], ["1: left right"], ["1: auto even"],
                    ["1: right", "1: left"], ["1: (1, 2)"]):
            with self.assertRaises(ValueError, msg=bad):
                props.parse_seam_options(bad)


class TestSeamOptionAnchors(DocCase):
    """ADR-0018: per-seam settings stay with their seam when the seams are renumbered."""

    def test_adr0018_settings_follow_a_renumbered_seam(self):
        split = self.split(100, 200, seam_options={1: SeamOptions(flip="right")})
        self.assertEqual(split.SeamOptions, ["1: right"])
        self.assertEqual(sorted(split.SeamAnchors), ["1"])
        self.sketch.delGeometry(0)                   # seam 1 becomes seam 0
        self.recompute()
        self.assertEqual(split.SeamOptions, ["0: right"])
        self.assertEqual(sorted(split.SeamAnchors), ["0"])
        self.assertEqual(split.Warnings, [])

    def test_adr0018_settings_follow_a_moved_seam(self):
        split = self.split(100, 200, seam_options={1: SeamOptions(flip="right")})
        for x in (210, 225):                         # two small moves, 25 mm in total
            set_line(self.sketch, 1, V(x, -10, 0), V(x, H + 10, 0))
            self.recompute()
        self.assertEqual(split.SeamOptions, ["1: right"])

    def test_adr0018_settings_of_a_deleted_seam_are_switched_off(self):
        split = self.split(100, 200, seam_options={1: SeamOptions(flip="right")})
        self.sketch.delGeometry(1)
        self.recompute()
        self.assertEqual(split.SeamOptions, ["# 1: right"])
        self.assertTrue(split.Warnings[0].startswith("[seam-options-unmatched]"))
        self.assertEqual(dict(split.SeamAnchors), {})

    def test_adr0018_unknown_seam_number_is_switched_off(self):
        split = self.split(150)
        split.SeamOptions = ["5: left"]
        self.recompute()
        self.assertEqual(split.SeamOptions, ["# 5: left"])
        self.assertIn("there is no seam 5", split.Warnings[0])

    def test_adr0018_new_line_uses_the_seam_number(self):
        split = self.split(100, 200)
        split.SeamOptions = ["0: left", "1: manual 40 190"]
        self.recompute()
        self.assertEqual(split.SeamOptions, ["0: left", "1: manual 40 190"])
        self.assertEqual(sorted(split.SeamAnchors), ["0", "1"])


if __name__ == "__main__":
    unittest.main()
