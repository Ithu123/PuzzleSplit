# ADR-0012: Hosting on Codeberg, MIT license

- Status: Accepted. The hosting part is superseded by ADR-0013 (GitHub). The MIT license stays
  in force.
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: SPEC NFR-08, NFR-09, ADR-0010

## Context
The project is public. Once code is pushed under a license, that grant cannot be revoked for the
pushed versions, so the license had to be settled before the first push. Earlier drafts of this
ADR proposed LGPL-2.1-or-later, because that is FreeCAD's license. This decision was made from
the project's facts, not from that draft.

| Fact | Consequence for the license |
|---|---|
| Python workbench. It imports only FreeCAD, OCCT and PySide (all LGPL) and no third-party packages (ADR-0010). | Any common free license works. Importing LGPL code does not restrict the choice. |
| The code is tightly bound to FreeCAD's Part API. | A company can hardly reuse it in closed form without rewriting it. Copyleft would guard against a risk that barely exists. |
| Comparable tools (plate-splitter, CutLine3d, PrintSplitWeb) are MIT. BOSL2 is BSD-2-Clause. | With MIT, joint shapes and ideas can be exchanged in both directions without friction. |
| Code may move into FreeCAD itself one day (which requires LGPL-2.1+ compatibility). | MIT code may be included in LGPL projects, so this is no obstacle. GPL would be one. Apache-2.0 is incompatible with LGPL-2.1. |
| Most of the code is written by AI agents. | Whether pure AI output is protected by copyright is unclear. German law (§ 2 Abs. 2 UrhG) requires a "personal intellectual creation". Copyleft can only be enforced through copyright, so its advantage rests on shaky ground here. For a permissive license the question hardly matters in practice. |
| One author, no external contributions yet. | Switching is easy now. Leaving copyleft later would need every contributor's consent. From MIT, a change is possible at any time. |

## Decision
- **License: MIT.** The full text is in `LICENSE`. Every source file carries
  `SPDX-License-Identifier: MIT`. A test enforces this.
- **Hosting: Codeberg** (Forgejo). The Addon Manager can install from any git URL. The account
  or organisation is still to be chosen (`package.xml` holds the placeholder `OWNER`).
- Contributions are accepted under the project license (inbound = outbound). There is no CLA.

## Options considered
1. **MIT** — short, widely understood, matches the neighbouring tools, can be included in
   FreeCAD (LGPL), and does not depend on the AI-copyright question. Chosen.
2. **LGPL-2.1-or-later** — the usual choice around FreeCAD, and a reasonable one. But it was
   written for C libraries, not Python applications. Terms like "Library" and "work that uses the
   Library" apply only vaguely to a workbench plugin. Its main benefit, "modified versions stay
   open", carries little weight here (see the table).
3. **GPL-3.0-or-later** — strongest copyleft. It would block inclusion in FreeCAD core.
4. **Apache-2.0** — has a patent clause, but is incompatible with LGPL-2.1, so it would block
   inclusion in FreeCAD core.

This is not legal advice. It is a deliberate choice for a hobby open-source project.

## Consequences
- Anyone may use, modify and redistribute PuzzleSplit, including in closed or commercial
  products, as long as they keep the copyright notice and license text.
- MIT/BSD code from other projects may be ported with attribution. GPL or LGPL code must not
  be copied into this repository, because that would change the license of the combined work.
  FreeCAD itself is only *imported*, which is fine.
- `package.xml` declares `MIT`.
