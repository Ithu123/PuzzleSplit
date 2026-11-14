# ADR-0006: Layered architecture — core / feature / gui

- Status: Proposed
- Date: 2026-11-14
- Deciders: Claude (proposal), Paul Baier (pending)
- Related: SPEC FR-50, FR-70, FR-71, NFR-03, NFR-06

## Context
**Most users, the owner included, work in the FreeCAD GUI. That is the primary use case.**
Scripting (FR-70) is a secondary use case. The layering below is *not* about how users work.
It is about how the code is organised internally, so that:
- the geometry (where almost all the bugs will be) can be tested automatically by agents,
  who can only run FreeCAD headless and cannot see or click the GUI;
- the parametric object recomputes correctly when a document is opened without a GUI (e.g.
  batch export, CI, or FreeCAD's own headless tools);
- the GUI stays a thin shell: commands, dialogs, icons.

## Decision
Use three layers. Imports only go downwards:

```
puzzlesplit/
  core/      pure geometry: seams, joints, partition, sampling, validation, params
             imports: FreeCAD (App), Part, stdlib — NEVER FreeCADGui / PySide
  feature/   FeaturePython proxies (Split, Piece), make_split(), property handling
             imports: core, FreeCAD, Part
  gui/       commands, task panels, view providers, icons, translations
             imports: feature, core, FreeCADGui, PySide
Init.py      registers nothing GUI-related
InitGui.py   registers the workbench (gui layer)
```

- `core` exposes `split_shape(shape, seams, params) -> SplitResult`. The result holds the
  pieces and the warnings. It never touches a document.
- Feature proxies keep no state outside properties (`dumps`/`loads` return `None`), so files
  stay loadable.
- A test (`tests/test_layering.py`) fails if `core` or `feature` imports a GUI module.

## Options considered
1. **Three layers, headless-first** — everything except the GUI is testable by agents. Scripts
   can call `core` or `feature` directly. Chosen.
2. **Classic macro-style workbench (GUI and logic mixed)** — common in FreeCAD addons, but
   untestable headless.

## Consequences
- The GUI stays thin. Most bugs are reproducible in tests.
- A little boilerplate (parameter dataclass ↔ FeaturePython properties).
