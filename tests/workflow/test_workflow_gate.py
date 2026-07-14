from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

from scripts.workflow_gate import template_manifest, validate_manifest


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_SCRIPT = REPOSITORY_ROOT / "scripts" / "workflow_gate.py"


def _git(root: Path, *arguments: str, input_text: str | None = None) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), *arguments],
        check=True,
        capture_output=True,
        text=True,
        input=input_text,
    )
    return result.stdout.strip()


def _git_history(root: Path) -> tuple[str, str, str]:
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.name", "Workflow Test")
    _git(root, "config", "user.email", "workflow@example.invalid")
    history = root / "history.txt"
    history.write_text("base\n", encoding="utf-8")
    _git(root, "add", ".")
    _git(root, "commit", "-m", "base")
    base = _git(root, "rev-parse", "HEAD")
    history.write_text("base\nimplementation\n", encoding="utf-8")
    _git(root, "add", "history.txt")
    _git(root, "commit", "-m", "implementation")
    implementation = _git(root, "rev-parse", "HEAD")
    history.write_text("base\nimplementation\nfix\n", encoding="utf-8")
    _git(root, "add", "history.txt")
    _git(root, "commit", "-m", "fix")
    fix = _git(root, "rev-parse", "HEAD")
    return base, implementation, fix


def _write_artifacts(root: Path) -> dict[str, str]:
    paths: dict[str, str] = {}
    for name in ("spec", "implementation", "review", "fix", "acceptance"):
        relative = Path("evidence") / f"{name}.md"
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(f"# {name}\n", encoding="utf-8")
        paths[name] = relative.as_posix()
    return paths


def _accepted_manifest(root: Path, *, kind: str = "process", risk: str = "medium"):
    manifest = template_manifest("OFL-TEST-001", "Gate test", kind, risk)
    manifest["artifacts"] = _write_artifacts(root)
    base, implementation_commit, fix_commit = _git_history(root)
    manifest["task"].update(
        {
            "status": "accepted",
            "base_ref": base,
            "goal": "Prove the delivery gate rejects incomplete evidence.",
            "context": ["The workflow is repository infrastructure."],
            "scope_in": ["Manifest validation."],
            "scope_out": ["Scientific solver changes."],
            "constraints": ["Use the Python standard library."],
            "done_when": ["All positive and negative tests pass."],
        }
    )
    manifest["capabilities"]["considered"] = [
        {
            "name": "skill-creator",
            "kind": "skill",
            "decision": "used",
            "reason": "Create a reusable repository skill.",
        }
    ]
    manifest["implementation"] = {
        "commit": implementation_commit,
        "tests": [
            {"command": "pytest", "outcome": "passed", "evidence": "1 passed"}
        ],
    }
    manifest["review"] = {
        "mode": "role_separated",
        "reviewer": "Codex review pass",
        "reviewed_ref": implementation_commit,
        "adversarial_checks": ["Remove a required field and require failure."],
        "findings": [],
    }
    manifest["fix"] = {
        "commit": fix_commit,
        "regression_tests": [
            {"command": "pytest", "outcome": "passed", "evidence": "1 passed"}
        ],
    }
    manifest["acceptance"] = {
        "decision": "pass",
        "accepted_ref": fix_commit,
        "accepted_finding_ids": [],
        "limitations": [],
    }
    return manifest


def test_complete_manifest_passes_all_gates(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    for gate in ("spec", "implementation", "review", "fix", "acceptance"):
        assert validate_manifest(manifest, gate, tmp_path) == []


def test_spec_rejects_missing_scope_and_capability_record(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    manifest["task"]["scope_out"] = []
    manifest["capabilities"]["considered"] = []
    errors = validate_manifest(manifest, "spec", tmp_path)
    assert any("task.scope_out" in error for error in errors)
    assert any("capabilities.considered" in error for error in errors)


def test_science_task_requires_two_independent_validation_paths(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path, kind="physics", risk="high")
    manifest["science"].update(
        {
            "assumptions": ["Axisymmetry."],
            "normalization": ["Explicit SI conversion."],
            "sign_conventions": ["COCOS 3 remains frozen."],
            "independent_validation": ["Reference Python implementation."],
        }
    )
    errors = validate_manifest(manifest, "spec", tmp_path)
    assert any("at least two paths" in error for error in errors)


def test_ui_task_requires_design_and_accessibility_evidence(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path, kind="ui")
    errors = validate_manifest(manifest, "spec", tmp_path)
    assert any("design.design_system" in error for error in errors)
    assert any("design.accessibility_standard" in error for error in errors)


def test_high_risk_review_cannot_use_same_context(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path, risk="high")
    errors = validate_manifest(manifest, "review", tmp_path)
    assert any("fresh_context or detached" in error for error in errors)


def test_git_evidence_must_resolve_and_match_reviewed_implementation(
    tmp_path: Path,
) -> None:
    manifest = _accepted_manifest(tmp_path)
    manifest["implementation"]["commit"] = "1234567"
    errors = validate_manifest(manifest, "implementation", tmp_path)
    assert any("does not resolve to a commit" in error for error in errors)

    manifest = _accepted_manifest(tmp_path / "mismatch")
    manifest["review"]["reviewed_ref"] = manifest["fix"]["commit"]
    errors = validate_manifest(manifest, "review", tmp_path / "mismatch")
    assert any("must resolve to implementation.commit" in error for error in errors)


def test_git_evidence_requires_commit_ancestry(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    tree = _git(tmp_path, "write-tree")
    divergent = _git(tmp_path, "commit-tree", tree, "-m", "divergent")
    manifest["fix"]["commit"] = divergent
    manifest["acceptance"]["accepted_ref"] = divergent
    errors = validate_manifest(manifest, "fix", tmp_path)
    assert any("fix ancestry" in error for error in errors)


def test_open_major_finding_blocks_fix_and_acceptance(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    manifest["review"]["findings"] = [
        {
            "id": "F-001",
            "severity": "major",
            "status": "open",
            "summary": "A false success path exists.",
            "evidence": "Mutation test reproduces it.",
            "required_action": "Reject the false success path.",
        }
    ]
    assert any("F-001" in error for error in validate_manifest(manifest, "fix", tmp_path))
    assert any(
        "F-001" in error for error in validate_manifest(manifest, "acceptance", tmp_path)
    )


def test_artifact_must_be_inside_repository(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    manifest["artifacts"]["spec"] = "../outside.md"
    errors = validate_manifest(manifest, "spec", tmp_path)
    assert any("inside the repository" in error for error in errors)


def test_accepted_limitation_must_be_disclosed_exactly(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    manifest["review"]["findings"] = [
        {
            "id": "F-LIMIT",
            "severity": "minor",
            "status": "accepted_limitation",
            "summary": "Review independence is limited.",
            "evidence": "Role-separated same-context review.",
            "required_action": "Disclose the limitation.",
        }
    ]
    errors = validate_manifest(manifest, "acceptance", tmp_path)
    assert any("exactly match" in error for error in errors)
    assert any("require pass_with_limitations" in error for error in errors)

    manifest["acceptance"].update(
        {
            "decision": "pass_with_limitations",
            "accepted_finding_ids": ["F-LIMIT"],
            "limitations": ["F-LIMIT: review used one context."],
        }
    )
    assert validate_manifest(manifest, "acceptance", tmp_path) == []

    manifest["acceptance"]["accepted_finding_ids"].append("F-UNKNOWN")
    assert any(
        "exactly match" in error
        for error in validate_manifest(manifest, "acceptance", tmp_path)
    )


def test_init_cli_refuses_overwrite(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.json"
    command = [
        sys.executable,
        str(WORKFLOW_SCRIPT),
        "init",
        "--id",
        "OFL-TEST-CLI",
        "--title",
        "CLI test",
        "--kind",
        "process",
        "--risk",
        "low",
        "--output",
        str(manifest_path),
    ]
    first = subprocess.run(command, check=False, capture_output=True, text=True)
    second = subprocess.run(command, check=False, capture_output=True, text=True)
    assert first.returncode == 0
    assert second.returncode == 2
    assert "refusing to overwrite" in second.stderr
    assert json.loads(manifest_path.read_text(encoding="utf-8"))["task"]["status"] == "draft"


def test_status_exit_code_requires_acceptance(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    manifest_path = tmp_path / "manifest.json"
    manifest["task"]["status"] = "implemented"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    command = [
        sys.executable,
        str(WORKFLOW_SCRIPT),
        "status",
        str(manifest_path),
        "--root",
        str(tmp_path),
    ]
    partial = subprocess.run(command, check=False, capture_output=True, text=True)
    assert partial.returncode == 1
    assert '"acceptance": false' in partial.stdout

    manifest["task"]["status"] = "accepted"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    accepted = subprocess.run(command, check=False, capture_output=True, text=True)
    assert accepted.returncode == 0
    assert '"acceptance": true' in accepted.stdout


def test_validator_does_not_mutate_manifest(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    before = copy.deepcopy(manifest)
    validate_manifest(manifest, "acceptance", tmp_path)
    assert manifest == before
