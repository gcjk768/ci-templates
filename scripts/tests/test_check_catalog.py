"""One test per known template defect: the check must find a planted copy of the defect."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_catalog as cc  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

VERSIONS = 'variables:\n  CI_IMAGE_PREFIX: ""\n  IMAGE_ALPINE: "${CI_IMAGE_PREFIX}alpine:3.25.0"\n'
HEADER = "# What it does\n# Required variables\n# Optional variables\n# Outputs\n# Example consumer job\n---\n"
COMMON = HEADER + "include:\n  - local: /templates/base/versions.yml\n.log-start:\n  script:\n    - echo start\n"


def catalog(tmp_path, files: dict[str, str]) -> Path:
    base = {"templates/base/versions.yml": VERSIONS, "templates/base/common.yml": COMMON}
    for name, text in {**base, **files}.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def template(body: str) -> str:
    return HEADER + "include:\n  - local: /templates/base/common.yml\n" + body


def test_the_real_catalog_has_no_error():
    assert [e for check in cc.CHECKS for e in check(ROOT)] == []


def test_minimal_good_catalog_passes(tmp_path):
    root = catalog(tmp_path, {"templates/sec/x.yml": template(".x:\n  image: $IMAGE_ALPINE\n  script:\n    - echo ok\n")})
    assert [e for check in cc.CHECKS for e in check(root)] == []


def test_defect_1_gate_that_cannot_block(tmp_path):
    body = ".hard-gate:\n  image: $IMAGE_ALPINE\n  allow_failure: true\n  script:\n    - echo gate\n"
    assert "allow_failure" in cc.check_jobs(catalog(tmp_path, {"templates/ops/gate.yml": template(body)}))[0]


def test_defect_2_flag_with_two_values(tmp_path):
    root = catalog(tmp_path, {"fixtures/a/.gitlab-ci.yml": 'job:\n  rules:\n    - if: $GATE_ENABLED == "on"\n'})
    assert '"on"' in cc.check_flags(root)[0]


def test_defect_3_versions_file_with_global_script(tmp_path):
    root = catalog(tmp_path, {"templates/base/versions.yml": VERSIONS + "before_script:\n  - echo hi\n"})
    assert "only 'variables'" in cc.check_versions_file(root)[0]


def test_defect_4_example_with_branch_ref(tmp_path):
    root = catalog(tmp_path, {"docs/readme.md": "include:\n  - project: g/ci-templates\n    ref: main\n"})
    assert "'main'" in cc.check_pinned_refs(root)[0]
    root = catalog(tmp_path, {"docs/readme.md": "    ref: v1.2.3\n    ref: $CATALOG_REF\n"})
    assert cc.check_pinned_refs(root) == []


def test_defect_5_image_without_prefix_or_with_latest(tmp_path):
    bad = VERSIONS + '  IMAGE_A: "node:22"\n  IMAGE_B: "${CI_IMAGE_PREFIX}node:latest"\n  IMAGE_C: "${CI_IMAGE_PREFIX}ghcr.io/x/node"\n'
    errors = cc.check_versions_file(catalog(tmp_path, {"templates/base/versions.yml": bad}))
    assert len(errors) == 3
    body = ".x:\n  image: alpine:3.25.0\n  script:\n    - echo ok\n"
    assert "IMAGE_ variable" in cc.check_jobs(catalog(tmp_path, {"templates/sec/x.yml": template(body)}))[0]


def test_defect_6_job_without_image_or_with_unchecked_variable(tmp_path):
    root = catalog(tmp_path, {"templates/sec/x.yml": template(".x:\n  script:\n    - echo $NO_DEFAULT\n")})
    assert "must have an image" in cc.check_jobs(root)[0]
    assert "$NO_DEFAULT" in cc.check_variables(root)[0]
    ok = ".x:\n  image: $IMAGE_ALPINE\n  variables:\n    A: x\n  script:\n    - check_variable B\n    - C=1\n    - echo $A $B $C $CI_JOB_NAME\n"
    assert cc.check_variables(catalog(tmp_path, {"templates/sec/x.yml": template(ok)})) == []


def test_defect_7_job_level_when(tmp_path):
    body = ".x:\n  image: $IMAGE_ALPINE\n  when: manual\n  script:\n    - echo ok\n"
    assert "job-level 'when'" in cc.check_jobs(catalog(tmp_path, {"templates/sec/x.yml": template(body)}))[0]


def test_defects_8_and_9_stage_order(tmp_path):
    root = catalog(tmp_path, {"fixtures/a/.gitlab-ci.yml": "stages: [build, dast, deploy-sit]\n"})
    assert "fixed order" in cc.check_stage_order(root)[0]
    root = catalog(tmp_path, {"fixtures/a/.gitlab-ci.yml": "stages: [package, deploy-sit, dast, gate, deploy-prd]\n"})
    assert cc.check_stage_order(root) == []


def test_defect_10_helper_from_a_file_that_is_not_included(tmp_path):
    body = HEADER + ".x:\n  image: $IMAGE_ALPINE\n  script:\n    - !reference [.log-start, script]\n"
    assert ".log-start script" in cc.check_references(catalog(tmp_path, {"templates/sec/x.yml": body}))[0]


def test_template_without_header(tmp_path):
    root = catalog(tmp_path, {"templates/sec/x.yml": "---\n.x:\n  image: $IMAGE_ALPINE\n  script:\n    - echo ok\n"})
    assert len(cc.check_headers(root)) == 5


def test_visible_job_in_a_template(tmp_path):
    body = "visible:\n  image: $IMAGE_ALPINE\n  script:\n    - echo ok\n"
    assert "hidden jobs only" in cc.check_jobs(catalog(tmp_path, {"templates/sec/x.yml": template(body)}))[0]
