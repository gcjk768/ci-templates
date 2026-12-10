# ADR 0004: A job that cannot run yet stays asleep

Status: accepted, 2026-12-10

## Context

A new project frequently has no scanner token, no cloud role and no test URL. The usual result is that the team removes the job and does not add it again.

## Decision

The job stays in the pipeline behind a guard variable. The rules are `if: $GUARD` then `when: never`. A comment above the rules names the variable that starts the job.

## Reasons

- The pipeline file shows the full plan from the first day.
- To start the job, a person sets one variable. No merge request is necessary.
- A report can list the asleep jobs and the variable that each one waits for.

## Result

- An asleep job gives no protection. The policy report (phase 4) shows it as `later`, not as `pass`.
