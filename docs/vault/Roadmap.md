---
tags: [active]
updated: 2026-12-10
---
# Roadmap

1. Done: base, secret detection, SAST, SCA, Node.js, Python, Java (Maven), Go, container, gate.
2. Next: Kotlin, .NET, Rust, PHP, Ruby, C and C++, Shell, static web, Gradle, IaC scans.
3. Deploy targets (ECS, Lambda, Kubernetes with Helm, Pages), DAST, performance tests, `.oidc-azure`, `.oidc-gcp`.
4. Generator: spec schema, `validate_spec.py`, `check_pipeline.py`, `tag_diff.py`, report, Claude Code skill.
5. Presets.

Open items from phase 1:

- GitLab `secret_detection` and `dependency_scanning` reports (a converter from Gitleaks and Trivy JSON).
- OSV-Scanner (its image has no shell).
- ESLint code quality report.
- The gate does not read the reports of the language tools.
