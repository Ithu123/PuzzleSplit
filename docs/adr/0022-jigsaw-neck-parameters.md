# ADR-0022: Jigsaw joint by head diameter, reach and neck width in mm

- Status: Accepted (2026-11-29, option chosen by the owner); the property `JointDepth` is
  renamed to `JointReach` by ADR-0024
- Date: 2026-11-29
- Deciders: Paul Baier (reach stays the main parameter; neck width in mm; a sketch in the
  panel), Claude (proposal)
- Related: SPEC FR-20, §7; ROADMAP M4.5; ADR-0007, ADR-0019, ADR-0020; ADR-0023 (adds a
  lock check to decision 3)

## Context
The jigsaw knob is a circle (diameter `JointWidth`) on a straight neck. Besides the width, two
numbers shape it: `JointDepth` (how far the knob reaches across the seam) and
`JointNeckRatio` (neck width ÷ head diameter). The neck *length* is whatever is left between
the seam line and the circle.

With the defaults (8 mm head, 8 mm reach, ratio 0.5) the circle sits right on the seam line:
the neck is 4 mm wide but only 0.54 mm long. Changing the ratio to 0.1 makes the opening
narrower (0.8 mm) but the neck even shorter (0.02 mm), so the knob looks almost the same. The
owner's GUI test (2026-11-28): "It is not clear what neck ratio does: put it to 0.1, nothing
changed."

The first draft of this ADR made neck width and neck length the parameters and derived the
reach. The owner rejected that: **the reach is what matters**. One designs for the space an
existing part leaves (the rib width on the CD page must be 2 × (reach + `MinWall`),
ADR-0007), so the reach must stay a number one sets. The neck length was only missed because
the ratio seemed to do nothing; as a user, the owner does not need to set it.

This must be settled before M5: M5 calibrates the joint parameters with test prints.

```
          ___
        /     \      head: a circle of diameter JointWidth (D)
       |       |                                             ^
        \     /                                              | JointDepth (reach)
         |   |       neck: JointNeckWidth (N) wide           |
  -------+   +------ seam line                               v
```

## Decision
1. **Jigsaw parameters.** A jigsaw knob is given by
   - `JointWidth` (`joint_width`), D: head diameter (as today),
   - `JointDepth` (`joint_depth`): reach across the seam, for jigsaw and dovetail (as today),
   - `JointNeckWidth` (`neck_width`), N: width of the neck in mm, new; replaces
     `JointNeckRatio`.

   The head circle touches `v = JointDepth` and passes through the top corners of the neck,
   as today. The neck length follows: `JointDepth − D/2 − sqrt((D/2)² − (N/2)²)`; if that is
   ≤ 0, the circle meets the seam line itself (short knob, as today).
2. **The panel shows what the numbers do.** The *Joint* box shows a small drawing of the
   current profile, made by the same code that makes the joint (`core.joints`), with D, N and
   the reach (jigsaw) or width, depth and angle (dovetail) written on it, and the derived neck
   length as text ("neck 0.5 mm long"). It follows the fields while typing; the pieces still
   update on *Apply*. The *Neck width* field is disabled for the dovetail.
3. **Validation.** `0 < N < D` (a neck as wide as the head cannot lock), `N > 2 × Clearance`
   (the neck must survive the clearance), and as today `JointDepth > D/2` (otherwise the head
   cannot reach past its widest point and does not lock). Bad values are refused in the panel
   with the field marked (ADR-0019).
4. **Defaults unchanged in shape:** D = 8 mm, reach = 8 mm, N = 4 mm (= ratio 0.5 today). M5
   calibrates them with the coupon; the owner's CD page note (joints too large for the ribs)
   is input for that.
5. **Old documents keep their shape exactly.** When a split or coupon from an older version
   is opened, `JointNeckWidth = JointNeckRatio × JointWidth` and `JointNeckRatio` is removed.
   A test checks that the old and the new profile are the same. Scripts that pass
   `neck_ratio=` get a clear error that names `neck_width`.
6. **Not in this ADR:** a corner radius at the neck base and the head (FR-20 asks for one;
   sharp inner corners are where printed necks break) and a printability warning for very
   narrow necks. Both are decided after the M5 prints show whether they are needed.

### SPEC §7 change (applied when this ADR is accepted)

| Property | Default | Notes |
|---|---|---|
| `JointWidth` (`joint_width`) | 8 mm | Widest extent along the seam (jigsaw: head diameter) |
| `JointDepth` (`joint_depth`) | 8 mm | Reach across the seam. Jigsaw needs > `JointWidth`/2 to lock. |
| `JointNeckWidth` / `DovetailAngle` (`neck_width` / `dovetail_angle`) | 4 mm / 15° | Type-specific. Jigsaw: neck width, less than `JointWidth`. |

FR-20 gets "jigsaw: head diameter, reach and neck width; dovetail: width, reach and angle".

## Options considered
1. **Head diameter, neck width, neck length; reach derived** (first draft) — every number of
   the drawing is a parameter. Rejected by the owner: the reach, the number one designs for,
   would have to be worked out backwards.
2. **Head diameter, reach and neck width in mm; neck length derived and shown** (chosen) —
   the reach stays a parameter; the neck width is in mm like everything else; the sketch and
   the derived neck length explain the shape. Smallest change: one property is replaced,
   the defaults keep their shape.
3. **Keep the ratio, better tooltip and the sketch only** — no migration, but a ratio is
   harder to calibrate in mm-based test prints than a width.

## Consequences
- The split and the coupon get `JointNeckWidth` and lose `JointNeckRatio`;
  `onDocumentRestored` converts old files (decision 5).
- With reach = head diameter (the defaults) the neck stays very short. That is a property of
  the default shape, not of the parameters; the sketch makes it visible, and M5 decides
  whether the defaults change.
- The panel sketch is drawn with QPainter (no new dependency, ADR-0010) and checked by eye
  (testing-gui.md).
