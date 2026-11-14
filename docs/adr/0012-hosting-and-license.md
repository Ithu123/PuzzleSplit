# ADR-0012: Hosting on Codeberg, license

- Status: **Proposed — BLOCKER for the first push** (see [`STATUS.md`](../STATUS.md))
- Date: 2026-11-14
- Deciders: Paul Baier (pending)
- Related: SPEC NFR-08, NFR-09

## Context
The project is public. Once code is pushed under a license, that grant cannot be revoked for the
pushed versions. Relicensing later needs the consent of every contributor. The license must
therefore be settled **before the first push**.

## Decision (proposed)
- **Hosting:** Codeberg (Forgejo). The Addon Manager can install from any git URL.
- **License:** **LGPL-2.1-or-later**, the same as FreeCAD. *Not yet confirmed by the owner.*
  The `LICENSE` file in the repo is a placeholder until this ADR is Accepted.

## Options considered
1. **LGPL-2.1-or-later** — same as FreeCAD, so code can move into FreeCAD core without friction.
   Modified versions of PuzzleSplit must stay open. Other programs may use it without becoming
   LGPL. There is no explicit patent clause.
2. **MIT** — maximally permissive. Anyone may close modified versions. It is compatible with
   FreeCAD, but improvements can disappear into closed forks.
3. **GPL-3.0-or-later** — strongest copyleft. Anything combined with it must be GPL. This
   complicates any use inside FreeCAD (LGPL) core.

Compatibility notes:
- MIT/BSD code (e.g. plate-splitter and CutLine3d, both MIT; BOSL2, verify its license before
  porting) may be ported with attribution.
- GPL code must not be copied in unless the project license becomes GPL.

## Consequences
- After acceptance: add SPDX headers (`# SPDX-License-Identifier: LGPL-2.1-or-later`) to all
  source files, and set `<license>` in `package.xml`.
- Contributions are accepted under the project license (inbound = outbound). There is no CLA.
