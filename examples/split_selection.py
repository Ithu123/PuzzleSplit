# SPDX-License-Identifier: MIT
"""Interim GUI test (before M3/M4): split the selected solid along the selected seam sketch.

In FreeCAD:
  1. Draw a sketch with the seam(s): straight lines only for now, each line running from
     outside the part, across it, to outside again.
  2. Select the solid (e.g. the Body) first, then the sketch (Ctrl+click in the tree).
  3. In the Python console (View > Panels > Python console):
       exec(open("/home/paulbaier/development/PuzzleSplit/examples/split_selection.py").read())

The result is static: plain copies of the pieces in a group "PuzzleSplit_Result". The base
object is hidden. Change the parameters below and run again (delete the old group first).
The parametric object follows in M3.
"""

import FreeCAD as App
import Part

from puzzlesplit.core import SplitParams, split_shape

PARAMS = SplitParams(
    clearance=0.15,        # mm gap between mating faces
    joint_type="jigsaw",   # "jigsaw", "dovetail" or "none"
    joint_width=8.0,
    joint_depth=8.0,
    joint_count=0,         # 0 = derive from joint_pitch
    joint_pitch=40.0,
)
MAX_SIZE = (250.0, 210.0)  # only used for the size report; set to None to skip


def seam_shapes(sketch):
    """The sketch's edges in global coordinates (construction geometry is not in Shape)."""
    shape = sketch.Shape.copy()
    shape.Placement = sketch.getGlobalPlacement()
    return list(shape.Edges)


def fits(piece, size):
    """Rough check: does the piece's XY bounding box fit the bed, straight or rotated 90°?"""
    bb = piece.BoundBox
    w, h = sorted((bb.XLength, bb.YLength))
    a, b = sorted(size)
    return w <= a and h <= b


def run(base, sketch, params=PARAMS, doc=None):
    doc = doc or base.Document
    result = split_shape(Part.getShape(base), seam_shapes(sketch), sketch.getGlobalPlacement(),
                         params)
    group = doc.addObject("App::DocumentObjectGroup", "PuzzleSplit_Result")
    for i, piece in enumerate(result.pieces):
        obj = doc.addObject("Part::Feature", f"Piece_{i + 1:02d}")
        obj.Shape = piece
        group.addObject(obj)
    base.Visibility = False
    sketch.Visibility = False
    doc.recompute()
    print(f"PuzzleSplit: {len(result.pieces)} pieces, {len(result.joints)} joints")
    for i, piece in enumerate(result.pieces):
        bb = piece.BoundBox
        note = ""
        if MAX_SIZE:
            note = "fits" if fits(piece, MAX_SIZE) else f"TOO BIG for {MAX_SIZE[0]:g} x {MAX_SIZE[1]:g}"
        print(f"  Piece_{i + 1:02d}: {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.2f} mm, "
              f"{piece.Volume / 1000:.1f} cm³  {note}")
    for w in result.warnings:
        print("  WARNING", w)
    return result


def run_on_selection():
    import FreeCADGui as Gui

    sel = [s.Object for s in Gui.Selection.getSelectionEx()]
    sketches = [o for o in sel if o.isDerivedFrom("Sketcher::SketchObject")]
    solids = [o for o in sel if o not in sketches]
    if len(solids) != 1 or len(sketches) != 1:
        raise RuntimeError("Select exactly one solid and one seam sketch.")
    return run(solids[0], sketches[0])


if App.GuiUp and __name__ == "__main__":
    run_on_selection()
