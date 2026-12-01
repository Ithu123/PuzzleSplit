# Status

> Update this file at the **end of every working session** (see `AGENTS.md`). Keep it short:
> it describes the present, not history. History is in git and the session log below.

**Current milestone:** M5 — acceptance prints and calibration (ROADMAP). In progress: first
coupon logged in [`prints/`](prints/README.md). M4 and M4.5 are done (GUI checklist 2026-11-29).
**Last updated:** 2026-12-01

## Blockers

Format: `- [ ] **BLOCKER(<gate>)** description — owner — link`. The `pre-push` git hook refuses
to push while any unchecked `BLOCKER(push)` line exists. Tick the box (`[x]`) to release it.

- [x] **BLOCKER(push)** Decide the license → MIT, ADR-0012 Accepted (2026-11-14) — Paul —
  [ADR-0012](adr/0012-hosting-and-license.md)

## Waiting for the owner (non-blocking)

- Nothing open.

No ADR is *Proposed*; 0001–0024 are all decided.

## Decided, not implemented yet

- ADR-0021: seam grid as an editable sketch (FR-08, SHOULD, after M5). Only the bed size as
  input, axis-parallel lines with distance constraints, own command and icon (first in the
  toolbar), sketch on the plane of the largest planar face, solid transparent while editing.

## Done (details in git history and the ADRs)

- M0–M2: skeleton, test runner, `core.split_shape` with straight/curved/poly/closed seams,
  junctions, jigsaw/dovetail, *Auto*/*Even*/*Manual* placement, FR-40..42 warnings, CD page
  and sign fixtures (ADR-0005, 0014–0016).
- M3: parametric `PuzzleSplit` object with one `Piece` object per piece, all SPEC §7
  parameters as properties, `SeamOptions` that follow their seams (ADR-0017, 0018).
- M4 (commits 0ca7f70, 111738c; ADR-0019, 0020): commands *Split into puzzle pieces* and
  *Clearance coupon*; view providers through `feature/hooks.py` (also for files saved
  headless: attached on `slotActivateDocument`, because FreeCAD 1.1.4 never calls
  `slotFinishRestoreDocument` on Python observers); task panel with all parameters, seam
  table, warnings list, seam overlay, one transaction; values checked before writing
  (`core.ParamError.field` marks the field); warnings notification (short popup + full list
  in the report view); parametric coupon 0.00–0.30 mm with stroke-digit engraving, takes the
  joint of a selected split or piece. `examples/gui_test_document.py` builds the checklist
  document.
- M4.5 (ADR-0022, SPEC v0.7): `JointNeckWidth` (mm) replaces `JointNeckRatio`; `JointDepth`
  stays the reach (the owner designs for the space a part leaves). Neck length derived
  (`core.joints.neck_length`). Old files are converted on restore with the same shape
  (`properties.upgrade`); `neck_ratio=` raises a TypeError naming `neck_width`. Panel labels
  *Reach* / *Neck width* and a live joint drawing (`gui/joint_sketch.py`, checked as PNG
  offscreen).
- Review of M4/M4.5 (2026-11-29): the short-knob drawing shows the real opening; double-click
  and seam overlay use the split's own document; small clean-ups.
- ADR-0023 (SPEC v0.8): a joint must still lock after the clearance. `core.joints.undercut`
  (exact for the straight pull, jigsaw with/without neck and dovetail); `validated()` refuses
  undercut ≤ 0 with the field to change; the panel caption says "Locks by … mm per side".
  The owner's `build/gui_test_document.FCStd` was checked read-only on 2026-11-29: nothing in
  it was refused.
- ADR-0024 (SPEC v0.9): `JointDepth` → `JointReach` (`joint_depth` → `joint_reach`) in code,
  properties, panel and tests; old files converted on restore (`properties.upgrade`),
  `joint_depth=` raises a TypeError naming `joint_reach`. GUI checklist §9 is open.
- 186 tests green, GUI smoke test OK (43 checks).
- Repository URL: `https://github.com/Ithu123/PuzzleSplit` in `package.xml` (2026-12-01;
  was the placeholder `OWNER`, ADR-0012/0013).

## Owner's findings worth remembering

- The owner's real CD page (`~/Nextcloud/Werkstatt/3 D Druck/CD-Ordner_Test/`, script
  `CD-Ordnerseite.py`) has a 2 mm rib: *Auto* places no joints there (ADR-0007). The widened
  20 mm ribs exist only in the `CdPage` test fixture. A rib that holds joints must be
  2 × (`JointReach` + `MinWall`) wide.
- On the `CdPage` fixture the default joints look too large for the ribs (input for M5).
- The owner's saved `build/gui_test_document.FCStd` contains their own work, which changes;
  do not overwrite it without asking, and do not describe its content here. Rebuild into
  another file if needed.

## Next steps

1. M5, owner: print three jigsaw coupons, made in the GUI like any user would (owner's wish:
   calibration is the users' workflow too, so no agent scripts for the coupons). All with
   `Thickness` 3.5 mm and `Clearances` 0.00, 0.02, 0.04, 0.06, 0.08, 0.10; seam along X
   (as the first print). Reason: [first coupon log](prints/2026-11-29-coupon-jigsaw-8-8-4.md).

   | Coupon | Head / reach / neck width | Neck length | Lock per side | Rib for joints |
   |---|---|---|---|---|
   | A (as before) | 8 / 8 / 4 mm | 0.54 mm | 2.0 mm | 18.4 mm |
   | B (more reach) | 8 / 10 / 4 mm | 2.54 mm | 2.0 mm | 22.4 mm |
   | C (smaller head) | 6 / 8 / 3 mm | 2.40 mm | 1.5 mm | 18.4 mm |

   M5, agent (owner's wish, 2026-11-29): **coupons must be editable directly** for test
   series; today the owner creates a new coupon for every variant. Task panel for the coupon,
   opened by double-click like the split's (joint type and size with the joint drawing,
   clearances, thickness, engraving). The property view works but is not enough (checklist
   §7). Needs a SPEC note under FR-60 and GUI checklist entries.
2. M5, agent, after that print: if the neck corners still jam, propose an ADR for a corner
   radius at the jigsaw neck (FR-20); decide the coupon's default clearance range (FR-60,
   today 0.00–0.30 in 0.05 steps, far too coarse on the owner's MK4S); calibrate the SPEC §7
   defaults; write a user guide for calibrating with the coupon (later part of the README).
3. M5: the owner's real CD page has 2 mm ribs; for the acceptance print one rib must be
   widened to 2 × (`JointReach` + `MinWall`) in `CD-Ordnerseite.py`, once the joint size is
   known. Then print the reference projects. Then the seam grid sketch (ADR-0021).
4. Later: pick manual joint positions in the 3D view; live preview in the split panel (today
   the pieces update on *Apply*).

## Known risks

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
- NFR-05 polyline test (50 segments): 3.6 s on 2026-11-29, but 4.8–5.0 s were measured on
  2026-11-16. Its limit is 5 s; it may fail on a busy machine. Levers: see the row-boolean risk below.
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
- With reach = head diameter (the default jigsaw) the neck is only 0.54 mm long. The first
  coupon print (2026-11-29) jams at the neck corners while the head has play: the default
  shape very likely needs a longer neck and/or a corner radius.
- ADR-0023 refuses only an undercut ≤ 0. A small positive undercut (e.g. 0.1 mm) passes but
  may not hold in print; the warning threshold comes from the M5 coupon prints.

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
| 2026-11-29 | Claude Opus 5.5 | Notification: short popup + full list in the report view. Outside review of ADR-0019/0020/0022; owner chose option 2 for ADR-0022 (reach stays) and accepted all three. M4.5: `JointNeckWidth` replaces `JointNeckRatio` (exact upgrade of old files), panel joint sketch; SPEC v0.7; 176 tests green, GUI smoke OK. |
| 2026-11-29 | Claude Opus 5.5 | Committed M4 fixes (111738c) and M4.5 (343e2d3). Owner completed checklist §4b and §5: M4 and M4.5 done; next M5. |
| 2026-11-29 | Claude Opus 5.5 | Review of M4/M4.5: joints that cannot lock after the clearance are accepted (short knob); ADR-0023 proposed and accepted by the owner (option B). Owner checked the two new GUI items. Clean-up: short-knob drawing shows the real opening (`core.joints.jigsaw_opening`), clearer neck message, double-click/overlay in the split's own document, `properties.set_param` public, smoke-test check fixed; 177 tests green, GUI smoke OK. |
| 2026-11-29 | Claude Opus 5.5 | ADR-0023 implemented: `core.joints.undercut`, validation refuses joints that cannot lock after the clearance (field marked), lock in the panel caption; SPEC v0.8; owner's test document checked read-only (nothing refused); 182 tests green, GUI smoke OK (43 checks); owner checked the two new GUI items. |
| 2026-11-29 | Claude Opus 5.5 | M5 started. Owner: coupons are made in the GUI like any user (no agent scripts). Print log format (`docs/prints/README.md`) and first entry: coupon 8/8/4, 1 mm, MK4S: > 0.10 mm too loose, at 0.00 the knob jams only at the 0.54 mm neck corners. Next print planned: coupons A/B/C at 3.5 mm, 0.00–0.10 in 0.02 steps. Coupon task panel moved from *later* to M5 (owner). ADR-0024 proposed and accepted (`JointDepth` → `JointReach`, owner's finding) and implemented (upgrade of old files, error for `joint_depth=`; SPEC v0.9; checklist §9). Owner's 3MF coupons A/B/C checked read-only before printing (dimensions and gaps exact), log entry started. 186 tests green, GUI smoke OK. |
| 2026-12-01 | Claude Opus 5.5 | Committed and pushed M5 print log (87749e5) and ADR-0024 (50b0313). Repository URL in `package.xml` set to `github.com/Ithu123/PuzzleSplit` (owner). |
| 2026-12-01 | Claude Opus 5.5 | README: development setup (clone, hooks, dev install, tests, `build/` not in git) for the owner's second PC; status line updated (alpha, M5). |
