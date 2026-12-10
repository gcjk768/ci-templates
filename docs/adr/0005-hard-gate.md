# ADR 0005: One hard gate that reads the scan reports

Status: accepted, 2026-12-10

## Context

Each scanner has its own exit codes and its own severity names. If each scan job decides alone to stop the pipeline, the rule for a release is in many places. A gate that only prints a warning does not stop a release.

## Decision

The scan jobs report. One job, `.hard-gate`, reads the reports and decides. `scripts/gate.py` is a small Python script with unit tests.

- Exit code 0: no finding at or above `GATE_SEVERITY`.
- Exit code 1: at least one finding at or above `GATE_SEVERITY`.
- Exit code 2: a report is missing or not readable. The gate does not pass.

The secret scan is the exception: it also stops its own job in the first stage, because a secret in the history must not go further.

## Reasons

- One threshold and one allowlist for all scanners.
- A missing report cannot open the gate.
- An accepted finding needs a reason and an expiry date, so it comes back for review.
- The script runs on a developer computer with the same result.

## Result

- The gate reads three formats: the GitLab security report, Trivy JSON and Gitleaks JSON. A new scanner must write one of them, or `gate.py` gets a new reader with a test.
- The language tools (Bandit, gosec, SpotBugs, npm audit, pip-audit, govulncheck) stop their own job. The gate does not read their reports in this version.
