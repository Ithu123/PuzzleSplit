# ADR-0025: Calibrated defaults from the M5 coupon prints

- Status: Accepted (2026-12-01, options chosen by the owner)
- Date: 2026-12-01
- Deciders: Paul Baier (clearance, jigsaw shape, hint instead of a corner radius), Claude
  (proposal, analysis)
- Related: SPEC FR-20, FR-60, §7; ADR-0020, ADR-0022, ADR-0023; print logs
  [2026-11-29 first coupon](../prints/2026-11-29-coupon-jigsaw-8-8-4.md) and
  [2026-11-29 coupons A/B/C](../prints/2026-11-29-coupons-jigsaw-abc.md)

## Context
SPEC §7 called its defaults educated guesses, to be calibrated in M5. Two coupon prints on the
owner's Prusa MK4S (0.4 mm HF nozzle, PLA, default PrusaSlicer profile) gave:

- The old default jigsaw (head 8 mm, reach 8 mm, neck width 4 mm) has a neck only 0.54 mm
  long. The socket's tips at the neck and the opposite inner corners cannot be printed to
  size with a 0.4 mm nozzle; the joint jams there at every clearance while the head has play.
- With a neck of about 2.5 mm (8/10/4 and 6/8/3) the joint works and the clearance changes
  the fit step by step, but the neck corners are still where it sticks most, clearly so at
  the larger clearances (owner). Best clearance: 0.02 mm; 0.04 mm is still good on 6/8/3
  and already too loose on 8/10/4; 0.08 mm is far too loose. The old default 0.15 mm is far
  too loose.
- FR-20 left a corner radius at the neck open until M5.

## Decision
1. **Default clearance: 0.02 mm** (was 0.15). It is the owner's measured value. Printers
   differ, so the tooltip and the docs keep saying: calibrate with the coupon.
2. **Default jigsaw: head 6 mm, reach 8 mm, neck width 3 mm** (was 8/8/4). Neck 2.4 mm long,
   lock 1.5 mm per side. Same reach, so a rib that holds joints stays 2 × (8 + `MinWall`) =
   18.4 mm wide; the joint is smaller (the owner found the old one too large for the ribs).
   The dovetail keeps its defaults (`JointWidth` 8 mm is shared with the jigsaw, so the
   dovetail default width becomes 6 mm as well; not printed yet).
3. **No corner radius for now** (FR-20): a long enough neck makes the joint usable. The neck
   corners remain the main sticking point; the owner revisits a corner radius after a few
   real projects.
4. **Hint for short necks in the panel.** When the jigsaw's neck is shorter than
   `SHORT_NECK` = 1.5 mm, or it has no neck at all, the caption under the joint drawing says
   so in the warning colour and suggests more reach or a smaller head. Nothing is refused and
   no warning code is added; 1.5 mm lies between the jamming 0.54 mm and the good 2.4 mm and
   is an estimate.
5. **Existing documents keep their values.** Defaults are only used for new splits and
   coupons; saved objects store every parameter.

## Options considered
- Clearance: **0.02** (chosen, measured), 0.04 (margin for less accurate printers), keep 0.15.
- Jigsaw: **6/8/3** (chosen: same rib width, more tolerant in the print), 8/10/4 (stronger
  lock, but ribs 4 mm wider).
- Short neck: **hint in the panel** (chosen), a warning code in the split, nothing, or a
  corner radius (more geometry, to be printed again).

## Consequences
- SPEC §7 and FR-20 change (v0.10). The junction exclusion radius `JointWidth/2 + JointReach +
  JointMargin` drops from 17 to 16 mm (ADR-0015).
- Tests that relied on the old defaults state their values explicitly or follow the new ones.
- The coupon's default clearance series is decided with the coupon tool (ADR-0026).
- Only one printer is measured. Feedback from other printers may move the clearance default.
