"""Deterministic gates for the OpenFusionLab delivery manifest.

The validator intentionally uses only the Python standard library so every
developer and review environment can run it before project dependencies exist.
It validates evidence, not the scientific result itself; domain tests remain
authoritative for physics and numerical correctness.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable


SCHEMA_VERSION = "1.0"
GATES = ("spec", "implementation", "review", "fix", "acceptance")
KINDS = {
    "process",
    "documentation",
    "bugfix",
    "physics",
    "numerics",
    "geqdsk",
    "inverse",
    "free_boundary",
    "browser",
    "ui",
    "infrastructure",
    "release",
}
RISKS = ("low", "medium", "high", "critical")
STATUSES = ("draft", "specified", "implemented", "reviewed", "fixed", "accepted")
REVIEW_MODES = ("role_separated", "fresh_context", "detached")
SEVERITIES = ("critical", "major", "minor", "nit")
FINDING_STATUSES = ("open", "resolved", "accepted_limitation")
CAPABILITY_DECISIONS = ("used", "skipped", "unavailable")
SCIENCE_KINDS = {"physics", "numerics", "geqdsk", "inverse", "free_boundary"}
DESIGN_KINDS = {"browser", "ui"}
COMMIT_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _nonempty_string_list(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(_nonempty_string(item) for item in value)
    )


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _require_string(errors: list[str], mapping: dict[str, Any], key: str, prefix: str) -> None:
    if not _nonempty_string(mapping.get(key)):
        errors.append(f"{prefix}.{key} must be a non-empty string")


def _require_string_list(
    errors: list[str], mapping: dict[str, Any], key: str, prefix: str
) -> None:
    if not _nonempty_string_list(mapping.get(key)):
        errors.append(f"{prefix}.{key} must be a non-empty list of strings")


def _status_at_least(status: Any, required: str) -> bool:
    return status in STATUSES and STATUSES.index(status) >= STATUSES.index(required)


def _resolve_git_commit(root: Path, ref: str) -> str | None:
    result = subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "rev-parse",
            "--verify",
            "--end-of-options",
            f"{ref}^{{commit}}",
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _require_git_commit(
    errors: list[str],
    value: Any,
    prefix: str,
    root: Path,
    *,
    object_id_only: bool,
) -> str | None:
    if not _nonempty_string(value):
        errors.append(f"{prefix} must be a Git commit reference")
        return None
    ref = value.strip()
    if object_id_only and not COMMIT_RE.fullmatch(ref):
        errors.append(f"{prefix} must be a 7-40 digit Git object ID")
        return None
    resolved = _resolve_git_commit(root, ref)
    if resolved is None:
        errors.append(f"{prefix} does not resolve to a commit in {root}: {ref!r}")
    return resolved


def _require_ancestor(
    errors: list[str], root: Path, ancestor: str | None, descendant: str | None, prefix: str
) -> None:
    if ancestor is None or descendant is None:
        return
    result = subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", ancestor, descendant],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode == 1:
        errors.append(f"{prefix}: {descendant} does not descend from {ancestor}")
    elif result.returncode != 0:
        detail = result.stderr.strip() or "git merge-base failed"
        errors.append(f"{prefix}: {detail}")


def _artifact_path(
    errors: list[str], artifacts: dict[str, Any], key: str, root: Path
) -> None:
    value = artifacts.get(key)
    if not _nonempty_string(value):
        errors.append(f"artifacts.{key} must be a repository-relative path")
        return
    path = Path(value)
    if path.is_absolute() or ".." in path.parts:
        errors.append(f"artifacts.{key} must stay inside the repository: {value!r}")
        return
    candidate = (root / path).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        errors.append(f"artifacts.{key} escapes the repository: {value!r}")
        return
    if not candidate.is_file():
        errors.append(f"artifacts.{key} does not exist: {value!r}")


def _validate_test_records(errors: list[str], records: Any, prefix: str) -> None:
    if not isinstance(records, list) or not records:
        errors.append(f"{prefix} must contain at least one test record")
        return
    for index, record in enumerate(records):
        item = _mapping(record)
        item_prefix = f"{prefix}[{index}]"
        _require_string(errors, item, "command", item_prefix)
        if item.get("outcome") != "passed":
            errors.append(f"{item_prefix}.outcome must be 'passed'")
        _require_string(errors, item, "evidence", item_prefix)


def _validate_capabilities(errors: list[str], manifest: dict[str, Any]) -> None:
    capabilities = _mapping(manifest.get("capabilities"))
    considered = capabilities.get("considered")
    if not isinstance(considered, list) or not considered:
        errors.append("capabilities.considered must record at least one skill or plugin")
        return
    for index, capability in enumerate(considered):
        item = _mapping(capability)
        prefix = f"capabilities.considered[{index}]"
        _require_string(errors, item, "name", prefix)
        if item.get("kind") not in {"skill", "plugin", "tool", "dependency"}:
            errors.append(f"{prefix}.kind has an unsupported value")
        if item.get("decision") not in CAPABILITY_DECISIONS:
            errors.append(
                f"{prefix}.decision must be one of {', '.join(CAPABILITY_DECISIONS)}"
            )
        _require_string(errors, item, "reason", prefix)


def _validate_spec(manifest: dict[str, Any], root: Path) -> list[str]:
    errors: list[str] = []
    if manifest.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must equal {SCHEMA_VERSION!r}")

    task = _mapping(manifest.get("task"))
    for key in ("id", "title", "owner", "base_ref", "goal"):
        _require_string(errors, task, key, "task")
    _require_git_commit(
        errors,
        task.get("base_ref"),
        "task.base_ref",
        root,
        object_id_only=False,
    )
    if task.get("kind") not in KINDS:
        errors.append(f"task.kind must be one of {', '.join(sorted(KINDS))}")
    if task.get("risk") not in RISKS:
        errors.append(f"task.risk must be one of {', '.join(RISKS)}")
    if not _status_at_least(task.get("status"), "specified"):
        errors.append("task.status must be at least 'specified' for the spec gate")
    for key in ("context", "scope_in", "scope_out", "constraints", "done_when"):
        _require_string_list(errors, task, key, "task")

    _validate_capabilities(errors, manifest)
    artifacts = _mapping(manifest.get("artifacts"))
    _artifact_path(errors, artifacts, "spec", root)

    science = _mapping(manifest.get("science"))
    touches_frozen = science.get("touches_frozen_baseline")
    if not isinstance(touches_frozen, bool):
        errors.append("science.touches_frozen_baseline must be true or false")
    if task.get("kind") in SCIENCE_KINDS or touches_frozen is True:
        for key in (
            "assumptions",
            "normalization",
            "sign_conventions",
            "independent_validation",
        ):
            _require_string_list(errors, science, key, "science")
        if len(_list(science.get("independent_validation"))) < 2:
            errors.append("science.independent_validation requires at least two paths")

    design = _mapping(manifest.get("design"))
    if task.get("kind") in DESIGN_KINDS:
        for key in ("design_system", "states", "viewports", "visual_validation"):
            _require_string_list(errors, design, key, "design")
        _require_string(errors, design, "accessibility_standard", "design")
    return errors


def _validate_implementation(manifest: dict[str, Any], root: Path) -> list[str]:
    errors = _validate_spec(manifest, root)
    task = _mapping(manifest.get("task"))
    if not _status_at_least(task.get("status"), "implemented"):
        errors.append("task.status must be at least 'implemented' for this gate")
    artifacts = _mapping(manifest.get("artifacts"))
    _artifact_path(errors, artifacts, "implementation", root)
    implementation = _mapping(manifest.get("implementation"))
    implementation_commit = _require_git_commit(
        errors,
        implementation.get("commit"),
        "implementation.commit",
        root,
        object_id_only=True,
    )
    base_commit = _resolve_git_commit(root, str(task.get("base_ref", "")))
    _require_ancestor(
        errors,
        root,
        base_commit,
        implementation_commit,
        "implementation ancestry",
    )
    _validate_test_records(errors, implementation.get("tests"), "implementation.tests")
    return errors


def _validate_findings(errors: list[str], review: dict[str, Any]) -> None:
    findings = review.get("findings")
    if not isinstance(findings, list):
        errors.append("review.findings must be a list (empty is allowed)")
        return
    seen: set[str] = set()
    for index, finding in enumerate(findings):
        item = _mapping(finding)
        prefix = f"review.findings[{index}]"
        _require_string(errors, item, "id", prefix)
        finding_id = item.get("id")
        if _nonempty_string(finding_id):
            if finding_id in seen:
                errors.append(f"{prefix}.id is duplicated: {finding_id!r}")
            seen.add(finding_id)
        if item.get("severity") not in SEVERITIES:
            errors.append(f"{prefix}.severity must be one of {', '.join(SEVERITIES)}")
        if item.get("status") not in FINDING_STATUSES:
            errors.append(
                f"{prefix}.status must be one of {', '.join(FINDING_STATUSES)}"
            )
        for key in ("summary", "evidence", "required_action"):
            _require_string(errors, item, key, prefix)


def _validate_review(manifest: dict[str, Any], root: Path) -> list[str]:
    errors = _validate_implementation(manifest, root)
    task = _mapping(manifest.get("task"))
    if not _status_at_least(task.get("status"), "reviewed"):
        errors.append("task.status must be at least 'reviewed' for this gate")
    artifacts = _mapping(manifest.get("artifacts"))
    _artifact_path(errors, artifacts, "review", root)
    review = _mapping(manifest.get("review"))
    mode = review.get("mode")
    if mode not in REVIEW_MODES:
        errors.append(f"review.mode must be one of {', '.join(REVIEW_MODES)}")
    if task.get("risk") in {"high", "critical"} and mode not in {
        "fresh_context",
        "detached",
    }:
        errors.append("high/critical-risk work requires fresh_context or detached review")
    _require_string(errors, review, "reviewer", "review")
    reviewed_commit = _require_git_commit(
        errors,
        review.get("reviewed_ref"),
        "review.reviewed_ref",
        root,
        object_id_only=True,
    )
    implementation_commit = _resolve_git_commit(
        root, str(_mapping(manifest.get("implementation")).get("commit", ""))
    )
    if (
        reviewed_commit is not None
        and implementation_commit is not None
        and reviewed_commit != implementation_commit
    ):
        errors.append("review.reviewed_ref must resolve to implementation.commit")
    _require_string_list(errors, review, "adversarial_checks", "review")
    _validate_findings(errors, review)
    return errors


def _blocking_findings(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    review = _mapping(manifest.get("review"))
    return [
        _mapping(finding)
        for finding in _list(review.get("findings"))
        if _mapping(finding).get("severity") in {"critical", "major"}
        and _mapping(finding).get("status") != "resolved"
    ]


def _validate_fix(manifest: dict[str, Any], root: Path) -> list[str]:
    errors = _validate_review(manifest, root)
    task = _mapping(manifest.get("task"))
    if not _status_at_least(task.get("status"), "fixed"):
        errors.append("task.status must be at least 'fixed' for this gate")
    artifacts = _mapping(manifest.get("artifacts"))
    _artifact_path(errors, artifacts, "fix", root)
    fix = _mapping(manifest.get("fix"))
    fix_commit = _require_git_commit(
        errors, fix.get("commit"), "fix.commit", root, object_id_only=True
    )
    implementation_commit = _resolve_git_commit(
        root, str(_mapping(manifest.get("implementation")).get("commit", ""))
    )
    _require_ancestor(
        errors, root, implementation_commit, fix_commit, "fix ancestry"
    )
    _validate_test_records(errors, fix.get("regression_tests"), "fix.regression_tests")
    for finding in _blocking_findings(manifest):
        errors.append(
            f"blocking finding remains unresolved: {finding.get('id', '<missing id>')}"
        )
    return errors


def _validate_acceptance(manifest: dict[str, Any], root: Path) -> list[str]:
    errors = _validate_fix(manifest, root)
    task = _mapping(manifest.get("task"))
    if task.get("status") != "accepted":
        errors.append("task.status must equal 'accepted' for the acceptance gate")
    artifacts = _mapping(manifest.get("artifacts"))
    _artifact_path(errors, artifacts, "acceptance", root)
    acceptance = _mapping(manifest.get("acceptance"))
    decision = acceptance.get("decision")
    if decision not in {"pass", "pass_with_limitations"}:
        errors.append("acceptance.decision must be 'pass' or 'pass_with_limitations'")
    accepted_commit = _require_git_commit(
        errors,
        acceptance.get("accepted_ref"),
        "acceptance.accepted_ref",
        root,
        object_id_only=True,
    )
    fix_commit = _resolve_git_commit(
        root, str(_mapping(manifest.get("fix")).get("commit", ""))
    )
    _require_ancestor(
        errors, root, fix_commit, accepted_commit, "acceptance ancestry"
    )
    limitations = acceptance.get("limitations")
    if not isinstance(limitations, list) or not all(
        _nonempty_string(item) for item in limitations
    ):
        errors.append("acceptance.limitations must be a list of non-empty strings")
    if decision == "pass_with_limitations" and not limitations:
        errors.append("pass_with_limitations requires at least one explicit limitation")
    if decision == "pass" and limitations:
        errors.append("acceptance.decision='pass' requires an empty limitations list")

    accepted_finding_ids = acceptance.get("accepted_finding_ids")
    if not isinstance(accepted_finding_ids, list) or not all(
        _nonempty_string(item) for item in accepted_finding_ids
    ):
        errors.append("acceptance.accepted_finding_ids must be a list of finding IDs")
        accepted_finding_ids = []
    if len(set(accepted_finding_ids)) != len(accepted_finding_ids):
        errors.append("acceptance.accepted_finding_ids must not contain duplicates")
    review_findings = [
        _mapping(finding) for finding in _list(_mapping(manifest.get("review")).get("findings"))
    ]
    expected_accepted_ids = {
        finding.get("id")
        for finding in review_findings
        if finding.get("status") == "accepted_limitation"
    }
    actual_accepted_ids = set(accepted_finding_ids)
    if actual_accepted_ids != expected_accepted_ids:
        errors.append(
            "acceptance.accepted_finding_ids must exactly match review findings "
            "with status='accepted_limitation'"
        )
    if expected_accepted_ids and decision != "pass_with_limitations":
        errors.append("accepted review limitations require pass_with_limitations")
    return errors


VALIDATORS = {
    "spec": _validate_spec,
    "implementation": _validate_implementation,
    "review": _validate_review,
    "fix": _validate_fix,
    "acceptance": _validate_acceptance,
}


def validate_manifest(manifest: dict[str, Any], gate: str, root: Path) -> list[str]:
    """Return deterministic validation errors for ``gate``."""

    if gate not in VALIDATORS:
        return [f"unknown gate: {gate!r}"]
    return VALIDATORS[gate](manifest, root)


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"manifest does not exist: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("manifest root must be a JSON object")
    return value


def template_manifest(task_id: str, title: str, kind: str, risk: str) -> dict[str, Any]:
    """Create an intentionally incomplete draft manifest."""

    return {
        "schema_version": SCHEMA_VERSION,
        "task": {
            "id": task_id,
            "title": title,
            "kind": kind,
            "risk": risk,
            "status": "draft",
            "owner": "Codex",
            "base_ref": "main",
            "goal": "",
            "context": [],
            "scope_in": [],
            "scope_out": [],
            "constraints": [],
            "done_when": [],
        },
        "science": {
            "touches_frozen_baseline": False,
            "assumptions": [],
            "normalization": [],
            "sign_conventions": [],
            "independent_validation": [],
        },
        "design": {
            "design_system": [],
            "states": [],
            "viewports": [],
            "accessibility_standard": "",
            "visual_validation": [],
        },
        "capabilities": {"considered": []},
        "artifacts": {
            "spec": "",
            "implementation": "",
            "review": "",
            "fix": "",
            "acceptance": "",
        },
        "implementation": {"commit": "", "tests": []},
        "review": {
            "mode": "",
            "reviewer": "",
            "reviewed_ref": "",
            "adversarial_checks": [],
            "findings": [],
        },
        "fix": {"commit": "", "regression_tests": []},
        "acceptance": {
            "decision": "",
            "accepted_ref": "",
            "accepted_finding_ids": [],
            "limitations": [],
        },
    }


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def _print_errors(errors: Iterable[str]) -> None:
    for error in errors:
        print(f"- {error}", file=sys.stderr)


def _command_init(args: argparse.Namespace) -> int:
    if args.kind not in KINDS:
        print(f"unsupported kind: {args.kind}", file=sys.stderr)
        return 2
    if args.risk not in RISKS:
        print(f"unsupported risk: {args.risk}", file=sys.stderr)
        return 2
    output = Path(args.output)
    try:
        _write_json(output, template_manifest(args.id, args.title, args.kind, args.risk))
    except FileExistsError:
        print(f"refusing to overwrite existing manifest: {output}", file=sys.stderr)
        return 2
    print(output)
    return 0


def _command_validate(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(Path(args.manifest))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    errors = validate_manifest(manifest, args.gate, Path(args.root))
    if errors:
        print(f"{args.gate}: FAIL ({len(errors)} issue(s))", file=sys.stderr)
        _print_errors(errors)
        return 1
    print(f"{args.gate}: PASS")
    return 0


def _command_status(args: argparse.Namespace) -> int:
    try:
        manifest = load_manifest(Path(args.manifest))
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    summary = {
        gate: not validate_manifest(manifest, gate, Path(args.root)) for gate in GATES
    }
    print(json.dumps(summary, indent=2))
    return 0 if summary["acceptance"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="create a draft task manifest")
    init_parser.add_argument("--id", required=True)
    init_parser.add_argument("--title", required=True)
    init_parser.add_argument("--kind", required=True)
    init_parser.add_argument("--risk", required=True)
    init_parser.add_argument("--output", required=True)
    init_parser.set_defaults(func=_command_init)

    validate_parser = subparsers.add_parser("validate", help="validate one gate")
    validate_parser.add_argument("manifest")
    validate_parser.add_argument("--gate", choices=GATES, required=True)
    validate_parser.add_argument("--root", default=".")
    validate_parser.set_defaults(func=_command_validate)

    status_parser = subparsers.add_parser("status", help="show all gate states")
    status_parser.add_argument("manifest")
    status_parser.add_argument("--root", default=".")
    status_parser.set_defaults(func=_command_status)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
