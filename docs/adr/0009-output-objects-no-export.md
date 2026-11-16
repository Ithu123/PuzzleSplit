# ADR-0009: Output is document objects; no export

- Status: Accepted (exposure mechanism decided by ADR-0017)
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: SPEC FR-50..53

## Context
FreeCAD already exports selected objects to STL, 3MF, STEP and more. Slicers arrange parts on
build plates. The tool's job is to split, nothing else.

## Decision
- The `Split` feature computes all pieces. **Each piece is its own document object** linked to
  the split, so the user can select and export single pieces, or all of them, with FreeCAD's
  normal export.
- PuzzleSplit contains **no export code**, no 3MF writer, no plate arranging.
- Pieces stay in their assembled position (FR-13). An optional exploded view is visual only.

## Options considered
1. **Pieces as objects, FreeCAD exports** — minimal, reuses FreeCAD. Chosen.
2. **Built-in 3MF/STL export with arranging** — duplicates FreeCAD and the slicers.

## Consequences
- Open (Q2): expose pieces as `Part::CompoundFilter` children (as *Part ▸ Explode compound*
  does), or as a custom `Piece` FeaturePython. Decide in M3.
