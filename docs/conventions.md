# Conventions

These rules apply to every template and to every pipeline that uses the catalog. `scripts/check_catalog.py` checks the rules that a script can check.

## Templates

1. A template contains hidden jobs only. The name of a hidden job starts with a dot.
2. A hidden job does not set `stage`, `rules` or `when`. The consumer job sets them.
3. A hidden job with a script has an image. The image is an `IMAGE_` variable from `templates/base/versions.yml`.
4. A template includes the files that it needs with `include: local`. You can include one template alone.
5. `templates/base/versions.yml` contains variables only.
6. A job reads a variable only when the variable has a default, or when the job calls `check_variable` for it.
7. A scan job writes its native report. It also writes a GitLab report when the tool has that format.
8. A template starts with a header comment: what it does, required variables, optional variables, outputs, and an example consumer job.

## Consumer pipelines

1. Include the catalog with `project` and a `ref` that is a `vX.Y.Z` tag. Do not use a branch.
2. A consumer job uses `extends` and adds only `stage`, `rules`, `environment` and `variables`.
3. Keep the fixed stage order. List only the stages that have a job.

   `.pre`, `lint`, `build`, `sast`, `sca`, `test`, `package`, `image-scan`, `sign`, `iac`, `deploy-sit`, `dast`, `deploy-uat`, `gate`, `deploy-prd`, `release`

   DAST is after the SIT deploy, so it tests the current build.
4. Put secrets in Settings > CI/CD > Variables, masked and protected. Do not put a secret in a file.

## Asleep jobs

A job that cannot run yet stays in the pipeline. It has a guard variable and starts when the variable has a value.

```yaml
sca-dependency-check:
  extends: .maven-dependency-check
  stage: sca
  # Asleep until NVD_API_KEY is set in Settings > CI/CD > Variables.
  rules:
    - if: $NVD_API_KEY
    - when: never
```

## Rules and `when`

A rule without `when` uses the `when` of the job. If a hidden job had `when: manual`, each rule without `when` would become manual. For this reason a hidden job does not set `when`. A deploy job sets `when: manual` or `when: on_success` in each rule.

## The hard gate

1. The gate job has `allow_failure: false`.
2. `gate.py` exits with 1 when a report has a finding at or above `GATE_SEVERITY`. The default is `CRITICAL`.
3. `gate.py` exits with 2 when a report is missing, is not readable or has an unknown format.
4. One flag controls the gate: `GATE_ENABLED`. The only "on" value is `"true"`.
5. An accepted finding is in `.scan-allowlist.yml` with `id`, `reason` and `expires`. After the expiry date the finding blocks again.

## Cache

Each language job has a cache with a key from the lock file at the root of the repository. GitLab does not accept a variable in `cache:key:files`. When the application is in a subfolder, set `cache:key:files` in the consumer job. See `fixtures/`.

## Versions and releases

1. Tags are `vX.Y.Z`.
2. Patch: a correction. No hidden job is renamed or removed. No new required variable.
3. Minor: a new template or a new optional variable.
4. Major: a renamed or removed hidden job, or a new required variable.
5. `CHANGELOG.md` has an upgrade note for each changed hidden job.
