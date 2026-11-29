# ADR-0021: Suggest a seam grid as an editable sketch

- Status: Accepted (2026-11-29; direction and all details decided by the owner)
- Date: 2026-11-29
- Deciders: Claude (proposal), Paul Baier (chose the direction)
- Related: SPEC §3 (non-goal "Automatic grid layout"), FR-02..05, FR-42; ADR-0002, ADR-0004,
  ADR-0008

## Context
ADR-0004 decided: seams are drawn by the user, no automatic grid, no "suggest seams". The
reason still holds: a grid from the bed size knows nothing about the design. On the CD page the
seam must run along a rib, on the sign between the letters; a fixed grid would cut through
both.

The owner's GUI test (2026-11-29) asked for an automatic grid anyway: drawing the first seams
means working out by hand how many pieces are needed and where the lines go, before moving
them to the right places. That arithmetic is exactly what a tool does well, and it does not
need to know the design if the user still decides where the seams end up.

## Decision
1. **A command creates a sketch, not a split.** *Seam grid sketch* (selected: one solid)
   creates a normal Sketcher sketch with straight seam lines that divide the solid's outline
   into equal cells. The user moves, deletes or redraws lines in the Sketcher, then runs
   *Split into puzzle pieces* as before. The split itself stays exactly as it is.
2. **The grid is filled in once.** The command fills a new sketch and keeps no link to it.
   The sketch is an ordinary, parametric input of the split like any hand-drawn seam sketch:
   editing it recomputes the split. Changing the solid later does not re-run the grid, so
   lines the user has moved onto ribs stay where they are. Seams are always drawn in sketches;
   there is no other way to enter them (ADR-0004).
3. **Lines with dimensions.** Every line is constrained horizontal or vertical and gets a
   distance constraint from the sketch origin (e.g. `150 mm`), so the user moves a line by
   changing a number in the Sketcher.
4. **Inputs.** A small dialog asks only for the bed size (e.g. `250x210`, remembered in
   FreeCAD's preferences). Each cell is made at most *bed size − 2 × reserve* in both
   directions, because a piece in the middle can carry knobs on all sides. The reserve is not
   an input (the owner found it hard to understand): it is the default `JointDepth` + 2 mm
   (10 mm today). If a piece still does not fit, the split warns (`piece-too-large`). Both
   orientations of the bed are tried; the one with fewer pieces wins.
5. **Plane and extent (owner, 2026-11-29).** The sketch is attached the way a user attaches a
   hand-drawn sketch: to the plane of the solid's largest planar face (the face FR-07 checks).
   If that face lies on a coordinate plane (the usual case, e.g. the underside on XY), the
   sketch is attached to that coordinate plane; otherwise to the face itself. So the sketch
   follows the part when it moves. Not at an arbitrary height such as half the bounding box:
   a part with one tall feature would put the plane far above the ribs, and a floating sketch
   is unusual in FreeCAD. The lines run 10 mm beyond the outline of the solid's projection, so
   they cross it (FR-03).
6. **Own command and icon.** *Seam grid sketch* (`PuzzleSplit_SeamGrid`) gets its own icon
   (a plate with dashed grid lines) and comes first in the toolbar and menu, because it is the
   first step: *Seam grid sketch* → *Split into puzzle pieces* → *Clearance coupon*. It uses a
   small dialog, not a task panel. Afterwards the new sketch opens in the Sketcher.
7. **Seeing the lines through the solid (owner, 2026-11-29).** The dialog has a check box
   *Show the solid transparent while editing*, on by default and remembered in FreeCAD's
   preferences. When it is on, the solid is drawn semi-transparent while the new grid sketch
   is open in the Sketcher, so the lines and the edges of ribs and rims are visible together;
   its previous transparency comes back when the sketch is closed. Not the Sketcher's
   *Section view*: the owner tried it with a sketch on the underside and it shows only the
   underside of the part, no ribs.
8. **No design knowledge.** The command does not look for ribs, holes or letters (ADR-0008
   still applies). The resulting split warns as usual (FR-41, FR-42).

## Options considered
1. **Editable grid sketch** — saves the arithmetic, keeps the user in charge of where seams go,
   no change to the split. Chosen direction (owner).
2. **Grid built into the split** (no sketch; `MaxPartSize` makes the seams) — the fastest for
   plain plates, but cuts through ribs and letters, which is the reason for ADR-0004. Rejected.
3. **Keep ADR-0004 unchanged** — the user keeps doing the arithmetic.

## Consequences
- ADR-0004's "no automatic grid" is amended by this ADR (its status line points here). SPEC
  §3: the non-goal is now automatic seams *inside the split*; a grid is only a sketch
  suggestion. New requirement FR-08 (SHOULD) describes the command. ROADMAP lists it after
  M5.
- Only straight lines parallel to the sketch axes (owner, 2026-11-29). No rotated grids: the
  user can rotate or replace single lines in the Sketcher.
- Scheduled after M5 (owner left the timing to Claude): the reference projects need seams on
  ribs and between letters, so the MVP does not need the grid, and the reserve depends on the
  joint depth that M5 calibrates.
- Pure geometry (cell count and line positions) goes into the core and is tested headless; the
  dialog is GUI and goes onto the GUI checklist.
