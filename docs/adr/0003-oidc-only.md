# ADR 0003: Short-lived identity (OIDC) only

Status: accepted, 2026-12-10

## Context

A pipeline needs an identity for an image signature and for a cloud account. A long-lived key in a secret has no expiry, and each person with access to the secret can copy it.

## Decision

The catalog uses the GitHub OIDC token. Sigstore exchanges the token for a certificate that is valid for some minutes. The catalog has no signing key and no cloud key.

## Reasons

- There is no key to rotate or to leak.
- The certificate records the workflow file and the commit that signed. The `verify` job accepts a signature only from `container.yml` of the catalog.
- A cloud role can trust one repository and one branch in the same way.

## Result

- A job that signs needs the permission `id-token: write`. The caller gives it to the container job only.
- A keyless signature writes the repository name to the public Sigstore transparency log.
