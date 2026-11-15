# ADR-0014: Material height by vertical sections along parallel rows

- Status: Accepted (2026-11-15, by the owner)
- Date: 2026-11-15
- Deciders: Claude (proposal), Paul Baier (accepted 2026-11-15)
- Related: SPEC FR-24, FR-41, NFR-05, Q1; ADR-0007

## Context
*Auto* placement (FR-24) and the joint warnings (FR-41) need the local material height (the
length of material on a vertical line) everywhere inside a joint footprint. SPEC Q1 asked:
ray casts on a grid, or a common-volume ratio? Measurements on FreeCAD 1.1.4 (300 × 230 mm
plate with rib):

| Method | Cost |
|---|---|
| One ray (`shape.common(line)`) | ≈ 4 ms per ray |
| Rays batched in one compound | 1000 rays ≈ 1.9 s (grows faster than linear) |
| `isInside` point test | ≈ 0.5 ms per point, and still no height |
| One vertical curtain along a line or arc (`shape.common(extruded edge)`) | 10–30 ms for the whole seam length |
| Same, along an extruded B-spline or offset curve | ≈ 190 ms |
| Same, along a polyline (0.05 mm chord error) | ≈ 50 ms |

A volume ratio cannot tell *where* the footprint is thin, so it cannot drive placement.

## In plain words
For each possible joint position the program must know: is the part thick enough everywhere
under the knob and in the wall around its socket (the *footprint*, by default about
10.4 mm along the seam × 9.2 mm to each side)?

*Material height* at a point is how much material a needle meets when it is pushed straight
down through the part there: 1.0 mm in the plate, 3.5 mm in a rib, 0 in a hole.

Instead of thousands of needles, the program puts a thin vertical "knife" (a curtain) along a
line parallel to the seam and cuts the part with it, like cutting a cake and looking at the
cut face. One cut shows the height along the whole line at once. It does this for about 23
parallel lines (*rows*): on the seam, and at 0.6, 1.2, 2.2, … 9.2 mm to the left and right:

```
top view                                     section along one row (side view)

 +9.2 ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄  row            z
  ...                                        3.5 ┤      ┌─────┐
 +1.2 ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄  row            1.0 ┤──────┘     └──────
    0 ━━━━━━━━━━━━━━━━━━━━━━  seam           0   ┼─────────────────── → along the seam
 -1.2 ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄  row                  plate  rib   plate
  ...                                        height: 1.0   3.5   1.0
 -9.2 ┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄  row
```

A joint centre at position `u` is allowed if, on every row the footprint covers, the height
is at least `MinJointHeight` over `u ± 5.2 mm`. On a seam running across a 20 mm rib, only the
middle 9.6 mm of the rib qualify: there the footprint (±5.2 mm along the seam) stays in the
rib. On a seam along a 20 mm rib the whole length qualifies. On the owner's 2 mm rib nothing
qualifies, because the rows at ±2 mm and beyond are already in the 1 mm plate.

## Decision
1. Sample the footprint in **rows**: curves parallel to the seam at offsets `v` from
   `-(JointDepth + MinWall)` to `+(JointDepth + MinWall)`, spaced at most `sample_step`
   (default 1 mm). The offsets 0, ±`MinWall`, ±`JointDepth` and ±(`JointDepth` + `MinWall`)
   are always rows.
2. Per row, **one boolean**: a vertical curtain along the row ∩ the part. The section faces
   are evaluated in Python: along the seam, the material height is piecewise constant (exact
   for prismatic parts), and the height at `u` is the summed vertical chord of the section.
   So rows are exact along the seam and sampled across it.
3. Rows along lines and arcs are exact offset curves. Rows along other curves are polylines
   with 0.05 mm chord error, because booleans with B-spline or offset surfaces are slow.
4. Before the rows, the part is cropped to the bounding box of the seam plus the footprint
   reach. On the CD page this makes each row boolean ≈ 7× faster.
5. *Auto*: a centre `u` is allowed when every row of the footprint has height ≥
   `MinJointHeight` over `u ± (JointWidth/2 + MinWall)`. For *alternate* both sides must
   qualify; for *left*/*right* only the knob side plus `MinWall` behind the seam.
6. FR-41 uses the same rows with the side-specific footprint: knob area with no material →
   `joint-hits-feature`; knob area thinner than `MinJointHeight` → `joint-thin-material`;
   the `MinWall` band around the knob too low → `joint-thin-wall`.
7. FR-24 warning: one `butt-section` warning per stretch of seam between junctions that has
   material but got no joint. Thin stretches next to joints are not reported (on the sign the
   pocket floor is meant to be a butt seam).

## Options considered
1. **Row sections** — exact along the seam, ~20 booleans per seam. Chosen.
2. **Ray grid** — simple, but ~4 ms per ray: a 230 mm seam at 1 mm × 1 mm needs > 4000 rays.
3. **Common-volume ratio per candidate** — fast, but it gives no location and no minimum.
4. **Horizontal slices** — fast, but only correct when the part has a flat bottom.

## Consequences
- Measured (M2 tests): 300 × 230 plate, 1 seam, 6 joints: 0.4–0.6 s; CD page A4+ (2 seams,
  12 joints): 1.9 s; sign with a B-spline seam: 2.1 s; 3 × 3 grid: 1.4–1.5 s. NFR-05 holds.
- Features narrower than `sample_step` *across* the seam can be missed between rows. Along
  the seam nothing is missed.
- The footprint follows the seam (curvilinear rows); the knob itself is placed in the tangent
  frame. On tight curves the two differ slightly.
