# ADR-0005: Geometry via shrunk 2D regions, extruded and intersected

- Status: Accepted (2026-11-14, by the spike criteria agreed with the owner: on the 300 × 230 mm
  reference plates all pieces are valid single solids, FR-11 clearance holds, NFR-05 timing is
  met). The evidence is in the section *Spike result* below.
- Date: 2026-11-14
- Deciders: Claude (proposal), Paul Baier (agreed to the spike criteria, 2026-11-14)
- Related: SPEC FR-10..13, NFR-04, NFR-05

## Context
Each piece must be a valid single solid, and every mating gap must be exactly `Clearance`. OCC
booleans are fragile with coincident faces, and 3D offsets of complex solids fail often. Since
all cuts are perpendicular to the plate plane (ADR-0002), the cut topology is fully described in
2D.

## Decision
Build everything in the 2D sketch plane, then make **one 3D intersection per piece**:

1. Project the base solid's bounding box onto the plate plane. Build an outer rectangle `R`
   (bounding box + margin).
2. Turn every seam into a *seam curve with joints*: the joint profiles are inserted along the
   local normal (FR-21).
3. Partition `R` by all seam curves into faces, the **regions** (2D `generalFuse`).
4. Shrink each region by `Clearance / 2` (`makeOffset2D`, arc joins). Adjacent regions are then
   exactly `Clearance` apart.
5. Extrude each shrunk region along the split direction, from below the solid's minimum to above
   its maximum.
6. `piece = base.common(prism)`; then `removeSplitter()`.

## Options considered
1. **Shrunk-region extrusion** — clean identity (region → piece), clearance is exact by
   construction, every prism overhangs the solid generously, so there are no coincident faces
   by design. It costs N 3D booleans for N pieces. Chosen.
2. **Kerf cut**: build a kerf of width `Clearance` along the seams, `base.cut(kerf)`, then
   assign the resulting solids to regions. It needs one boolean only, but assigning solids to
   pieces is extra logic, and a kerf through a thin wall can create stray solids.
   *Fallback if option 1 is too slow.*
3. **Part ▸ Split / Slice with zero-thickness tool, then offset the pieces in 3D** — 3D offsets
   are unreliable. Rejected.

## Consequences
- 2D work (seams, joints, offsets) is cheap and easy to unit-test without a base solid.
- Known risk: a seam drawn exactly onto a vertical face of the model creates coincident faces.
  Mitigation: validation (FR-40/41), plus OCC fuzzy booleans as an option.
- Concave corners of regions become arcs of radius `Clearance / 2`. This is harmless.
- The M1 spike must measure NFR-05 timings on a 300 × 230 mm reference plate.

## Spike result (M1, 2026-11-14)
Measured with `tests/test_core_split.py` on FreeCAD 1.1.4:
- `plain_plate` (300 × 230 × 2) and `plate_with_rib` (1 mm plate, 3.5 mm rim and rib), one
  straight seam, 4–6 jigsaw or dovetail joints: 2 valid single-solid pieces, zero overlap.
- Gap between the pieces = clearance to < 1e-9 mm, on straight sections and around arcs alike.
  With clearance 0, the piece volumes sum exactly to the base volume.
- Time per split: 0.20–0.28 s (NFR-05 target < 5 s).
- Diagonal seams, two seams, and arbitrary plate orientations (FR-06) work the same way.
