# Template map

This table gives the file and the hidden job for each pipeline step. The generator (phase 4) will use this table as its only source of names.

| Step | Stage | File | Hidden job | Reports |
| --- | --- | --- | --- | --- |
| Secret detection | `.pre` | `templates/sec/secret-detection.yml` | `.gitleaks-scan` | `gitleaks.json` |
| SAST, all languages | `sast` | `templates/sec/sast.yml` | `.semgrep-sast` | `gl-sast-report.json` (sast) |
| SCA, all languages | `sca` | `templates/sec/sca.yml` | `.trivy-fs-sca` | `trivy-fs.json` |
| Licence list | `sca` | `templates/sec/sca.yml` | `.trivy-fs-license` | `trivy-license.json` |
| Dockerfile lint | `lint` | `templates/sec/container.yml` | `.hadolint` | codequality |
| Container build | `package` | `templates/dev/container-build.yml` | `.buildkit-build` | dotenv `IMAGE_DIGEST_REF` |
| SBOM | `package` | `templates/sec/container.yml` | `.trivy-image-sbom` | `sbom.cdx.json` (cyclonedx) |
| Image scan | `image-scan` | `templates/sec/container.yml` | `.trivy-image-scan` | `trivy-image.json`, container_scanning |
| Image signature and attestations | `sign` | `templates/sec/container.yml` | `.cosign-sign` | `provenance.json` |
| Signature check | `gate` | `templates/sec/container.yml` | `.cosign-verify` | |
| Hard gate | `gate` | `templates/ops/gate.yml` | `.hard-gate` | `gate-result.json` |

## Languages

| Language | File | Build | Lint | Test | SAST | SCA |
| --- | --- | --- | --- | --- | --- | --- |
| JavaScript, TypeScript (npm) | `templates/dev/node.yml` | `.node-build` | `.node-lint` | `.node-test` | `.semgrep-sast` | `.node-sca` |
| Python (pip) | `templates/dev/python.yml` | `.python-build` | `.python-lint` | `.python-test` | `.python-sast` | `.python-sca` |
| Java (Maven) | `templates/dev/java-maven.yml` | `.maven-build` | `.maven-lint` | `.maven-test` | `.maven-sast` | `.maven-dependency-check` |
| Go | `templates/dev/go.yml` | `.go-build` | `.go-lint` | `.go-test` | `.go-sast` | `.go-sca` |

`.semgrep-sast` and `.trivy-fs-sca` apply to each language. The language SAST and SCA jobs are additional.

## Helpers

All helpers are in `templates/base/common.yml`. A job gets a helper with `!reference [.name, script]`.

| Helper | Gives |
| --- | --- |
| `.log-start`, `.log-end` | One line at the start and at the end of the job log |
| `.check-variable` | `check_variable NAME...`: stops the job when a variable is empty |
| `.registry-auth` | Login file for the GitLab container registry |
| `.oidc-aws` | Short-lived AWS identity from a GitLab ID token |
| `.fetch-catalog-script` | `fetch_catalog_script NAME`: gets a script from the catalog at `CATALOG_REF` |

## Which reports the gate reads

The gate reads `gitleaks.json`, `gl-sast-report.json`, `trivy-fs.json` and, for a container, `trivy-image.json`. The language tools (Bandit, gosec, SpotBugs, npm audit, pip-audit, govulncheck) stop their own job when they find a problem.
