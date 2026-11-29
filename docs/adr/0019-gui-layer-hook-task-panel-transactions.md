# ADR-0019: GUI layer: view providers through a hook, task panel in one transaction

- Status: Accepted (2026-11-29; command names and panel scope chosen by the owner on 2026-11-20)
- Date: 2026-11-20
- Deciders: Claude (proposal), Paul Baier (command names, panel scope)
- Related: SPEC FR-22, FR-23, FR-43, FR-60, NFR-03, NFR-07, Q5; ADR-0006, ADR-0017, ADR-0018

## Context
M4 adds the GUI. Three things need a decision:

1. The split creates its pieces while it recomputes, inside the feature layer (ADR-0017). The
   pieces need view providers (icon, warning colour, nesting under the split), but the feature
   layer must not import the GUI (ADR-0006, NFR-03).
2. Editing a split in a task panel changes several properties and recomputes, maybe several
   times (*Apply*). *Cancel* must bring everything back, including pieces that were created
   or removed in between. For a new split, *Cancel* must remove it and show its inputs again.
3. SPEC Q5 asked for the names and icons in the UI.

Measured in FreeCAD 1.1.4 (offscreen GUI, 2026-11-20):
- `ViewObject.ShapeColor` still works as an alias of `ShapeAppearance`.
- A view provider can be set on an object created inside a recompute.
- Leaving edit mode (`resetEdit`) commits the open transaction. To cancel, the transaction must
  be aborted *before* leaving edit mode.

## Decision
1. **Hook instead of import.** `puzzlesplit/feature/hooks.py` keeps a list of callbacks.
   `make_split`, `make_coupon` and the piece sync call `hooks.created(obj)` for every new
   object. `puzzlesplit/gui/viewproviders.py` registers its `attach` there when it is imported;
   `InitGui.py` imports it at startup, so objects made from the Python console get their view
   providers too. A failing callback is reported and never stops a recompute. Documents saved
   without the GUI get the view providers when they are opened: a document observer attaches
   them on `slotActivateDocument`, which FreeCAD sends after all objects of an opened document
   are restored. (FreeCAD 1.1.4 never calls `slotFinishRestoreDocument` on Python observers;
   the first version relied on it and the owner's test found the blue default icons.)
   FreeCAD does not call `attach` when a proxy is set on an existing view provider, so the
   view providers call it themselves.
2. **View providers.** The split nests its pieces in the tree (`claimChildren`) and opens the
   task panel on double-click. A piece with warnings is drawn in a warning colour and gets a
   warning icon (FR-43); the colour it had before comes back when the warnings are gone, unless
   the user picked another colour in between. Class and module names are stored in files: never
   rename them.
   **Notification (owner, 2026-11-29):** whenever a recompute leaves a split with warnings,
   a notification in FreeCAD's notification area lists them, also when the split was changed
   in the property editor and no panel is open. Without warnings, nothing is shown. Only piece
   warnings colour pieces; seam and joint warnings have no colour, so without the
   notification they would be invisible outside the panel.
   Implementation: the feature layer calls `hooks.recomputed(split)` at the end of every
   successful `execute`; the GUI writes one short line to the notification area
   (`Console.PrintUserWarning`: split label, number of warnings, where to read them) and the
   full list with the warning codes to the report view (`Console.PrintWarning`). The popup
   disappears after a few seconds and user warnings do not appear in the report view, so the
   first version (the whole list in the popup only) could not be read again (owner,
   2026-11-29). While the
   split's panel is open, the panel lists the warnings and no notification is shown; *OK*
   shows one if warnings are left.
3. **One transaction per panel.** Editing opens a transaction *Edit split*; the Split command
   opens *Create split* before creating the split. *Apply* writes the panel and recomputes;
   *OK* applies, commits and closes; *Cancel* aborts the transaction, then closes, and for a new
   split restores the inputs' visibility. Bad input in the panel (e.g. unreadable positions)
   keeps it open with a message.
   **Checked before writing (owner's test, 2026-11-29):** *Apply* and *OK* first check all
   values like the split would (`SplitParams.validated`, which names the field at fault in
   `ParamError.field`). A bad value (e.g. a clearance of 3 mm for an 8 mm joint) writes
   nothing; a red message at the top of the panel says why and the field is marked. Before,
   the recompute failed, the pieces kept the last good result and only a red line at the
   bottom of the panel told so. If a recompute still fails (e.g. a geometry error), the same
   message appears and *OK* keeps the panel open; *Cancel* goes back.
4. **Panel content (owner's choice: "basic").** All parameters of SPEC §7, grouped like the
   property editor; `SeamOptions` as a table with one row per seam (placement, knob side,
   positions as text); the result: piece count, error or warnings. Clicking a warning selects
   its piece, or its seam row. While the panel is open, the 3D view shows every seam's number
   and an arrow in its direction (not stored in the document). Picking joint positions in the
   3D view is left for later.
5. **Names (Q5, owner's choice).** Two commands in toolbar and menu: *Split into puzzle pieces*
   (`PuzzleSplit_Split`; select the solid and the seam sketches first) and *Clearance coupon*
   (`PuzzleSplit_Coupon`). Editing is by double-click or the context menu. Own simple SVG icons
   in the style of the workbench icon. All UI strings carry Qt translation markers (NFR-07).

## Options considered
1. **Hook in the feature layer** — keeps ADR-0006, testable headless. Chosen.
2. **`if App.GuiUp: import gui…` in the feature layer** — common in FreeCAD addons, but breaks
   ADR-0006 and `tests/test_layering.py`. Rejected.
3. **A document observer in the GUI that watches for new objects** — no change in the feature
   layer, but the proxy is set after the object is created, so the observer would have to
   guess when an object is complete. Rejected.

For the panel: one transaction for the whole panel (chosen) against undoing single *Apply*
steps; FreeCAD's own task panels (Pad, Pocket) behave the same way.

## Consequences
- `InitGui.py` imports `Part` and the feature layer at startup (small start-up cost).
- The seam overlay and the warning colours cannot be checked by the automated tests;
  `tests/gui_smoke.py` checks the logic offscreen and `docs/testing-gui.md` lists what the
  owner checks by eye.
- Warnings are still stored as text (`[code] message`). The panel finds the seam or piece of
  a warning from the start of its message (`seam 2: …`, `piece 3 …`, `SplitWarning.parse`);
  a test checks this for every warning the reference cases produce. New warning messages
  about a seam or piece must keep that form.
