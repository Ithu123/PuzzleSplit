# Roadmap

Each milestone has a **definition of done (DoD)**. A milestone is done only when its DoD is
met and `STATUS.md` has been updated. Requirement IDs refer to [`SPEC.md`](SPEC.md).

## M0 — Foundation
- Repo skeleton, docs (SPEC, ADRs, STATUS, AGENTS).
- Headless test runner `tests/run_tests.py`, layering test, first fixtures (plain plate, plate
  with rib).
- Addon skeleton: `package.xml`, `Init.py`, `InitGui.py` (empty workbench that loads).
- **DoD:** `run_tests.py` runs green in FreeCAD 1.1.4 flatpak. The workbench appears in the GUI
  (checked by the owner).

## M1 — Core spike: straight seams
- `core.split_shape` with a single straight seam, shrunk-region partition (ADR-0005), clearance.
- Jigsaw and Dovetail profiles, *Even* placement.
- Validation basics (FR-40).
- Timing measurement for NFR-05 on a 300 × 230 mm plate.
- **DoD:** tests cover FR-01, 10–13, 20, 21 (straight), 22 (Even), 40. ADR-0005 is Accepted or
  replaced.

## M2 — Real seams
- Polylines, arcs, B-splines, several seams, X/T junctions, closed seams (FR-03..05).
- *Auto* placement by material height (FR-24, resolve Q1). *Manual* placement. Flip rules (Q3).
- Full warnings (FR-41, 42).
- **DoD:** all core MUST tests are green. Fixtures "CD page A4+" and "sign" split without
  invalid pieces.

## M3 — Parametric feature
- `PuzzleSplit::Split` FeaturePython, pieces as child objects (resolve Q2), `make_split()` API
  (FR-50..52, 70).
- Recompute on base or sketch change. Save/reopen the document.
- **DoD:** headless test: create → change base parameter → recompute → pieces update →
  save/load round trip.

## M4 — GUI
- Commands, toolbar and menu. Task panel with parameters and a warnings list. Coloured warning
  pieces (FR-43). Icons. Translation markers.
- Coupon command (FR-60).
- `docs/testing-gui.md` checklist.
- **DoD:** the owner completes the GUI checklist on the reference projects.
  Done 2026-11-29.

## M4.5 — Jigsaw shape before calibration
- Jigsaw parameters the owner can read: neck width in mm instead of `JointNeckRatio`, the
  reach (`JointDepth`) stays; a sketch of the joint with the derived neck length in the task
  panel ([ADR-0022](adr/0022-jigsaw-neck-parameters.md), accepted; SPEC v0.7).
  Done 2026-11-29 (owner checked the sketch).
- Follow-up from the M4/M4.5 review: a joint must still lock after the clearance
  ([ADR-0023](adr/0023-joint-must-lock-after-clearance.md), accepted; SPEC v0.8).
  Done 2026-11-29 (owner checked the panel).
  Must come before M5, because M5 calibrates these parameters.
- **DoD:** tests for the new profile; the owner confirms the panel sketch.

## M5 — Acceptance prints (MVP)
- Print a coupon and calibrate the defaults (SPEC §7). Print the CD page A4+ and the sign.
- Found while calibrating: `JointDepth` renamed to `JointReach`
  ([ADR-0024](adr/0024-rename-joint-depth-to-reach.md), done 2026-11-29); defaults from the
  coupon prints ([ADR-0025](adr/0025-calibrated-defaults-m5.md), done 2026-12-01); a task
  panel to make and edit coupons ([ADR-0026](adr/0026-coupon-task-panel.md), done 2026-12-01).
- Log the prints in `docs/prints/`.
- **DoD:** SPEC §8 is met. **MVP reached.**

## M6 — Release
- GitHub repo, README with screenshots,
  Addon Manager entry (FreeCAD/FreeCAD-addons index), GitHub Actions CI with a FreeCAD AppImage
  (ADR-0013).
- **DoD:** installable through the Addon Manager from a clean FreeCAD 1.1.

## After M5
- Seam grid sketch (FR-08, [ADR-0021](adr/0021-seam-grid-suggestion-sketch.md)): core
  geometry with headless tests, command with icon and dialog, GUI checklist entries.

## Later (SHOULD/COULD, unscheduled)
Glue groove (FR-26) · exploded view (FR-53) · engraved piece IDs (FR-54) · butterfly key /
lap joint / dowels (FR-27) · keep-out zones (successor to ADR-0008) · kerf algorithm if
performance needs it (ADR-0005, option 2).
