# ADR 0001: Reusable workflows, not composite actions

Status: accepted, 2026-12-10

## Context

GitHub Actions has two methods to share pipeline code: reusable workflows (`workflow_call`) and composite actions. The catalog must give full jobs with their runner, their image and their permissions.

## Decision

The catalog gives reusable workflows. A caller job has `uses:` with a workflow of the catalog at a tag.

## Reasons

- A reusable workflow contains jobs. It sets the runner, the job image and the permissions of each job. A composite action gives steps only, and the caller must supply the rest.
- Each job of the catalog shows in the run graph of the caller with its own log.
- The identity of a keyless signature is the workflow file of the catalog. A caller cannot change the steps that sign.

## Result

- A caller cannot add a step in the middle of a catalog job. The inputs give the permitted changes (for example `lint-cmd`).
- GitHub permits a limited depth of nested reusable workflows. The catalog workflows do not call other workflows.
