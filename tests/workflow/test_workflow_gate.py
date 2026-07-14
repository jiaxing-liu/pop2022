from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

from scripts.workflow_gate import template_manifest, validate_manifest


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
    manifest["task"].update(
        {
            "status": "accepted",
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
    manifest["artifacts"] = _write_artifacts(root)
    manifest["implementation"] = {
        "commit": "1234567",
        "tests": [
            {"command": "pytest", "outcome": "passed", "evidence": "1 passed"}
        ],
    }
    manifest["review"] = {
        "mode": "role_separated",
        "reviewer": "Codex review pass",
        "reviewed_ref": "1234567",
        "adversarial_checks": ["Remove a required field and require failure."],
        "findings": [],
    }
    manifest["fix"] = {
        "commit": "2345678",
        "regression_tests": [
            {"command": "pytest", "outcome": "passed", "evidence": "1 passed"}
        ],
    }
    manifest["acceptance"] = {
        "decision": "pass",
        "accepted_ref": "2345678",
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


def test_init_cli_refuses_overwrite(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifest.json"
    command = [
        sys.executable,
        "scripts/workflow_gate.py",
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


def test_validator_does_not_mutate_manifest(tmp_path: Path) -> None:
    manifest = _accepted_manifest(tmp_path)
    before = copy.deepcopy(manifest)
    validate_manifest(manifest, "acceptance", tmp_path)
    assert manifest == before
