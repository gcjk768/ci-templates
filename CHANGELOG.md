# Changelog

## v1.0.0 (2026-12-10)

First release. Reusable GitHub Actions workflows.

- `security.yml`: Gitleaks, Semgrep, Trivy.
- `node.yml`, `python.yml`, `java-maven.yml`, `go.yml`: lint, test, SAST and SCA for each language.
- `container.yml`: Hadolint, BuildKit build by digest, CycloneDX SBOM, Trivy image scan, Cosign keyless signature, SBOM attestation, SLSA build provenance, verification.
- `gate.yml` and `scripts/gate.py`: the hard gate, with an allowlist that has expiry dates.
- `scripts/check_catalog.py`: self-lint with ten checks. `versions.yml`: the one list of versions.
- One fixture application for each language. `ci.yml` runs each workflow on the fixtures.

Known limits:

- The findings do not go to the GitHub Security tab (no SARIF upload).
- OSV-Scanner, Gradle and the other languages are not in this version.
- Go 1.23 is at end of life. The catalog uses Go 1.27.

History: the first commit of this repository has the same design as GitLab CI templates.
