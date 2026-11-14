# Prior art (researched 2026-11-14)

Summary: there are many **mesh-based** splitters, most of them young single-author browser
tools. **No FreeCAD workbench** automates splitting with jigsaw or dovetail joints. The gap
PuzzleSplit fills is BRep + parametric + feature-aware, inside FreeCAD.

| Tool | Type | Joints | Notes |
|---|---|---|---|
| [PrusaSlicer Cut tool](https://help.prusa3d.com/article/cut-tool_1779) | Slicer | Plug, dowel, snap; one dovetail per cut | Multiple dovetails: [#13544](https://github.com/prusa3d/PrusaSlicer/issues/13544) closed as not planned. Sequential dovetail bug [#15227](https://github.com/prusa3d/PrusaSlicer/issues/15227). Overhang complaint [#13145](https://github.com/prusa3d/PrusaSlicer/issues/13145). Bambu Studio and Orca are similar. |
| [plate-splitter](https://github.com/mudmin/plate-splitter) | Browser, JS, MIT | Dovetail, puzzle knob, butterfly key, straight | Made for flat plates. Auto cuts by bed size, draggable cuts, clearance, fit check. Uses manifold-3d. |
| [CutLine3d](https://github.com/anelcelik/CutLine3d) | Browser, JS, MIT | Dovetail, dowel, snap, thread, magnets, puzzle, jigsaw | Clearance test print, glue groove, seam bevel, 3MF output. |
| [stl_slicer](https://github.com/jjshoots/stl_slicer) | Python + web, manifold3d | Dowel, hexpin, tab, tongue, dovetail, jigsaw, magnet | Has a CLI; axis-aligned grid; no mesh repair. |
| [MagnusPetursson/splitter](https://github.com/MagnusPetursson/splitter) | Go→WASM + Manifold | Pins, magnets, finger, sliding dovetail | BSP search for the fewest parts. |
| [PrintSplitWeb](https://github.com/printsplit/PrintSplitWeb) | Browser, MIT | Pin holes | |
| [3D Splitter](https://www.3dsplitter.com/) | Browser | Alignment holes, dovetail/puzzle | Beta; license unknown. |
| [splicestl.com](https://splicestl.com/) | Browser | Flat, wave, zigzag, sawtooth, brick, pyramid, jigsaw | License unknown. |
| [BOSL2 `partition()`](https://github.com/BelfrySCAD/BOSL2/wiki/partitions.scad) | OpenSCAD library | jigsaw, dovetail, hammerhead, finger, comb, sinewave, … | A good reference for joint profile shapes. Check the license before porting. |
| [Manual FreeCAD workflow (R. Smith)](https://rsmith.home.xs4all.nl/3d-printing/splitting-up-parts-for-3d-printing.html) | Tutorial | Hand-drawn dovetails | Sketch → extrude → Part ▸ Split ▸ Slice apart. |
| [Pinsert](https://github.com/chrishuck/Pinsert) | FreeCAD macro | Alignment pin holes | Pins only. |

## Lessons taken from them
- A clearance test print is expected by users (CutLine3d) → FR-60.
- Joints that are too close to edges or holes must be flagged (plate-splitter colours them red)
  → FR-41/43.
- Butterfly keys make both sides symmetric and avoid weak male tabs → FR-27 (later).
- Slicer dovetails create overhangs. This does not apply to us: 2.5D joints are vertical
  extrusions (ADR-0002).
