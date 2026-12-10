# ADR 0003: Short-lived identity (OIDC) only

Status: accepted, 2026-12-10

## Context

A pipeline needs an identity for a cloud account and for an image signature. A long-lived key in a CI/CD variable has no expiry, and each person with access to the variable can copy it.

## Decision

The catalog uses GitLab ID tokens (`id_tokens`). The cloud provider or Sigstore exchanges the token for a short-lived identity. The catalog has no helper for a long-lived cloud key.

## Reasons

- A token is valid for one job. There is no key to rotate.
- The cloud role can trust one project and one protected branch.
- A keyless Cosign signature records which project and which pipeline made the image.

## Result

- Each cloud account needs a one-time trust setup for the GitLab OIDC provider.
- A keyless signature writes the project path to the public Sigstore transparency log. A private project can use a Cosign key pair in a later version.
