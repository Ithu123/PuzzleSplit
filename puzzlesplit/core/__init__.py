# SPDX-License-Identifier: MIT
"""Pure geometry layer (ADR-0006).

Allowed imports: FreeCAD (App), Part, stdlib, other ``puzzlesplit.core`` modules.
Forbidden: FreeCADGui, PySide*, ``puzzlesplit.feature``, ``puzzlesplit.gui``.
Enforced by tests/test_layering.py.
"""

from .anchors import match_anchors, seam_anchors
from .overview import SeamOutline, seam_outlines
from .params import ParamError, SeamOptions, SplitParams
from .result import JointInfo, SplitResult, SplitWarning
from .split import split_shape

__all__ = ["ParamError", "SeamOptions", "SplitParams", "SplitResult", "SplitWarning",
           "JointInfo", "split_shape", "match_anchors", "seam_anchors", "SeamOutline",
           "seam_outlines"]
