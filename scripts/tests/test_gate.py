import datetime
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gate  # noqa: E402

TODAY = datetime.date(2026, 12, 10)


def write(tmp_path, name, data):
    path = tmp_path / name
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def trivy(*vulns):
    return {
        "SchemaVersion": 2,
        "ArtifactName": ".",
        "Results": [
            {
                "Target": "package-lock.json",
                "Vulnerabilities": [
                    {"VulnerabilityID": i, "Severity": s, "PkgName": "pkg", "InstalledVersion": "1.0.0"} for i, s in vulns
                ],
            }
        ],
    }


def gitlab(*vulns):
    return {"version": "15.0.7", "vulnerabilities": [{"id": i, "severity": s, "name": "rule", "identifiers": [{"value": i}]} for i, s in vulns]}


def run(reports, severity="CRITICAL", allowlist=None):
    return gate.evaluate(reports, severity, allowlist, TODAY)


def test_passes_with_no_findings(tmp_path):
    reports = [
        write(tmp_path, "trivy-fs.json", {"SchemaVersion": 2, "ArtifactName": "."}),
        write(tmp_path, "gl-sast-report.json", gitlab()),
        write(tmp_path, "gitleaks.json", []),
    ]
    assert run(reports)["passed"]
    assert gate.main([str(r) for r in reports]) == 0


def test_blocks_at_threshold_and_exits_non_zero(tmp_path):
    report = write(tmp_path, "trivy-fs.json", trivy(("CVE-1", "CRITICAL"), ("CVE-2", "HIGH")))
    result = run([report])
    assert not result["passed"]
    assert [f["ids"] for f in result["blocking"]] == [["CVE-1"]]
    assert gate.main([str(report)]) == 1


def test_finding_below_threshold_does_not_block(tmp_path):
    report = write(tmp_path, "gl-sast-report.json", gitlab(("rule-1", "High")))
    assert run([report], "CRITICAL")["passed"]
    assert not run([report], "HIGH")["passed"]


def test_semgrep_native_report(tmp_path):
    def semgrep(severity):
        result = {"check_id": "rule.x", "path": "a.py", "start": {"line": 3}, "extra": {"severity": severity}}
        return write(tmp_path, "semgrep.json", {"version": "1.0", "results": [result], "errors": [], "paths": {}})

    assert run([semgrep("ERROR")], "HIGH")["blocking"][0]["ids"] == ["rule.x"]  # ERROR counts as HIGH
    assert run([semgrep("ERROR")], "CRITICAL")["passed"]
    assert not run([semgrep("CRITICAL")], "CRITICAL")["passed"]
    assert run([semgrep("WARNING")], "HIGH")["passed"]
    assert run([write(tmp_path, "semgrep.json", {"results": [], "errors": []})])["passed"]


def test_trivy_secret_in_an_image_blocks(tmp_path):
    data = {"SchemaVersion": 2, "ArtifactName": "img", "Results": [{"Target": "/app/.env", "Secrets": [{"RuleID": "aws-access-key-id", "Severity": "CRITICAL"}]}]}
    result = run([write(tmp_path, "trivy-image.json", data)])
    assert not result["passed"] and result["blocking"][0]["ids"] == ["aws-access-key-id"]


def test_gitlab_report_with_null_description(tmp_path):
    data = {"vulnerabilities": [{"id": "x", "severity": "Low", "description": None}]}
    assert run([write(tmp_path, "gl.json", data)])["passed"]


def test_every_secret_blocks(tmp_path):
    report = write(tmp_path, "gitleaks.json", [{"RuleID": "generic-api-key", "File": "a.py", "Fingerprint": "abc:a.py:generic-api-key:1"}])
    assert not run([report])["passed"]


def test_allowlist_accepts_until_expiry(tmp_path):
    report = write(tmp_path, "trivy-fs.json", trivy(("CVE-1", "CRITICAL")))
    allow = write(tmp_path, "allow.yml", "- id: CVE-1\n  reason: not reachable\n  expires: 2026-12-10\n")
    result = run([report], allowlist=allow)
    assert result["passed"] and len(result["accepted"]) == 1


def test_expired_allowlist_entry_blocks_again(tmp_path):
    report = write(tmp_path, "trivy-fs.json", trivy(("CVE-1", "CRITICAL")))
    allow = write(tmp_path, "allow.yml", "- id: CVE-1\n  reason: not reachable\n  expires: 2026-12-09\n")
    result = run([report], allowlist=allow)
    assert not result["passed"]
    assert "expired" in result["warnings"][0]


@pytest.mark.parametrize(
    "allowlist",
    ["- id: CVE-1\n  reason: no expiry\n", "- id: CVE-1\n  reason: x\n  expires: soon\n", "id: CVE-1\n", "- [broken"],
)
def test_bad_allowlist_cannot_check(tmp_path, allowlist):
    report = write(tmp_path, "trivy-fs.json", trivy(("CVE-1", "CRITICAL")))
    allow = write(tmp_path, "allow.yml", allowlist)
    with pytest.raises(gate.CannotCheck):
        run([report], allowlist=allow)
    assert gate.main(["--allowlist", str(allow), str(report)]) == 2


def test_missing_allowlist_file_is_allowed(tmp_path):
    report = write(tmp_path, "gitleaks.json", [])
    assert run([report], allowlist=tmp_path / "none.yml")["passed"]


def test_cannot_check_never_passes(tmp_path):
    good = write(tmp_path, "gitleaks.json", [])
    assert gate.main([]) == 2  # no reports
    assert gate.main([str(good), str(tmp_path / "missing.json")]) == 2
    assert gate.main([str(write(tmp_path, "bad.json", "{not json"))]) == 2
    assert gate.main([str(write(tmp_path, "other.json", {"hello": 1}))]) == 2
    assert gate.main(["--severity", "SEVERE", str(good)]) == 2


def test_result_file(tmp_path):
    report = write(tmp_path, "trivy-fs.json", trivy(("CVE-1", "CRITICAL")))
    out = tmp_path / "gate-result.json"
    gate.main(["--output", str(out), str(report)])
    assert json.loads(out.read_text())["passed"] is False
