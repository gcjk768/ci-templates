# Changelog

## v0.1.0 (2026-12-10)

First version. Phase 1 of 5.

Added:

- `templates/base`: `versions.yml`, `common.yml` (`.log-start`, `.log-end`, `.check-variable`, `.registry-auth`, `.oidc-aws`, `.fetch-catalog-script`).
- `templates/sec`: `.gitleaks-scan`, `.semgrep-sast`, `.trivy-fs-sca`, `.trivy-fs-license`, `.hadolint`, `.trivy-image-scan`, `.trivy-image-sbom`, `.cosign-sign`, `.cosign-verify`.
- `templates/dev`: Node.js, Python, Java (Maven) and Go jobs; `.buildkit-build`.
- `templates/ops`: `.hard-gate`.
- `scripts/gate.py` and `scripts/check_catalog.py`, with unit tests.
- One fixture application for each language, with a self-test pipeline.

Known limits:

- No GitLab `secret_detection` and `dependency_scanning` report. Gitleaks and Trivy do not write these formats for these scans. The native JSON reports are artifacts.
- OSV-Scanner is not in this version. Its image has no shell, so it cannot be the image of a GitLab job.
- Go 1.23 is at end of life. The catalog uses Go 1.27.
