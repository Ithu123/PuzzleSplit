# SPDX-License-Identifier: MIT
"""Checks on input and results (FR-01, FR-07, FR-40..42). Detect and report, never repair
(ADR-0008)."""

import math

import Part

from .heights import H_EPS
from .result import SplitWarning


def check_base(shape):
    """FR-01: raise ValueError unless ``shape`` is a valid shape with at least one solid."""
    if not isinstance(shape, Part.Shape) or shape.isNull():
        raise ValueError("the base object has no shape")
    if not shape.Solids:
        raise ValueError("the base object contains no solid (meshes and surfaces are not "
                         "supported; convert to a solid first)")
    if not shape.isValid():
        raise ValueError("the base shape is invalid; repair it first (Part > Check geometry)")


def check_plate_plane(local_shape):
    """FR-07: warn if the largest planar face is not parallel to the sketch plane."""
    planar = [f for f in local_shape.Faces if isinstance(f.Surface, Part.Plane)]
    if not planar:
        return [SplitWarning("plane-not-parallel",
                             "the part has no planar faces; cuts run perpendicular to the sketch")]
    largest = max(planar, key=lambda f: f.Area)
    normal = largest.normalAt(*largest.Surface.parameter(largest.CenterOfMass))
    if abs(normal.z) < 0.999:
        return [SplitWarning("plane-not-parallel",
                             "the seam sketch is not parallel to the part's largest flat face; "
                             "cuts run perpendicular to the sketch")]
    return []


def check_piece(piece, index, params):
    """FR-40: validity, single solid, sliver."""
    warnings = []
    if not piece.isValid():
        warnings.append(SplitWarning("piece-invalid", f"piece {index + 1} has invalid geometry",
                                     piece=index))
    if len(piece.Solids) != 1:
        warnings.append(SplitWarning(
            "piece-multiple-solids",
            f"piece {index + 1} consists of {len(piece.Solids)} separate solids; add a seam "
            "or move one", piece=index))
    if piece.Volume < params.min_piece_volume:
        warnings.append(SplitWarning(
            "piece-sliver", f"piece {index + 1} is a sliver ({piece.Volume:.2f} mm³)",
            piece=index))
    return warnings


def check_joint(seam, u, side, params, where):
    """FR-41: material under the knob and around the socket. ``where`` is a text position."""
    hw = params.joint_width / 2.0
    depth, wall, hmin = params.joint_depth, params.min_wall, params.min_joint_height
    knob = wall_min = math.inf
    for v, prof in seam.rows.items():
        vl = v * side
        if vl < -wall - 1e-9 or vl > depth + wall + 1e-9:
            continue
        if -1e-9 <= vl <= depth + 1e-9:
            knob = min(knob, prof.min_over(u - hw, u + hw))
            if wall > 0:
                wall_min = min(wall_min, prof.min_over(u - hw - wall, u - hw),
                               prof.min_over(u + hw, u + hw + wall))
        else:
            wall_min = min(wall_min, prof.min_over(u - hw - wall, u + hw + wall))
    label = f"seam {seam.index}: joint at {where}"
    if knob < H_EPS:
        return [SplitWarning("joint-hits-feature",
                             f"{label} runs into a hole, an edge or a cavity of the part",
                             seam=seam.index)]
    if knob < hmin - H_EPS:
        return [SplitWarning("joint-thin-material",
                             f"{label} sits in material only {knob:.2f} mm high "
                             f"(minimum {hmin:g} mm)", seam=seam.index)]
    if wall_min < hmin - H_EPS:
        return [SplitWarning("joint-thin-wall",
                             f"{label}: the wall around the socket is thinner than {wall:g} mm "
                             f"or lower than {hmin:g} mm", seam=seam.index)]
    return []


def _hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def fit_in_rectangle(points, width, height, step_deg=0.25):
    """FR-42: can the 2D point set be turned so that it fits a ``width`` × ``height`` bed?

    Returns ``(fits, (w, h))`` where ``(w, h)`` is the smallest-area bounding rectangle.
    Angles tried: every hull edge direction and a ``step_deg`` grid.
    """
    hull = _hull(points)
    angles = {k * step_deg for k in range(int(round(90.0 / step_deg)))}
    for a, b in zip(hull, hull[1:] + hull[:1]):
        angles.add(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) % 90.0)
    best = None
    fits = False
    tol = 1e-6
    for ang in sorted(angles):
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        xs = [x * c + y * s for x, y in hull]
        ys = [-x * s + y * c for x, y in hull]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        if best is None or w * h < best[0] * best[1]:
            best = (w, h)
        if (w <= width + tol and h <= height + tol) or (w <= height + tol and h <= width + tol):
            fits = True
    return fits, tuple(sorted(best, reverse=True))


def check_size(local_piece, index, size):
    """FR-42: warn if the piece does not fit ``size`` = (w, h) in the plate plane."""
    if size is None:
        return []
    pts = []
    for edge in local_piece.Edges:
        pts.extend((p.x, p.y) for p in edge.discretize(Deflection=0.05))
    fits, (w, h) = fit_in_rectangle(pts, *size)
    if fits:
        return []
    return [SplitWarning(
        "piece-too-large",
        f"piece {index + 1} ({w:.1f} x {h:.1f} mm) does not fit {size[0]:g} x {size[1]:g} mm "
        "in any rotation; add a seam", piece=index)]
