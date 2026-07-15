#!/usr/bin/env python3
"""Validate one nonzero M6 exact-state GEQDSK without granting export permission.

The persisted local-domain certificate deliberately has
``exact_geqdsk_qualified=false``.  This validation harness creates an
in-memory, content-bound authorization only to exercise the exact builder, then
writes a plainly labelled validation artifact through the raw GEQDSK writer.
It never calls the production output path and never writes an export-enabled
certificate.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.validate_external_geqdsk import internal_fields, run_validation
from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.domain import load_supported_domain
from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.nonlinear import FreeBoundarySolver
from solver.geqdsk.config import load_geqdsk_config
from solver.geqdsk.free_boundary import build_free_boundary_geqdsk
from solver.geqdsk.reader import read_geqdsk
from solver.geqdsk.writer import write_geqdsk
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case


DEFAULT_DOMAIN = ROOT / "reference/expected_outputs/supported_current_domain.json"
DEFAULT_CONFIG = ROOT / "reference/inputs/geqdsk_physical_scale.json"
DEFAULT_FIXTURE = ROOT / "reference/external/freeqdsk-0.5.2/test_2.geqdsk"
DEFAULT_OUTPUT = ROOT / "output/free_boundary_m6_geqdsk_validation"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def run(
    *,
    domain_path: Path,
    config_path: Path,
    fixture_path: Path,
    output: Path,
    group_index: int,
    direction: float,
) -> dict:
    domain = load_supported_domain(domain_path)
    if domain.status != "qualified_local_v1" or domain.exact_geqdsk_qualified:
        raise ValueError("expected a qualified local-only M6 domain certificate")
    if not np.isfinite(direction) or direction == 0.0:
        raise ValueError("direction must be finite and nonzero")
    forward = solve_forward_equilibrium(
        load_case(ROOT / "reference/inputs/symmetric_baseline.json")
    )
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
    if not 0 <= group_index < len(anchor.currents_hat):
        raise ValueError("group index is outside the certified current vector")
    requested = np.array(anchor.currents_hat, copy=True)
    requested[group_index] += (
        np.copysign(1.0, direction)
        * domain.normalized_radius
        * domain.per_group_scale_hat[group_index]
    )
    continuation = continue_currents(
        solver,
        anchor,
        requested,
        supported_domain=domain,
    )
    if not continuation.success or continuation.final_state is None:
        raise RuntimeError(f"certified endpoint continuation failed: {continuation.errors}")
    state = continuation.final_state
    domain.require_state(state)
    # The clone is in-memory only.  Its content identifier differs and is
    # reported so it cannot be confused with the persisted local-only domain.
    validation_domain = replace(
        domain,
        exact_geqdsk_qualified=True,
        production_ready=True,
        certificate_id="",
    )
    config = load_geqdsk_config(config_path)
    build = build_free_boundary_geqdsk(state, validation_domain, config)
    if not build.success:
        raise RuntimeError(f"exact GEQDSK build failed: {build.errors}")
    output.mkdir(parents=True, exist_ok=True)
    # Use the conventional extensionless name; the third-party adapter has a
    # dedicated suffix workaround for exactly this common GEQDSK convention.
    gfile = output / "gfile"
    write_geqdsk(build.data, gfile)
    parsed = read_geqdsk(gfile)
    external = run_validation(gfile, fixture_path)
    success = bool(
        external["compatibility_checks_passed"]
        and parsed.psirz_wb_per_rad.shape == build.data.psirz_wb_per_rad.shape
        and np.allclose(
            parsed.psirz_wb_per_rad,
            build.data.psirz_wb_per_rad,
            rtol=6.0e-10,
            atol=6.0e-10,
        )
    )
    document = {
        "format_version": "1.0.0",
        "validation_only": True,
        "production_ready": False,
        "status": "passed_validation_only" if success else "failed_validation",
        "success": success,
        "prohibition": (
            "This artifact validates a temporary in-memory authorization and does not "
            "grant exact GEQDSK export permission to the persisted M6 certificate."
        ),
        "local_domain": {
            "path": str(domain_path),
            "sha256": _sha256(domain_path),
            "certificate_id": domain.certificate_id,
            "exact_geqdsk_qualified": domain.exact_geqdsk_qualified,
            "production_ready": domain.production_ready,
        },
        "qualification_report_sha256": domain.qualification_report_sha256,
        "qualification_commit": domain.qualification_commit,
        "ephemeral_validation_domain_certificate_id": validation_domain.certificate_id,
        "state": {
            "state_id": state.state_id,
            "exact_anchor_id": state.exact_anchor_id,
            "group_index": group_index,
            "group_id": state.group_ids[group_index],
            "direction": int(np.sign(direction)),
            "current_norm": domain.norm(state.currents_hat),
            "currents_hat": state.currents_hat.tolist(),
            "continuation_attempts": len(continuation.attempts),
        },
        "gfile": {
            "path": str(gfile),
            "sha256": _sha256(gfile),
            "NW": build.data.nw,
            "NH": build.data.nh,
            "array_axis_order": ["Z", "R"],
        },
        "build": {
            "status": build.status,
            "success": build.success,
            "diagnostics": asdict(build.diagnostics),
            "current": asdict(build.current),
            "q_profile": {
                "status": build.q_profile.status,
                "q_axis": build.q_profile.q_axis,
                "q_boundary": build.q_profile.q_boundary,
                "warnings": list(build.q_profile.warnings),
                "errors": list(build.q_profile.errors),
            },
            "warnings": list(build.warnings),
            "errors": list(build.errors),
        },
        "internal_reader": {
            "fields": {
                name: (list(np.asarray(value).shape) if hasattr(value, "shape") else value)
                for name, value in internal_fields(parsed).items()
                if name in {"NW", "NH", "SIMAG", "SIBRY", "CURRENT", "NBBBS", "LIMITR"}
            },
        },
        "external_validation": external,
    }
    _write_json(output / "validation.json", document)
    return document


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--domain", type=Path, default=DEFAULT_DOMAIN)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--group-index", type=int, default=3)
    parser.add_argument("--direction", type=float, default=-1.0)
    arguments = parser.parse_args()
    result = run(
        domain_path=arguments.domain,
        config_path=arguments.config,
        fixture_path=arguments.fixture,
        output=arguments.output,
        group_index=arguments.group_index,
        direction=arguments.direction,
    )
    print(
        json.dumps(
            {
                "status": result["status"],
                "state_id": result["state"]["state_id"],
                "gfile_sha256": result["gfile"]["sha256"],
                "external_status": result["external_validation"]["status"],
            },
            indent=2,
        )
    )
    return 0 if result["success"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
