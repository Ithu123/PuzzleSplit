# SPDX-License-Identifier: MIT
"""The parametric clearance coupon (FR-60, ADR-0020).

One ``Coupon`` object holds all pairs as one compound, laid out to print. It recomputes when a
property changes. The class and module names are stored in saved documents: do not rename them.
"""

from dataclasses import replace

import FreeCAD as App
import Part

from puzzlesplit.core.coupon import DEFAULT_CLEARANCES, CouponParams, make_coupon as _coupon
from puzzlesplit.core.params import SplitParams

from . import hooks
from . import properties as props
from .split import split_of

JOINT_FIELDS = ("joint_type", "joint_width", "joint_depth", "neck_width", "dovetail_angle")
JOINT_TYPES = ("Jigsaw", "Dovetail")


def is_coupon(obj):
    return isinstance(getattr(obj, "Proxy", None), Coupon)


class Coupon:
    """Proxy of the coupon object. Keeps no state outside properties."""

    Type = "PuzzleSplit::Coupon"

    def __init__(self, obj):
        obj.Proxy = self
        self._setup(obj)

    @staticmethod
    def _setup(obj):
        defaults = SplitParams()
        for name, prop, ptype, _group, tip in props.PARAMS:
            if name in JOINT_FIELDS and prop not in obj.PropertiesList:
                obj.addProperty(ptype, prop, "Joint", tip)
                if name == "joint_type":
                    obj.JointType = list(JOINT_TYPES)
                props._set(obj, name, prop, getattr(defaults, name))
        if "Clearances" not in obj.PropertiesList:
            obj.addProperty("App::PropertyFloatList", "Clearances", "Coupon",
                            "One pair per clearance (gap between mating faces, mm)")
            obj.Clearances = list(DEFAULT_CLEARANCES)
        if "Thickness" not in obj.PropertiesList:
            obj.addProperty("App::PropertyLength", "Thickness", "Coupon",
                            "Plate height; use the material height your joints will sit in")
            obj.Thickness = CouponParams().thickness
        if "Engrave" not in obj.PropertiesList:
            obj.addProperty("App::PropertyBool", "Engrave", "Coupon",
                            "Engrave the clearance value on top of both halves of each pair")
            obj.Engrave = True

    def onDocumentRestored(self, obj):
        self._setup(obj)
        props.upgrade(obj)

    def execute(self, obj):
        obj.Shape = Part.makeCompound(
            [s for pair in _coupon(coupon_params(obj)) for s in (pair.male, pair.female)])

    def dumps(self):
        return None

    def loads(self, state):
        return None


def coupon_params(obj):
    joint = {}
    for name, prop, *_ in props.PARAMS:
        if name in JOINT_FIELDS:
            value = getattr(obj, prop)
            value = getattr(value, "Value", value)
            joint[name] = value.lower() if name == "joint_type" else value
    return CouponParams(joint=replace(SplitParams(), **joint),
                        clearances=tuple(obj.Clearances),
                        thickness=obj.Thickness.Value, engrave=bool(obj.Engrave))


def make_coupon(doc=None, name="Coupon", like=None, clearances=None, thickness=None,
                engrave=True, **joint):
    """Create a parametric clearance coupon (FR-60).

    like        a split, one of its pieces, or a coupon to copy the joint type and size from
    clearances  list of clearances in mm, one pair each (default 0.00 to 0.30 in 0.05 steps)
    thickness   plate height in mm (default 3)
    engrave     engrave the clearance value on both halves of each pair
    joint       joint fields of ``SplitParams``: ``joint_type`` (or ``joint``),
                ``joint_width``, ``joint_depth``, ``neck_width``, ``dovetail_angle``

    Call ``doc.recompute()`` afterwards to compute the pairs.
    """
    if "joint" in joint:
        if "joint_type" in joint:
            raise TypeError("give either joint or joint_type, not both")
        joint["joint_type"] = joint.pop("joint")
    props.check_renamed(joint)
    unknown = sorted(set(joint) - set(JOINT_FIELDS))
    if unknown:
        raise TypeError(f"unknown coupon parameter(s): {', '.join(unknown)}")
    if like is not None and not is_coupon(like):
        like = split_of(like)
        if like is None:
            raise ValueError("like must be a split, a piece of a split, or a coupon")
    doc = doc or App.ActiveDocument or App.newDocument()
    obj = doc.addObject("Part::FeaturePython", name)
    Coupon(obj)
    hooks.created(obj)
    if like is not None:
        for name_, prop, *_ in props.PARAMS:
            if name_ in JOINT_FIELDS and prop in like.PropertiesList:
                value = getattr(like, prop)
                if name_ == "joint_type" and value not in JOINT_TYPES:
                    continue   # "None": keep the default joint
                setattr(obj, prop, value)
    try:
        if "joint_type" in joint:
            joint["joint_type"] = str(joint["joint_type"]).lower()
            if joint["joint_type"] not in ("jigsaw", "dovetail"):
                raise ValueError("a coupon needs a joint type: jigsaw or dovetail")
        props.set_params(obj, **joint)
        if clearances is not None:
            obj.Clearances = [float(c) for c in clearances]
        if thickness is not None:
            obj.Thickness = thickness
        obj.Engrave = bool(engrave)
        coupon_params(obj).validated()   # clear errors right away
    except Exception:
        doc.removeObject(obj.Name)
        raise
    return obj
