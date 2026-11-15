# SPDX-License-Identifier: MIT
"""``split_shape``: the pure-geometry entry point (FR-71)."""

from . import heights, partition, placement as pl, seams as sm, validate
from .params import SplitParams
from .result import SplitResult

_VANISH = 1e-9  # mm³; regions that produce less material are dropped silently (FR-10)


def _local_edges(seam_shapes, to_local):
    edges = []
    for shape in seam_shapes:
        local = shape.copy()
        local.transformShape(to_local, True)
        edges.extend(local.Edges)
    return edges


def split_shape(shape, seam_shapes, placement, params=None):
    """Split ``shape`` along ``seam_shapes``. No document side effects.

    shape        Part.Shape with >= 1 solid, global coordinates
    seam_shapes  list of Part.Shape (edges/wires) in the sketch plane, global coordinates.
                 Every connected chain of edges is one seam (FR-03); seams are numbered in
                 the order of their first edge.
    placement    FreeCAD.Placement of the seam sketch; its local z axis is the split direction
    params       SplitParams (defaults if None)
    """
    validate.check_base(shape)
    params = (params or SplitParams()).validated()
    to_local = placement.inverse().toMatrix()
    to_global_m = placement.toMatrix()
    inv = placement.inverse()

    local = shape.copy()
    local.transformShape(to_local, True)
    bb = local.BoundBox
    zmin, zmax = bb.ZMin, bb.ZMax
    result = SplitResult()
    result.warnings.extend(validate.check_plate_plane(local))

    reach = bb.DiagonalLength + params.joint_depth + 10.0
    offsets = [0.0]
    if params.joint_type != "none":
        offsets = heights.row_offsets(params.joint_depth, params.min_wall, params.sample_step)

    seams = sm.make_seams(_local_edges(seam_shapes, to_local))
    edges = []
    for seam in seams:
        seam.rows = heights.profiles(local, seam.path, offsets, zmin, zmax)
        seam.material = seam.rows[0.0].material()
        result.warnings.extend(sm.check_ends(local, seam, reach, zmin, zmax))
        mode, flip, raw = params.for_seam(seam.index)
        if mode == "auto":
            positions, warns = pl.auto_positions(seam, params, flip)
        elif mode == "even":
            positions, warns = pl.even_positions(seam, params)
        else:
            positions, warns = pl.manual_positions(seam, params, raw, inv.multVec)
        result.warnings.extend(warns)
        sides = pl.sides_for(len(positions), flip)
        infos = sm.joint_infos(seam, positions, sides, placement.multVec)
        for info in infos:
            c = info.center
            where = f"({c.x:.1f}, {c.y:.1f}, {c.z:.1f})"
            result.warnings.extend(validate.check_joint(seam, info.u, info.side, params, where))
        result.joints.extend(infos)
        edges.extend(sm.jointed_edges(seam, positions, sides, params, reach))

    outer = partition.outer_face(bb, params.joint_depth + 10.0)
    size = params.part_size()
    for region in partition.regions(outer, edges):
        piece = partition.piece_for_region(local, region, params.clearance, zmin, zmax)
        if piece is None or piece.Volume < _VANISH:
            continue
        index = len(result.pieces)
        result.warnings.extend(validate.check_size(piece, index, size))
        piece.transformShape(to_global_m, True)
        result.warnings.extend(validate.check_piece(piece, index, params))
        result.pieces.append(piece)
    return result
