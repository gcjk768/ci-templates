# ci-templates

[![self-test](https://github.com/gcjk768/ci-templates/actions/workflows/ci.yml/badge.svg)](https://github.com/gcjk768/ci-templates/actions/workflows/ci.yml)

A catalog of reusable GitHub Actions workflows. An application repository calls the catalog at a fixed tag and gets the lint, the tests, the security scans, a signed container image, and a gate that stops a release with critical findings.

The catalog tests itself. Each push runs every reusable workflow on the small applications in `fixtures/`. Open the [latest run](https://github.com/gcjk768/ci-templates/actions/workflows/ci.yml) to see the full pipeline.

I built this project in my own time, with public tools only. It uses the design of a pipeline template catalog that I built and operated at work: one shared catalog, fixed versions, scan jobs that report, and one gate that decides.

## How it works

![Architecture: an application calls the catalog, the scans report, one gate decides](docs/diagrams/architecture.drawio.png)

The numbers in the diagram match the steps in its legend.

## What an application team sees

This wireframe shows a GitHub Actions run of an application that calls the catalog: one card for each reusable workflow, the gate before the deploy job, the output of the gate when it passes and when it blocks, and the scan reports as artifacts. It is a wireframe, not a screenshot. For a real run, open the [latest self-test run](https://github.com/gcjk768/ci-templates/actions/workflows/ci.yml).

![Wireframe of a GitHub Actions run that uses the catalog](docs/diagrams/github-wireframe.drawio.png)

You can open the two `.drawio.png` files in [draw.io](https://app.diagrams.net) to change them. The diagram data is in the image.

## Quick start

Add this file to an application repository as `.github/workflows/ci.yml`.

```yaml
name: ci

on:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  python:
    uses: gcjk768/ci-templates/.github/workflows/python.yml@v1.0.0
    with:
      app-name: my-app

  security:
    uses: gcjk768/ci-templates/.github/workflows/security.yml@v1.0.0
    with:
      app-name: my-app

  gate:
    needs: [python, security]
    uses: gcjk768/ci-templates/.github/workflows/gate.yml@v1.0.0
    with:
      app-name: my-app
```

Put the deploy job after `gate` with `needs: gate`. `.github/workflows/ci.yml` in this repository is a full example with four languages and a container.

## Workflows

| Workflow | Jobs | Tools |
| --- | --- | --- |
| `security.yml` | `secret-detection`, `sast`, `sca` | Gitleaks (full history), Semgrep, Trivy |
| `node.yml` | `lint`, `build`, `test`, `sca` | npm, ESLint, Vitest or Jest, npm audit |
| `python.yml` | `lint`, `test`, `sast`, `sca` | Ruff, mypy, pytest, Bandit, pip-audit |
| `java-maven.yml` | `lint`, `test`, `sast`, `dependency-check` | Checkstyle, JUnit, JaCoCo, SpotBugs, OWASP Dependency-Check |
| `go.yml` | `lint`, `test`, `sast`, `sca` | gofmt, golangci-lint, gotestsum, gosec, govulncheck |
| `container.yml` | `dockerfile-lint`, `build`, `sbom`, `image-scan`, `sign`, `verify` | Hadolint, BuildKit, Trivy, CycloneDX, Cosign keyless, GitHub build provenance |
| `gate.yml` | `hard-gate` | `scripts/gate.py` |

`docs/workflow-map.md` lists each input and each artifact.

## Design rules

- **Fixed versions.** Each image has a version tag and each action has a full commit SHA. `versions.yml` is the one list. No `latest`.
- **Least privilege.** The default permission of each workflow is `contents: read`. A job that writes (image push, signature) asks for that permission itself.
- **No long-lived keys.** Image signing and build provenance use the GitHub OIDC token. The catalog has no secret of its own.
- **No script injection.** A `run` step gets an input through an environment variable, not through `${{ }}`.
- **The gate blocks.** `gate.py` exits with 1 for a finding at or above the severity, and with 2 when it cannot read a report. An accepted finding needs a reason and an expiry date.
- **Same image from build to deploy.** After the build, each job uses the image by digest.
- **Asleep, not removed.** A job that cannot run yet stays in the workflow behind a repository variable. It starts when the variable is `true`.

`docs/conventions.md` gives the full list. `docs/adr/` gives the reason for each main decision.

## Defects that the self-tests prevent

These defects are common in shared pipeline templates. `scripts/check_catalog.py` looks for each one in every workflow. `scripts/tests/test_check_catalog.py` proves that each check finds a planted copy of the defect.

| Defect | Check |
| --- | --- |
| A gate that cannot block (`continue-on-error`, or no exit code) | `check_gate`, `test_gate.py`, job `gate-blocks` |
| A gate that does not wait for the scans | `check_gate` |
| One flag compared with different values in different files | `check_flags` |
| The same tool with different versions in different workflows | `check_versions` |
| An image or a runner with `latest` | `check_versions` |
| An action pinned to a tag or a branch | `check_actions_pinned` |
| An example that calls the catalog at a branch | `check_pinned_refs` |
| A workflow with no `permissions`, or with write access for every job | `check_permissions` |
| An input with no default and no description | `check_inputs` |
| An input used directly in a shell script (script injection) | `check_no_injection` |
| A call to a workflow file that does not exist | `check_local_uses` |

## Test the catalog

```bash
pip install pyyaml pytest yamllint
python -m pytest scripts/tests      # unit tests of the gate and the self-lint
python scripts/check_catalog.py     # self-lint of every workflow
yamllint --strict .
docker run --rm -v "$PWD:/repo" -w /repo rhysd/actionlint:1.7.12
```

## Repository layout

```
.github/workflows/   reusable workflows, and ci.yml (the self-test)
versions.yml         the one list of image tags, tool versions and action commits
scripts/             gate.py, check_catalog.py, unit tests
fixtures/            one small application for each language
docs/                conventions, workflow map, ADRs
```

## Status

| Phase | Content | State |
| --- | --- | --- |
| 1 | Security scans, Node.js, Python, Java (Maven), Go, container build, SBOM, signature, hard gate | Done |
| 2 | Kotlin, .NET, Rust, PHP, Ruby, C and C++, Shell, Gradle, IaC scans | Planned |
| 3 | Deploy workflows with cloud OIDC, DAST, performance tests | Planned |
| 4 | Generator: one spec file gives the caller workflow and a report | Planned |

## Licence

MIT. See `LICENSE`.
