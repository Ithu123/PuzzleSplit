# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M4 — GUI (code done; owner's first checklist pass found fixes). M3 is done.
**Last updated:** 2026-11-29

## Blockers

Format: `- [ ] **BLOCKER(<gate>)** description — owner — link`. The `pre-push` git hook refuses
to push while any unchecked `BLOCKER(push)` line exists. Tick the box (`[x]`) to release it.

- [x] **BLOCKER(push)** Decide the license → MIT, ADR-0012 Accepted (2026-11-14) — Paul —
  [ADR-0012](adr/0012-hosting-and-license.md)

## Decisions awaiting the owner (non-blocking)

- GitHub owner/organisation for the repository URL (`package.xml` holds the placeholder
  `OWNER`). Needed by M6.
- ADR-0019 (GUI: view providers through a hook, task panel in one transaction) and ADR-0020
  (coupon as a parametric object) are *Proposed*. The owner chose the options in them on
  2026-11-20 (command names, basic panel, parametric coupon, optional engraving with own
  digits); please accept or correct.
- Jigsaw parameters (M4.5): the owner prefers *neck width* (mm) and *neck length* over
  `JointNeckRatio` and `JointDepth`, with a sketch of the joint in the panel. Claude writes the
  ADR and the SPEC §7 change for the owner to accept.
- Complete [`testing-gui.md`](testing-gui.md) (M4 DoD).

## Decided 2026-11-29 (not implemented yet)

- ADR-0021 **Accepted**: seam grid as an editable sketch (FR-08, after M5). Only the bed size as
  input, axis-parallel lines with distance constraints, own command and icon (first in the
  toolbar), sketch attached to the plane of the largest planar face, solid transparent while
  editing (the Sketcher's section view showed only the underside in the owner's test).
  ADR-0004, SPEC v0.5 (§3, FR-08) and the ROADMAP are updated.
- Warnings notification: whenever a recompute leaves warnings (ADR-0019 decision 2).

## Done before M3 (details in git history)

- M0: package skeleton, headless test runner, layering/package tests, GUI smoke test, dev
  install via symlink. Owner confirmed the workbench in the GUI.
- M1: `core.split_shape` for straight seams, jigsaw/dovetail, *Even* placement (ADR-0005).
- M2: curved/poly/closed seams, X/T junctions, *Auto*/*Manual* placement, FR-41/42 warnings,
  CD page and sign fixtures (ADR-0014..0016). Review fixes: seam ends on the outline, one
  boolean per row, SPEC §5.4 warning-code table with sync test.
- On the owner's real A4 CD page (2 mm rib at y = 0): *Auto* places no joints and warns
  `butt-section`; joints need a rib ≈ 18.4 mm wide (ADR-0007).

## Done in M3 (details in git history and ADR-0017/0018)

- `make_split` creates a parametric `PuzzleSplit` object with one `Piece` object per piece,
  every SPEC §7 parameter as a property, `SeamOptions` that follow their seams, FR-52
  hide/restore. Review fixes: FR-14 order on closed seams, base and seams in global
  coordinates.

## M4 status (2026-11-20)

- Owner decisions: Q5 → commands *Split into puzzle pieces* and *Clearance coupon*, own icons;
  task panel "basic" (no picking in 3D yet); coupon as a parametric object; engraving optional
  (on by default) with own stroke digits. SPEC v0.4: FR-60 wording, Coupon in the glossary, Q5
  resolved.
- GUI (`puzzlesplit/gui/`): commands, view providers (pieces nested under the split, warning
  colour and icon, FR-43), task panel with all parameters, `SeamOptions` table, result and
  warnings list, seam numbers and arrows in the 3D view (`seam_overlay.py`). Create/edit/cancel
  run in one transaction (ADR-0019).
- Feature layer: `hooks.py` (the GUI attaches view providers without being imported,
  ADR-0006), `coupon.py` (`make_coupon`, `PuzzleSplit::Coupon`), `inputs_from_selection`,
  `seam_outlines_of`, table helpers in `properties.py`. Core: `coupon.py`, `digits.py` (stroke
  font), `overview.py` (seam outlines), `SplitWarning.parse`.
- 163 tests green (24 new in `tests/test_m4_coupon.py`, `tests/test_m4_gui_support.py`).
  GUI smoke test extended (commands, panel Apply/OK/Cancel, cancel on create, warning colours,
  reopen, coupon): OK.
- `examples/gui_test_document.py` builds `build/gui_test_document.FCStd` for the checklist.

## Next steps

1. Fix the findings of the owner's first checklist pass (commit 224b3c7, testing-gui.md):
   - files saved without the GUI get no view providers (§6, ADR-0019 observer does not work);
   - *Clearance coupon* ignores the selected split's joint (probably a piece was selected:
     accept a piece as "its split");
   - an invalid parameter (e.g. clearance 3 mm) only shows a red line in *Result*; make it
     obvious or limit the input;
   - rewrite checklist §4 "Default (…)" (it passed; wording unclear) and §8 (instructions
     unclear); explain where the property view is;
   - wish: a 0.00 clearance pair in the default coupon (check clearance 0 first).
2. Then: warnings notification (ADR-0019), M4.5 jigsaw neck parameters (ADR; before
   M5 because M5 calibrates them), M5 prints, then the seam grid sketch (ADR-0021).
   Owner: finish the checklist.
2. M5: print a coupon, calibrate the defaults (SPEC §7), print the reference projects, log in
   `docs/prints/`.
3. Later (not in M4): pick manual joint positions in the 3D view; a task panel for the coupon.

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
- The GUI finds the seam or piece of a warning from the start of its message (ADR-0019). New
  warnings about a seam or piece must start with `seam N` / `piece N`
  (`tests/test_m4_gui_support.py` checks the existing ones).
- The seam overlay, colours and icons are only checked by eye (testing-gui.md); the smoke test
  only checks the logic.
- A default coupon recomputes in ≈ 2.6 s (engraving ≈ 0.1 s per half).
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
| 2026-11-20 | Claude Opus 5.5 | M4: owner chose names/panel/coupon options; commands, view providers via hook, task panel with seam table and overlay, warning colours, parametric coupon with optional stroke-digit engraving; ADR-0019/0020 proposed, SPEC v0.4, testing-gui.md; 163 tests green, GUI smoke OK. |
| 2026-11-29 | Claude Opus 5.5 | M4 committed (0ca7f70) and the owner's checklist results separately (224b3c7). Answered the owner's questions (neck ratio, warnings, grid); ADR-0021 proposed (seam grid as an editable sketch). |
| 2026-11-29 | Claude Opus 5.5 | ADR-0021 accepted (seam grid sketch, FR-08, after M5; sketch on the plate plane, transparent solid instead of section view after the owner's test); ADR-0019 gets the warnings notification. No code changes; next: M4 checklist fixes. |
