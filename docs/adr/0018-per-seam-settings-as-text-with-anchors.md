# ADR-0018: Per-seam settings as text lines that follow their seam

- Status: Accepted (option chosen by the owner on 2026-11-16)
- Date: 2026-11-16
- Deciders: Claude (proposal), Paul Baier (chose the option)
- Related: SPEC FR-22, FR-23, FR-25; ADR-0015, ADR-0016

## Context
ADR-0016 lets single seams override the placement mode, the joint side and the manual
positions, and left open how this appears in FreeCAD's property editor. It also noted that
seam numbers follow the drawing order: deleting or redrawing a seam can renumber the others
and so move a setting to the wrong seam. M3 has to handle this.

## Decision
1. **One text line per seam** in the string-list property `SeamOptions`:
   `<seam number>: <words>`. The words come in any order: a placement mode
   (`auto`/`even`/`manual`), a side (`alternate`/`left`/`right`), and manual positions, each
   a distance in mm along the seam or a point `(x, y, z)` in global coordinates. Example:
   `1: manual right 50 120`. Empty lines and lines starting with `#` are ignored. Words are
   case-insensitive; after a recompute the line is rewritten in a normal form. A line that
   cannot be read is an error (the split turns invalid).
2. **Anchors.** For every line the split remembers two points on its seam, at 1/4 and 3/4 of
   the seam length (not the middle, where crossing seams often meet), in the hidden map
   `SeamAnchors`. On recompute each line goes to the seam that lies closest to both of its
   points, if both are within **20 mm** of it, measured in the sketch plane. The seam number
   in the line is updated, and the anchors are moved to the seam's current position. The
   closest match wins if two lines want the same seam.
3. A line without anchors (just typed) uses its number as given.
4. **No match** (the seam was deleted or moved by more than 20 mm in one step, or the number
   does not exist): the line is switched off by turning it into a comment (`# 1: right`), and
   the warning `seam-options-unmatched` is raised. Keeping it active would risk two lines with
   the same number after renumbering.
5. The core API stays index-based (`seam_options={1: SeamOptions(...)}`, ADR-0016);
   `make_split` turns it into lines. The anchor logic lives in the feature layer, with the
   geometry helpers `seam_anchors`/`match_anchors` in the core.

## Options considered
1. **Anchors, lines follow their seam** — survives renumbering and gradual moves; in M4 a
   seam picked in the 3D view gives a point naturally. Chosen.
2. **Seam number only, warn if it does not exist** — simple, but renumbering moves settings
   silently to another seam.
3. **Three aligned lists** (`SeamPlacement`, `SeamFlip`, `SeamPositions`) — native editors,
   but error-prone to keep aligned by index.

## Consequences
- The split rewrites its own `SeamOptions` during a recompute (numbers, normal form, comments).
- A seam moved by more than 20 mm in one edit loses its settings, with a warning. Parallel
  seams closer than 20 mm could swap settings if one is deleted; unlikely in practice.
- M4's task panel should edit these lines through a table, not by hand.
