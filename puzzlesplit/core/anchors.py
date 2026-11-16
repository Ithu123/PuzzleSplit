# SPDX-License-Identifier: MIT
"""Find seams again after the seam sketch changed (ADR-0018).

Seam numbers follow the drawing order (ADR-0015), so deleting or redrawing a seam can renumber
the others. Per-seam settings therefore remember two *anchor points* on their seam. After a
change, each set of anchors is matched to the seam that lies closest to both points.
"""

from .path import build_paths
from .seams import local_edges

FRACTIONS = (0.25, 0.75)  # not the middle: crossing seams often meet there


def _paths(seam_shapes, placement):
    return build_paths(local_edges(seam_shapes, placement.inverse().toMatrix()))


def seam_anchors(seam_shapes, placement):
    """For every seam, in seam order: its anchor points (global coordinates)."""
    return [tuple(placement.multVec(p.point(f * p.length)) for f in FRACTIONS)
            for p in _paths(seam_shapes, placement)]


def match_anchors(anchors, seam_shapes, placement, tol):
    """Assign each anchor set to a seam.

    anchors  {key: (point, ...)} in global coordinates
    tol      a seam is a candidate only if all points of the set lie within ``tol`` mm of it,
             measured in the sketch plane

    Returns ``{key: seam index or None}``. Every seam goes to at most one key; the closest
    pair wins.
    """
    paths = _paths(seam_shapes, placement)
    inv = placement.inverse()
    candidates = []
    for n, (key, points) in enumerate(anchors.items()):
        local = [inv.multVec(p) for p in points]
        for i, path in enumerate(paths):
            cost = max(path.u_of_point(q)[0] for q in local)   # u_of_point ignores z
            if cost <= tol:
                candidates.append((cost, n, i, key))
    out = {key: None for key in anchors}
    used = set()
    for _cost, _n, i, key in sorted(candidates, key=lambda c: c[:3]):
        if out[key] is None and i not in used:
            out[key] = i
            used.add(i)
    return out
