# SPDX-License-Identifier: MIT
"""Joint profiles (FR-20, FR-21).

A profile is drawn in a local seam frame: ``u`` runs along the seam, ``v`` along the seam
normal. It is centred at ``u = 0``, starts and ends on the seam line ``v = 0`` at ``u = -a`` and
``u = +a``, and protrudes towards ``+v``. ``place_profile`` maps it onto a seam, optionally
mirrored to the other side.
"""

import math

import Part
from FreeCAD import Vector


def neck_length(width, depth, neck_width):
    """Length of the straight neck of a jigsaw knob (ADR-0022); ``<= 0``: the head circle
    meets the seam line itself (short knob)."""
    r = width / 2.0
    n_half = neck_width / 2.0
    return depth - r - math.sqrt(max(r * r - n_half * n_half, 0.0))


def jigsaw_profile(width, depth, neck_width):
    """Round knob on a neck (ADR-0022). Returns ``(a, items)``.

    ``items`` is a list of ``("line", p0, p1)`` and ``("arc", p0, p_mid, p1)`` with ``(u, v)``
    tuples. The head is a circle of diameter ``width`` whose top touches ``v = depth`` and
    which passes through the top corners of a neck ``neck_width`` wide.
    """
    r = width / 2.0
    cy = depth - r
    n_half = neck_width / 2.0
    v_neck = neck_length(width, depth, neck_width)
    top = (0.0, cy + r)
    if v_neck > 1e-6:
        a = n_half
        return a, [
            ("line", (-a, 0.0), (-a, v_neck)),
            ("arc", (-a, v_neck), top, (a, v_neck)),
            ("line", (a, v_neck), (a, 0.0)),
        ]
    # Short knob: the circle itself meets the seam line; it still locks as long as cy > 0.
    a = math.sqrt(r * r - cy * cy)
    return a, [("arc", (-a, 0.0), top, (a, 0.0))]


def dovetail_profile(width, depth, angle_deg):
    """Trapezoid, narrow at the seam, ``width`` wide at the tip. Returns ``(a, items)``."""
    tip = width / 2.0
    a = tip - depth * math.tan(math.radians(angle_deg))
    return a, [
        ("line", (-a, 0.0), (-tip, depth)),
        ("line", (-tip, depth), (tip, depth)),
        ("line", (tip, depth), (a, 0.0)),
    ]


def profile_for(params):
    """Profile for ``params.joint_type``, or ``None`` for plain butt seams."""
    if params.joint_type == "jigsaw":
        return jigsaw_profile(params.joint_width, params.joint_depth, params.neck_width)
    if params.joint_type == "dovetail":
        return dovetail_profile(params.joint_width, params.joint_depth, params.dovetail_angle)
    return None


def frame_mapper(origin, direction, side):
    """Map ``(u, v)`` to a 3D point in the seam frame at ``origin``.

    ``direction`` is the unit seam tangent, ``side`` = +1 (knob to the left) or -1 (right).
    """
    normal = Vector(-direction.y, direction.x, 0)

    def to3d(uv):
        u, v = uv
        return origin + direction * u + normal * (side * v)

    return to3d


def place_profile(items, to3d, first=None, last=None):
    """Edges of a profile. ``first``/``last`` replace its two points on the seam line, so the
    profile meets a curved seam exactly (FR-21)."""
    edges = []
    for k, item in enumerate(items):
        pts = [to3d(uv) for uv in item[1:]]
        if k == 0 and first is not None:
            pts[0] = first
        if k == len(items) - 1 and last is not None:
            pts[-1] = last
        if item[0] == "line":
            edges.append(Part.LineSegment(*pts).toShape())
        else:
            edges.append(Part.Arc(*pts).toShape())
    return edges
