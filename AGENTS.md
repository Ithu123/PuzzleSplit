# AGENTS.md — start here

PuzzleSplit is a **FreeCAD workbench** that splits plate-like solids into interlocking puzzle
pieces along user-drawn seam sketches, so that large flat parts can be printed on small 3D
printers. It is parametric, printer-agnostic, and works on BRep only.

This project is built by changing AI agents. **You have no memory of earlier sessions. The repo
does.**

## 1. Read before doing anything

1. [`docs/STATUS.md`](docs/STATUS.md) — current milestone, blockers, next steps.
2. [`docs/SPEC.md`](docs/SPEC.md) — requirements (stable IDs `FR-…`, `NFR-…`), scope, glossary.
3. [`docs/adr/README.md`](docs/adr/README.md) — decision index. Read every ADR touching your
   task.
4. [`docs/ROADMAP.md`](docs/ROADMAP.md) — milestones and their definitions of done.

## 2. Hard rules

- **Stay in scope.** If a task needs something listed as a non-goal in SPEC §3, or contradicts
  an Accepted ADR, stop and ask the owner. Do not work around it.
- **Decisions go into ADRs.** When you make a non-trivial design choice, add an ADR with status
  *Proposed* and list it in `STATUS.md` under "awaiting the owner". Never edit an Accepted ADR's
  decision; supersede it instead.
- **Layering (ADR-0006):** `puzzlesplit/core` and `puzzlesplit/feature` must never import
  `FreeCADGui` or `PySide`. `tests/test_layering.py` enforces this.
- **No third-party Python packages** (ADR-0010).
- **License MIT** (ADR-0012). Every `.py` file starts with
  `# SPDX-License-Identifier: MIT` (enforced by `tests/test_package.py`). Never copy GPL/LGPL
  code into the repo. MIT/BSD code only with attribution.
- **Tests:** every behaviour change comes with headless tests. Name them after requirement IDs
  (`test_fr11_…`). Run the full suite before you declare work done.
- **Never push** while `STATUS.md` has an unchecked `BLOCKER(push)` (a git hook enforces this).
  Commit or push only when the owner asks.
- **Language:** code, docs, UI strings and commits are in English. Talk to the owner in
  **German**.
- **Update `docs/STATUS.md` at the end of every session**: milestone, next steps, new risks,
  plus one line in the session log.

## 3. Environment

- FreeCAD **1.1.4 as a flatpak** (`org.freecad.FreeCAD`). Headless:
  ```bash
  flatpak run --command=FreeCADCmd org.freecad.FreeCAD tests/run_tests.py
  ```
  Subset: `flatpak run --env=PS_TESTS='test_layering*' --command=FreeCADCmd org.freecad.FreeCAD
  tests/run_tests.py`. Never pass extra CLI arguments: FreeCADCmd treats them as files to open.
- GUI smoke test (real GUI, offscreen; result also in `build/gui_smoke.log`, because the GUI
  redirects `print`):
  ```bash
  flatpak run --env=QT_QPA_PLATFORM=offscreen org.freecad.FreeCAD tests/gui_smoke.py
  ```
- Dev install: `~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/PuzzleSplit` is a symlink to
  this repo. Code changes take effect after restarting FreeCAD.
- FreeCAD 1.1.4 bundles Python 3.13. Scripts must `sys.stdout.flush()` before `os._exit()`,
  otherwise output is lost.
- ⚠ The flatpak sandbox **cannot see the host's `/tmp`**. Scripts run by FreeCAD must read and
  write inside the repo (use `build/`, which is gitignored).
- There is no pytest in FreeCAD's Python. Use stdlib `unittest` (ADR-0011).
- Git hooks live in `.githooks/`. Activate them once per clone with
  `git config core.hooksPath .githooks`.
- You cannot see the GUI. For GUI work, write the code and add steps to `docs/testing-gui.md`
  for the owner to check.

## 4. Layout

```
AGENTS.md          this file (CLAUDE.md imports it)
docs/SPEC.md       what
docs/adr/          why
docs/ROADMAP.md    when
docs/STATUS.md     where we are now
docs/research/     background (prior art, …)
docs/prints/       physical test-print logs (from M5)
examples/          runnable demos; output goes to build/
puzzlesplit/       python package: core/ feature/ gui/   (ADR-0006)
tests/             unittest suite + fixtures + run_tests.py
Init.py InitGui.py package.xml   FreeCAD addon entry points (from M0)
```

## 5. Definition of done for any task

- [ ] The tests for the touched requirements exist and pass headless.
- [ ] No layering violations.
- [ ] SPEC/ADR updated if behaviour or a decision changed.
- [ ] `docs/STATUS.md` updated.
