# GUI checklist

Agents cannot see the GUI. `tests/gui_smoke.py` checks the GUI logic offscreen; this list is
what the owner checks by eye. Tick the boxes, note problems below each section, and record the
result in `docs/STATUS.md`. M4 is done when this list is complete on the reference projects
(ROADMAP M4).

First pass: 2026-11-28 (owner, commit 224b3c7). The fixes of 2026-11-29 are marked
**(re-test)**; boxes that passed and did not change stay ticked. Answers to the owner's
questions are marked **Answer**.

## Setup

1. Restart FreeCAD (code changes take effect after a restart; the repo is symlinked into
   `Mod/PuzzleSplit`).
2. Build the test document and open it in FreeCAD:
   ```bash
   flatpak run --command=FreeCADCmd org.freecad.FreeCAD examples/gui_test_document.py
   ```
   → `build/gui_test_document.FCStd` with `CdPage`, `Sign` and `Island`, each with a seam
   sketch `…Seams`, side by side.
3. Open the **property view**, needed in §4, §7 and §8: menu *View ▸ Panels ▸ Property view*
   (or the lower half of the *Combo view*, tab *Model*). Select an object in the tree; its
   properties are on the *Data* tab.
4. Open the **report view** (*View ▸ Panels ▸ Report view*) and keep an eye on the
   **notification area** (the bell/notification button at the right of the status bar).

## 1. Workbench and commands (Q5)

- [x] Workbench *PuzzleSplit* is in the workbench list with its icon.
- [x] Toolbar and menu *PuzzleSplit* show *Split into puzzle pieces* and *Clearance coupon*,
      with icons and tooltips.
- [x] *Split into puzzle pieces* with nothing selected, or only a solid: a message says what to
      select. Nothing is created.

## 2. Create a split (FR-50..52)

Select `Island`, then Ctrl+click `IslandSeams`, then *Split into puzzle pieces*.

- [x] The task panel opens with the boxes *Split*, *Joint*, *Joint placement*, *Seams*,
      *Checks* and *Result*.
- [x] The solid and the sketch are hidden; pieces `PuzzleSplit_01`, `PuzzleSplit_02` are shown.
- [x] The 3D view shows the seam in magenta with its number `0` and an arrow in its direction
      (a circle runs counter-clockwise, seen from the top).
- [x] *Result* says "2 pieces, 0 warnings".
- [x] *OK* closes the panel. In the tree the pieces sit under `PuzzleSplit` (expand it).
- [x] *Edit ▸ Undo* removes the split again and shows `Island` and `IslandSeams`.
      *Redo* brings it back.

## 3. Cancel and bad values

- [x] Create the split again, then *Cancel*: the split and its pieces are gone, `Island` and
      `IslandSeams` are visible again.
- [x] Create it, *OK*. Double-click `PuzzleSplit`: the panel opens. Change *Clearance* to
      0.3 mm, *Apply* (pieces update), then *Cancel*: *Clearance* is 0.15 mm again and the
      pieces look as before.
- [x] **(re-test)** Double-click `PuzzleSplit`, set *Clearance* to 3 mm, *Apply*: a red
      message at the top of the panel says the clearance is too large (below a quarter of the
      joint width, 2 mm for the 8 mm joint), the *Clearance* field is marked red, the pieces do
      not change. *OK* keeps the panel open. Set 0.3 mm, *Apply*: the message and the mark are
      gone.
      **Answer** to "3 mm did not change anything after 0.3 mm, is this expected?": yes,
      3 mm was refused, but before this fix only a red line at the bottom of *Result* said so.
      **result** The 3mm clearance works now as expected by a user: It creates a massive gap between the pieces. Do not know what to make of this.
      **Answer:** that was the `CdPage` split, whose *Width* is 13.5 mm in your saved test
      document. The limit is a quarter of the width, 3.375 mm, so 3 mm is allowed and gives a
      3 mm gap, as it should. With the default 8 mm width it is refused (re-test with
      `Island` if you like).

## 4. Parameters and seam table (FR-22, FR-23)

Split `CdPage` with `CdPageSeams` (two crossing seams, numbers 0 and 1).

- [x] Both seam numbers and arrows are shown; clicking a row in *Seams* draws that seam thicker
      in yellow.
- [x] *Joint type* = Dovetail enables *Dovetail angle* and disables *Neck width*; *None*
      disables the joint fields. *Joints per seam* is only enabled for *Even*.
      Only the fields change; the pieces update on *Apply* (by design: a split can take a few
      seconds to recompute, so the panel does not recompute on every change).
- [x] In the *Seams* table, the columns *Placement* and *Knob side* start with an entry
      "Default (Even)" / "Default (Alternate)": the word in brackets is the split's own
      setting from the boxes above, which the seam uses when you leave "Default". Change
      *Placement* above to *Auto*: the table entries now read "Default (Auto)".
      (First pass: passed; the old wording "Default (…)" was meant as a placeholder.)
- [x] Seam 1: *Knob side* = Right, *Apply*: the knobs of that seam now point to the right of
      its arrow. The property `SeamOptions` reads `1: right`.
- [x] Seam 0: *Placement* = Manual, *Positions* = `60 200`, *Apply*: two joints at about 60
      and 200 mm from the seam's start.
      **Answer** to "shouldn't this be separated by commas?": both work. Spaces, commas and
      semicolons separate positions: `60, 200` is the same as `60 200`. The property keeps
      the short form `0: manual 60 200`. The tooltip of *Positions* now says so.
- [x] *Positions* = `60 foo`, then *OK*: the panel stays open and says what is wrong (now in
      the red message at the top).
- [x] Hovering a label or field shows its tooltip.

## 4b. Joint sketch (M4.5, FR-20, ADR-0022)

Double-click any split. The *Joint* box now has *Reach* (was *Depth*) and *Neck width* (was
*Neck ratio*, converted: 0.5 × 8 mm = 4 mm), and a drawing of the joint below the fields.

- [x] The drawing shows the knob on the seam line (dashed) with Ø (head), *reach* and *neck*
      dimensions; below it a line like "Neck 4.0 mm wide, 0.5 mm long; reach 8 mm."
- [x] Set *Reach* to 12: the drawing grows a long neck while you type ("… 4.2 mm long"); the
      pieces only change on *Apply*.
- [x] **(new, review)** Set *Reach* to 7 (neck width 4): the caption says "No neck: … 5.3 mm
      wide there; the neck width has no effect", and the dimension under the knob reads
      *opening 5.3* instead of *neck 4*.
- [x] **(new, review)** Open a second document (*File ▸ New*), then double-click a split of
      the first document in the tree: the panel of that split opens and the seam numbers are
      drawn in its 3D view.
- [x] **(new, ADR-0023)** The caption ends with "Locks by … mm per side at … mm clearance"
      (defaults: 1.85 mm at 0.15 mm). Raise *Clearance*: the number gets smaller.
- [x] **(new, ADR-0023)** Set *Reach* to 5 (head 8, clearance 0.15): the drawing is replaced by
      "… the knob cannot lock …"; *Apply* refuses it and marks *Reach*.
- [x] Set *Neck width* to 9 (wider than the head): the drawing is replaced by a message; *Apply*
      refuses it with the red message at the top.
- [x] *Joint type* = Dovetail: the drawing shows the trapezoid with its width, angle and reach;
      *Neck width* is disabled.
- [x] The drawing is readable in your theme (light/dark) and does not get cut off at the width
      of your task panel.
- [-] Open a file saved before this change (e.g. your `gui_test_document.FCStd`): the split
      has *Neck width* instead of *Neck ratio* and the pieces look the same as before.
      Owner: could not find an old file; not relevant. Covered headless by
      `tests/test_m45_jigsaw.py` (old split and coupon saved, reopened, same shape).

## 5. Warnings (FR-43)

- [x] *Max. part size* = `100x100`, *Apply*: the pieces turn orange-red, their tree icons get a
      warning triangle, *Result* lists `piece … does not fit …` lines.
- [x] Clicking such a warning selects that piece in the 3D view and the tree.
- [x] Clicking a seam warning (e.g. split `CdPage` with *Placement* = Even to get
      `joint-thin-material`) selects that seam's row in the table.
- [x] *Max. part size* empty, *Apply*: the pieces get their normal colour back.
- [x] Give one warned piece another colour (*Appearance*), then clear the warnings: that piece
      keeps your colour.
      **Answer** to "gave it a colour, then turned 100x100 on and off, it kept its colour. Is
      that right?": yes. A colour you pick yourself is never overwritten; only the warning
      colour is taken away again.
- [x] **(new)** With *Max. part size* = `100x100`, *OK*: a notification "PuzzleSplit: …
      warning(s)" lists the warnings (notification area and report view). Then, without the
      panel, change `MaxPartSize` in the property view to `90x90` and recompute (Ctrl+R): the
      notification comes again. Set it empty and recompute: no notification.
      While the panel is open, no notification is shown (the panel lists the warnings).
      (owner: the popup was gone too fast and the list could not be found again.)
- [x] **(re-test)** The popup now has one short line ("… 3 warning(s). The list is in the
      report view …"). The report view (*View ▸ Panels ▸ Report view*) shows the full list
      with the codes and keeps it. Older popups are also listed when you click the
      notification button at the right end of the status bar.

## 6. Delete, save, reopen (FR-52, ADR-0017, ADR-0019)

- [x] Save, close and reopen the document: the split still nests its pieces, warned pieces are
      still coloured, double-click still opens the panel.
- [x] Delete `PuzzleSplit`: its pieces are deleted too, the solid and the sketch show again.
- [x] **(re-test)** Open a file made without the GUI: run the test suite (or only
      `PS_TESTS='test_m3*'`), then open `build/tests/m3_roundtrip.FCStd`. The pieces nest under
      the split and have the piece icon (not the blue cube); double-click on the split opens
      the panel.
      Fixed: FreeCAD 1.1.4 never sent the "restore finished" signal the first version waited
      for.

## 7. Coupon (FR-60)

Since ADR-0026 the command opens a panel and the default series is 0.00–0.10 (6 pairs);
see §9 *Coupon panel*. The ticks below are from before.

- [x] **(re-test)** With nothing selected, *Clearance coupon*: a `Coupon` with **7** pairs
      (four in the first row, three in the second) appears to the right of the model, values
      `0.00` … `0.30` engraved and readable on both halves of each pair. (0.00 added on your
      wish: the joint exactly as drawn.)
- [x] **(re-test)** Split `Island` with *Joint type* = Dovetail. Select the split in the tree
      **or click one of its pieces in the 3D view**, then *Clearance coupon*: the coupon has
      dovetails of the same size. The report view says
      "Clearance coupon: Dovetail joint 8 mm wide, 8 mm deep, from PuzzleSplit." (or the
      label of your split).
      Cause of the first result: a click in the 3D view selects a piece, and the command only
      accepted the split itself.
      **Proposal**: Clicking on an couon in the Model View in the Puzzle split workbench should open options for the joint, so that you can test it on its own.
- [x] Select the coupon, then in the property view (Setup, step 3), tab *Data*:
      `Engrave` = false removes the numbers; `Clearances` = `[0.1, 0.2]` gives 2 pairs
      (click the field, then the `…` button to edit the list); `Thickness` changes the
      height. Each recomputes in a few seconds at most.
- [x] Export the coupon as STL (*File ▸ Export*) and open it in the slicer: all halves lie flat,
      none touch.

## 8. Reference projects (M4 DoD)

For each project: select the solid, Ctrl+click its seam sketch, *Split into puzzle pieces*,
change nothing in the panel (the defaults: *Placement* = Auto), *OK*. Then look at the pieces
and read *Result* (double-click the split to see the panel again).

- [x] `Sign` with `SignSeams`: the joints sit only in the raised frame, none in the pocket
      in the middle; *Result* says "2 pieces, 0 warnings". Check that the seam numbers,
      arrows and the table look right, as in §2 and §4.
- [x] `CdPage` with `CdPageSeams`: joints in the ribs, no warnings.
      result: joints in the ribs, but too large; can be fixed by adjusting the width.
      (Noted for M4.5/M5: the joint size defaults are calibrated there.)
- [x] Your own CD page model (`CD-Ordner/CD-Ordnerseite.py`) with a seam sketch along the
      widened rib: as for `CdPage`. Note what is confusing or missing.

## 9. M5 changes

### Reach has one name (ADR-0024)

Restart FreeCAD first.

- [x] Open a document saved before 2026-11-29 that has a split or a coupon (e.g.
      `build/gui_test_document.FCStd`, or the document your coupons A/B/C came from). Select the
      split or coupon: in the property view, tab *Data*, group *Joint*, the field is now called
      `JointReach` (no `JointDepth` any more) and has the value it had before (coupon B: 10 mm).
      The pieces look as before.
- [x] Double-click the split: the panel field *Reach* shows the same value.

### Calibrated defaults and the short-neck hint (ADR-0025)

- [ ] Create a new split (any solid and seam sketch): the panel shows *Clearance* 0.02 mm,
      *Width* 6 mm, *Reach* 8 mm, *Neck width* 3 mm. The joint drawing says "Neck 3.0 mm wide,
      2.4 mm long" in the normal text colour.
- [ ] Set *Width* 8 and *Neck width* 4 (the old default): the text under the drawing turns
      orange and ends with "Short neck (under 1.5 mm): may jam in print; use more reach or a
      smaller head." Set *Reach* 10: the hint goes away. *Cancel*.
- [ ] Splits saved before this change keep their values (open `build/gui_test_document.FCStd`
      if it holds a split: *Clearance* and the joint are as before).

### Coupon panel (ADR-0026)

Restart FreeCAD first.

- [ ] With nothing selected, *Clearance coupon*: the task panel opens **at once**, with the
      boxes *Joint* (with the joint drawing), *Clearances* (*From* 0.00, *To* 0.10, *Step*
      0.02, below: "6 pairs: 0.00, 0.02, …") and *Coupon* (*Thickness*, *Engrave*; status
      "Not made yet: Apply or OK makes the pairs."). Nothing is shown in the 3D view yet.
- [ ] Set *To* 0.20, *Step* 0.05, *Thickness* 3.5 mm: the line below the fields says
      "5 pairs: 0.00, 0.05, 0.10, 0.15, 0.20". *Apply*: now the coupon is made, to the right
      of the model, with 5 pairs, 3.5 mm high; the view zooms to fit; the status line says how
      long it took.
- [ ] Set *Step* 0.01 and *To* 0.50, *Apply*: a red message at the top says 51 pairs are too
      many, *Step* is marked, the coupon does not change. Set *Step* 0.05 again.
- [ ] Set *Width* 8 and *Neck width* 4: the text under the joint drawing turns orange
      ("Short neck"). Set them back to 6 and 3. *OK* closes the panel.
- [ ] Double-click the coupon: the panel shows 0.00 / 0.20 / 0.05 and 3.5 mm. Change
      *Thickness*, *Apply*, then *Cancel*: the coupon is as before. Right-click the coupon:
      the menu has *Edit coupon*.
- [ ] *Clearance coupon* again, then *Cancel* right away: the new coupon is gone.
- [ ] Select a split (or click one of its pieces), *Clearance coupon*: the panel shows that
      split's joint. *OK* without *Apply*: the coupon is made and the panel closes.
- [ ] Your workflow: make one coupon for a test series, then change it in the panel for the
      next variant instead of making a new one. Note what is still awkward.

## Notes

- "It is not clear what *neck ratio* does: put it to 0.1, nothing changed." → Done in
  M4.5 (§4b): *neck width* in mm, and the panel shows a sketch of the joint with the
  resulting neck length. With reach = head diameter (the defaults) the neck is only 0.5 mm
  long whatever its width; more reach gives a visible neck
  ([ADR-0022](adr/0022-jigsaw-neck-parameters.md)).
- "Auto split in equal parts should be an option." → Planned as the seam grid command
  (ADR-0021, accepted, after M5): it draws an editable sketch with evenly spaced seams for a
  given bed size.
(problems, ideas)
