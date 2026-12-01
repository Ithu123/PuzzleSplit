# SPDX-License-Identifier: MIT
"""Split parameters (SPEC §7). Plain data, validated before use."""

import math
import re
from dataclasses import dataclass, field

from . import joints

JOINT_TYPES = ("jigsaw", "dovetail", "none")
PLACEMENTS = ("auto", "even", "manual")
FLIP_MODES = ("alternate", "left", "right")


class ParamError(ValueError):
    """A parameter value that cannot be used. ``field`` names the ``SplitParams`` field at
    fault (``None`` if no single field is), so a GUI can point at it."""

    def __init__(self, message, field=None):
        super().__init__(message)
        self.field = field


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

    clearance: float = 0.02        # gap between mating faces (FR-11); ADR-0025
    joint_type: str = "jigsaw"     # FR-20
    joint_width: float = 6.0       # widest extent along the seam (jigsaw: head diameter)
    joint_reach: float = 8.0       # reach across the seam (ADR-0022)
    neck_width: float = 3.0        # jigsaw: width of the neck (ADR-0022, ADR-0025)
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
        """Return self if all values are usable, else raise ``ParamError`` (a ValueError) with
        a clear message and the field at fault."""
        def need(cond, msg, field=None):
            if not cond:
                raise ParamError(msg, field)

        need(self.joint_type in JOINT_TYPES, f"joint_type must be one of {JOINT_TYPES}",
             "joint_type")
        need(self.placement in PLACEMENTS, f"placement must be one of {PLACEMENTS}", "placement")
        need(self.flip in FLIP_MODES, f"flip must be one of {FLIP_MODES}", "flip")
        need(self.clearance >= 0, "clearance must be >= 0", "clearance")
        need(self.joint_width > 0, "joint_width must be > 0", "joint_width")
        need(self.joint_reach > 0, "joint_reach must be > 0", "joint_reach")
        need(self.clearance < self.joint_width / 4,
             f"clearance {self.clearance:g} mm is too large for the joint width "
             f"{self.joint_width:g} mm: it must stay below a quarter of it "
             f"({self.joint_width / 4:g} mm)", "clearance")
        need(self.joint_count >= 0, "joint_count must be >= 0", "joint_count")
        need(self.joint_pitch > 0, "joint_pitch must be > 0", "joint_pitch")
        need(self.joint_margin >= 0, "joint_margin must be >= 0", "joint_margin")
        need(self.min_joint_height >= 0, "min_joint_height must be >= 0", "min_joint_height")
        need(self.min_wall >= 0, "min_wall must be >= 0", "min_wall")
        need(self.min_piece_volume >= 0, "min_piece_volume must be >= 0", "min_piece_volume")
        need(self.sample_step > 0, "sample_step must be > 0", "sample_step")
        try:
            self.part_size()
        except ValueError as exc:
            raise ParamError(str(exc), "max_part_size") from None
        for key, opt in self.seam_options.items():
            need(isinstance(key, int) and key >= 0, "seam_options keys must be seam indices",
                 "seam_options")
            need(isinstance(opt, SeamOptions), "seam_options values must be SeamOptions",
                 "seam_options")
            need(opt.placement in (None,) + PLACEMENTS,
                 f"seam {key}: placement must be one of {PLACEMENTS}", "seam_options")
            need(opt.flip in (None,) + FLIP_MODES,
                 f"seam {key}: flip must be one of {FLIP_MODES}", "seam_options")
        if self.joint_type == "jigsaw":
            need(0 < self.neck_width < self.joint_width,
                 f"jigsaw: neck_width ({self.neck_width:g} mm) must be > 0 and less than the "
                 f"joint_width ({self.joint_width:g} mm), otherwise it cannot lock",
                 "neck_width")
            need(self.neck_width > 2 * self.clearance,
                 f"jigsaw: neck_width ({self.neck_width:g} mm) must be more than twice the "
                 f"clearance ({2 * self.clearance:g} mm): the clearance takes "
                 f"{self.clearance:g} mm off the knob's neck, and what is left must stay "
                 "wider than the gap", "neck_width")
            need(self.joint_reach > self.joint_width / 2,
                 f"jigsaw: joint_reach ({self.joint_reach:g} mm) must exceed half "
                 f"the joint_width (> {self.joint_width / 2:g} mm), otherwise it cannot lock",
                 "joint_reach")
        if self.joint_type == "dovetail":
            need(0 < self.dovetail_angle < 45, "dovetail_angle must be between 0 and 45 degrees",
                 "dovetail_angle")
            base = self.joint_width / 2 - self.joint_reach * math.tan(math.radians(self.dovetail_angle))
            need(base > 0, "dovetail: too deep for its width and angle (the base would vanish)",
                 "joint_reach")
        self._check_lock()
        return self

    def _check_lock(self):
        """ADR-0023: the joint must still lock once the clearance is applied."""
        u = joints.undercut(self)
        if u is None or u > 0:
            return
        c = self.clearance
        if self.joint_type == "dovetail":
            raise ParamError(
                f"dovetail: with reach {self.joint_reach:g} mm, angle {self.dovetail_angle:g}° "
                f"and clearance {c:g} mm the tail cannot lock (undercut {u:.2f} mm per side); "
                "use more reach, a larger angle or less clearance", "joint_reach")
        if joints.has_neck(self.joint_width, self.joint_reach, self.neck_width):
            raise ParamError(
                f"jigsaw: with head Ø {self.joint_width:g} mm, neck {self.neck_width:g} mm and "
                f"clearance {c:g} mm the knob cannot lock (undercut {u:.2f} mm per side); the "
                f"neck must be narrower than {self.joint_width - 2 * c:g} mm, or use less "
                "clearance", "neck_width")
        raise ParamError(
            f"jigsaw: with reach {self.joint_reach:g} mm and clearance {c:g} mm the knob "
            f"cannot lock (undercut {u:.2f} mm per side); the head sits on the seam line, so "
            "the neck width does not help: use more reach or less clearance", "joint_reach")
