# SPDX-License-Identifier: MIT
"""Parametric document objects (ADR-0006).

Allowed imports: FreeCAD (App), Part, stdlib, ``puzzlesplit.core``.
Forbidden: FreeCADGui, PySide*, ``puzzlesplit.gui``.
Enforced by tests/test_layering.py.
"""

from .split import Piece, Split, is_piece, is_split, make_split

__all__ = ["Split", "Piece", "make_split", "is_split", "is_piece"]
