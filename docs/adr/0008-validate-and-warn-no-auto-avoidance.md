# ADR-0008: Validate and warn, no automatic feature avoidance

- Status: Accepted
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: SPEC FR-40..44

## Context
Joints can collide with holes, snap posts, edges or thin walls. Moving joints or bending seams
around features automatically is the most expensive possible feature, and it makes results
surprising.

## Decision
PuzzleSplit **detects and reports** problems, and **never moves** seams or joints on its own.
Checks: shape validity, one solid per piece, slivers, joint footprint intersecting holes/edges,
too little material height, socket wall < `MinWall`, piece larger than `MaxPartSize`. Warnings
are data (a property) and are shown in the GUI. They may suggest a shift distance.

## Options considered
1. **Validate + warn** — predictable, cheap, and the user stays in control. Chosen.
2. **Fully automatic avoidance** — expensive, unpredictable.
3. **User-marked keep-out zones** — a middle way. A possible later extension through a new ADR.

## Consequences
- The user fixes problems by editing the seam sketch or using *Manual* placement.
- Validation code is a first-class module in `core` (`validate.py`), with its own tests.
