# 2026-11-29: Jigsaw coupon 8/8/4, 1 mm thick

First coupon print, done by the owner before the M5 plan, logged afterwards (2026-11-29).

| | |
|---|---|
| Printer | Prusa MK4S, 0.4 mm HF nozzle |
| Slicer / profile | PrusaSlicer, default profile, no changes |
| Material | PLA, white |
| Object | Coupon (FR-60): jigsaw, head diameter (`JointWidth`) 8 mm, reach (`JointDepth`) 8 mm, `JointNeckWidth` 4 mm, engraving on |
| Thickness / material height | 1 mm |
| Clearances | coupon defaults, 0.00 to 0.30 mm in 0.05 steps |
| Orientation on the bed | seam along X (owner, from memory) |

Derived shape (`core.joints`): the straight neck is only **0.54 mm** long, because the reach
equals the head diameter. The lock is 2.0 mm per side at 0.00 clearance.

![Pairs 0.05 (left) and 0.00 (right), assembled](img/2026-11-29-coupon-8-8-4-pairs.jpg)

![Neck area of both pairs, enlarged: 0.05 left, 0.00 right](img/2026-11-29-coupon-8-8-4-necks.jpg)

## Result

- **> 0.10 mm:** far too loose, useless on this printer (owner).
- **0.05 mm:** assembles; the head wobbles in the socket. In the photo the gap is visible all
  round the head, but it closes towards the neck.
- **0.00 mm:** the head does not touch the socket either. The pair has to be pressed in, but
  only at the corners where the neck meets the seam line (in the plane, not elephant's foot).
  In the photo the seam line next to the knob stays open: the neck corners hold the halves
  apart.

## Findings

1. **The clearance range of the coupon is far too wide for this printer.** The useful range is
   0.00–0.10 mm; steps of 0.05 mm are too coarse there.
2. **The fit is decided at the neck corners, not at the head.** On the socket side, the
   material between the seam line and the head circle ends in a tip only 0.54 mm high at the
   neck. That is about one line width of a 0.4 mm nozzle; the printer cannot make that tip,
   or the sharp inner corner of the knob half opposite it, to size. Both come out too big
   and collide, while the head itself prints to size. Hypothesis: a longer neck (more reach
   or a smaller head) and/or a corner radius at the neck (FR-20, open until M5) fixes this.
3. A 1 mm coupon is thinner than the material the joints sit in on the reference projects
   (CD page rib 3.5 mm, sign frame 4 mm), and one fifth of it is first layer. The next
   coupons use 3.5 mm.

## Follow-up

Next print (owner, coupons made in the GUI as any user would), all with `Thickness` 3.5 mm,
`Clearances` 0.00, 0.02, 0.04, 0.06, 0.08, 0.10:

| Coupon | Head / reach / neck width | Neck length | Lock per side | Rib for joints |
|---|---|---|---|---|
| A (as before) | 8 / 8 / 4 mm | 0.54 mm | 2.0 mm | 18.4 mm |
| B (more reach) | 8 / 10 / 4 mm | 2.54 mm | 2.0 mm | 22.4 mm |
| C (smaller head) | 6 / 8 / 3 mm | 2.40 mm | 1.5 mm | 18.4 mm |

B and C separate the neck length from the head size; C keeps today's footprint. If the neck
corners still jam with a 2.4 mm neck, the corner radius at the neck (FR-20) is next (ADR).

Workflow finding (owner): for a test series the coupon must be editable directly; today the
owner creates a new coupon for every variant. The properties can be changed in the property
view (GUI checklist §7), but that is not how the owner works with it: a coupon task panel
(double-click, like the split) is needed in M5, see STATUS.
