#!/usr/bin/env python3
"""Bind a passed M6 local-domain report to a machine-readable certificate.

This deliberately grants local continuation permission only.  Exact
changed-current GEQDSK permission remains false until its independent export
qualification is complete.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import replace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.free_boundary.domain import candidate_domain
from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.nonlinear import FreeBoundarySolver
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case
from solver.response.anchor import anchor_from_forward
from solver.response.preview import FrozenSourcePreviewEngine


DEFAULT_REPORT = ROOT / "reference/expected_outputs/free_boundary_m6_qualification.json"
DEFAULT_OUTPUT = ROOT / "reference/expected_outputs/supported_current_domain.json"


def _write_json(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def build(report_path: Path) -> dict:
    report_bytes = report_path.read_bytes()
    report = json.loads(report_bytes)
    if report.get("milestone") != "M6" or report.get("success") is not True:
        raise ValueError("M6 report is not a passed local-domain qualification")
    if report.get("mesh_certification", {}).get("required_scans_success") is not True:
        raise ValueError("M6 report lacks successful required mesh scans")
    forward = solve_forward_equilibrium(
        load_case(ROOT / "reference/inputs/symmetric_baseline.json")
    )
    if not forward.success:
        raise RuntimeError("canonical forward case failed")
    invariant = compute_anchor_current(forward)
    if not invariant.success:
        raise RuntimeError("canonical current invariant failed")
    solver = FreeBoundarySolver(
        forward,
        invariant,
        axis_pressure_target_hat=0.00012338151786210893,
        boundary_pressure_hat=0.0,
        boundary_f_hat=1.0,
    )
    anchor = solver.solve_anchor()
    if not anchor.success:
        raise RuntimeError("canonical exact anchor failed")
    if anchor.state_id != report["anchor"]["state_id"]:
        raise ValueError("M6 report anchor does not reproduce from frozen inputs")
    preview = FrozenSourcePreviewEngine(anchor_from_forward(forward))
    candidate = candidate_domain(
        anchor,
        preview.per_group_trust_radii_hat,
        normalized_radius=float(report["candidate_domain"]["normalized_radius"]),
    )
    domain = replace(
        candidate,
        status="qualified_local_v1",
        qualification_report_sha256=hashlib.sha256(report_bytes).hexdigest(),
        qualification_commit=str(report["git_commit"]),
        exact_geqdsk_qualified=False,
        production_ready=False,
        certificate_id="",
    )
    return domain.to_mapping()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()
    document = build(arguments.report)
    _write_json(arguments.output, document)
    print(json.dumps(document, indent=2, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
