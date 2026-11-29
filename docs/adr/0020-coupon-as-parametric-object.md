# ADR-0020: Clearance coupon as a parametric object made by the split itself

- Status: Accepted (2026-11-29; object type and optional engraving chosen by the owner on 2026-11-20)
- Date: 2026-11-20
- Deciders: Claude (proposal), Paul Baier (parametric object, engraving optional, own digits)
- Related: SPEC FR-60, §7, §8; ADR-0005, ADR-0006, ADR-0010, ADR-0012

## Context
FR-60 wants a command and a script function that make coupon pieces: one joint type at a
series of clearances, so the user can find the clearance that fits their printer before the
real print (M5 calibrates the defaults with it). FR-60 also asked for the clearance value to be
engraved on each pair. Open: what the coupon looks like, whether it is parametric, and how the
digits are made without a font file (ADR-0010: no third-party dependencies; ADR-0012: no
font licences in the repo).

## Decision
1. **Made by the split.** Each pair is a small plate with one straight seam and exactly one
   joint, split by `core.split_shape` (*Even*, one joint, knob to the left). The coupon tests
   exactly the joints a real split makes, including the clearance code.
2. **Layout.** Pairs of about 22 × 34 mm (for the default 8 mm joint): the male half below the
   seam, the female half moved away by the joint depth plus 5 mm, so the knob is free. Four
   pairs per row (three until 2026-11-29), the first row at the top. Everything lies on z = 0, ready to print. The
   command puts the coupon to the right of the visible model.
3. **Parametric object (owner's choice).** `PuzzleSplit::Coupon` (FeaturePython) with
   `JointType` (Jigsaw / Dovetail), `JointWidth`, `JointDepth`, `JointNeckWidth` (until
   ADR-0022: `JointNeckRatio`),
   `DovetailAngle`, `Clearances` (default 0.00 to 0.30 in 0.05 steps: seven pairs; 0.00 added
   on the owner's wish on 2026-11-29), `Thickness` (default 3 mm) and `Engrave`. Its shape is a
   compound of all halves. `make_coupon(doc, like=split)` copies the joint of a split, or of
   the split a given piece belongs to; the command does this when a split or one of its pieces
   is selected (a click in the 3D view selects a piece, not the split: the owner's first GUI
   test got the default joint that way). The command reports the joint it used in the report
   view.
4. **Engraving optional (owner's choice), on by default.** The value (`0.15`, always two
   decimals) is engraved 0.4 mm deep on top of both halves, 4 mm high, 0.8 mm strokes.
5. **Own stroke digits (owner's choice).** `core/digits.py` has `0`–`9`, `.` and `-` as
   polylines. Strokes are widened in 2D with round ends, merged, extruded and cut in one boolean
   (≈ 0.1 s per half). No font file, the same result on every system.

## Options considered
- Coupon object: **parametric object** (chosen) vs. plain solids created once. Parametric
  costs little and lets the user try another joint size without a new coupon.
- Digits: **own stroke digits** (chosen); seven-segment digits from boxes (robust, but look
  technical); `Part.makeWireString` with a system font (best look, but the font differs per
  system and is not always there).
- Engraving with one cylinder and box per stroke segment was tried first: 0.7 s per half,
  8.7 s per coupon. Merging strokes in 2D brought the coupon down to 2.6 s.

## Consequences
- A coupon with the defaults recomputes in about 3 s (about 1.5 s without engraving).
- Only clearances whose text uses the stroke digits can be engraved; the font has no letters.
- The pair size follows `JointWidth`, `JointDepth` and the default `JointMargin` and
  `MinWall`; the coupon has no own properties for those.
- M5 decides whether the defaults (3 mm plate, 4 mm digits) print well.
