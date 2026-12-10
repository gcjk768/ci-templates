#!/usr/bin/env python3
"""Self-lint for the catalog. Each check keeps one known pipeline defect from coming back.

Run: python scripts/check_catalog.py [catalog-root]
Exit codes: 0 no error, 1 at least one error.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

HEADER_PARTS = ["What it does", "Inputs", "Outputs", "Permissions", "Example"]
SHA_PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")
RELEASE_REF = re.compile(r"^(v\d+\.\d+\.\d+|[0-9a-f]{40})$")
CATALOG_USES = re.compile(r"uses:\s*[\w.-]+/ci-templates/\.github/workflows/[\w.-]+@(\S+)")
SKIP_DIRS = {".git", "node_modules", "target", ".gitlab-ci-local"}


def workflow_files(root: Path) -> dict[str, dict]:
    paths = sorted((root / ".github" / "workflows").glob("*.yml"))
    return {p.name: yaml.safe_load(p.read_text(encoding="utf-8")) or {} for p in paths}


def trigger(doc: dict) -> dict:
    """The `on` section. YAML reads the key `on` as the boolean True."""
    value = doc.get("on", doc.get(True)) or {}
    return value if isinstance(value, dict) else {}


def call_inputs(doc: dict) -> dict:
    """The inputs of a reusable workflow. A bare `workflow_call:` has none."""
    return (trigger(doc).get("workflow_call") or {}).get("inputs") or {}


def reusable(doc: dict) -> bool:
    return "workflow_call" in trigger(doc)


def steps(doc: dict):
    for job_name, job in (doc.get("jobs") or {}).items():
        for step in job.get("steps") or []:
            yield job_name, step


def text_files(root: Path):
    for pattern in ("*.yml", "*.md"):
        for path in root.rglob(pattern):
            if not SKIP_DIRS.intersection(path.parts):
                yield path


def check_versions(root: Path) -> list[str]:
    """One version of each image, tool and action in the catalog, and no `latest`."""
    versions = yaml.safe_load((root / "versions.yml").read_text(encoding="utf-8")) or {}
    pinned = {**(versions.get("images") or {}), **(versions.get("tools") or {})}
    actions = versions.get("actions") or {}
    errors = []
    for name, value in (versions.get("images") or {}).items():
        tag = str(value).rsplit(":", 1)[-1] if ":" in str(value) else ""
        if not tag or tag == "latest" or "/" in tag:
            errors.append(f"versions.yml {name} must have a fixed tag, found '{value}'")
    for name, doc in workflow_files(root).items():
        envs = [doc.get("env") or {}] + [job.get("env") or {} for job in (doc.get("jobs") or {}).values()]
        for env in envs:
            for key, value in env.items():
                if (key.startswith("IMAGE_") or key.endswith("_VERSION")) and pinned.get(key) != value:
                    errors.append(f"{name}: {key} is '{value}', versions.yml has '{pinned.get(key)}'")
        for key, spec in call_inputs(doc).items():
            if (key == "image" or key.endswith("-image")) and (spec or {}).get("default") not in pinned.values():
                errors.append(f"{name}: default of input '{key}' is not an image from versions.yml")
        for job_name, job in (doc.get("jobs") or {}).items():
            if "latest" in str(job.get("runs-on", "")):
                errors.append(f"{name} {job_name}: runs-on must name a fixed runner version, not 'latest'")
        for job_name, step in steps(doc):
            uses = step.get("uses", "")
            if "@" in uses and not uses.startswith("./"):
                action, ref = uses.rsplit("@", 1)
                if actions.get(action) != ref:
                    errors.append(f"{name} {job_name}: {action}@{ref[:12]} is not the commit in versions.yml")
    return errors


def check_actions_pinned(root: Path) -> list[str]:
    """An action from a different repository is pinned to a full commit SHA, not to a tag or a branch."""
    errors = []
    for name, doc in workflow_files(root).items():
        for job_name, step in steps(doc):
            uses = step.get("uses", "")
            if uses and not uses.startswith("./") and not SHA_PINNED.match(uses):
                errors.append(f"{name} {job_name}: pin '{uses}' to a full commit SHA")
    return errors


def check_permissions(root: Path) -> list[str]:
    """Least privilege: the workflow default is read-only; a job asks for each write permission itself."""
    errors = []
    for name, doc in workflow_files(root).items():
        permissions = doc.get("permissions")
        if not isinstance(permissions, dict):
            errors.append(f"{name}: set workflow-level 'permissions' as a map (not write-all, not missing)")
        elif any(value == "write" for value in permissions.values()):
            errors.append(f"{name}: workflow-level permissions must be read-only; give 'write' in the job that needs it")
        for job_name, job in (doc.get("jobs") or {}).items():
            if isinstance(job.get("permissions"), str):
                errors.append(f"{name} {job_name}: list each permission; do not use '{job['permissions']}'")
    return errors


def check_inputs(root: Path) -> list[str]:
    """Each input has a description, a type, and a default unless it is required."""
    errors = []
    for name, doc in workflow_files(root).items():
        for key, spec in call_inputs(doc).items():
            spec = spec or {}
            if not spec.get("description") or not spec.get("type"):
                errors.append(f"{name}: input '{key}' needs a description and a type")
            if not spec.get("required") and "default" not in spec:
                errors.append(f"{name}: input '{key}' needs a default, or 'required: true'")
    return errors


def check_no_injection(root: Path) -> list[str]:
    """Script injection: a run step reads an input through an environment variable, not through ${{ }}."""
    errors = []
    for name, doc in workflow_files(root).items():
        for job_name, step in steps(doc):
            if "${{" in str(step.get("run", "")):
                errors.append(f"{name} {job_name}: do not use ${{{{ }}}} in 'run'; pass the value with 'env'")
    return errors


def check_flags(root: Path) -> list[str]:
    """An _ENABLED flag is compared with 'true' and with nothing else."""
    errors = []
    for path in text_files(root):
        for flag, value in re.findall(r"(\w+_ENABLED)\s*[=!]=\s*[\"']([^\"']*)[\"']", path.read_text(encoding="utf-8")):
            if value != "true":
                errors.append(f"{path.relative_to(root).as_posix()}: compare {flag} with 'true' only, found '{value}'")
    return errors


def check_pinned_refs(root: Path) -> list[str]:
    """Every example calls the catalog at a vX.Y.Z tag or a commit SHA, not at a branch."""
    errors = []
    for path in text_files(root):
        for ref in CATALOG_USES.findall(path.read_text(encoding="utf-8")):
            if not RELEASE_REF.match(ref):
                errors.append(f"{path.relative_to(root).as_posix()}: call the catalog at a vX.Y.Z tag, found '@{ref}'")
    return errors


def check_gate(root: Path) -> list[str]:
    """The gate blocks: no continue-on-error, and a caller job of the gate waits for the scans."""
    errors = []
    for name, doc in workflow_files(root).items():
        for job_name, job in (doc.get("jobs") or {}).items():
            is_gate = name == "gate.yml" or str(job.get("uses", "")).endswith("/gate.yml")
            if is_gate and job.get("continue-on-error"):
                errors.append(f"{name} {job_name}: a gate must not set continue-on-error")
            if str(job.get("uses", "")).endswith("/gate.yml") and not job.get("needs"):
                errors.append(f"{name} {job_name}: a gate job must wait for the scan jobs with 'needs'")
        if name == "gate.yml":
            for job_name, step in steps(doc):
                if step.get("continue-on-error"):
                    errors.append(f"{name} {job_name}: a gate step must not set continue-on-error")
    return errors


def check_local_uses(root: Path) -> list[str]:
    """A local `uses: ./...` points to a file that exists."""
    errors = []
    for name, doc in workflow_files(root).items():
        for job_name, job in (doc.get("jobs") or {}).items():
            uses = str(job.get("uses", ""))
            if uses.startswith("./") and not (root / uses[2:]).is_file():
                errors.append(f"{name} {job_name}: '{uses}' does not exist")
    return errors


def check_headers(root: Path) -> list[str]:
    """Every reusable workflow starts with a header comment that documents it."""
    errors = []
    for name, doc in workflow_files(root).items():
        if not reusable(doc):
            continue
        header = (root / ".github" / "workflows" / name).read_text(encoding="utf-8").split("\n---", 1)[0]
        for part in HEADER_PARTS:
            if part not in header:
                errors.append(f"{name}: the header comment has no '{part}' part")
    return errors


CHECKS = [
    check_versions,
    check_actions_pinned,
    check_permissions,
    check_inputs,
    check_no_injection,
    check_flags,
    check_pinned_refs,
    check_gate,
    check_local_uses,
    check_headers,
]


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = Path(args[0]) if args else Path(__file__).resolve().parents[1]
    errors = [e for check in CHECKS for e in check(root)]
    for error in errors:
        print(f"ERROR {error}")
    print(f"check_catalog: {len(CHECKS)} checks, {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
