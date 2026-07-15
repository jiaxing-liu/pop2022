#!/usr/bin/env python3
"""Execute and freeze the predeclared M5 exact-anchor/path qualification matrix."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.nonlinear import FreeBoundarySolver, compare_anchor_bridge
from solver.free_boundary.output import _git_commit, _solver_version
from solver.reference.contour_geometry import compare_curves
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case
from solver.response.anchor import anchor_from_forward
from solver.response.preview import FrozenSourcePreviewEngine

DEFAULT_OUTPUT = ROOT / "reference/expected_outputs/free_boundary_m5_qualification.json"
PERTURBATION_FRACTION = 0.02
REFINED_PATH_STEP = 0.0625
COMPARISON_THRESHOLDS = {
    "field_over_anchor_span": 5.0e-5,
    "axis_displacement_hat": 5.0e-5,
    "limiting_x_displacement_hat": 5.0e-5,
    "lcfs_bidirectional_distance_hat": 1.0e-4,
    "a_relative_difference": 1.0e-4,
    "b_relative_difference": 1.0e-4,
}


def _relative(first: float, second: float) -> float:
    return abs(first - second) / max(abs(first), abs(second), 1.0e-14)


def _compare(first, second, anchor_span: float) -> dict:
    first_total = first.psi_total_hat - first.topology.axis.psi_hat
    second_total = second.psi_total_hat - second.topology.axis.psi_hat
    axis = float(
        np.hypot(
            first.topology.axis.R_hat - second.topology.axis.R_hat,
            first.topology.axis.Z_hat - second.topology.axis.Z_hat,
        )
    )
    first_x = first.topology.x_points[first.topology.limiting_x_point_index]
    second_x = second.topology.x_points[second.topology.limiting_x_point_index]
    x_distance = float(
        np.hypot(first_x.R_hat - second_x.R_hat, first_x.Z_hat - second_x.Z_hat)
    )
    curves = compare_curves(
        first.topology.boundary.curve,
        second.topology.boundary.curve,
        sample_count=720,
    )
    values = {
        "field_over_anchor_span": float(
            np.max(np.abs(first_total - second_total)) / anchor_span
        ),
        "axis_displacement_hat": axis,
        "limiting_x_displacement_hat": x_distance,
        "lcfs_bidirectional_distance_hat": curves.maximum_bidirectional_distance_hat,
        "a_relative_difference": _relative(first.a_hat, second.a_hat),
        "b_relative_difference": _relative(first.b_hat, second.b_hat),
    }
    failures = [
        name
        for name, value in values.items()
        if value > COMPARISON_THRESHOLDS[name]
    ]
    return values | {"success": not failures, "failures": failures}


def _path_summary(result) -> dict:
    document = {
        "success": result.success,
        "status": result.status,
        "completed_progress": result.completed_progress,
        "accepted_attempts": sum(row.accepted for row in result.attempts),
        "rejected_attempts": sum(not row.accepted for row in result.attempts),
        "attempts": [
            {
                "target_progress": row.target_progress,
                "step_size": row.step_size,
                "accepted": row.accepted,
                "status": row.status,
                "nonlinear_iterations": row.nonlinear_iterations,
                "state_id": row.state_id,
                "errors": list(row.errors),
            }
            for row in result.attempts
        ],
        "errors": list(result.errors),
    }
    if result.final_state is not None:
        state = result.final_state
        document["final_state"] = {
            "state_id": state.state_id,
            "exact_anchor_id": state.exact_anchor_id,
            "parent_state_id": state.parent_state_id,
            "currents_hat": state.currents_hat.tolist(),
            "axis_hat": [state.topology.axis.R_hat, state.topology.axis.Z_hat],
            "limiting_x_hat": [
                state.topology.x_points[
                    state.topology.limiting_x_point_index
                ].R_hat,
                state.topology.x_points[
                    state.topology.limiting_x_point_index
                ].Z_hat,
            ],
            "a_hat": state.a_hat,
            "b_hat": state.b_hat,
            "nonlinear_relative_update": state.diagnostics.nonlinear_relative_update,
            "pde_relative_residual": state.diagnostics.pde_relative_residual,
            "green_boundary_relative_residual": state.diagnostics.green_boundary_relative_residual,
            "qualification_status": state.qualification_status,
            "exact_geqdsk_qualified": state.exact_geqdsk_qualified,
            "geqdsk_export_allowed": state.geqdsk_export_allowed,
        }
    return document


def run() -> dict:
    started = time.perf_counter()
    forward = solve_forward_equilibrium(
        load_case(ROOT / "reference/inputs/symmetric_baseline.json")
    )
    invariant = compute_anchor_current(forward)
    solver = FreeBoundarySolver(
        forward,
        invariant,
        axis_pressure_target_hat=0.00012338151786210893,
        boundary_pressure_hat=0.0,
        boundary_f_hat=1.0,
    )
    anchor = solver.solve_anchor()
    if not anchor.success:
        raise RuntimeError("exact anchor failed: " + ";".join(anchor.errors))
    bridge = compare_anchor_bridge(solver, anchor)
    if not bridge.success:
        raise RuntimeError("anchor bridge failed: " + ";".join(bridge.errors))
    preview = FrozenSourcePreviewEngine(anchor_from_forward(forward))
    radii = preview.per_group_trust_radii_hat
    base = np.array(anchor.currents_hat, copy=True)
    positive_currents = base.copy()
    positive_currents[0] += PERTURBATION_FRACTION * radii[0]
    negative_currents = base.copy()
    negative_currents[0] -= PERTURBATION_FRACTION * radii[0]
    signs = np.where(np.arange(len(base)) % 2 == 0, 1.0, -1.0)
    combined_currents = base + (
        PERTURBATION_FRACTION / np.sqrt(len(base)) * signs * radii
    )
    positive = continue_currents(solver, anchor, positive_currents)
    negative = continue_currents(solver, anchor, negative_currents)
    combined = continue_currents(solver, anchor, combined_currents)
    refined = continue_currents(
        solver,
        anchor,
        combined_currents,
        initial_path_step=REFINED_PATH_STEP,
        maximum_path_step=REFINED_PATH_STEP,
    )
    if not all(item.success for item in (positive, negative, combined, refined)):
        raise RuntimeError("one or more qualification paths failed")
    recovered = continue_currents(
        solver,
        anchor,
        anchor.currents_hat,
        starting_state=positive.final_state,
        initial_path_step=REFINED_PATH_STEP,
        maximum_path_step=REFINED_PATH_STEP,
    )
    if not recovered.success:
        raise RuntimeError("up/down recovery path failed")
    refinement_comparison = _compare(
        combined.final_state,
        refined.final_state,
        anchor.topology.boundary.flux_span_hat,
    )
    recovery_comparison = _compare(
        anchor,
        recovered.final_state,
        anchor.topology.boundary.flux_span_hat,
    )
    success = refinement_comparison["success"] and recovery_comparison["success"]
    return {
        "format_version": "1.0.0",
        "solver_version": _solver_version(),
        "git_commit": _git_commit(),
        "model": "solovev_free_boundary_fixed_ip_paxis",
        "milestone": "M5",
        "qualification_status": "experimental_unqualified",
        "exact_geqdsk_qualified": False,
        "geqdsk_export_allowed": False,
        "perturbation_fraction_of_m4_per_group_radius": PERTURBATION_FRACTION,
        "per_group_m4_preview_radii_hat": radii.tolist(),
        "comparison_thresholds": COMPARISON_THRESHOLDS,
        "path_step_caps": {
            "coarse": solver.settings.maximum_path_step,
            "refined": REFINED_PATH_STEP,
        },
        "anchor": {
            "state_id": anchor.state_id,
            "exact_anchor_id": anchor.exact_anchor_id,
            "forward_anchor_id": anchor.forward_anchor_id,
            "currents_hat": anchor.currents_hat.tolist(),
            "invariant_hat": invariant.resolved_value_hat,
            "bridge_success": bridge.success,
        },
        "paths": {
            "positive": _path_summary(positive),
            "negative": _path_summary(negative),
            "combined": _path_summary(combined),
            "combined_refined": _path_summary(refined),
            "positive_then_return_to_anchor": _path_summary(recovered),
        },
        "combined_path_refinement": refinement_comparison,
        "up_down_recovery": recovery_comparison,
        "elapsed_time_s": time.perf_counter() - started,
        "success": success,
        "status": "success" if success else "failed_validation",
        "errors": [] if success else ["predeclared path comparison threshold failed"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()
    report = run()
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report["success"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
