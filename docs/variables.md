# Variables

Each variable has a default, unless the table shows "required". Set a variable in the `variables` section of the pipeline or of one job. Put a secret in Settings > CI/CD > Variables.

## All templates

| Variable | Default | Read by | Use |
| --- | --- | --- | --- |
| `CI_IMAGE_PREFIX` | empty | `versions.yml` | Registry mirror in front of every image |
| `IMAGE_*` | see `versions.yml` | every job | Image of a job |
| `APP_DIR` | `.` | every job | Folder of the application |
| `ARTIFACT_EXPIRY` | `1 week` | every job | Time to keep artifacts |
| `CATALOG_PROJECT` | required for the gate | `.fetch-catalog-script` | Path of the catalog project |
| `CATALOG_REF` | required for the gate | `.fetch-catalog-script` | Tag of the catalog |

## Security

| Variable | Default | Read by | Use |
| --- | --- | --- | --- |
| `GITLEAKS_EXIT_CODE` | `1` | `.gitleaks-scan` | Exit code when a secret is found |
| `GITLEAKS_CONFIG` | empty | `.gitleaks-scan` | Path of a Gitleaks config file |
| `SEMGREP_CONFIG` | `p/default` | `.semgrep-sast` | Semgrep rule set |
| `TRIVY_SEVERITY` | all | Trivy jobs | Severities in the report |
| `DOCKERFILE` | `Dockerfile` | `.hadolint`, `.buildkit-build` | Path below `APP_DIR` |
| `HADOLINT_FAILURE_THRESHOLD` | `error` | `.hadolint` | Lowest level that fails the job |
| `IMAGE_DIGEST_REF` | from `.buildkit-build` | image jobs | Image as `name@sha256:...` |
| `COSIGN_IDENTITY_REGEXP` | this project | `.cosign-verify` | Identity that the signature must have |
| `NVD_API_KEY` | required, secret | `.maven-dependency-check` | Key for the NVD data download |

## Gate

| Variable | Default | Read by | Use |
| --- | --- | --- | --- |
| `GATE_ENABLED` | `true` | rules of the consumer job | The only "on" value is `true` |
| `GATE_SEVERITY` | `CRITICAL` | `.hard-gate` | Lowest severity that blocks |
| `GATE_REPORTS` | `gitleaks.json gl-sast-report.json trivy-fs.json` | `.hard-gate` | Report files, with a space between them |
| `GATE_ALLOWLIST` | `.scan-allowlist.yml` | `.hard-gate` | Accepted findings with expiry dates |

## Build and languages

| Variable | Default | Read by |
| --- | --- | --- |
| `BUILD_CONTEXT` | `$APP_DIR` | `.buildkit-build` |
| `IMAGE_NAME` | `$CI_REGISTRY_IMAGE` | `.buildkit-build` |
| `IMAGE_TAG` | `$CI_COMMIT_REF_SLUG-$CI_PIPELINE_IID` | `.buildkit-build` |
| `NODE_BUILD_CMD` | `npm run build --if-present` | `.node-build` |
| `NODE_LINT_CMD` | `npm run lint` | `.node-lint` |
| `NODE_TEST_CMD` | `npm test` | `.node-test` |
| `NPM_AUDIT_LEVEL` | `high` | `.node-sca` |
| `PYTHON_REQUIREMENTS` | `requirements.txt` | Python jobs |
| `PYTHON_DEV_REQUIREMENTS` | `requirements-dev.txt` | `.python-test` |
| `PYTHON_SRC` | `.` | `.python-lint`, `.python-sast` |
| `PYTHON_COV_SOURCE` | `.` | `.python-test` |
| `BANDIT_EXCLUDE` | `./tests,./.venv` | `.python-sast` |
| `BANDIT_LEVEL` | `medium` | `.python-sast` |
| `MAVEN_CLI_OPTS` | `-B -ntp` | Maven jobs |
| `MAVEN_CHECKSTYLE_CONFIG` | `google_checks.xml` | `.maven-lint` |
| `MAVEN_FAIL_ON_CVSS` | `7` | `.maven-dependency-check` |
| `GO_PACKAGES` | `./...` | Go jobs |

The tool versions (`RUFF_VERSION`, `GOSEC_VERSION` and the others) are in `templates/base/versions.yml`.
