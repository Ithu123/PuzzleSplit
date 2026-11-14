# ADR-0011: Testing strategy — headless unittest + print protocol

- Status: Accepted. The CI platform is amended by ADR-0013 (GitHub Actions).
- Date: 2026-11-14
- Deciders: Paul Baier (on Claude's proposal)
- Related: SPEC NFR-06, §8, [`AGENTS.md`](../../AGENTS.md)

## Context
Agents cannot see the FreeCAD GUI, and fit quality is only verifiable by printing. The FreeCAD
flatpak has no pytest, and its sandbox cannot see the host's `/tmp`.

## Decision
1. **Automated tests** use stdlib `unittest`, run headless:
   `flatpak run --command=FreeCADCmd org.freecad.FreeCAD tests/run_tests.py`
   (or `FreeCADCmd tests/run_tests.py` on native installs).
2. **Fixtures are generator functions** (`tests/fixtures.py`): a plain plate, a plate with a
   rib, a plate with holes, a sign with a pocket, an A4+ CD page. No binary `.FCStd` fixtures.
3. **Invariant-based assertions**, not golden files:
   - every piece is valid and is a single solid;
   - piece count is as expected;
   - no overlap: the volume of `common` between any two pieces ≈ 0;
   - gap: the minimum distance between neighbouring pieces ≈ `Clearance` (±0.01 mm);
   - volume: Σ pieces + kerf volume ≈ base volume;
   - the expected warnings are present.
4. Test output goes to `build/` inside the repo (gitignored), **never `/tmp`**, because of the
   flatpak sandbox.
5. **Layering test**: `core` and `feature` must not import GUI modules (ADR-0006).
6. **GUI**: a manual checklist in `docs/testing-gui.md` (created in M4), run by the owner.
7. **Print protocol**: every physical test print is logged in `docs/prints/` (date, printer,
   material, parameters, result, photo optional). It feeds the defaults in SPEC §7.

## Options considered
1. **unittest via FreeCADCmd** — works in every FreeCAD install, matches FreeCAD's own test
   style. Chosen.
2. **pytest** — nicer, but not available inside flatpak FreeCAD.

## Consequences
- Every MUST requirement gets ≥ 1 test, and the test names reference requirement IDs
  (`test_fr11_clearance_on_curved_seam`).
- CI (Codeberg/Forgejo Actions with a FreeCAD AppImage) is planned for M6.
