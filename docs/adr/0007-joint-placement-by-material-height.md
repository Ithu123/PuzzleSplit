# ADR-0007: Joint placement by local material height

- Status: Accepted (the sampling method is still open: SPEC Q1)
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: SPEC FR-20..25, FR-41

## Context
The reference parts mix very thin areas (a 1.0 mm plate, a thin pocket floor) with tall areas
(3.5 mm ribs and frames). A jigsaw knob in 1 mm PLA holds in-plane, but the seam hinges out of
plane. Joints are useful only where there is enough material height.

## Decision
- MVP joint types: **Jigsaw knob** and **Dovetail**. Both are parameterised 2D profiles inserted
  along the seam normal, so they work on curves. Other types (butterfly key, lap joint, dowels)
  come later as further profiles.
- Placement modes: **Auto** (default), **Even**, **Manual**.
- *Auto*: sample material height along the seam. Place joints only where the full joint
  footprint has height ≥ `MinJointHeight`, respecting `JointMargin`. Elsewhere use a butt
  section and warn.

## Options considered
1. **Auto by material height** — joints land in ribs and frames, matching the design intent.
   Chosen.
2. **Even spacing only** — simple, but joints land in 1 mm plate.
3. **Manual only** — tedious, and positions break when the model changes.

## Consequences
- Seam design guidance: run seams through regions about ≥ 2 × (`JointDepth` + `MinWall`) wide
  and ≥ `MinJointHeight` tall. On the CD page this means a widened rib between CDs.
- Sampling cost must be watched (NFR-05). Candidates: ray casts on a grid inside the footprint,
  or the ratio of footprint-prism ∩ solid volume to footprint area × height.
