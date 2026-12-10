#!/usr/bin/env python3
"""Self-lint for the catalog. Each check keeps one known template defect from coming back.

Run: python scripts/check_catalog.py [catalog-root]
Exit codes: 0 no error, 1 at least one error.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

# The fixed stage order. A pipeline lists only the stages that have a job.
STAGE_ORDER = [
    ".pre", "lint", "build", "sast", "sca", "test", "package", "image-scan", "sign", "iac",
    "deploy-sit", "dast", "deploy-uat", "gate", "deploy-prd", "release", ".post",
]  # fmt: skip
GLOBAL_KEYS = {"include", "variables", "stages", "workflow", "default", "spec"}
HELPER_FILE = "templates/base/common.yml"  # script fragments, not jobs
HEADER_PARTS = ["What it does", "Required variables", "Optional variables", "Outputs", "Example consumer job"]
PREDEFINED = re.compile(r"^(CI|GITLAB)_|^(CI|HOME|TMPDIR|PATH|PWD)$")
VAR_USE = re.compile(r"\$\{?([A-Z][A-Z0-9_]+)")
VAR_SET = re.compile(r"\b([A-Z][A-Z0-9_]+)=")
SEMVER_REF = re.compile(r"^v\d+\.\d+\.\d+$")


class Reference(list):
    """A `!reference [.job, key]` tag."""


class Loader(yaml.SafeLoader):
    pass


Loader.add_constructor("!reference", lambda loader, node: Reference(loader.construct_sequence(node)))


def load(path: Path) -> dict:
    return yaml.load(path.read_text(encoding="utf-8"), Loader=Loader) or {}


def template_files(root: Path) -> dict[str, dict]:
    return {p.relative_to(root).as_posix(): load(p) for p in sorted((root / "templates").rglob("*.yml"))}


def jobs(doc: dict) -> dict[str, dict]:
    return {k: v for k, v in doc.items() if k not in GLOBAL_KEYS and isinstance(v, dict)}


def closure(name: str, files: dict[str, dict], seen: set[str] | None = None) -> set[str]:
    """The file and every file it includes with include:local."""
    seen = seen if seen is not None else set()
    if name in seen or name not in files:
        return seen
    seen.add(name)
    includes = files[name].get("include") or []
    for inc in includes if isinstance(includes, list) else [includes]:
        local = inc.get("local") if isinstance(inc, dict) else inc
        if local:
            closure(str(local).lstrip("/"), files, seen)
    return seen


def resolve(job_name: str, scope: dict[str, dict]) -> dict:
    """Merge a job with the jobs it extends (the child wins)."""
    job = scope.get(job_name, {})
    merged: dict = {}
    parents = job.get("extends") or []
    for parent in [parents] if isinstance(parents, str) else parents:
        for key, value in resolve(parent, scope).items():
            merged[key] = {**value} if isinstance(value, dict) else value
    for key, value in job.items():
        merged[key] = {**merged.get(key, {}), **value} if isinstance(value, dict) and isinstance(merged.get(key), dict) else value
    return merged


def references(node) -> list[Reference]:
    if isinstance(node, Reference):
        return [node]
    if isinstance(node, dict):
        return [r for v in node.values() for r in references(v)]
    if isinstance(node, list):
        return [r for v in node for r in references(v)]
    return []


def check_versions_file(root: Path) -> list[str]:
    """Defects 3 and 5: the versions file holds variables only; every image has the prefix and a fixed tag."""
    doc = load(root / "templates/base/versions.yml")
    errors = []
    if set(doc) != {"variables"}:
        errors.append(f"versions.yml must contain only 'variables', found {sorted(doc)}")
    for name, value in (doc.get("variables") or {}).items():
        if isinstance(value, Reference):
            errors.append(f"versions.yml {name} must not use !reference")
        if not name.startswith("IMAGE_"):
            continue
        tag = str(value).rsplit(":", 1)[-1] if ":" in str(value) else ""
        if not str(value).startswith("${CI_IMAGE_PREFIX}"):
            errors.append(f"versions.yml {name} must start with ${{CI_IMAGE_PREFIX}}")
        if not tag or tag == "latest" or "/" in tag:
            errors.append(f"versions.yml {name} must have a fixed tag, found '{value}'")
    return errors


def check_jobs(root: Path) -> list[str]:
    """Defects 1, 6 and 7: hidden jobs only, an image on every job, no job-level when, a gate that blocks."""
    files = template_files(root)
    errors = []
    for name, doc in files.items():
        scope = {k: v for f in closure(name, files) for k, v in jobs(files[f]).items()}
        if "default" in doc:
            errors.append(f"{name}: a template must not have a 'default' section")
        for job_name, job in jobs(doc).items():
            where = f"{name} {job_name}"
            if not job_name.startswith("."):
                errors.append(f"{where}: a template must contain hidden jobs only")
            if "when" in job:
                errors.append(f"{where}: a hidden job must not set job-level 'when'")
            if "rules" in job or "stage" in job:
                errors.append(f"{where}: the consumer job sets 'stage' and 'rules', not the template")
            if job.get("allow_failure") is True and "gate" in job_name:
                errors.append(f"{where}: a gate must not set allow_failure: true")
            if name == HELPER_FILE or "script" not in job:
                continue
            image = resolve(job_name, scope).get("image")
            image = image.get("name") if isinstance(image, dict) else image
            if not image:
                errors.append(f"{where}: a job with a script must have an image")
            elif not re.fullmatch(r"\$IMAGE_[A-Z0-9_]+", str(image)):
                errors.append(f"{where}: image must be an IMAGE_ variable from versions.yml, found '{image}'")
    return errors


def check_references(root: Path) -> list[str]:
    """Defect 10: every !reference and extends target is in a file that the template includes."""
    files = template_files(root)
    errors = []
    for name, doc in files.items():
        scope = {k: v for f in closure(name, files) for k, v in jobs(files[f]).items()}
        for job_name, job in jobs(doc).items():
            parents = job.get("extends") or []
            targets = [(p, None) for p in ([parents] if isinstance(parents, str) else parents)]
            targets += [(r[0], r[1] if len(r) > 1 else None) for r in references(job)]
            for target, key in targets:
                if target not in scope or (key and key not in scope[target]):
                    errors.append(f"{name} {job_name}: '{target}{' ' + key if key else ''}' is not in an included file")
    return errors


def check_variables(root: Path) -> list[str]:
    """Defect 6: a job reads a variable only when it has a default, a check_variable call or a GitLab value."""
    files = template_files(root)
    errors = []
    for name, doc in files.items():
        included = closure(name, files)
        scope = {k: v for f in included for k, v in jobs(files[f]).items()}
        global_vars = {k for f in included for k in (files[f].get("variables") or {})}
        for job_name, job in jobs(doc).items():
            full = resolve(job_name, scope)
            text = json.dumps(full, default=list)
            known = global_vars | set(full.get("variables") or {}) | set(full.get("id_tokens") or {}) | set(VAR_SET.findall(text))
            for line in re.findall(r"check_variable ([A-Z0-9_ ]+)", text):
                known |= set(line.split())
            for var in sorted(set(VAR_USE.findall(text))):
                if var not in known and not PREDEFINED.search(var):
                    errors.append(f"{name} {job_name}: reads ${var}, which has no default and no check_variable")
    return errors


def check_flags(root: Path) -> list[str]:
    """Defect 2: an _ENABLED flag is compared with "true" and with nothing else."""
    errors = []
    for path in [*root.rglob("*.yml"), *root.rglob("*.md")]:
        if ".git" in path.parts or "node_modules" in path.parts:
            continue
        for flag, value in re.findall(r"\$(\w+_ENABLED)\s*[=!]=\s*[\"']([^\"']*)[\"']", path.read_text(encoding="utf-8")):
            if value != "true":
                errors.append(f"{path.relative_to(root).as_posix()}: compare ${flag} with \"true\" only, found \"{value}\"")
    return errors


def check_pinned_refs(root: Path) -> list[str]:
    """Defect 4: every example and every pipeline pins the catalog to a vX.Y.Z tag."""
    errors = []
    for path in [*root.rglob("*.yml"), *root.rglob("*.md")]:
        if ".git" in path.parts or "node_modules" in path.parts:
            continue
        for ref in re.findall(r"^[#\s-]*ref:\s*['\"]?([^'\"\s#]+)", path.read_text(encoding="utf-8"), flags=re.M):
            if not SEMVER_REF.match(ref) and not ref.startswith("$"):
                errors.append(f"{path.relative_to(root).as_posix()}: ref must be a vX.Y.Z tag, found '{ref}'")
    return errors


def check_headers(root: Path) -> list[str]:
    """Every template starts with a header comment that documents it."""
    errors = []
    for path in sorted((root / "templates").rglob("*.yml")):
        header = path.read_text(encoding="utf-8").split("---", 1)[0]
        if path.name == "versions.yml":
            continue
        for part in HEADER_PARTS:
            if part not in header:
                errors.append(f"{path.relative_to(root).as_posix()}: the header comment has no '{part}' part")
    return errors


def check_stage_order(root: Path) -> list[str]:
    """Defects 8 and 9: stages keep the fixed order (image push before deploy, DAST after the SIT deploy)."""
    errors = []
    for path in sorted((root / "fixtures").glob("*/.gitlab-ci.yml")):
        stages = load(path).get("stages") or []
        unknown = [s for s in stages if s not in STAGE_ORDER]
        if unknown:
            errors.append(f"{path.relative_to(root).as_posix()}: unknown stage(s) {unknown}")
        elif stages != sorted(stages, key=STAGE_ORDER.index):
            errors.append(f"{path.relative_to(root).as_posix()}: stages are not in the fixed order")
    return errors


CHECKS = [
    check_versions_file,
    check_jobs,
    check_references,
    check_variables,
    check_flags,
    check_pinned_refs,
    check_headers,
    check_stage_order,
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
