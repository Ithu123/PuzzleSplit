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


SHORT_NECK = 1.5   # mm; shorter necks jammed in the M5 coupon prints (ADR-0025)


def short_neck(params):
    """True for a jigsaw whose neck is shorter than ``SHORT_NECK`` or missing: its corners
    at the seam line tend to jam in print (ADR-0025). False for other joint types."""
    if params.joint_type != "jigsaw":
        return False
    return neck_length(params.joint_width, params.joint_reach, params.neck_width) < SHORT_NECK


def has_neck(width, depth, neck_width):
    """True if the knob has a straight neck; False for a short knob, whose head circle meets
    the seam line itself, so that ``neck_width`` has no effect."""
    return neck_length(width, depth, neck_width) > 1e-6


def jigsaw_opening(width, depth, neck_width):
    """Width of the knob where it leaves the seam line, as drawn (without clearance).

    ``neck_width`` if the knob has a neck; for a short knob the chord of the head circle on
    the seam line, which is wider than ``neck_width``.
    """
    if has_neck(width, depth, neck_width):
        return neck_width
    r, cy = width / 2.0, depth - width / 2.0
    return 2.0 * math.sqrt(max(r * r - cy * cy, 0.0))


def undercut(params):
    """How far, per side, the knob still locks in its socket once the clearance is applied
    (ADR-0023), in mm; ``<= 0``: it cannot lock. ``None`` for butt seams.

    Every piece is shrunk by ``clearance / 2`` (ADR-0005): the knob gets narrower, the socket
    opening wider. Exact for pulling the knob straight out of its socket.
    """
    c = params.clearance
    if params.joint_type == "jigsaw":
        width, depth, neck = params.joint_width, params.joint_reach, params.neck_width
        r = width / 2.0
        if has_neck(width, depth, neck):
            return r - neck / 2.0 - c
        cy = depth - r   # short knob: the socket opening is where the head meets the seam
        if cy <= c / 2.0:
            return -c
        return (r - c / 2.0) - math.sqrt((r + c / 2.0) ** 2 - (cy - c / 2.0) ** 2)
    if params.joint_type == "dovetail":
        t = math.radians(params.dovetail_angle)
        return params.joint_reach * math.tan(t) - c * (math.tan(t) + 1.0 / math.cos(t))
    return None


def jigsaw_profile(width, depth, neck_width):
    """Round knob on a neck (ADR-0022). Returns ``(a, items)``.

    ``items`` is a list of ``("line", p0, p1)`` and ``("arc", p0, p_mid, p1)`` with ``(u, v)``
    tuples. The head is a circle of diameter ``width`` whose top touches ``v = depth`` and
    which passes through the top corners of a neck ``neck_width`` wide.
    """
    r = width / 2.0
    cy = depth - r
    top = (0.0, cy + r)
    a = jigsaw_opening(width, depth, neck_width) / 2.0
    if has_neck(width, depth, neck_width):
        v_neck = neck_length(width, depth, neck_width)
        return a, [
            ("line", (-a, 0.0), (-a, v_neck)),
            ("arc", (-a, v_neck), top, (a, v_neck)),
            ("line", (a, v_neck), (a, 0.0)),
        ]
    # Short knob: the circle itself meets the seam line; it still locks as long as cy > 0.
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
        return jigsaw_profile(params.joint_width, params.joint_reach, params.neck_width)
    if params.joint_type == "dovetail":
        return dovetail_profile(params.joint_width, params.joint_reach, params.dovetail_angle)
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
