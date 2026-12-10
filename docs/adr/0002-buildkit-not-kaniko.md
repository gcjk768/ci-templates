# ADR 0002: BuildKit rootless, not Kaniko

Status: accepted, 2026-12-10

## Context

A shared runner must build a container image without a privileged Docker daemon. Kaniko was the usual tool, but its repository is archived and gets no corrections.

## Decision

The catalog builds images with BuildKit in rootless mode (`buildctl-daemonless.sh`).

## Reasons

- BuildKit is the build engine of Docker and is maintained.
- Rootless mode needs no privileged job and no Docker-in-Docker service.
- BuildKit writes the image digest to a metadata file. Later jobs use the image by digest, so the scan, the signature and the deploy use the same image.

## Result

- The job sets `BUILDKITD_FLAGS: --oci-worker-no-process-sandbox`. A rootless build in a container needs this flag.
- Buildah is a possible second tool for a later version.
