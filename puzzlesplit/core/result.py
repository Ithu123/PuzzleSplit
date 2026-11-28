# SPDX-License-Identifier: MIT
"""Result types of a split."""

import re
from dataclasses import dataclass, field

_TEXT = re.compile(r"^\[([a-z0-9-]+)\]\s*(.*)$", re.S)
_REF = re.compile(r"^(seam|piece) (\d+)\b")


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

    @classmethod
    def parse(cls, text):
        """A warning back from its text ``[code] message`` (as stored in ``Warnings``).

        The seam or piece is read from the start of the message (``seam 2: …``,
        ``piece 3 …``); messages about a seam or piece start that way. Unknown text gives the
        code ``""``.
        """
        m = _TEXT.match(text.strip())
        if not m:
            return cls("", text.strip())
        warning = cls(m.group(1), m.group(2))
        ref = _REF.match(warning.message)
        if ref and ref.group(1) == "seam":
            warning.seam = int(ref.group(2))
        elif ref:
            warning.piece = int(ref.group(2)) - 1
        return warning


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
