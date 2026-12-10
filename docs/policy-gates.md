# Policy gates

A policy gate is a rule about the full pipeline of an application. The generator (phase 4) will check each gate and write the result to a report. This page gives the rules now, so a person can check a pipeline by hand.

| Id | Level | The gate holds when |
| --- | --- | --- |
| secret-detection | required | The secret scan is on |
| source-scan | required | At least one SAST tool is on (not for an IaC repository) |
| dependency-scan | required | At least one SCA tool is on |
| image-scan | required | A container repository scans the image |
| image-sign | recommended | A container repository signs the image and attests the SBOM and the provenance |
| sbom | recommended | The pipeline makes a CycloneDX SBOM |
| prod-manual | required | Each production deploy is `when: manual` |
| prod-hard-gate | required | A gate job that blocks is before the production deploy |
| iac-scan | required | An IaC repository runs at least one IaC scanner |
| lint | recommended | The language linter and the Dockerfile linter are on |
| unit-tests | recommended | Unit tests write a JUnit report and a coverage report |
| dast | recommended | A web application runs a DAST baseline scan |
| pinned-templates | required | Each include `ref` is a `vX.Y.Z` tag |
| pinned-images | required | No image has the tag `latest` |
| three-envs | recommended | A pipeline with production also has SIT and UAT |

## Status of a gate

| Status | Meaning |
| --- | --- |
| pass | The gate holds |
| later | The tool is in the pipeline but asleep behind a guard variable |
| opted out | The spec has a reason in `optOuts`. The pipeline header shows the reason |
| fail | The gate does not hold. A failed required gate stops the generator |

## What the catalog checks today

`scripts/check_catalog.py` checks `pinned-templates` and `pinned-images` for the catalog and its fixtures. The fixture pipelines hold `secret-detection`, `source-scan`, `dependency-scan`, `lint`, `unit-tests` and `prod-hard-gate`. The Go fixture also holds `image-scan`, `image-sign` and `sbom`.
