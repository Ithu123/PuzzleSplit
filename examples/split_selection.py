# SPDX-License-Identifier: MIT
"""Create a parametric split of the selection from the Python console.

Since M4 the command *Split into puzzle pieces* does the same with a task panel; this script
remains for scripting without the panel.

In FreeCAD:
  1. Draw a sketch with the seam(s): lines, polylines, arcs or B-splines. An open seam runs
     from outside the part, across it, to outside again, or ends on another seam
     (T-junction). Seams may cross. A closed seam (e.g. a circle) cuts out an island.
  2. Select the solid (e.g. the Body) first, then the sketch(es) (Ctrl+click in the tree).
  3. In the Python console (View > Panels > Python console):
       exec(open("/home/paulbaier/development/PuzzleSplit/examples/split_selection.py").read())

The result is a parametric object "PuzzleSplit" with one object per piece (PuzzleSplit_01, …).
Change its properties in the property editor (e.g. Clearance, JointPlacement, SeamOptions) or
edit the sketch, then recompute. Problems are listed in its Warnings property. Deleting the
split deletes its pieces and shows the solid and the sketch again.
"""

import FreeCAD as App

from puzzlesplit import make_split

PARAMS = dict(
    clearance=0.15,          # mm gap between mating faces
    joint_type="jigsaw",     # "jigsaw", "dovetail" or "none"
    placement="auto",        # "auto" (only where material >= min_joint_height), "even", "manual"
    max_part_size="250x210",  # warn about pieces that do not fit the bed; "" = off
)


def run(base, sketches, **params):
    split = make_split(base, sketches, **{**PARAMS, **params})
    base.Document.recompute()
    print(f"PuzzleSplit: {len(split.Pieces)} pieces")
    for piece in split.Pieces:
        bb = piece.Shape.BoundBox
        print(f"  {piece.Label}: {bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.2f} mm, "
              f"{piece.Shape.Volume / 1000:.1f} cm³")
    for w in split.Warnings:
        print("  WARNING", w)
    return split


def run_on_selection():
    import FreeCADGui as Gui

    sel = [s.Object for s in Gui.Selection.getSelectionEx()]
    sketches = [o for o in sel if o.isDerivedFrom("Sketcher::SketchObject")]
    solids = [o for o in sel if o not in sketches]
    if len(solids) != 1 or not sketches:
        raise RuntimeError("Select exactly one solid and at least one seam sketch.")
    return run(solids[0], sketches)


if App.GuiUp and __name__ == "__main__":
    run_on_selection()
