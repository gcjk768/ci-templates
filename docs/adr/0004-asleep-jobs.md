# ADR 0004: A job that cannot run yet stays asleep

Status: accepted, 2026-12-10

## Context

A new project frequently has no scanner key and no cloud role. The usual result is that the team removes the job and does not add it again.

## Decision

The job stays in the workflow behind a repository variable: `if: vars.NAME_ENABLED == 'true'`. A comment above the condition names the variable.

## Reasons

- The workflow file shows the full plan from the first day.
- To start the job, a person sets one variable. No pull request is necessary.
- The run graph shows the job as skipped, so the gap is visible.

## Result

- An asleep job gives no protection. A policy report must show it as "later", not as "pass".
- The condition uses a variable, not a secret, because a job condition cannot read a secret.
