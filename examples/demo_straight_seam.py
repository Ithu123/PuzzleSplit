# SPDX-License-Identifier: MIT
"""Demo (M1): split the test plates along one straight seam and save the result for viewing.

    flatpak run --command=FreeCADCmd org.freecad.FreeCAD examples/demo_straight_seam.py

Writes build/demo_straight_seam.FCStd. Open it in FreeCAD. Each variant is shown twice: as cut
(assembled) and pulled apart by 20 mm so the joints are visible. It uses the core API directly;
the parametric object follows in M3.
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
from FreeCAD import Vector as V  # noqa: E402

import fixtures  # noqa: E402
from puzzlesplit.core import SplitParams, split_shape  # noqa: E402

OUT = os.path.join(ROOT, "build", "demo_straight_seam.FCStd")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

doc = App.newDocument("demo_straight_seam")
seam = Part.LineSegment(V(150, -10, 0), V(150, 240, 0)).toShape()
row = 0
for base_name, base in (("plate", fixtures.plain_plate()), ("rib", fixtures.plate_with_rib())):
    for joint in ("jigsaw", "dovetail"):
        result = split_shape(base, [seam], App.Placement(), SplitParams(joint_type=joint, joint_count=4))
        for exploded in (False, True):
            col = 1 if exploded else 0
            offset = V(col * 380, row * 280, 0)
            for i, piece in enumerate(sorted(result.pieces, key=lambda p: p.BoundBox.XMin)):
                shape = piece.copy()
                shape.translate(offset + (V(-10 + 20 * i, 0, 0) if exploded else V()))
                name = f"{base_name}_{joint}_{'apart' if exploded else 'cut'}_{i + 1}"
                doc.addObject("Part::Feature", name).Shape = shape
        print(f"{base_name}/{joint}: {len(result.pieces)} pieces, warnings: "
              f"{[str(w) for w in result.warnings] or 'none'}")
        row += 1
doc.recompute()
doc.saveAs(OUT)
print("saved", OUT)
sys.stdout.flush()
os._exit(0)
