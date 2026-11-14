# ADR-0002: Scope — plate-like (2.5D) solids only

- Status: Accepted
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: SPEC §3, FR-06, FR-12

## Context
The motivating parts are large and flat: a binder page for CDs (1.0 mm plate, 3.5 mm ribs) and a
sign (a plate with a pocket for press-fit letters). Splitting arbitrary 3D parts along arbitrary
surfaces is a much harder problem: assembly direction, overhangs of joints, and boolean
robustness on curved surfaces.

## Decision
PuzzleSplit only handles **plate-like solids**. All seams cut **perpendicular to the plate
plane**, through the full extent of the solid along the split direction. The plate plane is
given by the seam sketch's placement and may have any orientation.

## Options considered
1. **2.5D only** — simple, robust geometry. Pieces assemble by dropping them in along the split
   direction. Joints are 2D profiles. Chosen.
2. **Arbitrary planar cuts at any angle** — needs per-cut assembly logic and 3D joint shapes.
3. **Free-form 3D cut surfaces** — research-level problem.

## Consequences
- All joint geometry is 2D, then extruded.
- Pieces print flat with no joint overhangs.
- Curved parts (e.g. helmets) are explicitly unsupported. Revisiting this needs a new ADR.
