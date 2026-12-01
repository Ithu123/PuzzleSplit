# 2026-11-29: Jigsaw coupons A, B, C, 3.5 mm thick

Follow-up of the [first coupon](2026-11-29-coupon-jigsaw-8-8-4.md): does a longer neck stop
the jamming at the neck corners? Coupons made by the owner in the GUI, exported as 3MF.

| | |
|---|---|
| Printer | Prusa MK4S, 0.4 mm HF nozzle |
| Slicer / profile | PrusaSlicer, default profile, no changes |
| Material | Bambu Lab PLA; A white, B red, C black |
| Object | Coupons (FR-60), jigsaw, engraving on; see table |
| Thickness / material height | 3.5 mm |
| Clearances | 0.00, 0.02, 0.04, 0.06, 0.08, 0.10 mm |
| Orientation on the bed | seam along X (as the first print) |

| Coupon | Colour | Head / reach / neck width | Neck length | Lock per side |
|---|---|---|---|---|
| A | white | 8 / 8 / 4 mm | 0.54 mm | 2.0 mm |
| B | red | 8 / 10 / 4 mm | 2.54 mm | 2.0 mm |
| C | black | 6 / 8 / 3 mm | 2.40 mm | 1.5 mm |

**Files checked before printing** (agent, 2026-11-29, `build/Coupon A white.3mf`, `… B red`,
`… C black`, read only): 6 pairs each, 3.5 mm thick; head, reach and neck width as in the
table; the gap at the seam line and around the head equals the pair's clearance to 0.001 mm;
the head circle is meshed to within 0.001 mm. Note: the colours differ, and pigment can change
how a filament prints (shrinkage, line width); compare A, B and C with that in mind.

## Result

Per pair: assembles? (falls in / slides / press fit / does not go) · play ·
holds when lifted by one half? · where it touches or jams (head, neck corners).

### Coupons A - white coupons
Coupon-Pair | Press in      | press out | gaps/deformations | review
|---|---|---|---|---|
0.00        | tight         | raw force | slight deformation | the hight press in/out force is mainly because of the sharp edges at the (non exsistent)neck
0.02        |tight, less so than 0.00| firm | nearly none | second best of the coupons, still force is mainly because of the sharp edges at the (non exsistent)neck
0.04        |equal to 0.02 | equal to 0.02| none | best of the coupons, same neck problem
0.06        |tight, more than 0.02 | firm | gaps around the head | clearly only the neck holds this 
0.08        |tight, equal to 0.04 | see 0.06 | see 0.06 | see 0.06 
0.10        |tight, equal to 0.04 | see 0.06 | see 0.06 | see 0.06 


### Coupons B - red coupons
Coupon-Pair | Press in | press out | gaps/deformations | review
|---|---|---|---|---|
0.00        | firm |between firm and tight| sight gaps on the right side, visible gap around the neck | good
0.02        | comparable to 0.00 little bit less tight | see 0.00 | none | very good
0.04        |easy to firm | easy to firm | visible gap around the head, seam (?) at one corner | too loose already 
0.06        |see 0.04|see 0.04|see 0.04|see 0.04|see 0.04
0.08        |loose, wobbly |loose, wobbly | visible gaps between the parts and around the neck | far too loose
0.10        |see 0.08|see 0.08|see 0.08|see 0.08|see 0.08


### Coupons C - black coupons
Coupon-Pair | Press in | press out | gaps/deformations | review
|---|---|---|---|---|
0.00        | firm to tight | tight  | nearly none, only to the right | a little hard to press out, but good
0.02        |firm | firm | slight gaps between the parts, but no deformation, and no gap at the head - only one | very good 
0.04        |firm | firm | slight gaps between the parts, and around the head | good  
0.06        |firm to tight | firm to tight | visible gaps and slight deformation | 
0.08        |easy | easy |visible gaps | 
0.10        |





## Findings

I think the best option is to go for a standard of 0.02 as clearenc. With bigger parts 0.04 might be better, but for the sacke of stability press out is important

## Follow-up

Review by Claude Opus 5.5 and analysis of the [picture](/docs/prints/img/2026-11-30-coupons-jigsaw-A-B-C.jpg).
