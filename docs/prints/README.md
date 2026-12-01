# Print log

Every physical test print is logged here (ADR-0011, item 7). The logs feed the defaults in
SPEC §7 and the acceptance prints of SPEC §8 (M5).

One file per print: `YYYY-MM-DD-<what>.md`. Photos go to `img/` with the same prefix. Strip
the photo metadata before committing (`magick in.jpg -auto-orient -strip out.jpg`): phone
photos can carry the location.

## Entry format

```markdown
# <date>: <what was printed>

| | |
|---|---|
| Printer | e.g. Prusa MK4S, 0.4 mm HF nozzle |
| Slicer / profile | e.g. PrusaSlicer, default 0.20 mm profile, no changes |
| Material | e.g. PLA, colour, brand |
| Object | coupon / split, with all joint parameters (type, width, reach, neck width or angle) |
| Thickness / material height | mm |
| Clearances | list |
| Orientation on the bed | seam along X or Y |

## Result
Per pair or per joint: assembles? (falls in / slides / press fit / does not go) · play
(wobbles / firm) · holds when lifted by one half? · where it touches or jams.

## Findings
What this means for the defaults, the geometry or the workflow.

## Follow-up
Next print or code change, with links to ADRs / STATUS.
```

## Index

| Date | Print | Main finding |
|---|---|---|
| 2026-11-29 | [Jigsaw coupon 8/8/4, 1 mm](2026-11-29-coupon-jigsaw-8-8-4.md) | Above 0.10 mm too loose; even at 0.00 the knob jams only at the neck corners, the head has play. |
| 2026-11-29 | [Jigsaw coupons A/B/C, 3.5 mm](2026-11-29-coupons-jigsaw-abc.md) | Pending (printing). |
