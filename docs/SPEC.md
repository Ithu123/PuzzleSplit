# PuzzleSplit — Specification

Status: **Draft v0.11** · Last updated: 2026-11-29 · Owner: Paul Baier

This document defines **what** PuzzleSplit does. **Why** a decision was made lives in
[`adr/`](adr/README.md). **Where we are** lives in [`STATUS.md`](STATUS.md). **What comes next**
lives in [`ROADMAP.md`](ROADMAP.md).

Requirement IDs (`FR-…`, `NFR-…`) are stable. Never renumber them. Mark dropped requirements as
*withdrawn* instead of deleting them. Tests and commits reference these IDs.

Priorities: **MUST** = MVP · **SHOULD** = planned after MVP · **COULD** = idea, not scheduled.

---

## 1. Problem

Hobby 3D printers have small beds (e.g. 250 × 210 mm, 180 × 180 mm). Flat objects such as
signs, panels, binder inserts and trays are often larger than the bed. Today the user has three
options, and none of them works well:

- **Slicer cut tools** (PrusaSlicer, Bambu Studio, Orca) cut with one plane and allow only one
  dovetail per cut. There is no free-form seam, and they know nothing about the model's features.
- **Browser mesh splitters** (plate-splitter, CutLine3d, …) work on STL. They are not
  parametric, know nothing about the CAD model, and add a round trip out of the CAD tool.
- **Manual FreeCAD work**: sketch → extrude → *Part ▸ Split ▸ Slice apart*. Each joint is
  modelled by hand, and clearance has to be handled by hand too. It breaks when the model changes.

See [`research/prior-art.md`](research/prior-art.md).

## 2. Goal

A **FreeCAD workbench** that splits a finished, plate-like solid into interlocking pieces along
seams the user draws. Each piece prints on its own and the pieces fit back together. The split is
**parametric**: when the model or the seam sketch changes, the pieces recompute.

> One sentence: *Select solid + seam sketch → get puzzle pieces with correct clearance and
> warnings where the result will be weak.*

## 3. Scope

### In scope
- Plate-like (2.5D) solids: a dominant plane, called the *plate plane*. Seams cut
  perpendicular to it ([ADR-0002](adr/0002-scope-plate-like-solids-only.md)).
- Input: FreeCAD BRep solids only ([ADR-0003](adr/0003-input-brep-solids-only.md)).
- Seams defined by user sketches, which may be straight, polyline or curved
  ([ADR-0004](adr/0004-user-drawn-seams-printer-agnostic.md)).
- Interlocking joints placed along seams, preferably in thick material
  ([ADR-0007](adr/0007-joint-placement-by-material-height.md)).
- Validation with warnings instead of automatic feature avoidance
  ([ADR-0008](adr/0008-validate-and-warn-no-auto-avoidance.md)).
- A generator for clearance test coupons.
- Usable from scripts (`FreeCADCmd`, headless) and from the GUI.

### Out of scope (non-goals)
| Non-goal | Why |
|---|---|
| Mesh/STL input | Other tools do this well already; BRep is our advantage. |
| Cuts that are not perpendicular to the plate plane; curved/3D parts | 2.5D keeps geometry robust; this may be revisited by a new ADR. |
| Printer profiles, bed presets, auto-arranging on build plates | Printer-agnostic; the slicer arranges. |
| Export (STL/3MF/STEP) | FreeCAD already exports selected objects ([ADR-0009](adr/0009-output-objects-no-export.md)). |
| Automatic seam routing | Research-level problem; the user draws seams. |
| Automatic seams inside the split (e.g. a grid from a max size) | The seams must follow the design (ribs, letters); the user draws them. A max size is only checked. A grid may be *suggested* as an editable sketch (FR-08, [ADR-0021](adr/0021-seam-grid-suggestion-sketch.md)). |

## 4. Glossary

| Term | Meaning |
|---|---|
| **Base solid** | The finished solid that is split. Any FreeCAD object with a valid `Shape` containing ≥ 1 solid. |
| **Plate plane** | The plane the plate lies in. Defined by the seam sketch's placement. Its normal is the *split direction*. |
| **Seam** | A wire in a seam sketch along which the solid is divided. It is open (crossing the outline) or closed (cutting out an island). |
| **Region** | A 2D face in the plate plane bounded by seams and the outer bounding box. 1 region → 1 piece. |
| **Piece** | Result solid = base solid ∩ extruded (shrunk) region. |
| **Joint** | Interlocking 2D profile (e.g. jigsaw knob, dovetail) inserted into a seam. It protrudes from the *male* side into the *female* side. |
| **Knob** | The protruding part of a joint. It belongs to the *male* piece. |
| **Socket** | The matching recess in the neighbouring (*female*) piece that takes the knob, with `Clearance` all round. Every joint is one knob plus one socket. |
| **Joint footprint** | The 2D area a joint occupies (knob plus surrounding socket wall). |
| **Material height** | The local extent of the base solid along the split direction inside a joint footprint. |
| **Clearance** | The gap width between two mating faces after splitting (not per side). |
| **Butt section** | A part of a seam without joints: a plain straight or curved gap. |
| **Open / closed seam** | An open seam has two ends; it runs across the part or ends on another seam. A closed seam returns to its start (circle, closed polyline) and cuts out an island. |
| **Seam direction** | Every seam runs from a start to an end. A single line or arc runs the way it was drawn in the Sketcher (first point → second point). For a chain of edges, the edge drawn first decides. Closed seams always run counter-clockwise, seen from the front of the sketch. The direction defines *position along the seam* and *left/right* ([ADR-0015](adr/0015-seam-topology-and-open-ends.md), [ADR-0016](adr/0016-joint-sides-at-junctions-and-closed-seams.md)). |
| **Position along the seam** (`u`) | Distance in mm from the seam's start, measured along the seam (also around curves). |
| **Joint side** (`FlipSide`) | Where the knob points, seen when walking along the seam direction and looking at the sketch from the front: *left*, *right*, or *alternate* (left, right, left, …). |
| **Placement mode** | How joints are spread along a seam (FR-22): *Auto*, *Even* or *Manual*. |
| **Auto** (placement) | The program measures the material height along the seam and places joints only where the whole footprint has at least `MinJointHeight` (e.g. in a rib or frame), about one per `JointPitch`. Elsewhere the seam stays a butt section. Default. |
| **Even** (placement) | `JointCount` joints, or one per `JointPitch`, spread evenly over the seam, regardless of the material height. Joints in thin material are kept and reported (FR-41). Only a joint whose width would hang over a hole or gap in the seam (no material on the seam line somewhere within `JointWidth`) is left out and reported (`joint-dropped-no-material`). |
| **Manual** (placement) | The user gives the joint positions (mm along the seam, or points). They are used exactly as given and only checked. |
| **Junction** | A point where seams meet: *X* (two seams cross) or *T* (a seam ends on another seam). |
| **Corner** | A point where a seam changes direction abruptly (by more than 20°), e.g. a polyline vertex. |
| **Exclusion zone** | A stretch around a junction or corner where no joint is placed (FR-25). |
| **Continuation** | The straight extension of a free seam end beyond the part, added internally so the seam divides everything ([ADR-0015](adr/0015-seam-topology-and-open-ends.md)). |
| **Row** | A line parallel to the seam at a fixed distance, along which the material height is measured ([ADR-0014](adr/0014-material-height-by-row-sections.md)). |
| **Coupon** | A small test print to find the clearance that fits a printer: several pairs of small plates, each pair joined by one joint of the chosen type, each pair with another clearance (FR-60, [ADR-0020](adr/0020-coupon-as-parametric-object.md)). The user prints it, tries the pairs and uses the smallest clearance that still assembles. |

## 5. Functional requirements

### 5.1 Input and setup
- **FR-01 MUST** Accept one base object whose shape contains ≥ 1 valid solid. Reject meshes,
  invalid shapes, and shells without solids, with a clear message.
- **FR-02 MUST** Accept one or more seam sketches. All of them must share the same plate plane,
  within tolerance; otherwise reject with a message.
- **FR-03 MUST** Treat each connected wire in a seam sketch as one seam. Open seams must cross the
  outline of the base solid's projection or end on another seam (T-junction). Closed seams cut out
  islands. Construction geometry is ignored. An end exactly on the outline (e.g. snapped to
  external geometry) counts as outside. Free ends are continued straight along their end
  tangent; that continuation must not cut the part again
  ([ADR-0015](adr/0015-seam-topology-and-open-ends.md)).
- **FR-04 MUST** Support straight lines, polylines, arcs and B-splines in seams.
- **FR-05 MUST** Support several seams, including crossing seams (X and T junctions).
- **FR-06 MUST** Work with any orientation of the plate plane (not just XY).
- **FR-07 MUST** If no large planar face of the base solid is parallel to the seam sketch
  plane, emit a warning and compute anyway. Cuts always run perpendicular to the sketch.
- **FR-08 SHOULD** Provide a command that creates a seam sketch with an even grid of straight
  lines for a selected solid, from a bed size, so that every cell plus room for knobs fits
  the bed. The sketch is an ordinary sketch the user edits before splitting; it is attached
  to the plane of the solid's largest planar face, its lines carry distance constraints, and
  the solid is shown transparent while it is edited (switchable, on by default)
  ([ADR-0021](adr/0021-seam-grid-suggestion-sketch.md)).

### 5.2 Splitting
- **FR-10 MUST** Produce one piece per region that intersects the base solid. Regions that
  produce no material are dropped silently.
- **FR-11 MUST** Apply the clearance so that mating faces of adjacent pieces are exactly
  `Clearance` apart, along butt sections and joints alike (tolerance ≤ 0.01 mm).
- **FR-12 MUST** Cut each piece through the full extent of the base solid along the split
  direction. No partial-depth cuts.
- **FR-13 MUST** Keep each piece in its assembled position, in the base solid's coordinates.
- **FR-14 SHOULD** Name pieces predictably and stably (`<split label>_01` …), and keep the
  numbering stable when parameters change but the topology of regions does not
  ([ADR-0017](adr/0017-pieces-as-own-objects-owned-by-the-split.md)).
  Pieces are numbered in reading order of the regions without joints: bottom to top, then
  left to right, in the sketch plane.

### 5.3 Joints
- **FR-20 MUST** Provide the joint types **Jigsaw knob** and **Dovetail**. Both are parameterised
  2D profiles: jigsaw by head diameter, reach and neck width; dovetail by width, reach and
  angle ([ADR-0022](adr/0022-jigsaw-neck-parameters.md)). No corner radius for now: with a
  neck long enough the joint works, though its neck corners still stick most; revisited after
  a few real projects. The task panel points out a jigsaw neck shorter than 1.5 mm
  ([ADR-0025](adr/0025-calibrated-defaults-m5.md)).
- **FR-21 MUST** Orient each joint along the local seam normal, so that joints work on curved
  seams.
- **FR-22 MUST** Offer placement modes per seam:
  - *Auto*: joints prefer thick material, see FR-24.
  - *Even*: N joints or a pitch.
  - *Manual*: positions given as points or parameters along the seam.
- **FR-23 MUST** Let the user flip the male/female side per seam. Default: alternate along the
  seam.
- **FR-24 MUST** In *Auto* mode, sample the material height along the seam. Place joints only
  where the whole joint footprint has material height ≥ `MinJointHeight` (default 2.0 mm). Where
  no such place exists, leave a butt section and emit a warning (FR-41): one warning per stretch
  between junctions that gets no joint at all
  ([ADR-0014](adr/0014-material-height-by-row-sections.md)).
- **FR-25 MUST** Keep joints a minimum distance away from seam ends, junctions and other joints
  (`JointMargin`). The ends of an open seam are where its material begins and ends. A gap
  inside a seam (a hole the seam crosses, or where a closed seam runs outside the part) is not
  a seam end, and `JointMargin` does not apply there: *Auto* keeps the joint footprint clear of
  it (`JointWidth/2 + MinWall`, [ADR-0014](adr/0014-material-height-by-row-sections.md)),
  *Even* leaves out a joint that would hang over it, and FR-41 reports *Manual* joints that
  reach into it.
- **FR-26 SHOULD** Add an optional glue groove along butt sections.
- **FR-27 COULD** Add further joint types: butterfly key (separate key pieces), lap/step joint,
  dowel holes.

### 5.4 Validation and warnings
- **FR-40 MUST** Check every piece: valid shape, exactly one solid, no sliver solids
  (volume < `MinPieceVolume`).
- **FR-41 MUST** Warn when a joint or its footprint:
  - intersects a hole, edge or cavity of the base solid,
  - lies in material thinner than `MinJointHeight`,
  - leaves a wall thinner than `MinWall` around the socket.
- **FR-42 MUST** If `MaxPartSize` (X × Y, optional, empty = off) is set, warn about every piece
  whose smallest-area bounding rectangle in the plate plane does not fit, in any rotation.
- **FR-43 MUST** Expose warnings both as data (a property readable from scripts) and in the GUI
  (task panel list, pieces coloured in the 3D view). Every warning has a code from the table
  below, a message for humans, and the index of the seam or piece it is about.
- **FR-44 MUST NOT** Move seams or joints automatically to avoid features
  ([ADR-0008](adr/0008-validate-and-warn-no-auto-avoidance.md)). Warnings may suggest a shift.

**Warning codes.** Codes are stable: a code is never renamed or given another meaning; new
codes may be added. Warnings never stop the split. Input that cannot be split at all (FR-01,
FR-02, FR-03, overlapping seams, invalid *Manual* positions, unreadable `SeamOptions`) raises an
error instead. Each
joint gets at most one joint warning: the first that applies, in the order of the table.
`tests/test_warning_codes.py` checks that this table and the code agree.

| Code | About | Raised when | Req. |
|---|---|---|---|
| `plane-not-parallel` | — | The part's largest flat face is not parallel to the seam sketch, or the part has no flat face. | FR-07 |
| `seam-no-material` | seam | The seam does not cut the part anywhere. | FR-03 |
| `seam-options-unmatched` | seam | A `SeamOptions` line matches no seam: its seam was deleted or moved by more than 20 mm, or the number does not exist. The line is switched off (commented out). | FR-22, FR-23 |
| `butt-section` | seam | *Auto*: a stretch of seam between junctions has material but got no joint, because nowhere is the whole footprint at least `MinJointHeight` high. | FR-24 |
| `joints-reduced` | seam | *Even*: fewer joints fit than requested, or none (the seam stays a butt seam). | FR-22, FR-25 |
| `joint-dropped-no-material` | seam | *Even*: a joint would hang over a hole or gap in the seam and is left out. | FR-22 |
| `manual-no-positions` | seam | *Manual* placement without positions; the seam stays a butt seam. | FR-22 |
| `joint-margin` | seam | *Manual*: a joint is closer than `JointMargin` to another joint, or inside the exclusion zone of a junction, a corner or a seam end. The joint is kept. | FR-25 |
| `joint-hits-feature` | seam | The knob area has no material somewhere (hole, edge, cavity). | FR-41 |
| `joint-thin-material` | seam | The knob area is lower than `MinJointHeight` somewhere. | FR-41 |
| `joint-thin-wall` | seam | The `MinWall` band around the knob is missing or lower than `MinJointHeight` somewhere. | FR-41 |
| `piece-invalid` | piece | The piece's geometry is invalid. | FR-40 |
| `piece-multiple-solids` | piece | The piece consists of several separate solids. | FR-40 |
| `piece-sliver` | piece | The piece's volume is below `MinPieceVolume`. | FR-40 |
| `piece-too-large` | piece | The piece does not fit `MaxPartSize` in any rotation. | FR-42 |

### 5.5 Parametric object and output
- **FR-50 MUST** Implement the split as a parametric document object (`PuzzleSplit::Split`,
  FeaturePython). It links the base object and the seam sketches and holds all parameters as
  properties (§7). It recomputes when an input changes. Settings for single seams are lines
  in `SeamOptions` that follow their seam when seams are renumbered
  ([ADR-0018](adr/0018-per-seam-settings-as-text-with-anchors.md)).
- **FR-51 MUST** Make every piece available as its own document object, linked to the split
  object, so that FreeCAD's normal export and selection work on single pieces
  ([ADR-0009](adr/0009-output-objects-no-export.md),
  [ADR-0017](adr/0017-pieces-as-own-objects-owned-by-the-split.md)). The split creates and
  removes piece objects when the number of pieces changes.
- **FR-52 MUST** Hide the base object and the seam sketches after a split is created; restore
  them when it is deleted.
- **FR-53 SHOULD** Provide an *exploded view* toggle that spreads the pieces apart for
  inspection, without changing their placement for export.
- **FR-54 COULD** Engrave piece IDs and orientation marks on the underside of each piece.

### 5.6 Test coupon
- **FR-60 MUST** Provide a command and a script function that create coupon pieces for a chosen
  joint type and parameters at a series of clearances (default 0.00 to 0.10 mm in 0.02 mm steps;
  0.00 is the joint exactly as drawn, owner's wish 2026-11-29).
  Optionally (on by default), each pair carries its clearance value, engraved on both halves
  ([ADR-0020](adr/0020-coupon-as-parametric-object.md)). The command opens a task panel where
  the joint (with its drawing), the series (from, to, step; at least 0.01 mm, at most 20
  pairs), the thickness and the engraving are set before the coupon is kept; a double-click on
  a coupon opens the same panel ([ADR-0026](adr/0026-coupon-task-panel.md)).

### 5.7 Scripting API
- **FR-70 MUST** Make all functionality reachable from Python without the GUI:
  ```python
  import puzzlesplit
  split = puzzlesplit.make_split(base, [seam_sketch], clearance=0.15,
                                 joint="jigsaw", placement="auto")
  doc.recompute()
  split.Warnings          # list[str], "[code] message"
  split.Pieces            # list of piece objects; piece.Warnings: warnings about that piece
  coupon = puzzlesplit.make_coupon(doc, like=split)   # FR-60
  ```
- **FR-71 MUST** Provide a pure-geometry function that has no document side effects
  (`puzzlesplit.core.split_shape(shape, seams, params) -> SplitResult`).

## 6. Non-functional requirements

- **NFR-01 Platform**: FreeCAD ≥ 1.1 on Linux, Windows and macOS
  ([ADR-0010](adr/0010-freecad-version-and-language.md)). Development reference: FreeCAD 1.1.4
  flatpak.
- **NFR-02 Dependencies**: no third-party Python packages. Only FreeCAD, Part, Sketcher, PySide
  (GUI layer) and the stdlib.
- **NFR-03 Layering**: the `core` package must not import `FreeCADGui` or `PySide`
  ([ADR-0006](adr/0006-layered-architecture.md)).
- **NFR-04 Robustness**: no OCC boolean between faces that coincide by construction. Pieces are
  made by intersecting with regions that overlap the solid's faces generously
  ([ADR-0005](adr/0005-geometry-via-shrunk-region-extrusion.md)).
- **NFR-05 Performance**: a 300 × 230 mm plate with 1 seam and 6 joints recomputes in < 5 s on a
  typical desktop. A 3 × 3 grid of seams recomputes in < 30 s.
- **NFR-06 Testability**: every MUST requirement has at least one headless test, run with
  `FreeCADCmd` ([ADR-0011](adr/0011-testing-strategy.md)).
- **NFR-07 Language**: code, docs, UI strings and commit messages are in English. The UI is
  translatable (Qt translation markers) from the start.
- **NFR-08 License and hosting**: MIT ([ADR-0012](adr/0012-hosting-and-license.md)). Every
  source file carries an SPDX header. Hosted on GitHub. AI-assisted development is disclosed
  in the README ([ADR-0013](adr/0013-hosting-on-github-ai-disclosure.md)).
- **NFR-09 Distribution**: installable through FreeCAD's Addon Manager (`package.xml`).

## 7. Parameters (initial defaults)

Property names as on the split object; the Python API (`SplitParams`, `make_split`) uses the
snake_case field names in brackets.

| Property | Default | Notes |
|---|---|---|
| `Clearance` (`clearance`) | 0.02 mm | Gap between mating faces. Calibrate with a coupon; 0.02 mm is the owner's MK4S ([ADR-0025](adr/0025-calibrated-defaults-m5.md)). |
| `JointType` (`joint_type`) | Jigsaw | Jigsaw / Dovetail |
| `JointWidth` (`joint_width`) | 6 mm | Widest extent along the seam (jigsaw: head diameter; ADR-0025) |
| `JointReach` (`joint_reach`) | 8 mm | Reach across the seam. Jigsaw needs > `JointWidth`/2 to lock. The joint must still lock after the clearance ([ADR-0023](adr/0023-joint-must-lock-after-clearance.md)). Called `JointDepth` until [ADR-0024](adr/0024-rename-joint-depth-to-reach.md); old files are converted. |
| `JointNeckWidth` / `DovetailAngle` (`neck_width` / `dovetail_angle`) | 3 mm / 15° | Type-specific. Jigsaw: neck width, less than `JointWidth` ([ADR-0022](adr/0022-jigsaw-neck-parameters.md)); the joint must still lock after the clearance ([ADR-0023](adr/0023-joint-must-lock-after-clearance.md)). |
| `JointPlacement` (`placement`) | Auto | Auto / Even / Manual. Not `Placement`: that name is FreeCAD's object position. |
| `JointCount` / `JointPitch` (`joint_count` / `joint_pitch`) | 0 / 40 mm | *Even*: count per seam, 0 = by pitch. *Auto*: pitch only. |
| `MinJointHeight` (`min_joint_height`) | 2.0 mm | *Auto* mode and warnings |
| `JointMargin` (`joint_margin`) | 5 mm | From seam ends, junctions and other joints |
| `MinWall` (`min_wall`) | 1.2 mm | Around sockets |
| `MinPieceVolume` (`min_piece_volume`) | 1 mm³ | Sliver detection |
| `SampleStep` (`sample_step`) | 1 mm | Max distance between material-height rows across the seam (ADR-0014) |
| `MaxPartSize` (`max_part_size`) | empty | Optional, e.g. `250x210` |
| `FlipSide` (`flip`) | Alternate | Alternate / Left / Right |
| `SeamOptions` (`seam_options`) | empty | Per-seam placement, side and manual positions, e.g. `1: manual right 50 120` ([ADR-0018](adr/0018-per-seam-settings-as-text-with-anchors.md)) |

The joint defaults and the clearance come from the M5 coupon prints on one printer
([ADR-0025](adr/0025-calibrated-defaults-m5.md),
[print log](prints/README.md)); the default jigsaw has a 2.4 mm neck and locks by 1.48 mm per
side. The other values are still educated guesses; the acceptance prints (§8) check them.

## 8. Acceptance (MVP definition of done)

The MVP is done when **both reference projects are split with PuzzleSplit, printed, assembled
and hold**, and the automated tests pass:

1. **A4+ CD binder page.** Larger than A4, 1.0 mm base plate, 3.5 mm rim and ribs, binder holes,
   snap posts for CDs. The seam runs along a widened rib between the CDs. The joints sit in the
   rib (*Auto* placement), and the thin plate gets a butt section. Reference model: the user's
   `CD-Ordner/CD-Ordnerseite.py` (single-CD version) in the workshop folder.
2. **Sign.** A plate with a recessed pocket. Letters are printed separately and pressed into the
   pocket. The pocket floor is thin, so the seam passes between letters and the joints sit in the
   raised frame.
3. All MUST requirements are covered by green headless tests.

## 9. Open questions

| # | Question | Blocking |
|---|---|---|
| ~~Q1~~ | ~~Material-height sampling: ray casts on a grid in the footprint vs. a common-volume ratio. Accuracy vs. speed?~~ → resolved 2026-11-15: vertical sections along parallel rows ([ADR-0014](adr/0014-material-height-by-row-sections.md)) | — |
| ~~Q2~~ | ~~Exposing pieces: `Part::CompoundFilter` children (like *Explode compound*) or custom FeaturePython pieces?~~ → resolved 2026-11-16: own `Piece` objects kept in sync by the split ([ADR-0017](adr/0017-pieces-as-own-objects-owned-by-the-split.md)) | — |
| ~~Q3~~ | ~~Male/female rule at X/T junctions and on closed seams.~~ → resolved 2026-11-15: sides per seam, closed seams counter-clockwise ([ADR-0016](adr/0016-joint-sides-at-junctions-and-closed-seams.md)) | — |
| ~~Q4~~ | ~~Plate plane when the seam sketch is not parallel to any face~~ → resolved 2026-11-14: warn and compute (FR-07). | — |
| ~~Q5~~ | ~~Icons and naming in the UI.~~ → resolved 2026-11-20: commands *Split into puzzle pieces* and *Clearance coupon*, own icons ([ADR-0019](adr/0019-gui-layer-hook-task-panel-transactions.md)) | — |
