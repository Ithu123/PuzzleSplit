# SPDX-License-Identifier: MIT
"""The parametric split (FR-50..52, FR-70) and its pieces (ADR-0017).

``Split`` links the base object and the seam sketches, holds all parameters as properties and
stores all pieces as one compound in its ``Shape``. Every piece is a ``Piece`` object that
copies its solid out of that compound. The split creates missing pieces while it recomputes and
removes surplus ones right after the document recompute.

The class and module names are stored in saved documents: do not rename them.
"""

from dataclasses import replace

import FreeCAD as App
import Part

from puzzlesplit.core import (SplitParams, SplitWarning, match_anchors, seam_anchors,
                              seam_outlines, split_shape)

from . import hooks
from . import properties as props

ANCHOR_TOL = 20.0  # mm: how far a seam may move between two recomputes and keep its settings


def is_split(obj):
    return isinstance(getattr(obj, "Proxy", None), Split)


def is_piece(obj):
    return isinstance(getattr(obj, "Proxy", None), Piece)


def _same(a, b):
    """Same document object (do not rely on FreeCAD reusing its Python wrappers)."""
    return a is not None and b is not None and a.Document == b.Document and a.Name == b.Name


def split_of(obj):
    """The split ``obj`` is, or belongs to (a piece), or ``None``."""
    if is_split(obj):
        return obj
    if is_piece(obj) and obj.Split is not None and is_split(obj.Split):
        return obj.Split
    return None


def piece_label(split, index):
    return f"{split.Label}_{index + 1:02d}"


# --- after-recompute housekeeping ---------------------------------------------------------

class _Housekeeping:
    """Document observer. New pieces are recomputed inside ``Split.execute`` but FreeCAD marks
    them touched again afterwards (they depend on the split); surplus pieces must not be removed
    while the document recomputes. Both are settled once the recompute is done (ADR-0017)."""

    def __init__(self):
        self.created = {}   # document name -> {object name}
        self.surplus = {}

    def slotRecomputedDocument(self, doc):
        for name in self.surplus.pop(doc.Name, ()):
            obj = doc.getObject(name)
            if obj is not None and is_piece(obj) and not _owned(obj):
                doc.removeObject(name)
        for name in self.created.pop(doc.Name, ()):
            obj = doc.getObject(name)
            if obj is not None and "Touched" in obj.State and "Invalid" not in obj.State:
                obj.purgeTouched()

    def slotDeletedDocument(self, doc):
        self.created.pop(doc.Name, None)
        self.surplus.pop(doc.Name, None)


_HOUSEKEEPING = _Housekeeping()
App.addDocumentObserver(_HOUSEKEEPING)


def _owned(piece):
    split = piece.Split
    return split is not None and any(_same(p, piece) for p in split.Pieces)


# --- input ----------------------------------------------------------------------------------

def _global_shape(obj):
    """The shape of ``obj`` in global coordinates.

    ``Part.getShape`` applies the object's own placement, but not the placement of the
    containers it sits in (``App::Part``; for a feature inside a PartDesign body also not the
    body's). The pieces live at the top level of the document, and base and seams must be in
    the same frame, so both are taken with their global placement (FR-13).
    """
    shape = Part.getShape(obj).copy()
    own = getattr(obj, "Placement", None)
    if isinstance(own, App.Placement) and hasattr(obj, "getGlobalPlacement"):
        parents = obj.getGlobalPlacement().multiply(own.inverse())
        shape.Placement = parents.multiply(shape.Placement)
    return shape


def _seam_shapes(sketches):
    """Edges of all seam sketches in global coordinates (construction geometry is not in Shape)."""
    shapes = []
    for sk in sketches:
        if not sk.isDerivedFrom("Part::Part2DObject"):
            raise ValueError(f"{sk.Label} is not a sketch; seams must be drawn in sketches")
        if sk.Shape.isNull():
            continue
        shapes.append(_global_shape(sk))
    return shapes


def _resolve_seam_options(obj, seam_shapes, placement):
    """Per-seam settings by current seam number (ADR-0018).

    Returns ``(seam_options, lines, anchors, warnings)``: the settings for the core, the
    ``SeamOptions`` lines with updated seam numbers, the new anchors, and warnings about lines
    that match no seam (they are switched off by commenting them out).
    """
    parsed = props.parse_seam_options(obj.SeamOptions)
    if not parsed:
        return {}, list(obj.SeamOptions), {}, []
    current = seam_anchors(seam_shapes, placement)
    stored = {}
    for line in parsed:
        text = obj.SeamAnchors.get(str(line.seam))
        if text:
            stored[line.seam] = props.decode_anchors(text)
    matched = match_anchors(stored, seam_shapes, placement, ANCHOR_TOL) if stored else {}
    used = {i for i in matched.values() if i is not None}
    target = {}
    for line in parsed:
        if line.seam in stored:
            target[line.seam] = matched[line.seam]
        elif line.seam < len(current) and line.seam not in used:
            target[line.seam] = line.seam
            used.add(line.seam)
        else:
            target[line.seam] = None

    options, lines, anchors, warnings = {}, [], {}, []
    remaining = iter(parsed)
    for text in obj.SeamOptions:
        if not text.strip() or text.lstrip().startswith("#"):
            lines.append(text)
            continue
        line = next(remaining)
        i = target[line.seam]
        if i is None:
            if line.seam in stored:
                why = f"its seam was deleted or moved by more than {ANCHOR_TOL:g} mm"
            else:
                why = (f"there is no seam {line.seam} (seams are numbered from 0 to "
                       f"{len(current) - 1})")
            warnings.append(SplitWarning(
                "seam-options-unmatched",
                f"SeamOptions '{text.strip()}': {why}; the line was switched off (commented out)",
                seam=line.seam))
            lines.append("# " + text.strip())
            continue
        options[i] = line.options
        lines.append(props.format_seam_line(props.SeamLine(i, line.options)))
        anchors[str(i)] = props.encode_anchors(current[i])
    return options, lines, anchors, warnings


def inputs_from_selection(objects):
    """``(base, sketches)`` from selected objects, for the Split command.

    Sketches (any ``Part::Part2DObject``) are seams; exactly one other object with a shape
    must remain: the base. Raises ValueError with a message for the user otherwise.
    """
    unique = []
    for o in objects:
        if not any(_same(o, u) for u in unique):
            unique.append(o)
    sketches = [o for o in unique if o.isDerivedFrom("Part::Part2DObject")]
    others = [o for o in unique if not o.isDerivedFrom("Part::Part2DObject")]
    if not sketches:
        raise ValueError("Select the solid to split and at least one sketch with seams.")
    if len(others) != 1:
        raise ValueError("Select exactly one solid to split (and the seam sketches); "
                         f"{len(others)} other objects are selected.")
    base = others[0]
    if is_split(base) or is_piece(base):
        raise ValueError(f"{base.Label} is already a PuzzleSplit result. Select the original "
                         "solid, or edit the split by double-clicking it.")
    if not hasattr(base, "Shape") or not base.Shape.Solids:
        raise ValueError(f"{base.Label} has no solid to split.")
    return base, sketches


def seam_outlines_of(split, step=2.0):
    """The seams of ``split`` with numbers and directions, to show them (core.seam_outlines)."""
    if not split.Seams:
        return []
    return seam_outlines(_seam_shapes(split.Seams), split.Seams[0].getGlobalPlacement(), step)


# --- proxies --------------------------------------------------------------------------------

class Split:
    """Proxy of the parametric split object (FR-50). Keeps no state outside properties."""

    Type = "PuzzleSplit::Split"

    def __init__(self, obj):
        obj.Proxy = self
        self._setup(obj)

    @staticmethod
    def _setup(obj):
        def add(ptype, name, group, tip, mode=None):
            if name not in obj.PropertiesList:
                obj.addProperty(ptype, name, group, tip)
            if mode is not None:
                obj.setEditorMode(name, mode)

        add("App::PropertyLink", "Base", "Split", "The solid to split")
        add("App::PropertyLinkList", "Seams", "Split",
            "Sketches with the seams, all in the same plane")
        props.add_properties(obj)
        add("App::PropertyStringList", "SeamOptions", "Joint placement",
            "Settings for single seams, one line per seam: '<seam number>: <words>'. Words: "
            "auto/even/manual, alternate/left/right, manual positions in mm along the seam or "
            "as points (x, y, z). Example: '1: manual right 50 120'")
        add("App::PropertyMap", "SeamAnchors", "Joint placement",
            "Internal: points on the seams of SeamOptions, to find them again after the "
            "sketch changed", 2)
        # Not a dependency link: the pieces depend on the split, not the other way round.
        add("App::PropertyLinkListHidden", "Pieces", "Result", "The piece objects", 1)
        add("App::PropertyStringList", "Warnings", "Result",
            "Problems found by the last recompute: '[code] message'", 1)

    def onDocumentRestored(self, obj):
        self._setup(obj)   # adds properties introduced by later versions
        props.upgrade(obj)

    def execute(self, obj):
        if obj.Base is None:
            raise ValueError("no base object to split")
        if not obj.Seams:
            raise ValueError("no seam sketches")
        seam_shapes = _seam_shapes(obj.Seams)
        placement = obj.Seams[0].getGlobalPlacement()
        seam_options, lines, anchors, warnings = _resolve_seam_options(obj, seam_shapes,
                                                                       placement)
        params = replace(props.params_from(obj), seam_options=seam_options)
        result = split_shape(_global_shape(obj.Base), seam_shapes, placement, params)
        warnings.extend(result.warnings)

        obj.Shape = Part.makeCompound(result.pieces)
        obj.Warnings = [str(w) for w in warnings]
        if lines != list(obj.SeamOptions):
            obj.SeamOptions = lines
        if anchors != dict(obj.SeamAnchors):
            obj.SeamAnchors = anchors
        self._sync_pieces(obj, len(result.pieces), warnings)
        hooks.recomputed(obj)

    @staticmethod
    def _sync_pieces(obj, count, warnings):
        """Make ``obj.Pieces`` hold one piece per index; create missing, retire surplus ones."""
        doc = obj.Document
        by_index, surplus = {}, []
        for p in obj.Pieces:
            if is_piece(p) and _same(p.Split, obj) and 0 <= p.Index < count \
                    and p.Index not in by_index:
                by_index[p.Index] = p
            else:
                surplus.append(p)
        pieces, created = [], []
        for i in range(count):
            p = by_index.get(i)
            if p is None:
                p = doc.addObject("Part::FeaturePython", "Piece")
                Piece(p)
                p.Split = obj
                p.Index = i
                p.Label = piece_label(obj, i)
                p.AutoLabel = p.Label
                hooks.created(p)
                created.append(p)
            pieces.append(p)
        obj.Pieces = pieces
        for i, p in enumerate(pieces):
            mine = [str(w) for w in warnings if w.piece == i]
            if list(p.Warnings) != mine:
                p.Warnings = mine
        for p in created:
            p.recompute()
        if created:
            _HOUSEKEEPING.created.setdefault(doc.Name, set()).update(p.Name for p in created)
        if surplus:
            _HOUSEKEEPING.surplus.setdefault(doc.Name, set()).update(p.Name for p in surplus)

    def onChanged(self, obj, prop):
        if prop != "Label" or "Pieces" not in obj.PropertiesList:
            return
        for p in obj.Pieces:   # FR-14: pieces follow a renamed split, unless renamed themselves
            if is_piece(p) and p.Label == p.AutoLabel:
                p.Label = piece_label(obj, p.Index)
                p.AutoLabel = p.Label

    def unsetupObject(self, obj):
        """The split is being deleted: delete its pieces and show the inputs again (FR-52)."""
        doc = obj.Document
        for p in list(obj.Pieces):
            if is_piece(p) and doc.getObject(p.Name) is not None:
                doc.removeObject(p.Name)
        for o in [obj.Base] + list(obj.Seams):
            if o is not None and not any(is_split(u) and not _same(u, obj) for u in o.InList):
                o.Visibility = True

    def dumps(self):
        return None

    def loads(self, state):
        return None


class Piece:
    """Proxy of one piece (FR-51): solid number ``Index`` of its split's compound."""

    Type = "PuzzleSplit::Piece"

    def __init__(self, obj):
        obj.Proxy = self
        self._setup(obj)

    @staticmethod
    def _setup(obj):
        def add(ptype, name, tip, mode):
            if name not in obj.PropertiesList:
                obj.addProperty(ptype, name, "Piece", tip)
            obj.setEditorMode(name, mode)

        add("App::PropertyLink", "Split", "The split this piece belongs to", 1)
        add("App::PropertyInteger", "Index", "Position in the split's pieces, from 0", 1)
        add("App::PropertyStringList", "Warnings", "Problems with this piece", 1)
        add("App::PropertyString", "AutoLabel", "The label the split gave this piece", 2)

    def onDocumentRestored(self, obj):
        self._setup(obj)

    def execute(self, obj):
        split = obj.Split
        kids = [] if split is None or split.Shape.isNull() else split.Shape.childShapes()
        obj.Shape = kids[obj.Index] if 0 <= obj.Index < len(kids) else Part.Shape()

    def dumps(self):
        return None

    def loads(self, state):
        return None


# --- scripting API (FR-70) ------------------------------------------------------------------

def make_split(base, seams, doc=None, name="PuzzleSplit", **parameters):
    """Create a parametric split of ``base`` along the seam sketch(es) ``seams``.

    ``parameters`` are the fields of ``puzzlesplit.core.SplitParams`` (``clearance=0.2``,
    ``placement="even"``, ``seam_options={1: SeamOptions(flip="right")}``, …); ``joint`` is
    short for ``joint_type``. The base object and the sketches are hidden (FR-52). Call
    ``doc.recompute()`` afterwards to compute the pieces.
    """
    if not isinstance(seams, (list, tuple)):
        seams = [seams]
    values = dict(parameters)
    if "joint" in values:
        if "joint_type" in values:
            raise TypeError("give either joint or joint_type, not both")
        values["joint_type"] = values.pop("joint")
    seam_options = values.pop("seam_options", None) or {}
    props.check_renamed(values)
    unknown = sorted(set(values) - {field for field, *_ in props.PARAMS})
    if unknown:
        raise TypeError(f"unknown split parameter(s): {', '.join(unknown)}")
    for key in props.ENUMS:
        if key in values:
            values[key] = str(values[key]).lower()
    SplitParams(**values, seam_options=seam_options).validated()   # clear errors right away

    doc = doc or base.Document
    obj = doc.addObject("Part::FeaturePython", name)
    Split(obj)
    hooks.created(obj)
    obj.Base = base
    obj.Seams = list(seams)
    props.set_params(obj, **values)
    obj.SeamOptions = [props.format_seam_line(props.SeamLine(i, o))
                       for i, o in sorted(seam_options.items())]
    for o in [base] + list(seams):
        o.Visibility = False
    obj.Visibility = False   # the pieces show the result; the split's compound would overlap
    return obj
