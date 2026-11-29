# SPDX-License-Identifier: MIT
"""Parametric document objects (ADR-0006).

Allowed imports: FreeCAD (App), Part, stdlib, ``puzzlesplit.core``.
Forbidden: FreeCADGui, PySide*, ``puzzlesplit.gui``.
Enforced by tests/test_layering.py.
"""

from .coupon import Coupon, is_coupon, make_coupon
from .split import (Piece, Split, inputs_from_selection, is_piece, is_split, make_split,
                    seam_outlines_of, split_of)

__all__ = ["Split", "Piece", "Coupon", "make_split", "make_coupon", "is_split", "is_piece",
           "is_coupon", "seam_outlines_of", "inputs_from_selection", "split_of"]
