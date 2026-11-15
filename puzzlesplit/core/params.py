# SPDX-License-Identifier: MIT
"""Split parameters (SPEC §7). Plain data, validated before use."""

import math
import re
from dataclasses import dataclass, field

JOINT_TYPES = ("jigsaw", "dovetail", "none")
PLACEMENTS = ("auto", "even", "manual")
FLIP_MODES = ("alternate", "left", "right")


@dataclass(frozen=True)
class SeamOptions:
    """Per-seam overrides (FR-22, FR-23). ``None`` means: use the value from ``SplitParams``.

    ``positions`` (manual placement): joint centres, each either a distance in mm along the
    seam from its start, or a ``FreeCAD.Vector`` in global coordinates (projected onto the
    seam).
    """

    placement: str = None
    flip: str = None
    positions: tuple = ()


@dataclass(frozen=True)
class SplitParams:
    """All parameters of one split. Lengths in mm, angles in degrees."""

    clearance: float = 0.15        # gap between mating faces (FR-11)
    joint_type: str = "jigsaw"     # FR-20
    joint_width: float = 8.0       # widest extent along the seam (jigsaw: head diameter)
    joint_depth: float = 8.0       # protrusion perpendicular to the seam
    neck_ratio: float = 0.5        # jigsaw: neck width / joint_width
    dovetail_angle: float = 15.0   # dovetail: flank angle against the seam normal
    placement: str = "auto"        # FR-22
    joint_count: int = 0           # even: fixed count per seam; 0 = derive from joint_pitch
    joint_pitch: float = 40.0      # even and auto: target distance between joints
    joint_margin: float = 5.0      # FR-25: from seam ends, junctions, corners, other joints
    flip: str = "alternate"        # FR-23: which side gets the knob
    min_joint_height: float = 2.0  # FR-24, FR-41
    min_wall: float = 1.2          # FR-41: material around a socket
    min_piece_volume: float = 1.0  # FR-40: smaller pieces are reported as slivers (mm³)
    max_part_size: object = None   # FR-42: (w, h), "250x210" or None/"" = off
    sample_step: float = 1.0       # ADR-0014: max distance between height rows across the seam
    seam_options: dict = field(default_factory=dict)  # {seam index: SeamOptions}

    def part_size(self):
        """``max_part_size`` as ``(w, h)`` floats, or ``None``."""
        size = self.max_part_size
        if size is None or size == "":
            return None
        if isinstance(size, str):
            m = re.fullmatch(r"\s*([0-9.]+)\s*[xX×*]\s*([0-9.]+)\s*", size)
            if not m:
                raise ValueError("max_part_size must look like '250x210'")
            size = (m.group(1), m.group(2))
        w, h = (float(s) for s in size)
        if w <= 0 or h <= 0:
            raise ValueError("max_part_size must be > 0")
        return (w, h)

    def for_seam(self, index):
        """``(placement, flip, positions)`` for one seam."""
        opt = self.seam_options.get(index) or SeamOptions()
        return (opt.placement or self.placement, opt.flip or self.flip, tuple(opt.positions))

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
        need(self.min_joint_height >= 0, "min_joint_height must be >= 0")
        need(self.min_wall >= 0, "min_wall must be >= 0")
        need(self.min_piece_volume >= 0, "min_piece_volume must be >= 0")
        need(self.sample_step > 0, "sample_step must be > 0")
        self.part_size()
        for key, opt in self.seam_options.items():
            need(isinstance(key, int) and key >= 0, "seam_options keys must be seam indices")
            need(isinstance(opt, SeamOptions), "seam_options values must be SeamOptions")
            need(opt.placement in (None,) + PLACEMENTS,
                 f"seam {key}: placement must be one of {PLACEMENTS}")
            need(opt.flip in (None,) + FLIP_MODES, f"seam {key}: flip must be one of {FLIP_MODES}")
        if self.joint_type == "jigsaw":
            need(0 < self.neck_ratio < 1, "neck_ratio must be between 0 and 1")
            need(self.joint_depth > self.joint_width / 2,
                 "jigsaw: joint_depth must exceed half the joint_width, otherwise it cannot lock")
        if self.joint_type == "dovetail":
            need(0 < self.dovetail_angle < 45, "dovetail_angle must be between 0 and 45 degrees")
            base = self.joint_width / 2 - self.joint_depth * math.tan(math.radians(self.dovetail_angle))
            need(base > 0, "dovetail: too deep for its width and angle (the base would vanish)")
        return self
