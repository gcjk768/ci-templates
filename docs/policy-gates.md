# Policy gates

A policy gate is a rule about the full pipeline of an application. A later version will check each gate with a script and write a report. This page gives the rules now, so a person can check a caller workflow by hand.

| Id | Level | The gate holds when |
| --- | --- | --- |
| secret-detection | required | The caller uses `security.yml` |
| source-scan | required | At least one SAST tool is on |
| dependency-scan | required | At least one SCA tool is on |
| image-scan | required | A container repository uses `container.yml` |
| image-sign | recommended | The image has a signature, an SBOM attestation and build provenance |
| sbom | recommended | The pipeline makes a CycloneDX SBOM |
| prod-manual | required | The production deploy job uses an environment with required reviewers |
| prod-hard-gate | required | The production deploy job has `needs` with the gate job |
| lint | recommended | The language linter and the Dockerfile linter are on |
| unit-tests | recommended | Unit tests write a JUnit report and a coverage report |
| pinned-catalog | required | Each call of the catalog is at a `vX.Y.Z` tag or a commit SHA |
| pinned-images | required | No image has the tag `latest` |

## Status of a gate

| Status | Meaning |
| --- | --- |
| pass | The gate holds |
| later | The job is in the workflow but asleep behind a variable |
| opted out | The team recorded a reason |
| fail | The gate does not hold |

## What the catalog checks today

`scripts/check_catalog.py` checks `pinned-catalog` and `pinned-images` for the catalog. The fixture callers in `ci.yml` hold `secret-detection`, `source-scan`, `dependency-scan`, `lint`, `unit-tests` and `prod-hard-gate`. The Go fixture also holds `image-scan`, `image-sign` and `sbom`.
