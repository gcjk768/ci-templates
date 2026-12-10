# ADR 0002: BuildKit build, image by digest

Status: accepted, 2026-12-10

## Context

A tag can move to a different image. If the scan job and the deploy job use a tag, they can get different images.

## Decision

The build job uses BuildKit (`docker buildx`) with a fixed BuildKit image, pushes the image, and gives the digest as an output. Each later job uses `name@sha256:...`.

## Reasons

- The scan, the SBOM, the signature and the deploy use the same bytes.
- BuildKit writes the digest to a metadata file, so no second registry call is necessary.
- A fixed BuildKit image gives the same builder for each run.

## Result

- The tag (`<branch>-<run number>`) is for people only. No job reads it.
- The build sets `--provenance=false`, so the digest is the image manifest. The `sign` job attaches the provenance as a signed attestation.
