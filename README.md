# PuzzleSplit

*A FreeCAD workbench that splits large flat parts into interlocking puzzle pieces, so they
print on small beds.*

> **Status: pre-alpha, design phase.** No usable code yet. See [`docs/STATUS.md`](docs/STATUS.md).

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

## Documentation

- [Specification](docs/SPEC.md)
- [Architecture decisions](docs/adr/README.md)
- [Roadmap](docs/ROADMAP.md)
- [Prior art](docs/research/prior-art.md)

## License

[MIT](LICENSE). See [ADR-0012](docs/adr/0012-hosting-and-license.md) for the reasoning.
