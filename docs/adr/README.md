# Architecture Decision Records

An ADR records **one** decision: its context, the options considered and the consequences.
ADRs are how a new contributor or agent learns *why* the code looks the way it does, without
re-litigating it.

## Rules

1. **One decision per file**: `NNNN-kebab-title.md`, numbered sequentially. Numbers are never
   reused.
2. **Status**:
   - **Proposed**: drafted, not yet confirmed by the owner. Work may build on it, but expect change.
   - **Accepted**: confirmed. Follow it.
   - **Superseded by ADR-XXXX**: replaced. Keep the file and only change its status line.
   - **Deprecated**: no longer relevant.
3. **Accepted ADRs are immutable.** To change a decision, write a new ADR that supersedes the
   old one. Typo fixes are fine.
4. If code or docs contradict an Accepted ADR, the ADR wins. Fix the code, or write a superseding
   ADR.
5. Reference ADRs from code comments only where the reason is non-obvious
   (`# see ADR-0005`).

## Index

| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-scope-plate-like-solids-only.md) | Scope: plate-like (2.5D) solids only | Accepted |
| [0003](0003-input-brep-solids-only.md) | Input: BRep solids only, no meshes | Accepted |
| [0004](0004-user-drawn-seams-printer-agnostic.md) | User-drawn seams, printer-agnostic | Accepted (grid suggestion: amended by 0021) |
| [0005](0005-geometry-via-shrunk-region-extrusion.md) | Geometry via shrunk 2D regions, extruded and intersected | Accepted |
| [0006](0006-layered-architecture.md) | Layered architecture: core / feature / gui | Accepted |
| [0007](0007-joint-placement-by-material-height.md) | Joint placement by local material height | Accepted |
| [0008](0008-validate-and-warn-no-auto-avoidance.md) | Validate and warn, no automatic feature avoidance | Accepted |
| [0009](0009-output-objects-no-export.md) | Output is document objects; no export | Accepted (exposure: 0017) |
| [0010](0010-freecad-version-and-language.md) | FreeCAD ≥ 1.1, English, no third-party deps | Accepted |
| [0011](0011-testing-strategy.md) | Testing strategy: headless unittest + print protocol | Accepted (CI platform amended by 0013) |
| [0012](0012-hosting-and-license.md) | Hosting on Codeberg, MIT license | Accepted (license); hosting superseded by 0013 |
| [0013](0013-hosting-on-github-ai-disclosure.md) | Hosting on GitHub; disclose AI-assisted development | Accepted |
| [0014](0014-material-height-by-row-sections.md) | Material height by vertical sections along parallel rows (Q1) | Accepted |
| [0015](0015-seam-topology-and-open-ends.md) | Seam topology, open ends and junction margins | Accepted |
| [0016](0016-joint-sides-at-junctions-and-closed-seams.md) | Joint sides on closed seams and at junctions (Q3) | Accepted |
| [0017](0017-pieces-as-own-objects-owned-by-the-split.md) | Pieces are own objects, owned and kept in sync by the split (Q2) | Accepted |
| [0018](0018-per-seam-settings-as-text-with-anchors.md) | Per-seam settings as text lines that follow their seam | Accepted |
| [0019](0019-gui-layer-hook-task-panel-transactions.md) | GUI layer: view providers through a hook, task panel in one transaction | Accepted |
| [0020](0020-coupon-as-parametric-object.md) | Clearance coupon as a parametric object made by the split itself | Accepted (default series and task panel: 0026) |
| [0021](0021-seam-grid-suggestion-sketch.md) | Suggest a seam grid as an editable sketch | Accepted |
| [0022](0022-jigsaw-neck-parameters.md) | Jigsaw joint by head diameter, reach and neck width in mm | Accepted (validation extended by 0023; `JointDepth` renamed by 0024; defaults by 0025) |
| [0023](0023-joint-must-lock-after-clearance.md) | A joint must still lock after the clearance | Accepted |
| [0024](0024-rename-joint-depth-to-reach.md) | Rename `JointDepth` to `JointReach` | Accepted |
| [0025](0025-calibrated-defaults-m5.md) | Calibrated defaults from the M5 coupon prints | Accepted |
| [0026](0026-coupon-task-panel.md) | A task panel to make and edit coupons (range, step, thickness) | Accepted |

## Template

```markdown
# ADR-NNNN: Title

- Status: Proposed | Accepted | Superseded by ADR-XXXX | Deprecated
- Date: YYYY-MM-DD
- Deciders: …
- Related: SPEC FR-…, ADR-…

## Context
What forces are at play? What problem needs a decision?

## Decision
What we do, stated plainly.

## Options considered
1. **Option A** — pros / cons
2. **Option B** — pros / cons

## Consequences
What becomes easier, what becomes harder, what we must now watch out for.
```
