# GUI checklist

Agents cannot see the GUI. `tests/gui_smoke.py` checks the GUI logic offscreen; this list is
what the owner checks by eye. Tick the boxes, note problems below each section, and record the
result in `docs/STATUS.md`. M4 is done when this list is complete on the reference projects
(ROADMAP M4).

## Setup

1. Restart FreeCAD (code changes take effect after a restart; the repo is symlinked into
   `Mod/PuzzleSplit`).
2. Build the test document and open it in FreeCAD:
   ```bash
   flatpak run --command=FreeCADCmd org.freecad.FreeCAD examples/gui_test_document.py
   ```
   → `build/gui_test_document.FCStd` with `CdPage`, `Sign` and `Island`, each with a seam
   sketch `…Seams`, side by side.

## 1. Workbench and commands (Q5)

- [x] Workbench *PuzzleSplit* is in the workbench list with its icon.
- [x] Toolbar and menu *PuzzleSplit* show *Split into puzzle pieces* and *Clearance coupon*,
      with icons and tooltips.
      Result: There should also be one coupon with 0.00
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

## 3. Cancel

- [x] Create the split again, then *Cancel*: the split and its pieces are gone, `Island` and
      `IslandSeams` are visible again.
- [x] Create it, *OK*. Double-click `PuzzleSplit`: the panel opens. Change *Clearance* to
      0.3 mm, *Apply* (pieces update), then *Cancel*: *Clearance* is 0.15 mm again and the
      pieces look as before.
      result: Tested also with 3mm, which did not change anything after 0.3mm, is this expected?

## 4. Parameters and seam table (FR-22, FR-23)

Split `CdPage` with `CdPageSeams` (two crossing seams, numbers 0 and 1).

- [x] Both seam numbers and arrows are shown; clicking a row in *Seams* draws that seam thicker
      in yellow.
- [x] *Joint type* = Dovetail enables *Dovetail angle* and disables *Neck ratio*; *None*
      disables the joint fields. *Joints per seam* is only enabled for *Even*.
      result: Does not update the preview, when selected, but does redner it with apply
- [0] The first entry of *Placement* and *Knob side* in the table reads "Default (…)" with the
      split's current value, and follows when the value above changes.
      result: It reads Default, but without the value:
      Playcement reads Default (Even) and Knobside reads Default (Alternate)  
- [x] Seam 1: *Knob side* = Right, *Apply*: the knobs of that seam now point to the right of
      its arrow. The property `SeamOptions` reads `1: right`.
- [x] Seam 0: *Placement* = Manual, *Positions* = `60 200`, *Apply*: two joints at about 60
      and 200 mm from the seam's start.
      question: Shouldnt this be seperated by commas?
- [x] *Positions* = `60 foo`, then *OK*: the panel stays open and says what is wrong.
- [x] Hovering a label or field shows its tooltip.

## 5. Warnings (FR-43)

- [x] *Max. part size* = `100x100`, *Apply*: the pieces turn orange-red, their tree icons get a
      warning triangle, *Result* lists `piece … does not fit …` lines.
- [x] Clicking such a warning selects that piece in the 3D view and the tree.
- [x] Clicking a seam warning (e.g. split `CdPage` with *Placement* = Even to get
      `joint-thin-material`) selects that seam's row in the table.
- [x] *Max. part size* empty, *Apply*: the pieces get their normal colour back.
- [x] Give one warned piece another colour (*Appearance*), then clear the warnings: that piece
      keeps your colour.
      result: gave it color, then turned 100x100 max size on and off, kept its color. Is that right?

## 6. Delete, save, reopen (FR-52, ADR-0017, ADR-0019)

- [x] Save, close and reopen the document: the split still nests its pieces, warned pieces are
      still coloured, double-click still opens the panel.
- [x] Delete `PuzzleSplit`: its pieces are deleted too, the solid and the sketch show again.
- [ ] Open a file made without the GUI (`build/tests/m3_roundtrip.FCStd` after a test run):
      the pieces nest under the split and have the piece icon.
      result: it does not open the tool for puzzle split and they hav the blue cube as icon

## 7. Coupon (FR-60)

- [x] With nothing selected, *Clearance coupon*: a `Coupon` with 6 pairs appears to the right
      of the model, values `0.05` … `0.30` engraved and readable on both halves of each pair.
- [0] Select a split with *Joint type* = Dovetail, then *Clearance coupon*: the coupon has
      dovetails of the same size.
      result: Still jigsaw
- [0] In the property editor: `Engrave` = false removes the numbers; `Clearances` =
      `[0.1, 0.2]` gives 2 pairs; `Thickness` changes the height. Each recomputes in a few
      seconds at most.
      How do i get to the property window?
- [x] Export the coupon as STL (*File ▸ Export*) and open it in the slicer: all halves lie flat,
      none touch.

## 8. Reference projects (M4 DoD)

- [0] `Sign` with `SignSeams`, defaults (*Auto*): joints only in the frame, no warnings, the
      panel shows everything above correctly.
      result: did not test instructions not clear
- [0] `CdPage` with `CdPageSeams`, defaults: joints in the ribs, no warnings.
      result: joints in the ribs, but too large. can be fixed by adjusting the width. no warnings
- [ ] Your own CD page model (`CD-Ordner/CD-Ordnerseite.py`) with a seam sketch along the
      widened rib: the same as above. Note what is confusing or missing.

## Notes
- It is not clear, what "neck ratio" does: Put it to 0.1, nothing changed 
- Auto split in euqal parts should be an option.
(problems, ideas)
