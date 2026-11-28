# SPDX-License-Identifier: MIT
"""Build a document to test the GUI with (docs/testing-gui.md, M4).

    flatpak run --command=FreeCADCmd org.freecad.FreeCAD examples/gui_test_document.py

Writes build/gui_test_document.FCStd: the reference parts as plain solids, each with its seam
sketch, side by side and not split yet. Open it in FreeCAD and use the PuzzleSplit commands.

- CdPage / CdPageSeams: CD page A4+, two seams crossing on the ribs (Auto puts joints there)
- Sign / SignSeams:     sign with a pocket, S-shaped B-spline seam (joints only in the frame)
- Island / IslandSeams: plain plate with a circular seam (closed seam, island)
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
from FreeCAD import Vector as V  # noqa: E402

import fixtures  # noqa: E402

OUT = os.path.join(ROOT, "build", "gui_test_document.FCStd")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

CASES = [
    ("CdPage", fixtures.cd_page_a4plus(), fixtures.cd_seams()),
    ("Sign", fixtures.sign(), [fixtures.sign_seam()]),
    ("Island", fixtures.plain_plate(),
     [Part.Circle(V(150, 115, 0), V(0, 0, 1), 60).toShape()]),
]

doc = App.newDocument("gui_test_document")
y = 0.0
for name, shape, seams in CASES:
    bb = shape.BoundBox
    offset = V(-bb.XMin, y - bb.YMin, 0)
    base = doc.addObject("Part::Feature", name)
    base.Shape = shape
    base.Placement.Base = offset
    sketch = doc.addObject("Sketcher::SketchObject", name + "Seams")
    sketch.Placement.Base = offset
    for seam in seams:
        for edge in seam.Edges:
            curve = edge.Curve
            if isinstance(curve, Part.Line):
                geo = Part.LineSegment(edge.Vertexes[0].Point, edge.Vertexes[-1].Point)
            elif isinstance(curve, Part.Circle) and edge.isClosed():
                geo = curve
            else:
                geo = curve.trim(*edge.ParameterRange) if hasattr(curve, "trim") else curve
            sketch.addGeometry(geo, False)
    y += bb.YLength + 40.0

doc.recompute()
doc.saveAs(OUT)
print(f"wrote {OUT}")
for o in doc.Objects:
    print(f"  {o.Label}: {o.TypeId}, valid={o.isValid()}")
sys.stdout.flush()
os._exit(0)
