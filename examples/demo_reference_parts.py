# SPDX-License-Identifier: MIT
"""Demo (M2): split the reference fixtures and save them for viewing.

    flatpak run --command=FreeCADCmd org.freecad.FreeCAD examples/demo_reference_parts.py

Writes build/demo_reference_parts.FCStd with three rows, each shown as cut and pulled apart:
the CD page A4+ (two seams crossing on the ribs, Auto placement), the sign (S-shaped B-spline
seam, joints only in the frame), and a plate with an island cut out by a circular seam.
Warnings are printed. It uses the core API directly; the parametric object follows in M3.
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
from test_reference_parts import cd_seams, sign_seam  # noqa: E402

OUT = os.path.join(ROOT, "build", "demo_reference_parts.FCStd")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

CASES = [
    ("cd_page", fixtures.cd_page_a4plus(), cd_seams()),
    ("sign", fixtures.sign(), [sign_seam()]),
    ("island", fixtures.plain_plate(), [Part.Circle(V(150, 115, 0), V(0, 0, 1), 60).toShape()]),
]

doc = App.newDocument("demo_reference_parts")
y = 0.0
for name, base, seams in CASES:
    result = split_shape(base, seams, App.Placement(), SplitParams(max_part_size="250x210"))
    bb = base.BoundBox
    centre = bb.Center
    for exploded in (False, True):
        dx = (bb.XLength + 120) if exploded else 0.0
        for i, piece in enumerate(result.pieces):
            shape = piece.copy()
            move = V(dx - bb.XMin, y - bb.YMin, 0)
            if exploded:   # push every piece 15 mm away from the part centre
                d = shape.BoundBox.Center - centre
                d.z = 0
                if d.Length > 1e-6:
                    move += d.normalize() * 15
            shape.translate(move)
            doc.addObject("Part::Feature", f"{name}_{'apart' if exploded else 'cut'}_{i + 1}").Shape = shape
    print(f"{name}: {len(result.pieces)} pieces, {len(result.joints)} joints, warnings: "
          f"{[str(w) for w in result.warnings] or 'none'}")
    y += bb.YLength + 60
doc.recompute()
doc.saveAs(OUT)
print("saved", OUT)
sys.stdout.flush()
os._exit(0)
