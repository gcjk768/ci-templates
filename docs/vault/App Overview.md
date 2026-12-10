---
tags: [active]
updated: 2026-12-10
---
# App Overview

A GitLab CI/CD template catalog. An application includes it at a `vX.Y.Z` tag and each job extends a hidden job.

- Versions and helpers: `templates/base/versions.yml`, `templates/base/common.yml`
- Language jobs and container build: `templates/dev/`
- Scans, SBOM, signature: `templates/sec/`
- Hard gate: `templates/ops/gate.yml`, `scripts/gate.py`
- Self-lint (one check for each known defect): `scripts/check_catalog.py`
- Unit tests: `scripts/tests/`
- Sample applications with pipelines: `fixtures/`
- Catalog pipeline: `.gitlab-ci.yml` (starts one child pipeline for each fixture)
- Rules: `docs/conventions.md`. Names: `docs/template-map.md`. Decisions: `docs/adr/`

Home: GitLab.com runs the pipelines. GitHub is a mirror. See [[Roadmap]].
