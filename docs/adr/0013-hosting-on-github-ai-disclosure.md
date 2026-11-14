# ADR-0013: Hosting on GitHub; disclose AI-assisted development

- Status: Accepted
- Date: 2026-11-14
- Deciders: Paul Baier
- Related: supersedes the hosting part of ADR-0012 (the MIT license stays in force), amends the
  CI platform named in ADR-0011, SPEC NFR-08, NFR-09

## Context
ADR-0012 chose Codeberg as the host. The Codeberg community is very critical of LLM-assisted
development. This project is mostly written by AI agents (see ADR-0001 and ADR-0012), so
hosting it there would cause friction with the platform and its community.

## Decision
- **Hosting: GitHub.** The account or organisation is still to be chosen. `package.xml` holds the
  placeholder `OWNER`.
- **CI: GitHub Actions** with a FreeCAD AppImage, running `tests/run_tests.py`. This replaces
  the "Codeberg/Forgejo Actions" in ADR-0011. The rest of ADR-0011 stands.
- **Disclosure:** the README states openly that the project is developed with AI agents, and
  that the maintainer makes the decisions (ADRs) and reviews the results (tests, print logs).
  Commits keep their `Co-Authored-By` trailers.

## Options considered
1. **GitHub** — FreeCAD itself, the official addon index (FreeCAD/FreeCAD-addons) and most
   addons live there. It has the best visibility, Actions for CI, and AI-assisted development
   is common there. Chosen.
2. **GitLab.com** — a full alternative, but less common in the FreeCAD ecosystem.
3. **Self-hosted Forgejo/Gitea** — full control, but it needs maintenance, has little
   visibility, and is awkward for outside contributors.
4. **Codeberg** — rejected, see the context.

## Consequences
- Release steps (M6) target GitHub: the repository, Actions CI, and an entry in the addon
  index.
- The AI disclosure in the README is part of the project's public face. Keep it accurate when
  the way of working changes.
