"""One test per known pipeline defect: the check must find a planted copy of the defect."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_catalog as cc  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SHA = "3d3c42e5aac5ba805825da76410c181273ba90b1"

VERSIONS = f"""
images:
  IMAGE_TRIVY: "aquasec/trivy:0.77.0"
  IMAGE_PYTHON: "python:3.12.16-slim-bookworm"
tools:
  RUFF_VERSION: "0.17.6"
actions:
  actions/checkout: "{SHA}"
"""

HEADER = "# What it does\n# Inputs\n# Outputs\n# Permissions\n# Example\n---\n"

GOOD = (
    HEADER
    + f"""
on:
  workflow_call:
    inputs:
      app-name:
        description: Name.
        type: string
        required: true
      image:
        description: Image.
        type: string
        default: "python:3.12.16-slim-bookworm"
permissions:
  contents: read
env:
  IMAGE_TRIVY: "aquasec/trivy:0.77.0"
  APP: ${{{{ inputs.app-name }}}}
jobs:
  scan:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@{SHA}
      - run: echo "$APP"
"""
)


def catalog(tmp_path, workflows: dict[str, str], extra: dict[str, str] | None = None) -> Path:
    files = {"versions.yml": VERSIONS, **{f".github/workflows/{k}": v for k, v in workflows.items()}, **(extra or {})}
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def all_errors(root: Path) -> list[str]:
    return [e for check in cc.CHECKS for e in check(root)]


def test_the_real_catalog_has_no_error():
    assert all_errors(ROOT) == []


def test_minimal_good_catalog_passes(tmp_path):
    assert all_errors(catalog(tmp_path, {"scan.yml": GOOD})) == []


def test_version_that_is_different_from_versions_yml(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD.replace("trivy:0.77.0", "trivy:0.50.0")})
    assert "IMAGE_TRIVY" in cc.check_versions(root)[0]


def test_image_with_latest_and_runner_with_latest(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD.replace("ubuntu-24.04", "ubuntu-latest")})
    assert "runs-on" in cc.check_versions(root)[0]
    root = catalog(tmp_path, {"scan.yml": GOOD}, {"versions.yml": VERSIONS.replace("trivy:0.77.0", "trivy:latest")})
    assert any("fixed tag" in e for e in cc.check_versions(root))


def test_input_image_that_is_not_in_versions_yml(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD.replace("python:3.12.16-slim-bookworm", "python:3")})
    assert "input 'image'" in cc.check_versions(root)[0]


def test_action_pinned_to_a_tag(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD.replace(f"checkout@{SHA}", "checkout@v7")})
    assert "full commit SHA" in cc.check_actions_pinned(root)[0]
    assert "not the commit in versions.yml" in cc.check_versions(root)[0]


def test_missing_or_wide_permissions(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD.replace("permissions:\n  contents: read\n", "")})
    assert "permissions" in cc.check_permissions(root)[0]
    root = catalog(tmp_path, {"scan.yml": GOOD.replace("permissions:\n  contents: read", "permissions: write-all")})
    assert "permissions" in cc.check_permissions(root)[0]
    root = catalog(tmp_path, {"scan.yml": GOOD.replace("contents: read", "contents: write")})
    assert "read-only" in cc.check_permissions(root)[0]


def test_input_without_default_or_description(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD.replace("        required: true\n", "")})
    assert "needs a default" in cc.check_inputs(root)[0]
    root = catalog(tmp_path, {"scan.yml": GOOD.replace("        description: Name.\n", "")})
    assert "description" in cc.check_inputs(root)[0]


def test_script_injection(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD.replace('echo "$APP"', "echo ${{ inputs.app-name }}")})
    assert "pass the value with 'env'" in cc.check_no_injection(root)[0]


def test_flag_with_two_values(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD}, {"docs/a.md": "if: vars.SCAN_ENABLED == 'on'\n"})
    assert "'on'" in cc.check_flags(root)[0]
    root = catalog(tmp_path, {"scan.yml": GOOD}, {"docs/a.md": "if: vars.SCAN_ENABLED == 'true'\n"})
    assert cc.check_flags(root) == []


def test_example_that_calls_the_catalog_at_a_branch(tmp_path):
    doc = "    uses: me/ci-templates/.github/workflows/gate.yml@main\n"
    assert "'@main'" in cc.check_pinned_refs(catalog(tmp_path, {"scan.yml": GOOD}, {"README.md": doc}))[0]
    doc = f"uses: me/ci-templates/.github/workflows/gate.yml@v1.2.3\nuses: me/ci-templates/.github/workflows/gate.yml@{SHA}\n"
    assert cc.check_pinned_refs(catalog(tmp_path, {"scan.yml": GOOD}, {"README.md": doc})) == []


def test_gate_that_cannot_block(tmp_path):
    gate = GOOD.replace("  scan:\n", "  scan:\n    continue-on-error: true\n")
    assert "continue-on-error" in cc.check_gate(catalog(tmp_path, {"gate.yml": gate}))[0]
    gate = GOOD.replace('- run: echo "$APP"', '- run: echo "$APP"\n        continue-on-error: true')
    assert "gate step" in cc.check_gate(catalog(tmp_path, {"gate.yml": gate}))[0]


def test_gate_that_does_not_wait_for_the_scans(tmp_path):
    caller = "on: push\npermissions:\n  contents: read\njobs:\n  gate:\n    uses: ./.github/workflows/gate.yml\n"
    root = catalog(tmp_path, {"gate.yml": GOOD, "ci.yml": caller})
    assert "needs" in cc.check_gate(root)[0]
    root = catalog(tmp_path, {"gate.yml": GOOD, "ci.yml": caller + "    needs: [scan]\n"})
    assert cc.check_gate(root) == []


def test_reusable_workflow_without_inputs_does_not_crash(tmp_path):
    bare = HEADER + "on:\n  workflow_call:\npermissions:\n  contents: read\njobs: {}\n"
    assert all_errors(catalog(tmp_path, {"scan.yml": bare})) == []
    empty_spec = GOOD.replace("        description: Name.\n        type: string\n        required: true\n", "")
    assert any("app-name" in e for e in all_errors(catalog(tmp_path, {"scan.yml": empty_spec})))


def test_local_workflow_that_does_not_exist(tmp_path):
    caller = "on: push\npermissions:\n  contents: read\njobs:\n  a:\n    uses: ./.github/workflows/none.yml\n"
    assert "does not exist" in cc.check_local_uses(catalog(tmp_path, {"ci.yml": caller}))[0]


def test_reusable_workflow_without_header(tmp_path):
    root = catalog(tmp_path, {"scan.yml": GOOD.replace(HEADER, "---\n")})
    assert len(cc.check_headers(root)) == 5
