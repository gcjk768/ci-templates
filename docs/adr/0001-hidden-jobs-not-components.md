# ADR 0001: Hidden jobs, not CI/CD components

Status: accepted, 2026-12-10

## Context

GitLab has two methods to share pipeline code: `include: project` with hidden jobs, and CI/CD components with `spec: inputs`.

## Decision

The catalog uses hidden jobs. A consumer job uses `extends`.

## Reasons

- A consumer job can change one key (for example `rules` or `variables`) and keep the others. A component gives only the inputs that its author declared.
- The consumer pipeline shows each job, its stage and its rules. A reviewer reads one file.
- `gitlab-ci-local` runs hidden jobs on a developer computer. This makes the self-tests fast.

## Result

- The catalog cannot check the type of a variable, as `spec: inputs` does. `check_variable` and the header comments replace this.
- A later version can add components as a thin layer over the hidden jobs.
