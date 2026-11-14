# SPDX-License-Identifier: MIT
"""Seam handling in the local sketch frame (z = split direction).

M1 scope: every seam is one straight line segment. Polylines, arcs, splines and junction rules
follow in M2 (ROADMAP).
"""

from dataclasses import dataclass

import Part
from FreeCAD import Vector

from . import joints as jt
from .result import JointInfo, SplitWarning

TOL = 1e-6


@dataclass
class StraightSeam:
    index: int
    start: Vector      # drawn start point, local frame, z = 0
    end: Vector
    direction: Vector  # unit vector start -> end

    @property
    def length(self):
        return (self.end - self.start).Length


def straight_seam(index, shape):
    """Turn a seam shape (local frame) into a StraightSeam, or raise ValueError."""
    edges = shape.Edges
    if len(edges) != 1 or not isinstance(edges[0].Curve, Part.Line):
        raise ValueError(f"seam {index}: only single straight lines are supported so far (M1)")
    p0, p1 = edges[0].Vertexes[0].Point, edges[0].Vertexes[1].Point
    if abs(p0.z) > 1e-6 or abs(p1.z) > 1e-6:
        raise ValueError(f"seam {index}: does not lie in the sketch plane")
    p0, p1 = Vector(p0.x, p0.y, 0), Vector(p1.x, p1.y, 0)
    if (p1 - p0).Length < TOL:
        raise ValueError(f"seam {index}: has zero length")
    return StraightSeam(index, p0, p1, (p1 - p0).normalize())


def material_intervals(local_shape, seam, reach, zmin, zmax):
    """Intervals of ``u`` (along the infinite seam line) where the seam passes through material.

    ``reach`` extends the line on both sides so that material beyond the drawn end points is
    found too. Returns a sorted list of merged ``(u0, u1)``.
    """
    a = seam.start - seam.direction * reach
    b = seam.end + seam.direction * reach
    curtain = Part.LineSegment(Vector(a.x, a.y, zmin - 1), Vector(b.x, b.y, zmin - 1)).toShape()
    curtain = curtain.extrude(Vector(0, 0, zmax - zmin + 2))
    section = local_shape.common(curtain)
    spans = []
    for face in section.Faces:
        us = [(p - seam.start).dot(seam.direction)
              for edge in face.Edges for p in edge.discretize(8)]
        spans.append((min(us), max(us)))
    spans.sort()
    merged = []
    for u0, u1 in spans:
        if merged and u0 <= merged[-1][1] + TOL:
            merged[-1] = (merged[-1][0], max(merged[-1][1], u1))
        else:
            merged.append((u0, u1))
    return merged


def check_crossing(seam, intervals):
    """FR-03: an open seam must cross the part outline at both ends."""
    if not intervals:
        return [SplitWarning("seam-no-material", f"seam {seam.index} does not touch the part",
                             seam=seam.index)]
    if intervals[0][0] < TOL or intervals[-1][1] > seam.length - TOL:
        raise ValueError(f"seam {seam.index}: both ends must lie outside the part "
                         "(draw the seam across the whole part)")
    return []


def even_positions(seam, intervals, params):
    """FR-22 *Even* placement. Returns ``(positions, warnings)``."""
    warnings = []
    if params.joint_type == "none" or not intervals:
        return [], warnings
    hw = params.joint_width / 2.0
    m = params.joint_margin
    start, end = intervals[0][0], intervals[-1][1]
    span = end - start
    wanted = params.joint_count or max(1, int(round(span / params.joint_pitch)))
    n = wanted
    while n > 0 and (span / n < params.joint_width + m or span / (2 * n) < hw + m):
        n -= 1
    if n < wanted:
        msg = (f"seam {seam.index}: room for {n} of {wanted} joints"
               if n else f"seam {seam.index}: too short for joints, left as a butt seam")
        warnings.append(SplitWarning("joints-reduced", msg, seam=seam.index))
    positions = []
    for i in range(n):
        u = start + (i + 0.5) * span / n
        if any(u - hw >= u0 - TOL and u + hw <= u1 + TOL for u0, u1 in intervals):
            positions.append(u)
        else:
            warnings.append(SplitWarning(
                "joint-dropped-no-material",
                f"seam {seam.index}: joint at {u:.1f} mm dropped, it would hang over a gap or hole",
                seam=seam.index))
    return positions, warnings


def sides_for(count, flip):
    if flip == "left":
        return [1] * count
    if flip == "right":
        return [-1] * count
    return [1 if i % 2 == 0 else -1 for i in range(count)]


def jointed_wire(seam, positions, sides, params, reach):
    """The seam as a wire with joint profiles inserted, extended by ``reach`` at both ends."""
    a_ext = seam.start - seam.direction * reach
    b_ext = seam.end + seam.direction * reach
    profile = jt.profile_for(params)
    edges = []
    current = a_ext
    for u, side in zip(positions, sides):
        a, items = profile
        to3d = jt.frame_mapper(seam.start, seam.direction, side)
        p_in = to3d((-a, 0.0), u)
        edges.append(Part.LineSegment(current, p_in).toShape())
        edges.extend(jt.place_profile(items, to3d, u))
        current = to3d((a, 0.0), u)
    edges.append(Part.LineSegment(current, b_ext).toShape())
    return Part.Wire(edges)


def joint_infos(seam, positions, sides, to_global):
    return [JointInfo(seam.index, u, s, to_global(seam.start + seam.direction * u))
            for u, s in zip(positions, sides)]
