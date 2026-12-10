---
tags: [active]
updated: 2026-12-10
---
# App Overview

A catalog of reusable GitHub Actions workflows. An application calls it at a `vX.Y.Z` tag.

- Reusable workflows: `.github/workflows/security.yml`, `node.yml`, `python.yml`, `java-maven.yml`, `go.yml`, `container.yml`, `gate.yml`
- Self-test (calls each workflow on the fixtures): `.github/workflows/ci.yml`
- One list of versions: `versions.yml`
- Hard gate: `scripts/gate.py`
- Self-lint (ten checks): `scripts/check_catalog.py`
- Unit tests: `scripts/tests/`
- Sample applications: `fixtures/`
- Rules: `docs/conventions.md`. Names: `docs/workflow-map.md`. Decisions: `docs/adr/`

Home: <https://github.com/gcjk768/ci-templates>. See [[Roadmap]].

Diagrams: `docs/diagrams/architecture.drawio.png`, `docs/diagrams/github-wireframe.drawio.png`.
