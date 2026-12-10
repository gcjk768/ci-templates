# Workflow map

Each workflow is in `.github/workflows/`. Each one has the required input `app-name` and the optional input `app-dir` (default `.`).

## security.yml

| Job | Tool | Stops the run | Artifact |
| --- | --- | --- | --- |
| `secret-detection` | Gitleaks, full Git history | Yes, when it finds a secret | `scan__<app-name>__gitleaks` |
| `sast` | Semgrep | No, the gate decides | `scan__<app-name>__semgrep` |
| `sca` | Trivy, dependency files | No, the gate decides | `scan__<app-name>__trivy-fs` |

Input: `semgrep-config` (default `p/default`).

## Language workflows

| Workflow | Job | Tool | Artifact |
| --- | --- | --- | --- |
| `node.yml` | `lint` | `lint-cmd` (default `npm run lint`) | |
| | `build` | `build-cmd` (default `npm run build --if-present`) | |
| | `test` | `test-cmd` (default `npm test`) | `test-<app-name>-node` |
| | `sca` | npm audit, `audit-level` (default `high`) | `report-<app-name>-npm-audit` |
| `python.yml` | `lint` | Ruff, mypy | |
| | `test` | pytest, pytest-cov | `test-<app-name>-python` |
| | `sast` | Bandit, `bandit-level` (default `medium`) | `report-<app-name>-bandit` |
| | `sca` | pip-audit | `report-<app-name>-pip-audit` |
| `java-maven.yml` | `lint` | Checkstyle, `checkstyle-config` | |
| | `test` | `mvn verify`, Surefire, JaCoCo | `test-<app-name>-java`, `build-<app-name>-jar` |
| | `sast` | SpotBugs | `report-<app-name>-spotbugs` |
| | `dependency-check` | OWASP Dependency-Check, asleep behind `DEPENDENCY_CHECK_ENABLED` | `report-<app-name>-dependency-check` |
| `go.yml` | `lint` | gofmt, golangci-lint | |
| | `test` | `go build`, gotestsum | `test-<app-name>-go` |
| | `sast` | gosec | `report-<app-name>-gosec` |
| | `sca` | govulncheck | `report-<app-name>-govulncheck` |

Each language workflow has the input `image`. `go.yml` also has `lint-image` and `packages`. `python.yml` also has `requirements`, `dev-requirements`, `src`, `cov-source` and `bandit-exclude`.

The language SAST and SCA tools stop their own job when they find a problem. The gate does not read their reports.

## container.yml

| Job | Tool | Result |
| --- | --- | --- |
| `dockerfile-lint` | Hadolint | Stops at `hadolint-threshold` (default `error`) |
| `build` | BuildKit | Image in the GitHub container registry; output `image` as `name@sha256:...` |
| `sbom` | Trivy | Artifact `sbom-<app-name>` (CycloneDX) |
| `image-scan` | Trivy | Artifact `scan__<app-name>__trivy-image`; the gate decides |
| `sign` | Cosign keyless, `actions/attest-build-provenance` | Signature, SBOM attestation, SLSA build provenance |
| `verify` | Cosign, `gh attestation verify` | Stops when the signature or an attestation is not valid |

Inputs: `dockerfile` (default `Dockerfile`), `image-name` (default `ghcr.io/<owner>/<repository>`).

The caller job gives these permissions: `contents: read`, `packages: write`, `id-token: write`, `attestations: write`.

## gate.yml

| Input | Default | Use |
| --- | --- | --- |
| `severity` | `CRITICAL` | Lowest severity that blocks |
| `reports` | `gitleaks.json semgrep.json trivy-fs.json` | Report files. Add `trivy-image.json` for a container |
| `allowlist` | `.scan-allowlist.yml` | Accepted findings with expiry dates |

The job downloads each artifact with the name `scan__<app-name>__*`, then runs `scripts/gate.py` from the catalog at the commit of the workflow. Artifact: `gate-<app-name>`.
