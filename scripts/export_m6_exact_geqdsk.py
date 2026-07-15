#!/usr/bin/env python3
"""Export one certified nonzero M6 equilibrium with bound external evidence."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.domain import load_supported_domain
from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.nonlinear import FreeBoundarySolver
from solver.geqdsk.config import load_geqdsk_config
from solver.geqdsk.free_boundary import (
    build_free_boundary_geqdsk,
    write_free_boundary_geqdsk_outputs,
)
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case


DEFAULT_DOMAIN = ROOT / "reference/expected_outputs/supported_current_domain.json"
DEFAULT_REPORT = ROOT / "reference/expected_outputs/free_boundary_m6_qualification.json"
DEFAULT_VALIDATION = ROOT / "reference/expected_outputs/free_boundary_m6_geqdsk_validation/validation.json"
DEFAULT_CONFIG = ROOT / "reference/inputs/geqdsk_physical_scale.json"
DEFAULT_OUTPUT = ROOT / "output/free_boundary_m6_exact/gfile"


def _state(domain, *, group_index: int, direction: float):
    forward = solve_forward_equilibrium(load_case(ROOT / "reference/inputs/symmetric_baseline.json"))
    if not forward.success:
        raise RuntimeError("canonical forward solve failed")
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
    domain.require_state(anchor)
    if not 0 <= group_index < len(anchor.currents_hat) or not np.isfinite(direction) or direction == 0.0:
        raise ValueError("group index or direction is invalid")
    requested = np.array(anchor.currents_hat, copy=True)
    requested[group_index] += np.copysign(
        domain.normalized_radius * domain.per_group_scale_hat[group_index], direction
    )
    continuation = continue_currents(solver, anchor, requested, supported_domain=domain)
    if not continuation.success or continuation.final_state is None:
        raise RuntimeError(f"certified endpoint continuation failed: {continuation.errors}")
    domain.require_state(continuation.final_state)
    return continuation.final_state


def run(
    *,
    domain_path: Path,
    report_path: Path,
    validation_path: Path,
    config_path: Path,
    output: Path,
    group_index: int,
    direction: float,
) -> dict:
    domain = load_supported_domain(domain_path)
    state = _state(domain, group_index=group_index, direction=direction)
    config = load_geqdsk_config(config_path)
    build = build_free_boundary_geqdsk(state, domain, config)
    if not build.success or not build.production_ready:
        raise RuntimeError(f"exact GEQDSK build failed: {build.errors}")
    export = write_free_boundary_geqdsk_outputs(
        state,
        domain,
        build,
        config,
        output,
        domain_certificate_path=domain_path,
        qualification_report_path=report_path,
        external_validation_path=validation_path,
        overwrite=True,
    )
    return {
        "success": export.success,
        "status": export.status,
        "production_ready": export.production_ready,
        "state_id": state.state_id,
        "gfile": str(export.gfile_path),
        "metadata": str(export.metadata_path),
        "gfile_sha256": export.gfile_sha256,
        "domain_certificate_id": domain.certificate_id,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain", type=Path, default=DEFAULT_DOMAIN)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--group-index", type=int, default=3)
    parser.add_argument("--direction", type=float, default=-1.0)
    args = parser.parse_args()
    result = run(
        domain_path=args.domain,
        report_path=args.report,
        validation_path=args.validation,
        config_path=args.config,
        output=args.output,
        group_index=args.group_index,
        direction=args.direction,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["success"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
