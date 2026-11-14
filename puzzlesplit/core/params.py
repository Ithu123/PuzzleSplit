# SPDX-License-Identifier: MIT
"""Split parameters (SPEC §7). Plain data, validated before use."""

import math
from dataclasses import dataclass

JOINT_TYPES = ("jigsaw", "dovetail", "none")
PLACEMENTS = ("even",)  # "auto" and "manual" follow in M2
FLIP_MODES = ("alternate", "left", "right")


@dataclass(frozen=True)
class SplitParams:
    """All parameters of one split. Lengths in mm, angles in degrees."""

    clearance: float = 0.15        # gap between mating faces (FR-11)
    joint_type: str = "jigsaw"     # FR-20
    joint_width: float = 8.0       # widest extent along the seam (jigsaw: head diameter)
    joint_depth: float = 8.0       # protrusion perpendicular to the seam
    neck_ratio: float = 0.5        # jigsaw: neck width / joint_width
    dovetail_angle: float = 15.0   # dovetail: flank angle against the seam normal
    placement: str = "even"        # FR-22
    joint_count: int = 0           # even: fixed count per seam; 0 = derive from joint_pitch
    joint_pitch: float = 40.0      # even: target distance between joints
    joint_margin: float = 5.0      # FR-25: from material ends and between joints
    flip: str = "alternate"        # FR-23: which side gets the knob
    min_piece_volume: float = 1.0  # FR-40: smaller pieces are reported as slivers (mm³)

    def validated(self):
        """Return self if all values are usable, else raise ValueError with a clear message."""
        def need(cond, msg):
            if not cond:
                raise ValueError(msg)

        need(self.joint_type in JOINT_TYPES, f"joint_type must be one of {JOINT_TYPES}")
        need(self.placement in PLACEMENTS, f"placement must be one of {PLACEMENTS}")
        need(self.flip in FLIP_MODES, f"flip must be one of {FLIP_MODES}")
        need(self.clearance >= 0, "clearance must be >= 0")
        need(self.joint_width > 0 and self.joint_depth > 0, "joint size must be > 0")
        need(self.clearance < self.joint_width / 4, "clearance is too large for the joint size")
        need(self.joint_count >= 0, "joint_count must be >= 0")
        need(self.joint_pitch > 0, "joint_pitch must be > 0")
        need(self.joint_margin >= 0, "joint_margin must be >= 0")
        need(self.min_piece_volume >= 0, "min_piece_volume must be >= 0")
        if self.joint_type == "jigsaw":
            need(0 < self.neck_ratio < 1, "neck_ratio must be between 0 and 1")
            need(self.joint_depth > self.joint_width / 2,
                 "jigsaw: joint_depth must exceed half the joint_width, otherwise it cannot lock")
        if self.joint_type == "dovetail":
            need(0 < self.dovetail_angle < 45, "dovetail_angle must be between 0 and 45 degrees")
            base = self.joint_width / 2 - self.joint_depth * math.tan(math.radians(self.dovetail_angle))
            need(base > 0, "dovetail: too deep for its width and angle (the base would vanish)")
        return self
