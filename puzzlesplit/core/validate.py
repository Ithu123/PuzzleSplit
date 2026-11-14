# SPDX-License-Identifier: MIT
"""Checks on input and results (FR-01, FR-07, FR-40). Detect and report, never repair (ADR-0008)."""

import Part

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
