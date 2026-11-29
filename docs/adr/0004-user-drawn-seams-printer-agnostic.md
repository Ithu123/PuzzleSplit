# ADR-0004: User-drawn seams, printer-agnostic

- Status: Accepted ("no automatic grid" amended by ADR-0021: a grid may be suggested as an
  editable sketch)
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: SPEC FR-02..05, FR-42

## Context
A good seam position depends on the design. On the CD page, the seam must run along a rib
between CDs, because the 1 mm plate is too thin for joints. On the sign, it must pass between
the letters. A fixed grid derived from bed size ignores this. Printer-specific presets would tie
the tool to a hardware list that ages quickly.

## Decision
- Seams are **Sketcher sketches drawn by the user**: lines, polylines, arcs and B-splines, open
  or closed, several per sketch, several sketches.
- The tool knows **no printers**. The only size-related input is an optional, neutral
  `MaxPartSize` used to **warn**.
- No automatic grid, no "suggest seams" feature.

## Options considered
1. **Sketch seams + optional max-size warning** — full control, printer-agnostic. Chosen.
2. **Auto grid from bed size** — fast for simple plates, but it ignores the design, and only
   straight seams are possible.
3. **Straight seams only, draggable** — simpler, but cannot follow a rib.
4. **Automatic seam routing through thick material** — attractive, but a research problem. Out of
   scope.

## Consequences
- The user has to draw a sketch. That is acceptable for FreeCAD users, and it is parametric.
- Seam handling must support curves, junctions and closed wires (FR-03..05).
- Designs may need features made for seams, such as a wider rib. This is documented guidance,
  not tool logic.
