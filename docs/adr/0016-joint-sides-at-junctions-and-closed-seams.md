# ADR-0016: Joint sides on closed seams and at junctions

- Status: Accepted (2026-11-15, by the owner)
- Date: 2026-11-15
- Deciders: Claude (proposal), Paul Baier (accepted 2026-11-15)
- Related: SPEC FR-23, Q3; ADR-0015

## Context
FR-23 lets the user choose per seam which side gets the knob (default: alternate). SPEC Q3
asked how this works at X/T junctions and on closed seams, where "left" and "right" depend on
the drawing direction.

## Decision
1. Sides are per seam: `alternate` (default), `left`, `right`, relative to the seam direction
   (ADR-0015). *Alternate* starts with a knob to the left at the first joint of each seam and
   restarts on every seam. Other seams and junctions do not influence it.
2. **Closed seams are always walked counter-clockwise** in the sketch frame, whatever the
   drawing direction. So `left` = knobs point into the island, `right` = knobs point outwards.
3. Junctions get no special side rule; the exclusion zones (ADR-0015) keep joints of
   different seams apart.
4. **Per-seam settings.** By default every setting applies to all seams. Single seams can
   override the placement mode, the joint side and the manual positions. In the Python API,
   `seam_options={1: SeamOptions(placement="manual", positions=(50, 120), flip="right")}`
   means: seam no. 1 (the second seam, numbered as in ADR-0015) gets manual joints at 50 mm
   and 120 mm along the seam, knobs to the right; all other seams use the global settings.
   How these overrides appear in FreeCAD's property editor is decided in M3.

## Options considered
1. **Independent seams + counter-clockwise closed seams** — easy to explain, stable when
   other seams change. Chosen.
2. **Balance knobs per piece** (each piece gets about as many knobs as sockets, i.e. as many
   protruding parts as recesses) — attractive for
   assembly, but a global optimisation that changes when any seam changes. Possible later.
3. **Inside/outside as separate flip values for closed seams** — clearer names, but two
   vocabularies for one property.

## Consequences
- Seam numbers follow the drawing order. Deleting and redrawing a line can renumber the seams
  and so move per-seam settings to another seam. M3 must handle this.
- Reversing a closed seam in the sketch changes nothing. Reversing an open seam swaps
  `left`/`right` (and the alternation start), as in M1.
- The GUI (M4) should show the seam direction, or name the sides by example ("knobs point
  into the island").
