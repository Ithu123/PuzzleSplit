# ADR-0003: Input — BRep solids only, no meshes

- Status: Accepted
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: SPEC FR-01, [prior art](../research/prior-art.md)

## Context
Several open-source browser tools already split STL meshes with jigsaw joints (plate-splitter,
CutLine3d, stl_slicer). What PuzzleSplit adds is that it works on exact CAD geometry inside
FreeCAD: parametric updates, and knowing where features are.

## Decision
Accept only objects whose `Shape` holds ≥ 1 valid BRep solid: PartDesign bodies, Part
features, STEP imports, script-generated `Part::Feature`. Reject meshes and give a hint to
convert them first.

## Options considered
1. **BRep only** — exact geometry, reliable booleans and measurements. Chosen.
2. **BRep + mesh** — mesh-to-solid conversion is slow and fragile for high triangle counts, and
   it duplicates the existing tools.

## Consequences
- Users with STL files are directed to the existing mesh tools, or to convert first.
- All algorithms may assume valid OCC shapes.
