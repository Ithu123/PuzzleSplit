# SPDX-License-Identifier: MIT
"""Split parameters as FreeCAD properties, and the text form of per-seam settings.

SPEC §7 lists the parameters; ``SplitParams`` (core) holds them. This module maps one onto the
other, so the split object keeps no state outside its properties (ADR-0006).
"""

import re
from dataclasses import dataclass

from FreeCAD import Vector

from puzzlesplit.core.params import FLIP_MODES, PLACEMENTS, SeamOptions, SplitParams

_LEN = "App::PropertyLength"

# (SplitParams field, property, property type, group, tooltip). ``Placement`` is taken by
# Part::Feature, so the placement mode is ``JointPlacement``.
PARAMS = (
    ("clearance", "Clearance", _LEN, "Split",
     "Gap between mating faces of neighbouring pieces. Printers differ: find yours with a "
     "clearance coupon"),
    ("max_part_size", "MaxPartSize", "App::PropertyString", "Split",
     "Optional print bed size, e.g. 250x210. Pieces that do not fit in any rotation are "
     "reported. Empty = no check"),
    ("joint_type", "JointType", "App::PropertyEnumeration", "Joint",
     "Shape of the joints"),
    ("joint_width", "JointWidth", _LEN, "Joint",
     "Widest extent of a joint along the seam (jigsaw: head diameter)"),
    ("joint_reach", "JointReach", _LEN, "Joint",
     "Reach: how far a joint reaches across the seam. A rib that holds joints must be "
     "2 x (JointReach + MinWall) wide"),
    ("neck_width", "JointNeckWidth", _LEN, "Joint",
     "Jigsaw: width of the neck, less than JointWidth. The neck length follows from width, "
     "reach and neck width"),
    ("dovetail_angle", "DovetailAngle", "App::PropertyAngle", "Joint",
     "Dovetail: angle of the flanks against the seam normal"),
    ("placement", "JointPlacement", "App::PropertyEnumeration", "Joint placement",
     "Auto: only where the material is high enough. Even: evenly spread. "
     "Manual: at the positions given in SeamOptions"),
    ("joint_count", "JointCount", "App::PropertyInteger", "Joint placement",
     "Even: joints per seam. 0 = one per JointPitch"),
    ("joint_pitch", "JointPitch", _LEN, "Joint placement",
     "Auto and Even: target distance between joints"),
    ("joint_margin", "JointMargin", _LEN, "Joint placement",
     "Minimum distance of a joint from seam ends, junctions, corners and other joints"),
    ("flip", "FlipSide", "App::PropertyEnumeration", "Joint placement",
     "Which side of the seam gets the knob, walking along the seam"),
    ("min_joint_height", "MinJointHeight", _LEN, "Checks",
     "Auto: minimum material height for a joint. Below it, joints are reported"),
    ("min_wall", "MinWall", _LEN, "Checks",
     "Minimum wall around a socket"),
    ("min_piece_volume", "MinPieceVolume", "App::PropertyVolume", "Checks",
     "Smaller pieces are reported as slivers"),
    ("sample_step", "SampleStep", _LEN, "Checks",
     "Maximum distance between the rows that measure the material height"),
)

ENUMS = {
    "joint_type": ("Jigsaw", "Dovetail", "None"),
    "placement": ("Auto", "Even", "Manual"),
    "flip": ("Alternate", "Left", "Right"),
}

PROPERTY_OF = {name: prop for name, prop, *_ in PARAMS}   # SplitParams field -> property

RENAMED = {"neck_ratio": "neck_width (the neck width in mm, ADR-0022)",
           "joint_depth": "joint_reach (same meaning, new name, ADR-0024)"}


def check_renamed(names):
    """Raise TypeError for parameters of older versions, naming their replacement."""
    for name in names:
        if name in RENAMED:
            raise TypeError(f"{name} was replaced by {RENAMED[name]}")


def upgrade(obj):
    """Convert properties of documents saved by older versions; call after
    ``add_properties`` when a document is restored. Keeps the joint shape exactly."""
    if "JointNeckRatio" in obj.PropertiesList:   # ADR-0022: ratio -> neck width in mm
        obj.JointNeckWidth = obj.JointNeckRatio * obj.JointWidth.Value
        obj.removeProperty("JointNeckRatio")
    if "JointDepth" in obj.PropertiesList:       # ADR-0024: renamed to JointReach
        obj.JointReach = obj.JointDepth.Value
        obj.removeProperty("JointDepth")


def add_properties(obj):
    """Add every parameter property that ``obj`` does not have yet, with its default."""
    defaults = SplitParams()
    for name, prop, ptype, group, tip in PARAMS:
        if prop in obj.PropertiesList:
            continue
        obj.addProperty(ptype, prop, group, tip)
        if name in ENUMS:
            setattr(obj, prop, list(ENUMS[name]))
        set_param(obj, name, getattr(defaults, name))


def set_param(obj, name, value):
    """Set one parameter by its ``SplitParams`` field name, converted to the property's form
    (enumeration spelling, ``MaxPartSize`` text)."""
    prop = PROPERTY_OF[name]
    if name in ENUMS:
        value = {v.lower(): v for v in ENUMS[name]}[str(value).lower()]
    elif name == "max_part_size":
        if value is None:
            value = ""
        elif not isinstance(value, str):
            value = "x".join(f"{v:g}" for v in value)
    setattr(obj, prop, value)


def set_params(obj, **values):
    """Set parameters by their ``SplitParams`` field name (e.g. ``clearance=0.2``)."""
    for name, value in values.items():
        set_param(obj, name, value)


def params_from(obj):
    """``SplitParams`` from the properties of ``obj``, without per-seam settings."""
    return params_from_values({prop: getattr(obj, prop) for _name, prop, *_ in PARAMS})


def params_from_values(values_by_property):
    """``SplitParams`` from ``{property name: value}`` (e.g. the fields of a task panel), not
    validated. Values may be quantities or plain numbers."""
    values = {}
    for name, prop, *_ in PARAMS:
        value = values_by_property[prop]
        value = getattr(value, "Value", value)    # Quantity -> float in mm, mm³ or degrees
        if name in ENUMS:
            value = value.lower()
        elif name == "max_part_size":
            value = value.strip() or None
        values[name] = value
    return SplitParams(**values)


# --- per-seam settings (ADR-0018) ---------------------------------------------------------

_LINE = re.compile(r"^\s*(\d+)\s*:(.*)$")
_TOKEN = re.compile(r"\([^)]*\)|[^\s,;()]+")


@dataclass(frozen=True)
class SeamLine:
    """One line of the ``SeamOptions`` property: settings for seam number ``seam``."""

    seam: int
    options: SeamOptions


def parse_seam_options(lines):
    """Parse the ``SeamOptions`` lines. Empty lines and lines starting with ``#`` are ignored.

    A line is ``<seam number>: <words>``, the words in any order: a placement mode
    (auto, even, manual), a joint side (alternate, left, right), and manual joint positions,
    each a distance in mm along the seam or a point ``(x, y, z)`` in global coordinates.
    Example: ``1: manual right 50 120``. Raises ValueError with the line on bad input.
    """
    out, seen = [], set()
    for text in lines:
        if not text.strip() or text.lstrip().startswith("#"):
            continue
        m = _LINE.match(text)
        if not m:
            raise ValueError(f"SeamOptions: '{text}' must start with a seam number and ':'")
        seam = int(m.group(1))
        if seam in seen:
            raise ValueError(f"SeamOptions: seam {seam} appears twice")
        seen.add(seam)
        placement = flip = None
        positions = []
        for tok in _TOKEN.findall(m.group(2)):
            word = tok.lower()
            if word in PLACEMENTS:
                if placement:
                    raise ValueError(f"SeamOptions: '{text}' names two placement modes")
                placement = word
            elif word in FLIP_MODES:
                if flip:
                    raise ValueError(f"SeamOptions: '{text}' names two joint sides")
                flip = word
            else:
                positions.append(_position(tok, text))
        out.append(SeamLine(seam, SeamOptions(placement, flip, tuple(positions))))
    return out


def _position(tok, text):
    try:
        if tok.startswith("("):
            xyz = [float(v) for v in re.split(r"[\s,;]+", tok.strip("() ")) if v]
            if len(xyz) != 3:
                raise ValueError
            return Vector(*xyz)
        return float(tok)
    except ValueError:
        raise ValueError(f"SeamOptions: '{tok}' in '{text}' is not a placement mode "
                         f"{PLACEMENTS}, a side {FLIP_MODES}, a distance in mm or a point "
                         "(x, y, z)") from None


def format_seam_line(line):
    words = [w for w in (line.options.placement, line.options.flip) if w]
    for p in line.options.positions:
        words.append(f"({p.x:g}, {p.y:g}, {p.z:g})" if isinstance(p, Vector) else f"{p:g}")
    return f"{line.seam}: {' '.join(words)}".rstrip()


def encode_anchors(points):
    return "; ".join(f"{p.x:.9g} {p.y:.9g} {p.z:.9g}" for p in points)


def decode_anchors(text):
    return tuple(Vector(*(float(v) for v in part.split())) for part in text.split(";"))


# --- SeamOptions as a table (task panel, FR-22, FR-23) ------------------------------------

def positions_text(options):
    """The manual positions of ``options`` as text, e.g. ``50 120 (10, 20, 0)``."""
    line = format_seam_line(SeamLine(0, SeamOptions(None, None, tuple(options.positions))))
    return line.partition(":")[2].strip()


def seam_line(seam, placement=None, flip=None, positions=""):
    """One ``SeamOptions`` line from table cells, or ``None`` if every cell is the default.

    ``placement`` / ``flip``: a mode name or ``None`` (= the split's value); ``positions``:
    text with distances in mm along the seam and points ``(x, y, z)``. Raises ValueError with
    a clear message on bad positions.
    """
    text = positions.strip()
    if text:
        parsed = parse_seam_options([f"{seam}: {text}"])[0].options
        if parsed.placement or parsed.flip:
            raise ValueError(f"seam {seam}: positions must be numbers or points (x, y, z), "
                             f"not '{text}'")
        positions_ = parsed.positions
    else:
        positions_ = ()
    options = SeamOptions(placement or None, flip or None, positions_)
    if options == SeamOptions():
        return None
    return format_seam_line(SeamLine(seam, options))


def split_seam_options(lines):
    """``({seam: SeamOptions}, other lines)``: the active lines by seam, and the comment
    lines (e.g. switched-off lines) that a table cannot show but must keep."""
    return ({line.seam: line.options for line in parse_seam_options(lines)},
            [t for t in lines if t.strip() and t.lstrip().startswith("#")])
