# SPDX-License-Identifier: MIT
"""Seams as the user sees them: number, direction and a polyline to draw (FR-22, FR-23).

The GUI shows these so that ``SeamOptions`` lines (by seam number) and the joint side
(left/right of the seam direction) can be matched to the drawing.
"""

from dataclasses import dataclass

from FreeCAD import Vector

from .path import build_paths
from .seams import local_edges


@dataclass
class SeamOutline:
    index: int
    closed: bool
    length: float      # mm
    points: list       # FreeCAD.Vector along the seam, global coordinates
    middle: object     # FreeCAD.Vector: where to put the seam number
    direction: object  # unit FreeCAD.Vector: seam direction at ``middle`` (global)
    normal: object     # unit FreeCAD.Vector: towards the left of the seam direction (global)


def seam_outlines(seam_shapes, placement, step=2.0):
    """One ``SeamOutline`` per seam, numbered like ``split_shape`` numbers them.

    ``points`` are at most ``step`` mm apart along curves; straight segments keep only their
    ends.
    """
    rot = placement.Rotation
    out = []
    for i, path in enumerate(build_paths(local_edges(seam_shapes, placement.inverse().toMatrix()))):
        us = []
        for seg in path.segs:
            n = 1 if seg.edge.Curve.TypeId == "Part::GeomLine" else max(2, int(seg.length / step))
            us.extend(seg.u0 + seg.length * k / n for k in range(n))
        us.append(path.length)
        if path.closed:
            us[-1] = 0.0
        mid = path.length / 2
        out.append(SeamOutline(
            index=i, closed=path.closed, length=path.length,
            points=[placement.multVec(path.point(u)) for u in us],
            middle=placement.multVec(path.point(mid)),
            direction=rot.multVec(path.tangent(mid)),
            normal=rot.multVec(path.normal(mid))))
    return out
