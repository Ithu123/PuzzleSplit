# ADR-0026: A task panel to make and edit coupons (range, step, thickness)

- Status: Accepted (2026-12-01; default series chosen by the owner)
- Date: 2026-12-01
- Deciders: Paul Baier (wish: enter range, thickness and step before the coupons are made;
  edit a coupon directly), Claude (proposal)
- Related: SPEC FR-60; ADR-0019 (task panel, one transaction), ADR-0020 (coupon object),
  ADR-0022 (joint drawing), ADR-0025 (short-neck hint)

## Context
In M5 the owner printed three coupons with their own clearance series and thickness. Today the
*Clearance coupon* command makes a coupon with the default series (0.00 to 0.30 in 0.05 steps)
at once; changing it means editing `Clearances` as a list in the property view, which the
owner did not find, so they made a new coupon for every variant. The owner asked for a tool
where range, thickness and step are entered before the coupons are generated, and for editing
a coupon directly (STATUS, M5).

## Decision
1. **A task panel for the coupon**, built like the split's (ADR-0019):
   - The *Clearance coupon* command creates the coupon object (joint from the selected split
     or piece, as today) and opens the panel right away, **without computing it**: the pairs
     take seconds, and the user should only wait for them after setting range, step and
     thickness (owner, 2026-12-01). *Apply* or *OK* computes it; *OK* keeps it, *Cancel*
     removes it again; all in one transaction.
   - A double-click on a coupon opens the same panel; *Cancel* restores the old values.
   - *Apply* recomputes without closing; values are checked before they are written, and the
     field at fault is marked.
2. **Fields.**
   - *Joint*: type (Jigsaw / Dovetail), width (jigsaw: head diameter), reach, neck width or
     dovetail angle, with the joint drawing and the short-neck hint of the split panel.
   - *Clearances*: **From**, **To**, **Step** (mm, two decimals), and a line with the result,
     e.g. "6 pairs: 0.00, 0.02, 0.04, 0.06, 0.08, 0.10".
   - *Thickness* (mm) and *Engrave*.
3. **`Clearances` stays the stored list** and the only source of truth: scripts
   (`make_coupon(clearances=[…])`) and saved files keep working. The panel writes the series.
   When it opens on a list that is not an even series (made by a script), it shows the
   smallest and largest value and says that the list is kept unless *From*, *To* or *Step*
   is changed (so changing only the thickness does not lose it).
4. **Series rules.** Step ≥ 0.01 mm and every value is rounded to 0.01 mm, because the
   engraving shows two decimals (two pairs must not carry the same label). From ≥ 0,
   To ≥ From, at most 20 pairs (7 engraved pairs take about 3 s, so 20 take about 9 s). A
   core function `clearance_series(start, stop, step)` makes the list, for the panel and for
   scripts.
5. **Default series: 0.00 to 0.10 in 0.02 steps** (6 pairs; owner's choice), the series of
   the M5 prints; the panel shows it before anything is printed, so a user with a less
   accurate printer widens it there. The owner checks it on a second printer (Bambu Lab H2S).
   Rejected: 0.00 to 0.16 (9 pairs).
6. Default thickness stays 3 mm; the field's tooltip says to use the material height of the
   joints (e.g. 3.5 mm for the CD page rib).

## Options considered
1. **Panel with From/To/Step, list stays the stored value** (proposed): one source of truth,
   no file migration; a script's odd list is shown honestly.
2. **New properties `ClearanceFrom`, `ClearanceTo`, `ClearanceStep`; `Clearances` derived**:
   also editable in the property view, but two ways to say the same thing, and old files and
   scripts need a migration.
3. **A dialog only before creation, no editing**: simpler, but misses the owner's second wish
   (edit a coupon directly).

## Consequences
- SPEC FR-60 gets: the command opens a panel where the clearance series (from, to, step),
  thickness, engraving and joint are set before the coupon is made; a double-click edits it.
  The default series changes (decision 5).
- New GUI checklist section; the GUI smoke test drives the panel offscreen.
- `make_coupon` keeps its signature; the default of `clearances` follows decision 5.
