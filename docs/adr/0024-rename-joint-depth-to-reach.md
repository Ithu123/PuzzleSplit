# ADR-0024: Rename `JointDepth` to `JointReach`

- Status: Accepted (2026-11-29)
- Date: 2026-11-29
- Deciders: Paul Baier (found the inconsistency), Claude (proposal)
- Related: SPEC FR-20, §7; ADR-0019, ADR-0020; ADR-0022 (decision 1: amended by this ADR)

## Context
ADR-0022 made the reach the number one designs a jigsaw joint for, and the task panel, the
joint drawing, the messages and SPEC all call it *reach*. The property kept its old name
`JointDepth` (`joint_depth` in Python): ADR-0022 decision 1 says "`JointDepth` … (as today)".

In M5 the owner edits coupons in the property view, where only `JointDepth` appears, while the
panel says *Reach*. Two names for one number make the calibration notes and the GUI harder
to match (owner, 2026-11-29).

Nothing is released yet (M6), so a rename costs only the owner's own saved documents and
scripts, and the upgrade path for those already exists (ADR-0022 decision 5).

## Decision
1. The property `JointDepth` becomes **`JointReach`**, on the split and on the coupon; the
   `SplitParams` field and the `make_split`/`make_coupon` keyword `joint_depth` become
   **`joint_reach`**. It stays the reach for both joint types (jigsaw and dovetail).
2. **Old documents keep their shape.** On restore, `JointReach = JointDepth` and
   `JointDepth` is removed (`properties.upgrade`, as for `JointNeckRatio`).
3. **Old scripts get a clear error.** `joint_depth=` raises a `TypeError` that names
   `joint_reach` (`properties.RENAMED`, as for `neck_ratio`).
4. The panel label stays *Reach*. `JointWidth` keeps its name: panel and property already
   agree, and it is shared by both joint types (jigsaw: head diameter, dovetail: width at the
   tip; the tooltip says so).
5. Done before the coupon task panel (STATUS, M5), so the new panel uses the new name.

### SPEC §7 change (applied when this ADR is accepted)

| Property | Default | Notes |
|---|---|---|
| `JointReach` (`joint_reach`) | 8 mm | Reach across the seam. Jigsaw needs > `JointWidth`/2 to lock. The joint must still lock after the clearance ([ADR-0023](0023-joint-must-lock-after-clearance.md)). Was `JointDepth` until ADR-0024. |

The rib rule in STATUS and the tooltips becomes 2 × (`JointReach` + `MinWall`).

## Options considered
1. **Rename to `JointReach`** (proposed): one name everywhere; the upgrade and error
   mechanism exist; cheap before the release, expensive after it.
2. **Keep `JointDepth`, label the panel *Depth* again**: no migration, but *reach* is the
   word the owner designs with (ADR-0022), and it is in the drawing and the messages.
3. **Keep both names** (property `JointDepth`, label *Reach*, tooltip explains): today's state;
   the owner found it confusing.

## Consequences
- About 65 places in code and tests change (`joint_depth` → `joint_reach`); one test checks
  the upgrade of an old document and one the error for `joint_depth=`.
- Saved documents open with the new property name; older PuzzleSplit versions cannot read
  `JointReach` (they would add `JointDepth` with its default). Acceptable before the release.
- Past print logs and ADRs keep the old name; new ones use `JointReach`.
