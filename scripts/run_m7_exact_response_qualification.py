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
from solver.free_boundary.qualified_response import QualifiedResponseEngine
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case
from solver.response.exact_anchor import exact_preview_anchor
from solver.response.preview import FrozenSourcePreviewEngine
from solver.response.qualified_comparison import compare_exact_and_preview


DEFAULT_CASE = ROOT / "reference/inputs/symmetric_baseline.json"
DEFAULT_DOMAIN = ROOT / "reference/expected_outputs/supported_current_domain.json"


def validate_existing_replay(
    *,
    existing_bytes: bytes,
    source_path: Path,
    expected_document: dict,
    derivative_h: np.ndarray,
    derivative_h2: np.ndarray,
) -> dict:
    """Reject any prior response artifact not reproduced by a full replay."""

    try:
        existing = json.loads(
            existing_bytes,
            parse_constant=lambda token: (_ for _ in ()).throw(
                ValueError(f"nonstandard JSON constant {token}")
            ),
        )
        first = np.asarray(
            existing.get("derivative_h_hat_per_current"), dtype=np.float64
        )
        second = np.asarray(
            existing.get("derivative_h2_hat_per_current"), dtype=np.float64
        )
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        raise RuntimeError("existing response artifact is not valid replay input") from error
    expected_ids = expected_document["endpoint_state_ids"]
    previous_ids = existing.get("endpoint_state_ids")
    first_match = first.shape == derivative_h.shape and np.array_equal(
        first, derivative_h
    )
    second_match = second.shape == derivative_h2.shape and np.array_equal(
        second, derivative_h2
    )
    identity_match = (
        existing.get("domain_certificate_id")
        == expected_document["domain_certificate_id"]
        and existing.get("exact_anchor_id") == expected_document["exact_anchor_id"]
        and existing.get("group_ids") == expected_document["group_ids"]
        and previous_ids == expected_ids
    )
    validation = {
        "source_path": str(source_path),
        "source_sha256": hashlib.sha256(existing_bytes).hexdigest(),
        "source_git_commit": existing.get("git_commit"),
        "endpoint_states_recomputed": True,
        "endpoint_state_ids_match": previous_ids == expected_ids,
        "identity_match": identity_match,
        "derivative_h_exact_match": first_match,
        "derivative_h2_exact_match": second_match,
        "success": bool(identity_match and first_match and second_match),
    }
    if not validation["success"]:
        raise RuntimeError("full replay disagrees with existing response artifact")
    return validation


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
    verify_existing_path: Path | None = None,
) -> dict:
    existing_bytes = (
        verify_existing_path.read_bytes() if verify_existing_path is not None else None
    )
    started = time.perf_counter()
    engine = _engine(case_path, domain_path)
    table = engine.centered_response(groups, normalized_radius_h=radius)
    if not table.success:
        return {
            "format_version": table.format_version,
            "milestone": "M7",
            "model": table.model,
            "qualification_status": table.qualification_status,
            "git_commit": _git_commit(),
            "domain_certificate_id": table.domain_certificate_id,
            "exact_anchor_id": table.exact_anchor_id,
            "group_ids": list(table.group_ids),
            "elapsed_time_s": time.perf_counter() - started,
            "success": False,
            "status": table.status,
            "warnings": list(table.warnings),
            "errors": list(table.errors),
        }

    preview_anchor = exact_preview_anchor(engine.solver, engine.anchor, domain_path)
    preview_engine = FrozenSourcePreviewEngine(preview_anchor)
    endpoint_comparisons: dict[str, dict[str, dict]] = {}
    labels = (
        ("plus_h", radius, 1.0),
        ("minus_h", radius, -1.0),
        ("plus_h2", 0.5 * radius, 1.0),
        ("minus_h2", 0.5 * radius, -1.0),
    )
    replay_derivative_h = np.empty_like(table.derivative_h_hat_per_current)
    replay_derivative_h2 = np.empty_like(table.derivative_h2_hat_per_current)
    all_model_form_differences: list[float] = []
    for column, group in enumerate(groups):
        group_index = engine.group_ids.index(group)
        records: dict[str, dict] = {}
        for label, endpoint_radius, sign in labels:
            delta = np.zeros(len(engine.group_ids), dtype=np.float64)
            delta[group_index] = (
                sign
                * endpoint_radius
                * engine.domain.per_group_scale_hat[group_index]
            )
            exact = engine.solve(delta)
            preview = preview_engine.evaluate(delta)
            comparison = compare_exact_and_preview(exact, preview)
            all_model_form_differences.extend(
                abs(value) for value in comparison.model_form_difference.values()
            )
            records[label] = {
                "normalized_radius": endpoint_radius,
                "direction": int(sign),
                "delta_currents_hat": comparison.delta_currents_hat.tolist(),
                "currents_hat": comparison.currents_hat.tolist(),
                "exact_state_id": comparison.exact_state_id,
                "exact_observables": dict(comparison.exact_observables),
                "preview_observables": dict(comparison.preview_observables),
                "model_form_difference": dict(comparison.model_form_difference),
                "comparison_kind": comparison.comparison_kind,
                "comparison_status": comparison.status,
                "preview_truth": {
                    "model": comparison.preview_model,
                    "is_equilibrium": comparison.preview_is_equilibrium,
                    "geqdsk_export_allowed": comparison.preview_geqdsk_export_allowed,
                },
            }
        endpoint_comparisons[group] = records
        names = table.observable_names
        plus_h = np.asarray(
            [records["plus_h"]["exact_observables"][name] for name in names]
        )
        minus_h = np.asarray(
            [records["minus_h"]["exact_observables"][name] for name in names]
        )
        plus_h2 = np.asarray(
            [records["plus_h2"]["exact_observables"][name] for name in names]
        )
        minus_h2 = np.asarray(
            [records["minus_h2"]["exact_observables"][name] for name in names]
        )
        step_h = radius * engine.domain.per_group_scale_hat[group_index]
        replay_derivative_h[:, column] = (plus_h - minus_h) / (2.0 * step_h)
        replay_derivative_h2[:, column] = (plus_h2 - minus_h2) / step_h
    if not np.array_equal(replay_derivative_h, table.derivative_h_hat_per_current):
        raise RuntimeError("endpoint replay does not reproduce h derivative")
    if not np.array_equal(replay_derivative_h2, table.derivative_h2_hat_per_current):
        raise RuntimeError("endpoint replay does not reproduce h/2 derivative")

    document = {
        "format_version": table.format_version,
        "milestone": "M7",
        "model": table.model,
        "qualification_status": table.qualification_status,
        "git_commit": _git_commit(),
        "domain_certificate_id": table.domain_certificate_id,
        "exact_anchor_id": table.exact_anchor_id,
        "exact_preview_anchor_id": preview_anchor.anchor_id,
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
        "endpoint_comparisons": endpoint_comparisons,
        "maximum_absolute_model_form_difference": float(
            max(all_model_form_differences, default=0.0)
        ),
        "endpoint_replay": {
            "endpoint_states_recomputed": True,
            "derivative_h_reconstructed_from_endpoint_observables": True,
            "derivative_h2_reconstructed_from_endpoint_observables": True,
            "preview_and_exact_used_identical_currents": True,
        },
        "elapsed_time_s": time.perf_counter() - started,
        "success": table.success,
        "status": table.status,
        "warnings": list(table.warnings),
        "errors": list(table.errors),
    }
    if existing_bytes is not None and verify_existing_path is not None:
        document["replay_validation"] = validate_existing_replay(
            existing_bytes=existing_bytes,
            source_path=verify_existing_path,
            expected_document=document,
            derivative_h=replay_derivative_h,
            derivative_h2=replay_derivative_h2,
        )
    return document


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
    parser.add_argument(
        "--verify-existing",
        type=Path,
        help="fully recompute endpoints and require exact agreement with this prior artifact",
    )
    args = parser.parse_args()
    if not args.groups:
        parser.error("--groups is required")
    document = run(
        case_path=args.case,
        domain_path=args.domain,
        groups=tuple(args.groups),
        radius=args.radius,
        verify_existing_path=args.verify_existing,
    )
    _write(args.output, document)
    print(
        json.dumps(
            {
                "success": document["success"],
                "status": document["status"],
                "groups": document["group_ids"],
                "elapsed_time_s": document["elapsed_time_s"],
                "maximum_h_h2_scaled_difference": document.get(
                    "maximum_h_h2_scaled_difference"
                ),
            },
            indent=2,
        )
    )
    return 0 if document["success"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
