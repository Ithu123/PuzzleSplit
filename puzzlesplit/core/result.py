# SPDX-License-Identifier: MIT
"""Result types of a split."""

from dataclasses import dataclass, field


@dataclass
class SplitWarning:
    """A problem the user should look at (FR-40..43). ``code`` is stable and listed in SPEC §5.4
    (keep that table in sync, ``tests/test_warning_codes.py`` checks it); ``message`` is for
    humans."""

    code: str
    message: str
    piece: int = None   # index into SplitResult.pieces
    seam: int = None    # index of the seam

    def __str__(self):
        return f"[{self.code}] {self.message}"


@dataclass
class JointInfo:
    """One placed joint. ``u`` is measured along the drawn seam from its start point."""

    seam: int
    u: float
    side: int           # +1: knob points to the left of the seam direction, -1: to the right
    center: object      # FreeCAD.Vector, global coordinates, on the seam line


@dataclass
class SplitResult:
    pieces: list = field(default_factory=list)    # Part.Shape, global coordinates (FR-13)
    warnings: list = field(default_factory=list)  # SplitWarning
    joints: list = field(default_factory=list)    # JointInfo
