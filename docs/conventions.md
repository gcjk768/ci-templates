# Conventions

These rules apply to every workflow in the catalog. `scripts/check_catalog.py` checks the rules that a script can check.

## Reusable workflows

1. A reusable workflow has the trigger `workflow_call` only. The caller decides when it runs.
2. Each input has a description and a type. An input has a default, unless it is required.
3. Each workflow has the input `app-name`. The name is part of each artifact name, so two applications in one repository do not mix their reports.
4. The workflow-level `permissions` are `contents: read`. A job that writes lists its permissions itself.
5. A `run` step does not contain `${{ }}`. The step gets the value through `env`. This prevents script injection.
6. A scan job writes its native report and uploads it as the artifact `scan__<app-name>__<tool>`. The gate reads these artifacts.
7. A workflow starts with a header comment: what it does, inputs, outputs, the permissions that the caller gives, and an example.

## Versions

1. `versions.yml` is the one list of image tags, tool versions and action commits.
2. A workflow cannot read a file of the catalog before its first step, so each workflow repeats the values that it uses. `check_catalog.py` fails when a value is different from `versions.yml`.
3. An image has a version tag. The tag `latest` is not permitted.
4. An action from a different repository has a full commit SHA, with the version in a comment.
5. A runner has a version, for example `ubuntu-24.04`.

## Callers

1. Call the catalog at a `vX.Y.Z` tag or at a commit SHA. Do not use a branch.
2. Keep this order with `needs`: language and security workflows, then the container workflow, then the gate, then the deploy job.
3. Put secrets in Settings > Secrets and variables > Actions. Do not put a secret in a file.

## Asleep jobs

A job that cannot run yet stays in the workflow. It has a guard variable and starts when the variable is `true`.

```yaml
dependency-check:
  # Asleep until the repository variable DEPENDENCY_CHECK_ENABLED is "true".
  if: vars.DEPENDENCY_CHECK_ENABLED == 'true'
```

The only "on" value of a flag is `true`.

## The hard gate

1. The gate job and its steps do not set `continue-on-error`.
2. A caller job of the gate has `needs` with the scan jobs.
3. `gate.py` exits with 1 when a report has a finding at or above the severity. The default is `CRITICAL`.
4. `gate.py` exits with 2 when a report is missing, is not readable or has an unknown format.
5. An accepted finding is in `.scan-allowlist.yml` with `id`, `reason` and `expires`. After the expiry date the finding blocks again.

## Container images

1. The build job pushes the image and gives the digest as an output.
2. Each later job uses `name@sha256:...`, not a tag.
3. The `verify` job accepts a signature only from `container.yml` of the catalog.

## Cache

Each language workflow has a dependency cache. The key is the hash of the lock file or the dependency file in `app-dir`.

## Releases of the catalog

1. Tags are `vX.Y.Z`.
2. Patch: a correction. No job or input is renamed or removed. No new required input.
3. Minor: a new workflow or a new optional input.
4. Major: a renamed or removed job or input, or a new required input.
5. `CHANGELOG.md` has an upgrade note for each changed workflow.
