# ADR-0015: Seam topology, open ends and junction margins

- Status: Accepted (2026-11-15, by the owner)
- Date: 2026-11-15
- Deciders: Claude (proposal), Paul Baier (accepted 2026-11-15)
- Related: SPEC FR-03, FR-04, FR-05, FR-25; ADR-0005

## Context
M2 adds polylines, arcs, B-splines, several seams, X/T junctions and closed seams. The region
partition (ADR-0005) only works if every seam really divides the outer rectangle, and joints
must not collide with other seams or sit on sharp corners.

## Decision
1. **Which edges form one seam.** In a sketch every line or arc is a separate edge; a
   polyline drawn in the Sketcher is several lines. Edges whose end points coincide (closer
   than 1e-4 mm, which is what a coincident constraint gives) are chained into one seam.
   Where 3 or more edges meet in one point, the chains end there and the point is a junction:
   a T drawn inside one sketch gives 3 seams. A chain that returns to its start is a closed
   seam (a full circle is internally split into two halves). Seams are numbered in drawing
   order of their first-drawn edge, and an open seam runs in the drawing direction of that
   edge (the *seam direction*, see the SPEC glossary). Two seams lying on top of each other
   over a length are rejected.
2. **Parameter.** Every seam is parametrised by arc length `u` from its start. Joint positions
   (also *Manual* positions) are distances along the seam in mm.
3. **Open ends.** The partition (ADR-0005) divides a rectangle around the part (part plus a
   margin) into regions. A seam only separates two regions if it runs from edge to edge of
   that rectangle, or to another seam. A seam drawn "across the part" usually ends somewhere
   between the part and the rectangle edge (or exactly on the part's outline); the regions
   would stay connected around that end. Therefore:
   - An end that lies on another seam (≤ 1e-4 mm; a tiny connector closes any gap) is a
     T-junction and is left as it is.
   - Every other end is **continued straight along its end direction** to beyond the
     rectangle. The continuation runs through empty space only, so the cut through the part
     is exactly what the user drew.
   - If the continuation would hit material again (a U-shaped part, or a curved seam whose end
     points back towards the part), the split is rejected: "draw the seam further out".
   - An end inside material is rejected: "ends inside the part".
4. **Exclusion zones (FR-25).** No joint centre within
   `JointWidth/2 + JointDepth + JointMargin` (17 mm by default) of a junction or of a corner
   (tangent change > 20°), measured along the seam. A knob next to a crossing seam then
   cannot reach that seam, whatever the angle up to 90°. Seam ends keep
   `JointWidth/2 + JointMargin` from where the material ends, as in M1.
5. *Manual* joints are never moved (ADR-0008): margin violations are warnings
   (`joint-margin`); overlapping joints or positions off the seam are errors.

## Options considered
1. **Straight continuation of free ends** — simple, predictable. Chosen.
2. **Clip the partition to the part's outline** — needs a projection of the solid, which is
   expensive and fragile.
3. **Snap ends to the outline** — changes what the user drew.

## Consequences
- A curved seam whose end points back into the part must be drawn further out.
- Junction zones are conservative; on acute crossings the knob could still come close.
  The FR-40 checks will report a broken piece in that case.
- *Even* placement spreads joints over the seam minus the exclusion zones.
