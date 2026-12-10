# ci-templates

[![GitLab pipeline](https://gitlab.com/gcjk768/ci-templates/badges/main/pipeline.svg)](https://gitlab.com/gcjk768/ci-templates/-/pipelines)
[![GitHub self-test](https://github.com/gcjk768/ci-templates/actions/workflows/ci.yml/badge.svg)](https://github.com/gcjk768/ci-templates/actions/workflows/ci.yml)

The pipelines run on GitLab: <https://gitlab.com/gcjk768/ci-templates>. The GitHub repository is a mirror.

A GitLab CI/CD template catalog. An application repository includes the catalog at a fixed tag, then each pipeline job extends one hidden job. The catalog supplies the build, the tests, the security scans and a gate that stops a release with critical findings.

The catalog tests itself. Its pipeline starts one child pipeline for each sample application in `fixtures/`, with the templates of the commit under test.

## Status

| Phase | Content | State |
| --- | --- | --- |
| 1 | Base helpers, secret detection, SAST, SCA, Node.js, Python, Java (Maven), Go, container build, image scan, SBOM, signature, hard gate | Done |
| 2 | Kotlin, .NET, Rust, PHP, Ruby, C and C++, Shell, static web, Gradle, IaC scans | Planned |
| 3 | Deploy targets, DAST, performance tests | Planned |
| 4 | Generator: one `cicd-spec.yaml` gives a full `.gitlab-ci.yml` and a report | Planned |
| 5 | Presets: one file for each common application shape | Planned |

## How it works

```mermaid
flowchart LR
  subgraph app["Application repository"]
    ci[".gitlab-ci.yml<br/>include: project, ref: vX.Y.Z<br/>jobs: extends + stage"]
  end
  subgraph catalog["ci-templates (this repository)"]
    base["templates/base<br/>versions, helpers"]
    dev["templates/dev<br/>build, lint, test"]
    sec["templates/sec<br/>secrets, SAST, SCA, image"]
    ops["templates/ops<br/>hard gate"]
    gate["scripts/gate.py"]
  end
  ci --> dev & sec & ops
  dev & sec & ops --> base
  ops --> gate
```

Stages have a fixed order. A pipeline lists only the stages that have a job.

```mermaid
flowchart LR
  pre[".pre<br/>secrets"] --> lint --> build --> sast --> sca --> test --> package["package<br/>image, SBOM"] --> scan["image-scan"] --> sign --> gate["gate<br/>blocks"] --> prd["deploy-prd<br/>manual"]
```

## Quick start

1. Add the catalog to the `.gitlab-ci.yml` of the application. Use a tag, not a branch.

   ```yaml
   include:
     - project: gcjk768/ci-templates
       ref: v0.1.0
       file:
         - /templates/dev/python.yml
         - /templates/sec/secret-detection.yml
         - /templates/sec/sast.yml
         - /templates/sec/sca.yml
         - /templates/ops/gate.yml

   variables:
     CATALOG_PROJECT: gcjk768/ci-templates
     CATALOG_REF: v0.1.0

   stages: [lint, sast, sca, test, gate]
   ```

2. Add one job for each step. A job extends a hidden job and sets only the stage.

   ```yaml
   secret-detection:
     extends: .gitleaks-scan
     stage: .pre

   lint:
     extends: .python-lint
     stage: lint

   sast-semgrep:
     extends: .semgrep-sast
     stage: sast

   sca-trivy:
     extends: .trivy-fs-sca
     stage: sca

   unit-test:
     extends: .python-test
     stage: test

   hard-gate:
     extends: .hard-gate
     stage: gate
     rules:
       - if: $GATE_ENABLED == "true"
   ```

3. Push. Read the job logs and the report artifacts.

Each folder in `fixtures/` is a full example. `docs/template-map.md` lists every hidden job.

## What phase 1 contains

| Area | Hidden jobs | Tool |
| --- | --- | --- |
| Secret detection | `.gitleaks-scan` | Gitleaks, full Git history |
| SAST | `.semgrep-sast` | Semgrep, GitLab SAST report |
| SCA | `.trivy-fs-sca`, `.trivy-fs-license` | Trivy |
| Node.js | `.node-build`, `.node-lint`, `.node-test`, `.node-sca` | npm, ESLint, Vitest or Jest, npm audit |
| Python | `.python-build`, `.python-lint`, `.python-test`, `.python-sast`, `.python-sca` | pip, Ruff, mypy, pytest, Bandit, pip-audit |
| Java | `.maven-build`, `.maven-lint`, `.maven-test`, `.maven-sast`, `.maven-dependency-check` | Maven, Checkstyle, JUnit, JaCoCo, SpotBugs, OWASP Dependency-Check |
| Go | `.go-build`, `.go-lint`, `.go-test`, `.go-sast`, `.go-sca` | golangci-lint, gotestsum, gosec, govulncheck |
| Container | `.hadolint`, `.buildkit-build`, `.trivy-image-scan`, `.trivy-image-sbom`, `.cosign-sign`, `.cosign-verify` | Hadolint, BuildKit rootless, Trivy, CycloneDX, Cosign keyless |
| Gate | `.hard-gate` | `scripts/gate.py` |

## Design rules

- **Hidden jobs only.** A template never makes a visible job. The application decides the stage and the rules.
- **Fixed versions.** Every image tag and tool version is in `templates/base/versions.yml`. No `latest`. One variable, `CI_IMAGE_PREFIX`, puts a registry mirror in front of every image.
- **No long-lived cloud keys.** Cloud login and image signing use GitLab ID tokens (OIDC).
- **The gate blocks.** `gate.py` exits with 1 for a finding at or above `GATE_SEVERITY`, and with 2 when it cannot read a report. An accepted finding needs a reason and an expiry date.
- **Asleep, not removed.** A job that cannot run yet stays in the pipeline behind a guard variable. It starts when the variable has a value.
- **A missing variable fails fast.** `check_variable` stops the job with a clear message.

`docs/conventions.md` gives the full list. `docs/adr/` gives the reason for each main decision.

## Defects that the self-tests prevent

These defects are common in shared pipeline templates. `scripts/check_catalog.py` looks for each one in every pipeline, and `scripts/tests/test_check_catalog.py` proves that each check finds a planted copy of the defect.

| No. | Defect | Check |
| --- | --- | --- |
| 1 | A gate that cannot block (`allow_failure: true`, or no exit code) | `check_jobs`, `test_gate.py` |
| 2 | One flag compared with different values in different files | `check_flags` |
| 3 | A versions file that needs a second file | `check_versions_file` |
| 4 | An example that includes the catalog from a branch | `check_pinned_refs` |
| 5 | An image without the common prefix, or with `latest` | `check_versions_file`, `check_jobs` |
| 6 | A job with no image, or a variable with no default and no check | `check_jobs`, `check_variables` |
| 7 | `when: manual` in a hidden job, which makes each rule manual | `check_jobs` |
| 8 | Image push and deploy with no order | `check_stage_order` |
| 9 | DAST before the deploy that it tests | `check_stage_order` |
| 10 | A helper from a file that the template does not include | `check_references` |

## Test the catalog

```bash
pip install pyyaml pytest yamllint
python -m pytest scripts/tests      # unit tests of the gate and the self-lint
python scripts/check_catalog.py     # self-lint of every template
yamllint --strict .

# Run a fixture pipeline on your computer (Docker is necessary).
npx gitlab-ci-local --file fixtures/python/.gitlab-ci.yml
```

On GitLab, the pipeline in `.gitlab-ci.yml` does the same checks, then starts the four fixture pipelines.

## Repository layout

```
templates/base/   versions.yml (all versions), common.yml (helpers)
templates/dev/    build, lint and test jobs for each language; container build
templates/sec/    secret detection, SAST, SCA, image scan, SBOM, signature
templates/ops/    hard gate
scripts/          gate.py, check_catalog.py, unit tests
fixtures/         one small application for each language, with its pipeline
docs/             conventions, template map, variables, ADRs
```

## Licence

MIT. See `LICENSE`.
