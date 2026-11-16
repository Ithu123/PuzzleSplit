# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M4 — GUI (not started). M3 is done.
**Last updated:** 2026-11-16

## Blockers

Format: `- [ ] **BLOCKER(<gate>)** description — owner — link`. The `pre-push` git hook refuses
to push while any unchecked `BLOCKER(push)` line exists. Tick the box (`[x]`) to release it.

- [x] **BLOCKER(push)** Decide the license → MIT, ADR-0012 Accepted (2026-11-14) — Paul —
  [ADR-0012](adr/0012-hosting-and-license.md)

## Decisions awaiting the owner (non-blocking)

- GitHub owner/organisation for the repository URL (`package.xml` holds the placeholder
  `OWNER`). Needed by M6.

## Done before M3 (details in git history)

- M0: package skeleton, headless test runner, layering/package tests, GUI smoke test, dev
  install via symlink. Owner confirmed the workbench in the GUI.
- M1: `core.split_shape` for straight seams, jigsaw/dovetail, *Even* placement (ADR-0005).
- M2: curved/poly/closed seams, X/T junctions, *Auto*/*Manual* placement, FR-41/42 warnings,
  CD page and sign fixtures (ADR-0014..0016). Review fixes: seam ends on the outline, one
  boolean per row, SPEC §5.4 warning-code table with sync test.
- On the owner's real A4 CD page (2 mm rib at y = 0): *Auto* places no joints and warns
  `butt-section`; joints need a rib ≈ 18.4 mm wide (ADR-0007).

## M3 result (done 2026-11-16)

- ADR-0017 and ADR-0018 Accepted by the owner (2026-11-16); SPEC Q2 resolved.

- `puzzlesplit.make_split(base, sketches, **params)` creates a `PuzzleSplit` object
  (`feature/split.py`): links base and sketches, every SPEC §7 parameter is a property
  (`feature/properties.py`; `Placement` is taken by FreeCAD, so it is `JointPlacement`).
  `Shape` = compound of all pieces; `Warnings` = `[code] message`.
- Q2 → ADR-0017: one `Piece` object per piece (`PuzzleSplit_01`, …), created/removed by the
  split when the piece count changes, renamed with the split, own `Warnings`. Base, sketches
  and split are hidden; deleting the split deletes the pieces and shows the inputs again.
- ADR-0018: per-seam settings are lines in `SeamOptions` (`1: manual right 50 120`). Each line
  remembers two anchor points on its seam and follows it when seams are renumbered or moved
  (≤ 20 mm per step); otherwise it is commented out with the new warning
  `seam-options-unmatched`.
- FR-14 fixed in the core: pieces were sorted by the centres of the jointed regions, so
  flipping a joint could swap piece numbers. Now ordered by the regions without joints.
- Spikes (measured in FreeCAD 1.1.4) are in ADR-0017: `PropertyLinkListHidden` avoids the
  split↔piece cycle; new objects stay touched after recompute unless a document observer
  clears them; `unsetupObject` runs on delete, also headless.
- 136 tests green (24 new in `tests/test_m3_feature.py`, incl. the M3 DoD: create → change
  base → recompute → save/load). GUI smoke test now also creates, shrinks and deletes a split
  in the real GUI: OK. `examples/split_selection.py` creates the parametric split.
- M3 review fixes (2026-11-16, not committed yet):
  - FR-14 on closed seams: frame and island swapped piece numbers when a joint changed
    sides, because the frame's centre of mass lies inside the island. `partition._owners`
    now falls back to the largest overlap when two faces claim the same plain region
    (the cheap centre test stays the normal path, so there is no extra cost on the
    reference parts).
  - Base and seams are both taken in global coordinates (`_global_shape`). Before, a base
    inside a moved `App::Part`, or a feature inside a moved PartDesign body, was split in
    its local frame: the seam missed it.
  - 139 tests green (3 new: closed-seam order, moved `App::Part`, pad in a moved body; all
    three fail on the old code). GUI smoke OK.

## Next steps

1. M4: commands, task panel (edit `SeamOptions` as a table), view providers (nest pieces
   under the split, colour pieces with warnings), coupon command (FR-60),
   `docs/testing-gui.md`. The feature layer must not import the GUI: let `gui` register
   view providers through a hook when pieces are created.
2. Put the M3 checks into `docs/testing-gui.md` (the owner tests them with M4): pieces
   `PuzzleSplit_01…` appear, editing the sketch or a property (`Clearance`, `SeamOptions`)
   and recomputing updates them, deleting the split brings back the solid and the sketch.

## Known risks

- Jigsaw defaults (8 × 8 mm) give a very short neck (≈ 0.5 mm). It works, but the shape and the
  defaults should be calibrated with the coupon (FR-60) and test prints.
- Material-height rows are 1 mm apart across the seam; features narrower than that between
  two rows can be missed (ADR-0014). Exact along the seam.
- Junction zones (17 mm) are conservative for right angles; on acute crossings a knob may still
  come close to the other seam (ADR-0015). FR-40 would report a broken piece.
- Seams drawn exactly on vertical model faces → coincident faces in booleans (ADR-0005).
- Per-seam settings follow their seam by anchor points (ADR-0018). A seam moved by more than
  20 mm in one edit loses its settings (with a warning).
- Pieces are created/removed around FreeCAD's recompute (ADR-0017). This relies on behaviour
  measured in FreeCAD 1.1.4; re-check on new FreeCAD versions (tests + GUI smoke test).
- Piece geometry is stored twice in the file (compound in the split + each piece).
- Recomputing only the split (`split.recompute()`, "Recompute object" in the GUI) leaves
  surplus pieces in the document until the next document recompute; the document observer
  only runs on `slotRecomputedDocument`.
- NFR-05 polyline test (50 segments) runs 4.8–5.0 s on this machine today, also without the
  M3 changes (the M2 review measured 3.5 s). It is close to its 5 s limit and may
  fail on a busy machine. Levers: see the row-boolean risk below.
- Free-form (B-spline) seams cost ~2 s because their rows are polylines (ADR-0014).
- Row booleans cost grows with the number of faces a row crosses. On the CD page (fixture build
  excluded): diagonal seam ≈ 4 s, 50-segment polyline ≈ 5 s. NFR-05 holds for its reference
  cases, but detailed parts with long seams may exceed 5 s. Next levers if needed: fewer rows
  (sample the footprint borders first), or one boolean with all rows of a seam.
- 1 mm plates: joints only work in ribs/frames. The design guidance must be clear (ADR-0007).

## Session log

| Date | Agent | Summary |
|---|---|---|
| 2026-11-14 | Claude Opus 5.5 | Prior-art research, requirements interview, SPEC v0.1, ADR-0001..0012, roadmap, agent docs, push-blocker hook. |
| 2026-11-14 | Claude Opus 5.5 | ADR-0006/0010/0011 accepted, M0 done (owner confirmed the GUI), ADR-0006 context corrected, Q4 → FR-07. M0 code: skeleton, test runner, layering/package/fixture tests (10 green), offscreen GUI smoke test OK, dev install via symlink. |
| 2026-11-14 | Claude Opus 5.5 | License → MIT (ADR-0012), history rewritten so all commits carry MIT. Codeberg dropped → GitHub + AI disclosure in README (ADR-0013). |
| 2026-11-14 | Claude Opus 5.5 | M1: core split for straight seams, jigsaw/dovetail, Even placement, validation basics; 38 tests green; ADR-0005 accepted (0.2–0.3 s per split, gap exact); demo script. |
| 2026-11-15 | Claude Opus 5.5 | M2: curved/poly seams, junctions, closed seams, Auto/Manual placement, FR-41/42 warnings, CD page and sign fixtures; 103 tests green; ADR-0014..0016 proposed (Q1, Q3). Glossary extended (placement modes, seam direction, knob/socket, …), ADR-0014..0016 reworded for clarity. |
| 2026-11-15 | Claude Opus 5.5 | Owner accepted ADR-0014..0016; Q1/Q3 resolved; M2 closed and committed. |
| 2026-11-16 | Claude Opus 5.5 | M2 review fixes: seam ends on the outline accepted, one boolean per row (polyline 6.3 → 3.5 s), SPEC warning-code table + sync test, glossary/FR-03/FR-25 clarified, FR-11 gap sampled along the seam, test names with IDs, demo decoupled from tests; 112 tests green. Owner confirmed the SPEC clarifications. |
| 2026-11-16 | Claude Opus 5.5 | M3: parametric `Split` + `Piece` objects, `make_split`, properties for all parameters, `SeamOptions` with anchors, FR-14 order fix in the core, FR-52 hide/restore; ADR-0017/0018 proposed (options chosen by the owner); 136 tests green, GUI smoke OK. |
| 2026-11-16 | Claude Opus 5.5 | Owner accepted ADR-0017/0018; M3 closed and committed. The owner tests the split in the GUI together with M4. |
| 2026-11-16 | Claude Opus 5.5 | M3 review: 136 tests green, GUI smoke OK, undo of deleting a split OK. Two bugs reproduced (FR-14 order on closed seams, base in a moved `App::Part` or body) and fixed with tests; 139 tests green, GUI smoke OK. |
