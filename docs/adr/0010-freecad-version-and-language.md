# ADR-0010: FreeCAD ≥ 1.1, English, no third-party dependencies

- Status: Accepted
- Date: 2026-11-14
- Deciders: Paul Baier (on Claude's proposal)
- Related: SPEC NFR-01, NFR-02, NFR-07

## Context
The reference environment is FreeCAD 1.1.4 (flatpak). The project is meant to be public and
installed through the Addon Manager. Flatpak and AppImage FreeCAD builds cannot `pip install`
easily.

## Decision
- Minimum FreeCAD **1.1** (declared in `package.xml`). No compatibility shims for 0.21 or 1.0.
- Python: whatever FreeCAD 1.1 bundles. Use no syntax newer than Python 3.10.
- **No third-party Python packages.** Only FreeCAD modules, PySide (through FreeCAD) and the stdlib.
- Code, identifiers, docs, UI strings and commits are in **English**. UI strings are wrapped for
  Qt translation from day one. Conversation with the owner is in German.

## Options considered
1. **1.1+, English, stdlib only** — simplest to install and test. Chosen.
2. **Support 1.0** — more users, but more API differences to test.
3. **Use numpy/shapely for 2D** — handy, but breaks installs on sandboxed FreeCAD builds.

## Consequences
- 2D geometry is done with Part (OCC) and plain Python.
- If FreeCAD 1.2 changes APIs, add a CI matrix entry, not shims.
