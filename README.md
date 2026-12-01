# PuzzleSplit

*A FreeCAD workbench that splits large flat parts into interlocking puzzle pieces, so they
print on small beds.*

> **Status: alpha, in development.** Splitting, the task panel and the clearance coupon work in
> FreeCAD 1.1; the defaults are being calibrated with test prints (milestone M5). Not in the
> Addon Manager yet: install it from git (see *Development setup*). Details:
> [`docs/STATUS.md`](docs/STATUS.md).

## Idea

1. Model your sign, panel or tray in FreeCAD as usual.
2. Draw a sketch with the seams: straight, polyline or curved, wherever the design allows.
3. Run **PuzzleSplit**. You get separate pieces with jigsaw or dovetail joints and the right
   clearance. Joints are placed where the material is thick enough. The tool warns where the
   result would be weak.
4. Change the model, and the pieces update. Export them with FreeCAD's normal export.

It works with any printer. You decide where the seams go.

## How this project is built

PuzzleSplit is developed mostly by AI coding agents, working under the maintainer's direction.
The maintainer sets the scope and makes every design decision. The decisions are recorded as
[ADRs](docs/adr/README.md). Results are checked by automated headless tests and by real test
prints. Commits written with an agent carry a `Co-Authored-By` trailer.

## Development setup

Needs FreeCAD 1.1.4 as a flatpak (`org.freecad.FreeCAD`) and git with SSH access to GitHub.

```bash
git clone git@github.com:Ithu123/PuzzleSplit.git
cd PuzzleSplit
git config core.hooksPath .githooks     # activate the hooks (pre-push blocker check)
mkdir -p ~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod
ln -s "$PWD" ~/.var/app/org.freecad.FreeCAD/data/FreeCAD/v1-1/Mod/PuzzleSplit   # dev install
```

Restart FreeCAD after every code change; the workbench *PuzzleSplit* then appears in the
workbench list. Check the setup with the headless tests:

```bash
flatpak run --command=FreeCADCmd org.freecad.FreeCAD tests/run_tests.py
```

`build/` is not in git: test output, example documents and your own exported files (3MF/STL)
stay on the machine that made them. Copy them by hand if you need them elsewhere.
More for contributors and agents: [`AGENTS.md`](AGENTS.md).

## Documentation

- [Specification](docs/SPEC.md)
- [Architecture decisions](docs/adr/README.md)
- [Roadmap](docs/ROADMAP.md)
- [Prior art](docs/research/prior-art.md)

## License

[MIT](LICENSE). See [ADR-0012](docs/adr/0012-hosting-and-license.md) for the reasoning.
