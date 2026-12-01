# SPDX-License-Identifier: MIT
"""Joint placement along a seam (FR-22..25, ADR-0007, ADR-0014..0016).

All functions return ``(positions, warnings)``; positions are sorted seam parameters ``u``.
"""

from . import intervals as iv
from .heights import H_EPS
from .result import SplitWarning


def _span(seam):
    """``(intervals, cyclic)``: where joints may go at most, before margins and zones."""
    mat = seam.material
    if not mat:
        return [], False
    if seam.closed and iv.total(mat) >= seam.length - 1e-6:
        return [(0.0, seam.length)], True
    return [(mat[0][0], mat[-1][1])], False


def junction_radius(params):
    """FR-25: distance from a junction or corner to the nearest joint centre."""
    return params.joint_width / 2.0 + params.joint_reach + params.joint_margin


def zones(seam, params):
    r = junction_radius(params)
    z = [(u - r, u + r) for u in seam.junctions + seam.corners]
    return iv.wrap(z, seam.length) if seam.closed else iv.merge(z)


def _spacing_filter(seam, positions, min_gap):
    kept = []
    for u in sorted(positions):
        if kept and u - kept[-1] < min_gap - 1e-9:
            continue
        kept.append(u)
    if seam.closed and len(kept) > 1 and kept[0] + seam.length - kept[-1] < min_gap - 1e-9:
        kept.pop()
    return kept


def _fits_material(seam, u, hw):
    return seam.rows[0.0].min_over(u - hw, u + hw) > H_EPS


def even_positions(seam, params):
    """*Even*: ``joint_count`` joints, or one per ``joint_pitch``, spread over the seam."""
    warnings = []
    span, _ = _span(seam)
    if params.joint_type == "none" or not span:
        return [], warnings
    hw = params.joint_width / 2.0
    m = params.joint_margin
    usable = iv.subtract(span, zones(seam, params))
    length = iv.total(usable)
    if length <= 0:
        return [], warnings
    wanted = params.joint_count or max(1, int(round(length / params.joint_pitch)))
    n = wanted
    while n > 0 and (length / n < params.joint_width + m
                     or (not seam.closed and length / (2 * n) < hw + m)):
        n -= 1
    if n < wanted:
        msg = (f"seam {seam.index}: room for {n} of {wanted} joints"
               if n else f"seam {seam.index}: too short for joints, left as a butt seam")
        warnings.append(SplitWarning("joints-reduced", msg, seam=seam.index))
    positions = []
    for i in range(n):
        u = iv.locate(usable, (i + 0.5) * length / n)
        if _fits_material(seam, u, hw):
            positions.append(u)
        else:
            warnings.append(SplitWarning(
                "joint-dropped-no-material",
                f"seam {seam.index}: joint at {u:.1f} mm dropped, it would hang over a gap or hole",
                seam=seam.index))
    return positions, warnings


def auto_positions(seam, params, flip):
    """*Auto* (FR-24): joints only where the whole footprint has enough material height.

    The footprint is the knob plus ``min_wall`` around it, on the knob side; for *alternate*
    both sides must qualify.
    """
    span, _ = _span(seam)
    if params.joint_type == "none" or not span:
        return [], []
    hw = params.joint_width / 2.0
    m = params.joint_margin
    wall = params.min_wall
    reach = params.joint_reach + wall + 1e-9
    allowed = iv.subtract(span, zones(seam, params))
    if not seam.closed:
        allowed = iv.intersect(allowed, [(span[0][0] + hw + m, span[0][1] - hw - m)])
    bad = []
    for v, prof in seam.rows.items():
        if flip == "left" and not -wall - 1e-9 <= v <= reach:
            continue
        if flip == "right" and not -reach <= v <= wall + 1e-9:
            continue
        bad.extend(iv.dilate(prof.below(params.min_joint_height), hw + wall))
    bad = iv.wrap(bad, seam.length) if seam.closed else iv.merge(bad)
    allowed = iv.subtract(allowed, bad)
    positions = []
    for a, b in allowed:
        length = b - a
        n = max(1, int(round((length + params.joint_width) / params.joint_pitch)))
        while n > 1 and length / n < params.joint_width + m:
            n -= 1
        positions.extend(a + (i + 0.5) * length / n for i in range(n))
    positions = _spacing_filter(seam, positions, params.joint_width + m)
    return positions, butt_warnings(seam, positions, params)


def butt_warnings(seam, positions, params):
    """FR-24: warn about every stretch between junctions that got no joint at all."""
    if not seam.material:
        return []
    cuts = list(seam.junctions)
    if seam.closed:
        if cuts:
            stretches = [[(a, b)] for a, b in zip(cuts, cuts[1:])]
            stretches.append([(cuts[-1], seam.length), (0.0, cuts[0])])
        else:
            stretches = [[(0.0, seam.length)]]
    else:
        bounds = [0.0] + cuts + [seam.length]
        stretches = [[(a, b)] for a, b in zip(bounds, bounds[1:])]
    warnings = []
    for stretch in stretches:
        mat = iv.intersect(seam.material, stretch)
        if iv.total(mat) < params.joint_width:
            continue
        if any(a - 1e-9 <= u <= b + 1e-9 for u in positions for a, b in stretch):
            continue
        a, b = mat[0][0], mat[-1][1]
        warnings.append(SplitWarning(
            "butt-section",
            f"seam {seam.index}: no joint between {a:.1f} and {b:.1f} mm along the seam; "
            f"nowhere is the material at least {params.min_joint_height:g} mm high over the "
            "whole joint footprint, so this stretch is a plain butt seam",
            seam=seam.index))
    return warnings


def manual_positions(seam, params, raw, to_local):
    """*Manual*: positions as given (ADR-0008: never moved). Problems are reported."""
    warnings = []
    if params.joint_type == "none":
        return [], warnings
    if not raw:
        warnings.append(SplitWarning(
            "manual-no-positions", f"seam {seam.index}: manual placement without positions",
            seam=seam.index))
        return [], warnings
    length = seam.length
    us = []
    for p in raw:
        if isinstance(p, (int, float)):
            u = float(p)
        else:
            u = seam.path.u_of_point(to_local(p))[1]
        if seam.closed:
            u %= length
        elif not 0.0 <= u <= length:
            raise ValueError(f"seam {seam.index}: manual joint at {u:.1f} mm is off the seam "
                             f"(length {length:.1f} mm)")
        us.append(u)
    us.sort()
    gaps = list(zip(us, us[1:]))
    if seam.closed and len(us) > 1:
        gaps.append((us[-1], us[0] + length))
    hw = params.joint_width / 2.0
    for a, b in gaps:
        if b - a < params.joint_width + 2 * params.clearance:
            raise ValueError(f"seam {seam.index}: manual joints at {a:.1f} and {b % length:.1f} mm "
                             "overlap")
        if b - a < params.joint_width + params.joint_margin:
            warnings.append(_margin(seam, a, "closer than joint_margin to the next joint"))
    near = zones(seam, params)
    span, _ = _span(seam)
    for u in us:
        if any(a < u < b for a, b in near):
            warnings.append(_margin(seam, u, "too close to a junction or corner"))
        if not seam.closed and span and (u - span[0][0] < hw + params.joint_margin
                                         or span[0][1] - u < hw + params.joint_margin):
            warnings.append(_margin(seam, u, "too close to the end of the seam"))
    return us, warnings


def _margin(seam, u, what):
    return SplitWarning("joint-margin", f"seam {seam.index}: joint at {u:.1f} mm is {what} (FR-25)",
                        seam=seam.index)


def sides_for(count, flip):
    """FR-23 / ADR-0016. +1: knob points to the left of the seam direction."""
    if flip == "left":
        return [1] * count
    if flip == "right":
        return [-1] * count
    return [1 if i % 2 == 0 else -1 for i in range(count)]
