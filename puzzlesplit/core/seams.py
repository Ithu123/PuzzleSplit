# SPDX-License-Identifier: MIT
"""Seams in the local sketch frame (z = split direction): topology, ends, jointed outline.

FR-03..05, FR-21, ADR-0015. A seam is a ``Path`` plus what the split needs to know about it:
which ends sit on another seam (T-junctions), where other seams cross it, and its corners.
"""

from dataclasses import dataclass, field

import Part
from FreeCAD import Vector

from . import intervals as iv
from . import joints as jt
from .path import NODE_TOL, build_paths
from .result import JointInfo, SplitWarning

Z_TOL = 1e-6


@dataclass
class Seam:
    index: int
    path: object                                   # path.Path
    attached: list = field(default_factory=lambda: [False, False])  # start/end on a seam
    junctions: list = field(default_factory=list)  # u of crossings and T-junctions
    corners: list = field(default_factory=list)    # u of kinks (FR-25)
    connectors: list = field(default_factory=list)  # tiny edges that close T-junction gaps
    rows: dict = field(default_factory=dict)       # {v: heights.Profile} (ADR-0014)
    material: list = field(default_factory=list)   # u intervals with material on the seam

    @property
    def closed(self):
        return self.path.closed

    @property
    def length(self):
        return self.path.length


def local_edges(seam_shapes, to_local):
    """All edges of ``seam_shapes``, transformed by the matrix ``to_local``."""
    edges = []
    for shape in seam_shapes:
        local = shape.copy()
        local.transformShape(to_local, True)
        edges.extend(local.Edges)
    return edges


def make_seams(edges):
    """Build seams from all seam edges (local frame). Raises ValueError on bad input."""
    for e in edges:
        bb = e.BoundBox
        if abs(bb.ZMin) > Z_TOL or abs(bb.ZMax) > Z_TOL:
            raise ValueError("all seams must lie in the plane of the seam sketch (FR-02)")
    if not edges:
        raise ValueError("no seams given")
    seams = [Seam(i, p) for i, p in enumerate(build_paths(edges))]
    shapes = [s.path.shape() for s in seams]
    for i, a in enumerate(seams):
        for j in range(i + 1, len(seams)):
            b = seams[j]
            section = shapes[i].section(shapes[j])
            if any(e.Length > NODE_TOL for e in section.Edges):
                raise ValueError(f"seams {i} and {j} overlap; seams may only cross or touch")
            for vx in section.Vertexes:
                a.junctions.append(a.path.u_of_point(vx.Point)[1])
                b.junctions.append(b.path.u_of_point(vx.Point)[1])
    for s in seams:
        if s.closed:
            continue
        for end, u in ((0, 0.0), (1, s.length)):
            p = s.path.point(u)
            for other in seams:
                if other is s:
                    continue
                d, uo = other.path.u_of_point(p)
                if d < NODE_TOL:
                    s.attached[end] = True
                    s.junctions.append(u)
                    other.junctions.append(uo)
                    if d > 1e-9:
                        s.connectors.append(Part.LineSegment(p, other.path.point(uo)).toShape())
                    break
    for s in seams:
        s.junctions = sorted({round(u, 7) for u in s.junctions})
        s.corners = s.path.corners()
    return seams


def _curtain(edge, zmin, zmax):
    e = edge.copy()
    e.translate(Vector(0, 0, zmin - 1))
    return e.extrude(Vector(0, 0, zmax - zmin + 2))


def _extension(seam, end, reach):
    """Straight line continuing an open seam end outwards (ADR-0015)."""
    if end == 0:
        p, t = seam.path.point(0.0), -seam.path.tangent(0.0)
    else:
        p, t = seam.path.point(seam.length), seam.path.tangent(seam.length)
    return Part.LineSegment(p, p + t * reach).toShape()


def check_ends(local_shape, seam, reach, zmin, zmax):
    """FR-03: an open seam must end outside the part, exactly on its outline, or on another seam.

    The free ends are extended straight outwards (so that the seam divides the whole part).
    That extension may touch the part at the seam end (end on the outline), but it must not
    run through material: right at the end that means the end is inside the part, further
    out it means the extension would cut the part again (ADR-0015).
    """
    warnings = []
    if not seam.material:
        warnings.append(SplitWarning("seam-no-material", f"seam {seam.index} does not touch the part",
                                     seam=seam.index))
    if seam.closed:
        return warnings
    for end, name in ((0, "start"), (1, "end")):
        if seam.attached[end]:
            continue
        ext = _extension(seam, end, reach)
        start = ext.Vertexes[0].Point
        direction = ext.Vertexes[1].Point - start
        direction.normalize()
        section = local_shape.common(_curtain(ext, zmin, zmax))
        spans = []   # extent of each section face along the continuation, from the seam end
        for f in section.Faces:
            if f.Area <= 1e-6:
                continue
            s = [(q - start).dot(direction) for e in f.Edges
                 for q in e.discretize(Deflection=0.01)]
            spans.append((min(s), max(s)))
        # An end exactly on the outline (snapped in the Sketcher) only touches the part; an
        # end that is less than NODE_TOL inside it counts as on the outline, too.
        if any(lo < NODE_TOL and hi > NODE_TOL for lo, hi in spans):
            raise ValueError(
                f"seam {seam.index}: its {name} lies inside the part. Open seams must end "
                "outside the part or exactly on its outline (draw the seam across the whole "
                "part) or on another seam")
        if any(lo >= NODE_TOL for lo, hi in spans):
            raise ValueError(
                f"seam {seam.index}: its {name} lies outside the part, but continuing it straight "
                "on would cut the part again; draw the seam further out")
    return warnings


def jointed_edges(seam, positions, sides, params, reach):
    """All edges of the seam with joint profiles inserted, plus the end extensions."""
    path = seam.path
    profile = jt.profile_for(params) if positions else None
    cuts = []
    if profile:
        a = profile[0]
        cuts = [(u - a, u + a) for u in positions]
        if seam.closed:
            cuts = iv.wrap(cuts, path.length)
    edges = []
    for lo, hi in iv.subtract([(0.0, path.length)], cuts):
        edges.extend(path.edges_between(lo, hi))
    for u, side in zip(positions, sides):
        a, items = profile
        to3d = jt.frame_mapper(path.point(u), path.tangent(u), side)
        edges.extend(jt.place_profile(items, to3d, path.point(u - a), path.point(u + a)))
    if not seam.closed:
        for end in (0, 1):
            if not seam.attached[end]:
                edges.append(_extension(seam, end, reach))
    edges.extend(seam.connectors)
    return edges


def joint_infos(seam, positions, sides, to_global):
    return [JointInfo(seam.index, u, s, to_global(seam.path.point(u)))
            for u, s in zip(positions, sides)]
