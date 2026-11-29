# ADR-0023: A joint must still lock after the clearance

- Status: Accepted (2026-11-29, option B)
- Date: 2026-11-29
- Deciders: Paul Baier (owner), Claude (proposal, from the M4/M4.5 review)
- Related: SPEC FR-20, FR-50, §7; ADR-0005, ADR-0008, ADR-0020, ADR-0022

## Context
A joint locks because its widest part cannot pass through the opening of its socket. The
difference, per side, is the **undercut**. The clearance eats into it: every piece is shrunk by
`Clearance`/2 (ADR-0005), so the knob gets narrower and the socket opening wider.

Today's validation does not look at the undercut:
- jigsaw: `JointDepth > JointWidth/2` and `NeckWidth < JointWidth` (ADR-0022, decision 3);
- dovetail: the base must not vanish.

Both rules hold for joints that cannot lock at all once the clearance is applied. The M4/M4.5
review found this for the **short knob** (ADR-0022: no straight neck, the head circle meets
the seam line itself). There the neck width has no effect, and the opening is the chord of
the head circle on the seam line, which gets wider the less reach there is. Undercut per side,
head Ø 8 mm, neck 4 mm (values from the formulas below):

| Reach | Knob | c = 0 | c = 0.15 mm (default) | c = 0.30 mm |
|---|---|---|---|---|
| 8 mm (default) | neck | 2.00 | 1.85 | 1.70 |
| 7 mm | short | 1.35 | 1.09 | 0.83 |
| 6 mm | short | 0.54 | 0.33 | 0.14 |
| 5.5 mm | short | 0.29 | 0.11 | **−0.07** |
| 5 mm | short | 0.13 | **−0.04** | **−0.21** |

At reach 5 mm and the default clearance the pieces simply fall apart, but the split accepts
the values. The same happens with a wide neck (Ø 8 mm, neck 7.5 mm, c = 0.30: −0.05) and with
a shallow dovetail (8 mm, 15°, reach 1 mm, c = 0.30: −0.12).

This matters for M5. The owner found the default joints too large for the CD page ribs, so
the calibration will most likely try a smaller reach, and that leads straight to this case.
The coupon validates every clearance (ADR-0020), so today it would print pairs that cannot
hold.

The panel drawing already shows the real opening and says "the neck width has no effect"
for a short knob (done in the review clean-up, no decision needed). This ADR is about what
the validation does.

## Undercut formulas
`r = JointWidth/2`, `N = JointNeckWidth`, `c = Clearance`, `cy = JointDepth − r` (centre of the
head), θ = `DovetailAngle`, `a` = half the dovetail base. Exact for the straight pull out of
the socket, from the offset geometry of ADR-0005:

- jigsaw with neck: `u = r − N/2 − c`
- jigsaw, short knob: `u = (r − c/2) − sqrt((r + c/2)² − (cy − c/2)²)`, and `u = −c` if
  `cy ≤ c/2`
- dovetail: `u = (JointWidth/2 − a) − c · (tan θ + 1/cos θ)`

## Decision (option B)
1. Add `core.joints.undercut(params)` with the formulas above. `SplitParams.validated()`
   refuses `u ≤ 0` with a `ParamError`. The message explains the cause and what to change, e.g.
   "jigsaw: with reach 5 mm and clearance 0.15 mm the knob cannot lock (undercut −0.04 mm);
   more reach, a narrower neck or less clearance". It marks `JointDepth` for a short knob and
   for a dovetail, and `JointNeckWidth` for a knob with a neck.
2. The panel drawing shows the undercut at the current clearance in its caption ("locks by
   1.9 mm per side").
3. The existing rules of ADR-0022 (decision 3) stay as they are. The new rule is added to
   them, not swapped in.
4. A warning for an undercut that is too small to hold in print is not part of this ADR. Its
   threshold comes from the M5 coupon prints, like the neck printability warning
   (ADR-0022, decision 6).

## Options considered
1. **A: keep as today, only the drawing** — no risk for existing files, but splits and
   coupons with joints that cannot hold are accepted without a word.
2. **B: refuse `u ≤ 0`** (proposed) — the same kind of rule as the existing "otherwise it
   cannot lock" checks. A joint that cannot hold is never what the user wants, so this is an
   error, not a warning (ADR-0008 warns about things that can be intended).
3. **C: B plus a warning below a fixed undercut, e.g. 0.5 mm** — useful, but any number
   picked today is a guess. Better after M5.
4. **D: a warning only (`joint-no-lock`)** — files never fail, but the coupon would still
   print useless pairs, and the warning is easy to miss.

## Consequences
- A split or coupon that was saved with values that cannot lock fails on its next recompute.
  The pieces keep their last good result, and the panel shows the message with the field
  marked (ADR-0019). The owner's `build/gui_test_document.FCStd` has to be checked by opening
  it.
- A coupon refuses a clearance list in which the largest clearance cannot lock, and the
  message names that clearance. For a short reach this limits the coupon's range. That is
  intended: such a pair cannot hold.
- New tests: the formulas against the table above (`test_fr20_…`), a validation test with the
  field at fault (`test_fr50_…`), and a coupon test.
- SPEC §7: the notes for `JointDepth` and `JointNeckWidth` get "must still lock after the
  clearance (ADR-0023)".
