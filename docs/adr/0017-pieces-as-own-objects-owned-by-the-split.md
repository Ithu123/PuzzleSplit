# ADR-0017: Pieces are own objects, owned and kept in sync by the split

- Status: Accepted (option chosen by the owner on 2026-11-16)
- Date: 2026-11-16
- Deciders: Claude (proposal), Paul Baier (chose the option)
- Related: SPEC FR-14, FR-43, FR-50..52, FR-70, Q2; ADR-0006, ADR-0009

## Context
FR-51 wants every piece as its own document object, so that FreeCAD's selection and export
work on single pieces (ADR-0009). SPEC Q2 asked how: as `Part::CompoundFilter` children (like
*Part ▸ Explode compound*) or as our own FeaturePython objects. The number of pieces changes
when seams are added or removed, so the split must be able to create and remove piece objects
on its own. Pieces must also stay recognisable for the user (FR-14).

Measured in FreeCAD 1.1.4 (spike, 2026-11-16):
- A normal `PropertyLinkList` from the split to its pieces plus the pieces' link back to the
  split is a dependency cycle ("The graph must be a DAG"). `PropertyLinkListHidden` is not.
- Objects created inside `execute` can be recomputed right there, but FreeCAD marks them
  touched again after the split's `execute` returns (they depend on it). A document observer
  (`slotRecomputedDocument`) can clear that once the recompute is done.
- `unsetupObject` of a FeaturePython proxy is called when the object is deleted (also
  headless), not when the document is closed.

## Decision
1. **Own piece objects.** `Split` and `Piece` are `Part::FeaturePython` objects with proxies in
   `puzzlesplit/feature/split.py` (module and class names are stored in files; never rename).
2. **The split holds the geometry.** `Split.Shape` is a compound of all pieces, in piece
   order. `Piece` has `Split` (link), `Index` (from 0) and `Warnings`; its `execute` copies
   solid number `Index` out of the compound. `Split.Pieces` is a `PropertyLinkListHidden`, so
   the dependency only runs piece → split.
3. **Sync while recomputing.** `Split.execute` reuses piece objects by `Index`, creates
   missing ones (and recomputes them at once), and retires surplus ones. A document observer
   removes retired pieces and clears the touched state of new ones after the document
   recompute. A piece the user deleted comes back on the next recompute of the split.
4. **Stable numbers (FR-14).** The core orders the pieces by the regions of the seams
   *without* joints (reading order: bottom to top, then left to right), so joints moving or
   flipping sides do not renumber pieces.
5. **Labels `<split label>_01`, `_02`, …** A renamed split renames its pieces, except pieces
   the user renamed (the split remembers the label it gave in a hidden `AutoLabel`).
6. **Hide and restore (FR-52).** `make_split` hides the base object, the seam sketches and
   the split itself (its compound would overlap the pieces). Deleting the split deletes its
   pieces and shows the inputs again, unless another split still uses them.
7. **Warnings (FR-43).** `Split.Warnings` holds all warnings as `[code] message`;
   `Piece.Warnings` holds the warnings about that piece. Input that cannot be split raises
   an error: the split turns invalid and the pieces keep their last shape.

## Options considered
1. **Own `Piece` objects** — per-piece properties (warnings for colouring in M4, own icon),
   an out-of-range index degrades to an empty shape that is cleaned up. Without the addon a
   file opens with a warning; the stored shapes stay visible. Chosen.
2. **`Part::CompoundFilter` children** — FreeCAD standard; but no per-piece properties
   unless added dynamically, and an index out of range is an error state.
3. **Plain `Part::Feature` pieces written by the split** — writing other objects' shapes
   from `execute` breaks FreeCAD's recompute bookkeeping. Rejected.

## Consequences
- Every piece's geometry is stored twice in the file (in the compound and in the piece).
  Simple and robust; watch the file size on detailed parts.
- Creating and removing objects around a recompute relies on FreeCAD behaviour measured in
  1.1.4. `tests/test_m3_feature.py` and the GUI smoke test check that nothing stays touched.
- The tree does not nest pieces under the split yet; that needs a view provider (M4).
- Shapes are taken with `Part.getShape(base)` and the sketches' global placement. A base
  object inside a moved `App::Part` container is not handled specially yet.
- *Update 2026-11-16 (M3 review, the decision is unchanged):* the base is now taken in global
  coordinates too, like the sketches, so a base inside a moved `App::Part` or PartDesign body
  is split correctly. For closed seams, decision 4 assigns a frame to its plain region by
  overlap, because the frame's centre of mass lies inside the island.
