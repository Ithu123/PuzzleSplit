# SPDX-License-Identifier: MIT
"""``split_shape``: the pure-geometry entry point (FR-71)."""

from . import partition, seams as sm, validate
from .params import SplitParams
from .result import SplitResult

_VANISH = 1e-9  # mm³; regions that produce less material are dropped silently (FR-10)


def split_shape(shape, seam_shapes, placement, params=None):
    """Split ``shape`` along ``seam_shapes``. No document side effects.

    shape        Part.Shape with >= 1 solid, global coordinates
    seam_shapes  list of Part.Shape (edges/wires) in the sketch plane, global coordinates
    placement    FreeCAD.Placement of the seam sketch; its local z axis is the split direction
    params       SplitParams (defaults if None)
    """
    validate.check_base(shape)
    params = (params or SplitParams()).validated()
    to_local = placement.inverse().toMatrix()
    to_global_m = placement.toMatrix()

    local = shape.copy()
    local.transformShape(to_local)
    bb = local.BoundBox
    zmin, zmax = bb.ZMin, bb.ZMax
    result = SplitResult()
    result.warnings.extend(validate.check_plate_plane(local))

    reach = bb.DiagonalLength + params.joint_depth + 10.0
    wires = []
    for i, seam_shape in enumerate(seam_shapes):
        seam_local = seam_shape.copy()
        seam_local.transformShape(to_local)
        seam = sm.straight_seam(i, seam_local)
        intervals = sm.material_intervals(local, seam, reach, zmin, zmax)
        result.warnings.extend(sm.check_crossing(seam, intervals))
        positions, warns = sm.even_positions(seam, intervals, params)
        result.warnings.extend(warns)
        sides = sm.sides_for(len(positions), params.flip)
        wires.append(sm.jointed_wire(seam, positions, sides, params, reach))
        result.joints.extend(sm.joint_infos(seam, positions, sides, placement.multVec))

    outer = partition.outer_face(bb, params.joint_depth + 10.0)
    for region in partition.regions(outer, wires):
        piece = partition.piece_for_region(local, region, params.clearance, zmin, zmax)
        if piece is None or piece.Volume < _VANISH:
            continue
        piece.transformShape(to_global_m)
        result.warnings.extend(validate.check_piece(piece, len(result.pieces), params))
        result.pieces.append(piece)
    return result
