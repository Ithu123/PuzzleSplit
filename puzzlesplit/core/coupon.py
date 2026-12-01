# SPDX-License-Identifier: MIT
"""Clearance test coupons (FR-60, ADR-0020).

A coupon is a set of pairs. Each pair is a small plate split by one straight seam with exactly
one joint, made by ``split_shape`` itself, so the coupon tests the very joints a split makes.
Every pair has another clearance, optionally engraved on both halves. The halves are laid out
apart, ready to print.
"""

import math
from dataclasses import dataclass, field, replace

import Part
from FreeCAD import Placement, Vector

from . import digits
from .params import ParamError, SplitParams
from .split import split_shape

MIN_STEP = 0.01        # mm; the engraving shows two decimals (ADR-0026)
MAX_PAIRS = 20         # about 9 s to recompute with engraving


def clearance_series(start, stop, step):
    """Clearances from ``start`` to ``stop`` (inclusive) in steps of ``step``, in mm, each
    rounded to 0.01 mm (ADR-0026). Raises ``ParamError`` whose field is ``"start"``,
    ``"stop"`` or ``"step"``."""
    start, stop, step = round(start, 2), round(stop, 2), round(step, 2)
    if start < 0:
        raise ParamError("the first clearance must be >= 0", "start")
    if stop < start:
        raise ParamError(f"the last clearance ({stop:.2f} mm) must not be smaller than the "
                         f"first ({start:.2f} mm)", "stop")
    if step < MIN_STEP:
        raise ParamError(f"the step must be at least {MIN_STEP:.2f} mm: the engraving shows "
                         "two decimals", "step")
    count = int(math.floor((stop - start) / step + 1e-6)) + 1
    if count > MAX_PAIRS:
        raise ParamError(f"{count} pairs are too many (at most {MAX_PAIRS}): use a larger step "
                         "or a smaller range", "step")
    return tuple(round(start + k * step, 2) for k in range(count))


def series_of(clearances):
    """``(start, stop, step)`` if ``clearances`` is an even series as made by
    ``clearance_series``, else ``None`` (a list made by a script)."""
    values = [round(float(c), 2) for c in clearances]
    if not values:
        return None
    if len(values) == 1:
        return values[0], values[0], 0.02
    step = round(values[1] - values[0], 2)
    try:
        same = clearance_series(values[0], values[-1], step) == tuple(values)
    except ParamError:
        return None
    return (values[0], values[-1], step) if same else None


DEFAULT_CLEARANCES = clearance_series(0.0, 0.10, 0.02)   # the M5 series (ADR-0026)
TEXT_HEIGHT = 4.0      # mm, glyph height of the engraved value
STROKE = 0.8           # mm, two lines of a 0.4 mm nozzle
ENGRAVE_DEPTH = 0.4    # mm
EDGE = 2.0             # mm, free border around text and joint
SPACING = 5.0          # mm between pairs and between the halves of a pair
PER_ROW = 4            # pairs per row


@dataclass(frozen=True)
class CouponParams:
    """Parameters of a coupon. ``joint`` holds the joint type and size (``SplitParams``);
    its clearance, placement and checks are ignored."""

    joint: SplitParams = field(default_factory=SplitParams)
    clearances: tuple = DEFAULT_CLEARANCES
    thickness: float = 3.0    # mm, plate height
    engrave: bool = True      # engrave the clearance value on both halves

    def validated(self):
        """Return self, or raise ``ParamError``; its field is a ``SplitParams`` field or
        ``"clearances"`` / ``"thickness"``."""
        if self.joint.joint_type not in ("jigsaw", "dovetail"):
            raise ParamError("a coupon needs a joint type: jigsaw or dovetail", "joint_type")
        if not self.clearances:
            raise ParamError("a coupon needs at least one clearance", "clearances")
        if any(c < 0 for c in self.clearances):
            raise ParamError("clearances must be >= 0", "clearances")
        if self.thickness <= 0:
            raise ParamError("thickness must be > 0", "thickness")
        if self.engrave and self.thickness <= ENGRAVE_DEPTH + 0.4:
            raise ParamError(f"thickness must be > {ENGRAVE_DEPTH + 0.4:g} mm to engrave",
                             "thickness")
        for c in self.clearances:
            replace(self.joint, clearance=c).validated()
        return self


@dataclass
class CouponPair:
    clearance: float
    male: object      # Part.Shape: the half with the knob
    female: object    # Part.Shape: the half with the socket


def pair_size(params):
    """``(length along the seam, depth of one half)`` in mm."""
    j = params.joint
    text = max(digits.text_width(digits.format_clearance(c), TEXT_HEIGHT)
               for c in params.clearances)
    length = max(j.joint_width + 2 * (j.joint_margin + EDGE), text + 2 * EDGE)
    depth = j.joint_reach + j.min_wall + EDGE + TEXT_HEIGHT + EDGE
    return length, depth


def make_pair(params, clearance):
    """One pair at ``clearance``, assembled: seam along x at y = 0, knob towards +y.

    The male half is below the seam (y < 0), the female half above it.
    """
    length, depth = pair_size(params)
    plate = Part.makeBox(length, 2 * depth, params.thickness, Vector(-length / 2, -depth, 0))
    seam = Part.LineSegment(Vector(-length / 2 - 5, 0, 0), Vector(length / 2 + 5, 0, 0)).toShape()
    split_params = replace(params.joint, clearance=clearance, placement="even", joint_count=1,
                           flip="left", max_part_size=None, seam_options={})
    result = split_shape(plate, [seam], Placement(), split_params)
    if len(result.pieces) != 2 or len(result.joints) != 1:
        raise ValueError(f"coupon pair at {clearance:g} mm: expected 2 halves with one joint, "
                         f"got {len(result.pieces)} halves and {len(result.joints)} joints")
    male, female = sorted(result.pieces, key=lambda s: s.BoundBox.Center.y)
    if params.engrave:
        text = digits.format_clearance(clearance)
        width = digits.text_width(text, TEXT_HEIGHT)
        j = params.joint
        free_from = j.joint_reach + clearance + j.min_wall   # beyond the socket
        y_female = (free_from + depth) / 2 - TEXT_HEIGHT / 2
        y_male = -depth / 2 - TEXT_HEIGHT / 2
        tool = digits.engraving_tool(text, TEXT_HEIGHT, STROKE, ENGRAVE_DEPTH, (-width / 2, 0),
                                     params.thickness)
        male = _engrave(male, tool, y_male)
        female = _engrave(female, tool, y_female)
    return CouponPair(clearance, male, female)


def _engrave(shape, tool, y):
    tool = tool.copy()
    tool.translate(Vector(0, y, 0))
    cut = shape.cut(tool)
    return cut.Solids[0] if len(cut.Solids) == 1 else cut


def make_coupon(params):
    """All pairs of a coupon, laid out to print. Returns a list of ``CouponPair``.

    Pair ``k`` sits in row ``k // PER_ROW``, column ``k % PER_ROW``. Within a pair the female
    half is moved away from the male one by the joint depth plus ``SPACING``, so the knob is
    free. Everything lies on z = 0 with the engraving on top.
    """
    params = params.validated()
    length, depth = pair_size(params)
    pull = params.joint.joint_reach + SPACING
    pitch_x = length + SPACING
    pitch_y = 2 * depth + pull + SPACING
    rows = math.ceil(len(params.clearances) / PER_ROW)
    pairs = []
    for k, c in enumerate(params.clearances):
        pair = make_pair(params, c)
        col, row = k % PER_ROW, rows - 1 - k // PER_ROW   # first row at the top
        offset = Vector(col * pitch_x + length / 2, row * pitch_y + depth, 0)
        pair.male.translate(offset)
        pair.female.translate(offset + Vector(0, pull, 0))
        pairs.append(pair)
    return pairs
