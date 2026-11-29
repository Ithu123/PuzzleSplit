# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M4 — GUI, done except the owner's re-test of §5 (notification).
Next: M4.5 (ADR-0022, accepted).
**Last updated:** 2026-11-29

## Blockers

Format: `- [ ] **BLOCKER(<gate>)** description — owner — link`. The `pre-push` git hook refuses
to push while any unchecked `BLOCKER(push)` line exists. Tick the box (`[x]`) to release it.

- [x] **BLOCKER(push)** Decide the license → MIT, ADR-0012 Accepted (2026-11-14) — Paul —
  [ADR-0012](adr/0012-hosting-and-license.md)

## Decisions awaiting the owner (non-blocking)

- GitHub owner/organisation for the repository URL (`package.xml` holds the placeholder
  `OWNER`). Needed by M6.
- Re-test [`testing-gui.md`](testing-gui.md) §5 (notification: short popup, full list in
  the report view).

## Decided 2026-11-29 (not implemented yet)

- ADR-0021 **Accepted**: seam grid as an editable sketch (FR-08, after M5). Only the bed size as
  input, axis-parallel lines with distance constraints, own command and icon (first in the
  toolbar), sketch attached to the plane of the largest planar face, solid transparent while
  editing (the Sketcher's section view showed only the underside in the owner's test).
  ADR-0004, SPEC v0.5 (§3, FR-08) and the ROADMAP are updated.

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

## M4 fixes after the owner's first checklist pass (2026-11-29)

- Files saved without the GUI: FreeCAD 1.1.4 never calls `slotFinishRestoreDocument` on
  Python observers (measured). View providers are now attached on `slotActivateDocument`;
  `attach` is called by the view providers themselves (FreeCAD does not when a proxy is set
  late). Tree nesting checked offscreen.
- Coupon command accepts a piece as "its split" (`feature.split_of`); reports the joint used.
- Task panel checks all values before writing (`ParamError.field` in the core); bad values:
  red message at the top, field marked, nothing written, *OK* stays open. Same message when a
  recompute fails.
- Warnings notification (ADR-0019): `hooks.recomputed` → `Console.PrintUserWarning`, not
  while the split's panel is open, once more on *OK*.
- Default coupon: 0.00 … 0.30 (7 pairs, 4 per row); clearance 0 checked (valid, exact).
- Notification after the owner's second pass: the popup vanished too fast and user warnings
  never reach the report view. Now a one-line popup plus the full list as a normal warning in
  the report view.
  SPEC v0.6 (FR-60).
- Checklist rewritten (§3 bad values, §4 "Default (…)", §5 notification, §6, §7 property
  view, §8 instructions) with answers to the owner's questions.
- Owner's second checklist pass: everything ticked, §8 done. §3 "Clearance 3 mm applied" was
  correct (the owner's `CdPage` split has a 13.5 mm joint, limit 3.375 mm). The owner's own
  CD page still has the 2 mm rib (the widened ribs exist only in the `CdPage` fixture).
- ADR-0019, ADR-0020 and ADR-0022 (M4.5, option 2: reach stays, neck width in mm) accepted by the owner (2026-11-29) after an outside
  review (open points kept as risks below).

## Next steps

1. Owner: re-test §5 of the checklist.
2. M4.5 (ADR-0022): `JointNeckWidth` replaces `JointNeckRatio` with an exact upgrade of old
   files, panel joint sketch, SPEC §7 change.
3. M5: print a coupon, calibrate the defaults (SPEC §7), print the reference projects, log in
   `docs/prints/`. Then the seam grid sketch (ADR-0021).
4. Later (not in M4): pick manual joint positions in the 3D view; a task panel for the coupon;
   live preview in the panel (today the pieces update on *Apply*). Owner's wish
   2026-11-29: double-click on a coupon opens a panel with its joint options.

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
- A default coupon (7 pairs) recomputes in ≈ 3 s (engraving ≈ 0.1 s per half).
- View providers for headless files rely on `slotActivateDocument` coming after the restore
  (measured in FreeCAD 1.1.4; the GUI smoke test checks it). Re-check on new FreeCAD versions.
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
- From the ADR review (2026-11-29): the coupon lays every seam along X; printers differ in X
  and Y, so M5 may want one pair turned by 90°. Set the coupon `Thickness` to the real
  material height of the joints when calibrating. Persistent, accepted warnings (e.g.
  `butt-section`) notify on every recompute; an "acknowledge" option may be needed. Corner
  radius at the neck (FR-20) and a narrow-neck printability warning: after M5 (ADR-0022).
- With reach = head diameter (the default jigsaw) the neck is only 0.5 mm long; M5 shows
  whether the default shape needs more reach.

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
| 2026-11-29 | Claude Opus 5.5 | M4 checklist fixes: view providers for headless files (`slotActivateDocument`), coupon from a selected piece, panel checks values before writing (`ParamError`), warnings notification, 0.00 coupon pair (SPEC v0.6); checklist rewritten with answers; ADR-0022 proposed (M4.5 jigsaw neck parameters); 169 tests green, GUI smoke OK. |
