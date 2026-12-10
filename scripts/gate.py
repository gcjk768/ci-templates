#!/usr/bin/env python3
"""Hard gate: stop the pipeline when a scan report has a finding at or above a severity.

Reads four report shapes:
  - Semgrep native JSON: {"results": [{"check_id": ..., "extra": {"severity": ...}}], "errors": [...]}
  - GitLab security report (Semgrep --gitlab-sast-output, Trivy gitlab.tpl): {"vulnerabilities": [...]}
  - Trivy native JSON: {"SchemaVersion": 2, "Results": [{"Vulnerabilities": [...], "Secrets": [...]}]}
  - Gitleaks native JSON: [{"RuleID": ..., "Fingerprint": ...}]  (every secret counts as CRITICAL)

Exit codes: 0 pass, 1 blocked by findings, 2 cannot check (the gate does not pass).

Allowlist file (optional, YAML list). An entry stops counting after its expiry date:
  - id: CVE-2024-12345
    reason: The vulnerable function is not called.
    expires: 2027-03-31
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

SEVERITIES = ["UNKNOWN", "INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
SEMGREP_SEVERITY = {"ERROR": "HIGH", "WARNING": "MEDIUM", "INFO": "LOW"}  # older rule levels


class CannotCheck(Exception):
    """The gate cannot read an input."""


def _finding(source: str, ids, severity: str, title: str) -> dict:
    severity = (severity or "UNKNOWN").upper()
    return {
        "source": source,
        "ids": sorted({str(i) for i in ids if i}),
        "severity": severity if severity in SEVERITIES else "UNKNOWN",
        "title": title,
    }


def load_findings(path: Path) -> list[dict]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CannotCheck(f"report not found: {path}") from None
    except (OSError, ValueError) as exc:
        raise CannotCheck(f"report not readable: {path}: {exc}") from None

    name = path.name
    if isinstance(data, list):  # Gitleaks
        return [
            _finding(name, [f.get("Fingerprint"), f.get("RuleID")], "CRITICAL", f"{f.get('RuleID')} in {f.get('File')}")
            for f in data
        ]
    if isinstance(data, dict) and isinstance(data.get("results"), list) and "errors" in data:  # Semgrep
        return [
            _finding(
                name,
                [r.get("check_id")],
                SEMGREP_SEVERITY.get(sev := str(r.get("extra", {}).get("severity", "")).upper(), sev),
                f"{r.get('path')}:{r.get('start', {}).get('line')}",
            )
            for r in data["results"]
        ]
    if isinstance(data, dict) and isinstance(data.get("vulnerabilities"), list):  # GitLab report
        return [
            _finding(
                name,
                [v.get("id")] + [i.get("value") for i in v.get("identifiers") or []],
                v.get("severity", ""),
                v.get("name") or v.get("message") or (v.get("description") or "")[:80],
            )
            for v in data["vulnerabilities"]
        ]
    if isinstance(data, dict) and "SchemaVersion" in data and "ArtifactName" in data:  # Trivy
        results = data.get("Results") or []
        vulns = [
            _finding(name, [v.get("VulnerabilityID")], v.get("Severity", ""), f"{v.get('PkgName')} {v.get('InstalledVersion')}")
            for result in results
            for v in result.get("Vulnerabilities") or []
        ]
        # `trivy image` also looks for secrets in the image layers.
        secrets = [
            _finding(name, [s.get("RuleID")], s.get("Severity", ""), f"secret in {result.get('Target')}")
            for result in results
            for s in result.get("Secrets") or []
        ]
        return vulns + secrets
    raise CannotCheck(f"unknown report format: {path}")


def load_allowlist(path: Path | None, today: datetime.date) -> tuple[set[str], list[str]]:
    """Return (ids that are accepted today, warnings for expired entries)."""
    if path is None or not path.exists():
        return set(), []
    try:
        import yaml  # only needed when an allowlist exists

        entries = yaml.safe_load(path.read_text(encoding="utf-8")) or []
    except Exception as exc:  # a broken allowlist must not open the gate
        raise CannotCheck(f"allowlist not readable: {path}: {exc}") from None
    if not isinstance(entries, list):
        raise CannotCheck(f"allowlist must be a list: {path}")

    active, warnings = set(), []
    for entry in entries:
        if not isinstance(entry, dict) or not all(entry.get(k) for k in ("id", "reason", "expires")):
            raise CannotCheck(f"allowlist entry needs id, reason and expires: {entry!r}")
        expires = entry["expires"]
        if not isinstance(expires, datetime.date):
            try:
                expires = datetime.date.fromisoformat(str(expires))
            except ValueError:
                raise CannotCheck(f"allowlist expiry is not a date (YYYY-MM-DD): {entry!r}") from None
        if expires < today:
            warnings.append(f"allowlist entry {entry['id']} expired on {expires}")
        else:
            active.add(str(entry["id"]))
    return active, warnings


def evaluate(reports: list[Path], severity: str, allowlist: Path | None, today: datetime.date) -> dict:
    severity = severity.upper()
    if severity not in SEVERITIES:
        raise CannotCheck(f"unknown severity {severity!r}; use one of {', '.join(SEVERITIES)}")
    if not reports:
        raise CannotCheck("no report files given")
    threshold = SEVERITIES.index(severity)
    accepted_ids, warnings = load_allowlist(allowlist, today)

    blocking, accepted, total = [], [], 0
    for report in reports:
        for finding in load_findings(report):
            total += 1
            if SEVERITIES.index(finding["severity"]) < threshold:
                continue
            (accepted if accepted_ids.intersection(finding["ids"]) else blocking).append(finding)
    return {
        "threshold": severity,
        "reports": [str(r) for r in reports],
        "findings_total": total,
        "blocking": blocking,
        "accepted": accepted,
        "warnings": warnings,
        "passed": not blocking,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("reports", nargs="*", type=Path, help="scan report files")
    parser.add_argument("--severity", default="CRITICAL", help="lowest severity that blocks (default CRITICAL)")
    parser.add_argument("--allowlist", type=Path, help="YAML allowlist file (optional)")
    parser.add_argument("--output", type=Path, help="write the result as JSON to this file")
    args = parser.parse_args(argv)

    try:
        result = evaluate(args.reports, args.severity, args.allowlist, datetime.date.today())
    except CannotCheck as exc:
        print(f"GATE CANNOT CHECK: {exc}")
        print("The gate does not pass when it cannot read its input.")
        return 2

    if args.output:
        args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")
    for warning in result["warnings"]:
        print(f"WARNING: {warning}")
    print(f"Gate threshold: {result['threshold']}. Findings read: {result['findings_total']}.")
    for label in ("accepted", "blocking"):
        for f in result[label]:
            print(f"  {label.upper():8} {f['severity']:8} {f['source']}: {', '.join(f['ids'])} {f['title']}")
    if result["passed"]:
        print("GATE PASSED")
        return 0
    print(f"GATE BLOCKED: {len(result['blocking'])} finding(s) at or above {result['threshold']}.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
