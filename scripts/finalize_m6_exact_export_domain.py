#!/usr/bin/env python3
"""Promote a validated local M6 certificate to an exact-export certificate.

The promotion is deliberately mechanical: it does not rerun or reinterpret
physics.  It verifies that the external two-reader validation was performed
against the exact local certificate and passed M6 report, then writes the
content-addressed export-enabled successor.  The production writer repeats
these checks before every export.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.free_boundary.domain import load_supported_domain


DEFAULT_LOCAL_DOMAIN = ROOT / "reference/expected_outputs/supported_current_domain_local_only.json"
DEFAULT_REPORT = ROOT / "reference/expected_outputs/free_boundary_m6_qualification.json"
DEFAULT_VALIDATION = ROOT / "reference/expected_outputs/free_boundary_m6_geqdsk_validation/validation.json"
DEFAULT_OUTPUT = ROOT / "reference/expected_outputs/supported_current_domain.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path, name: str) -> dict:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read {name} {path}: {error}") from error
    if not isinstance(document, dict):
        raise ValueError(f"{name} must be a JSON object")
    return document


def build(*, local_domain_path: Path, report_path: Path, validation_path: Path) -> dict:
    local = load_supported_domain(local_domain_path)
    if local.status != "qualified_local_v1" or local.production_ready or local.exact_geqdsk_qualified:
        raise ValueError("input must be a qualified local-only M6 certificate")
    report = _read(report_path, "M6 qualification report")
    if (
        _sha256(report_path) != local.qualification_report_sha256
        or report.get("milestone") != "M6"
        or report.get("success") is not True
        or report.get("git_commit") != local.qualification_commit
        or report.get("mesh_certification", {}).get("required_scans_success") is not True
    ):
        raise ValueError("local certificate is not bound to a passed M6 report")
    validation = _read(validation_path, "external GEQDSK validation")
    external = validation.get("external_validation", {})
    cocos = external.get("cocos", {}) if isinstance(external, dict) else {}
    if (
        validation.get("success") is not True
        or validation.get("validation_only") is not True
        or validation.get("production_ready") is not False
        or validation.get("qualification_report_sha256") != local.qualification_report_sha256
        or validation.get("qualification_commit") != local.qualification_commit
        or validation.get("local_domain", {}).get("certificate_id") != local.certificate_id
        or external.get("compatibility_checks_passed") is not True
        or cocos.get("eqdsk_identified") != 3
        or cocos.get("selected_with_frozen_inputs") != 3
    ):
        raise ValueError("external GEQDSK validation does not qualify this local certificate")
    export = replace(
        local,
        exact_geqdsk_qualified=True,
        production_ready=True,
        certificate_id="",
    )
    if validation.get("ephemeral_validation_domain_certificate_id") != export.certificate_id:
        raise ValueError("validation did not test the exact export-domain successor")
    return export.to_mapping()


def _write(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-domain", type=Path, default=DEFAULT_LOCAL_DOMAIN)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()
    document = build(
        local_domain_path=arguments.local_domain,
        report_path=arguments.report,
        validation_path=arguments.validation,
    )
    _write(arguments.output, document)
    print(json.dumps(document, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
