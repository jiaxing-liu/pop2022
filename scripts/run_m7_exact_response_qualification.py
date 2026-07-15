#!/usr/bin/env python3
"""Compute an exact h/h2 PF-current response artifact for selected groups."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.nonlinear import FreeBoundarySolver
from solver.free_boundary.qualified_response import QualifiedResponseEngine, exact_observables
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case


DEFAULT_CASE = ROOT / "reference/inputs/symmetric_baseline.json"
DEFAULT_DOMAIN = ROOT / "reference/expected_outputs/supported_current_domain.json"


def _git_commit() -> str:
    result = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False
    )
    return result.stdout.strip() if result.returncode == 0 else "unknown"


def _engine(case_path: Path, domain_path: Path) -> QualifiedResponseEngine:
    forward = solve_forward_equilibrium(load_case(case_path))
    if not forward.success:
        raise RuntimeError(f"canonical forward solve failed: {forward.errors}")
    invariant = compute_anchor_current(forward)
    if not invariant.success:
        raise RuntimeError(f"canonical current invariant failed: {invariant.errors}")
    solver = FreeBoundarySolver(
        forward,
        invariant,
        axis_pressure_target_hat=0.00012338151786210893,
        boundary_pressure_hat=0.0,
        boundary_f_hat=1.0,
    )
    anchor = solver.solve_anchor()
    if not anchor.success:
        raise RuntimeError(f"canonical exact anchor failed: {anchor.errors}")
    return QualifiedResponseEngine(solver, anchor, domain_path)


def run(
    *,
    case_path: Path,
    domain_path: Path,
    groups: tuple[str, ...],
    radius: float,
) -> dict:
    started = time.perf_counter()
    engine = _engine(case_path, domain_path)
    table = engine.centered_response(groups, normalized_radius_h=radius)
    document = {
        "format_version": table.format_version,
        "milestone": "M7",
        "model": table.model,
        "qualification_status": table.qualification_status,
        "git_commit": _git_commit(),
        "domain_certificate_id": table.domain_certificate_id,
        "exact_anchor_id": table.exact_anchor_id,
        "group_ids": list(table.group_ids),
        "observable_names": list(table.observable_names),
        "normalized_radius_h": table.normalized_radius_h,
        "normalized_radius_h2": table.normalized_radius_h2,
        "derivative_h_hat_per_current": (
            None if table.derivative_h_hat_per_current is None else table.derivative_h_hat_per_current.tolist()
        ),
        "derivative_h2_hat_per_current": (
            None if table.derivative_h2_hat_per_current is None else table.derivative_h2_hat_per_current.tolist()
        ),
        "h_h2_absolute_difference": (
            None if table.h_h2_absolute_difference is None else table.h_h2_absolute_difference.tolist()
        ),
        "h_h2_scaled_difference": (
            None if table.h_h2_scaled_difference is None else table.h_h2_scaled_difference.tolist()
        ),
        "significant_response_mask": (
            None if table.significant_response_mask is None else table.significant_response_mask.tolist()
        ),
        "response_effect_significance_fraction": table.response_effect_significance_fraction,
        "maximum_h_h2_scaled_difference": (
            None
            if table.h_h2_scaled_difference is None
            else float(np.max(table.h_h2_scaled_difference))
        ),
        "maximum_significant_h_h2_relative_difference": (
            None
            if table.h_h2_scaled_difference is None or table.significant_response_mask is None
            else float(
                np.max(
                    table.h_h2_scaled_difference[table.significant_response_mask],
                    initial=0.0,
                )
            )
        ),
        "maximum_insignificant_effect_floor_fraction": (
            None
            if table.h_h2_scaled_difference is None or table.significant_response_mask is None
            else float(np.max(table.h_h2_scaled_difference[~table.significant_response_mask], initial=0.0))
        ),
        "endpoint_state_ids": {
            name: list(values) for name, values in table.endpoint_state_ids.items()
        },
        "elapsed_time_s": time.perf_counter() - started,
        "success": table.success,
        "status": table.status,
        "warnings": list(table.warnings),
        "errors": list(table.errors),
    }
    return document


def reclassify_existing(
    *, case_path: Path, domain_path: Path, existing_path: Path
) -> dict:
    """Recompute only the dimensionally corrected h/h2 diagnostic.

    Exact derivatives and endpoint IDs remain byte-for-byte values from the
    already completed four-endpoint run; their provenance is recorded rather
    than silently rerunning or replacing scientific states.
    """

    existing_bytes = existing_path.read_bytes()
    existing = json.loads(existing_bytes)
    engine = _engine(case_path, domain_path)
    groups = tuple(existing.get("group_ids", ()))
    names = tuple(existing.get("observable_names", ()))
    if (
        existing.get("success") is not True
        or existing.get("exact_anchor_id") != engine.anchor.state_id
        or existing.get("domain_certificate_id") != engine.domain.certificate_id
        or names != tuple(exact_observables(engine.anchor))
    ):
        raise ValueError("existing response artifact identity is invalid")
    first = np.asarray(existing["derivative_h_hat_per_current"], dtype=np.float64)
    second = np.asarray(existing["derivative_h2_hat_per_current"], dtype=np.float64)
    absolute, scaled, significant, fraction = engine.classify_response_consistency(
        groups,
        normalized_radius_h=float(existing["normalized_radius_h"]),
        derivative_h=first,
        derivative_h2=second,
    )
    existing["h_h2_absolute_difference"] = absolute.tolist()
    existing["h_h2_scaled_difference"] = scaled.tolist()
    existing["significant_response_mask"] = significant.tolist()
    existing["response_effect_significance_fraction"] = fraction
    existing["maximum_h_h2_scaled_difference"] = float(np.max(scaled))
    existing["maximum_significant_h_h2_relative_difference"] = float(
        np.max(scaled[significant], initial=0.0)
    )
    existing["maximum_insignificant_effect_floor_fraction"] = float(
        np.max(scaled[~significant], initial=0.0)
    )
    existing["diagnostic_reclassification"] = {
        "method": "relative_for_significant_response_absolute_effect_floor_for_symmetry_zero",
        "source_path": str(existing_path),
        "source_sha256": hashlib.sha256(existing_bytes).hexdigest(),
        "endpoint_states_recomputed": False,
        "git_commit": _git_commit(),
    }
    return existing


def _write(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, default=DEFAULT_CASE)
    parser.add_argument("--domain", type=Path, default=DEFAULT_DOMAIN)
    parser.add_argument("--groups", nargs="+")
    parser.add_argument("--radius", type=float, default=0.01)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reclassify-existing", type=Path)
    args = parser.parse_args()
    if args.reclassify_existing is not None:
        document = reclassify_existing(
            case_path=args.case,
            domain_path=args.domain,
            existing_path=args.reclassify_existing,
        )
    else:
        if not args.groups:
            parser.error("--groups is required unless --reclassify-existing is used")
        document = run(
            case_path=args.case,
            domain_path=args.domain,
            groups=tuple(args.groups),
            radius=args.radius,
        )
    _write(args.output, document)
    print(
        json.dumps(
            {
                "success": document["success"],
                "status": document["status"],
                "groups": document["group_ids"],
                "elapsed_time_s": document["elapsed_time_s"],
                "maximum_h_h2_scaled_difference": document["maximum_h_h2_scaled_difference"],
            },
            indent=2,
        )
    )
    return 0 if document["success"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
