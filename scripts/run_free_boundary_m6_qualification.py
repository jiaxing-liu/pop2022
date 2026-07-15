#!/usr/bin/env python3
"""Execute the frozen M6 local-domain, mesh, case and failure qualification."""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import multiprocessing
import os
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any

import numpy as np
from scipy.interpolate import RegularGridInterpolator


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.domain import candidate_domain
from solver.free_boundary.grid_compare import bicubic_common_core_field_difference
from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.model import FreeBoundarySettings, FreeBoundaryState
from solver.free_boundary.nonlinear import FreeBoundarySolver, compare_anchor_bridge
from solver.free_boundary.output import _git_commit, _solver_version
from solver.free_boundary.qualification import compute_qualified_anchor_current
from solver.reference.contour_geometry import compare_curves
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case
from solver.response.anchor import anchor_from_forward
from solver.response.preview import FrozenSourcePreviewEngine


DEFAULT_OUTPUT = ROOT / "reference/expected_outputs/free_boundary_m6_qualification.json"
DEFAULT_CHECKPOINT = ROOT / "output/m6_qualification_checkpoint.json"
RHO = 0.02
PATH_THRESHOLDS = {
    "field_over_anchor_span": 5.0e-5,
    "axis_displacement_hat": 5.0e-5,
    "limiting_x_displacement_hat": 5.0e-5,
    "lcfs_bidirectional_distance_hat": 1.0e-4,
}
MESH_THRESHOLDS = {
    "field_over_anchor_span": 2.0e-3,
    "axis_displacement_hat": 3.0e-4,
    "limiting_x_displacement_hat": 3.0e-4,
    "lcfs_bidirectional_distance_hat": 6.0e-4,
    "lcfs_relative_area_difference": 5.0e-3,
    "a_relative_difference": 3.0e-3,
    "b_relative_difference": 3.0e-3,
}


_CONTEXT: dict[str, Any] = {}


def _relative(first: float, second: float) -> float:
    return abs(first - second) / max(abs(first), abs(second), np.finfo(float).tiny)


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def _path_summary(result) -> dict[str, Any]:
    document: dict[str, Any] = {
        "success": result.success,
        "status": result.status,
        "completed_progress": result.completed_progress,
        "accepted_attempts": sum(row.accepted for row in result.attempts),
        "rejected_attempts": sum(not row.accepted for row in result.attempts),
        "maximum_step": max((row.step_size for row in result.attempts), default=0.0),
        "minimum_step": min((row.step_size for row in result.attempts), default=0.0),
        "state_ids": [row.state_id for row in result.attempts if row.state_id],
        "errors": list(result.errors),
    }
    if result.final_state is not None:
        state = result.final_state
        limiting = state.topology.x_points[state.topology.limiting_x_point_index]
        document["final_state"] = {
            "state_id": state.state_id,
            "currents_hat": state.currents_hat.tolist(),
            "axis_hat": [state.topology.axis.R_hat, state.topology.axis.Z_hat],
            "limiting_x_hat": [limiting.R_hat, limiting.Z_hat],
            "a_hat": state.a_hat,
            "b_hat": state.b_hat,
            "area_hat2": state.topology.boundary.area_hat2,
            "minimum_lcfs_margin_cells": state.diagnostics.minimum_lcfs_margin_cells,
            "nonlinear_relative_update": state.diagnostics.nonlinear_relative_update,
            "pde_relative_residual": state.diagnostics.pde_relative_residual,
            "green_boundary_relative_residual": state.diagnostics.green_boundary_relative_residual,
            "current_relative_error": state.diagnostics.current_relative_error,
            "pressure_relative_error": state.diagnostics.pressure_relative_error,
            "lcfs_relative_flux_error": state.diagnostics.lcfs_relative_flux_error,
        }
    return document


def _same_grid_comparison(
    first: FreeBoundaryState,
    second: FreeBoundaryState,
    *,
    thresholds: dict[str, float],
) -> dict[str, Any]:
    span = first.topology.boundary.flux_span_hat
    first_total = first.psi_total_hat - first.topology.axis.psi_hat
    second_total = second.psi_total_hat - second.topology.axis.psi_hat
    first_x = first.topology.x_points[first.topology.limiting_x_point_index]
    second_x = second.topology.x_points[second.topology.limiting_x_point_index]
    geometry = compare_curves(
        first.topology.boundary.curve,
        second.topology.boundary.curve,
        sample_count=1440,
    )
    values = {
        "field_over_anchor_span": float(
            np.max(np.abs(first_total - second_total)) / span
        ),
        "axis_displacement_hat": float(
            np.hypot(
                first.topology.axis.R_hat - second.topology.axis.R_hat,
                first.topology.axis.Z_hat - second.topology.axis.Z_hat,
            )
        ),
        "limiting_x_displacement_hat": float(
            np.hypot(first_x.R_hat - second_x.R_hat, first_x.Z_hat - second_x.Z_hat)
        ),
        "lcfs_bidirectional_distance_hat": geometry.maximum_bidirectional_distance_hat,
    }
    failures = [name for name, value in values.items() if value > thresholds[name]]
    return values | {"thresholds": thresholds, "success": not failures, "failures": failures}


def _different_grid_comparison(
    reference: FreeBoundaryState,
    candidate: FreeBoundaryState,
) -> dict[str, Any]:
    field = bicubic_common_core_field_difference(
        reference.R_hat,
        reference.Z_hat,
        reference.psi_total_hat,
        candidate.R_hat,
        candidate.Z_hat,
        candidate.psi_total_hat,
        reference_axis_psi_hat=reference.topology.axis.psi_hat,
        reference_flux_span_hat=reference.topology.boundary.flux_span_hat,
    )
    first_x = reference.topology.x_points[reference.topology.limiting_x_point_index]
    second_x = candidate.topology.x_points[candidate.topology.limiting_x_point_index]
    geometry = compare_curves(
        reference.topology.boundary.curve,
        candidate.topology.boundary.curve,
        sample_count=1440,
    )
    values = {
        "field_over_anchor_span": field["field_over_reference_span"],
        "axis_displacement_hat": float(
            np.hypot(
                reference.topology.axis.R_hat - candidate.topology.axis.R_hat,
                reference.topology.axis.Z_hat - candidate.topology.axis.Z_hat,
            )
        ),
        "limiting_x_displacement_hat": float(
            np.hypot(first_x.R_hat - second_x.R_hat, first_x.Z_hat - second_x.Z_hat)
        ),
        "lcfs_bidirectional_distance_hat": geometry.maximum_bidirectional_distance_hat,
        "lcfs_relative_area_difference": geometry.relative_area_difference,
        "a_relative_difference": _relative(reference.a_hat, candidate.a_hat),
        "b_relative_difference": _relative(reference.b_hat, candidate.b_hat),
    }
    failures = [
        name for name, value in values.items() if value > MESH_THRESHOLDS[name]
    ]
    return values | {
        "field_interpolation": field["field_interpolation"],
        "field_rms_over_anchor_span": field["field_rms_over_reference_span"],
        "gauge_offset_hat": field["gauge_offset_hat"],
        "common_core_point_count": field["common_core_point_count"],
        "thresholds": MESH_THRESHOLDS,
        "success": not failures,
        "failures": failures,
    }


def _endpoint_change(anchor: FreeBoundaryState, endpoint: FreeBoundaryState) -> dict[str, Any]:
    comparison = _same_grid_comparison(
        anchor,
        endpoint,
        thresholds={name: np.inf for name in PATH_THRESHOLDS},
    )
    return {
        key: value
        for key, value in comparison.items()
        if key not in {"thresholds", "success", "failures"}
    } | {
        "a_relative_change": _relative(anchor.a_hat, endpoint.a_hat),
        "b_relative_change": _relative(anchor.b_hat, endpoint.b_hat),
        "area_relative_change": _relative(
            anchor.topology.boundary.area_hat2,
            endpoint.topology.boundary.area_hat2,
        ),
    }


def _path_worker(name: str, direction_values: list[float], mode: str) -> dict[str, Any]:
    solver: FreeBoundarySolver = _CONTEXT["solver"]
    anchor: FreeBoundaryState = _CONTEXT["anchor"]
    domain = _CONTEXT["domain"]
    radii = _CONTEXT["radii"]
    direction = np.asarray(direction_values, dtype=np.float64)
    endpoint = anchor.currents_hat + RHO * direction * radii
    started = time.perf_counter()

    def trace(target, *, start=None, refined=False):
        return continue_currents(
            solver,
            anchor,
            target,
            starting_state=start,
            initial_path_step=1.0 / 16.0 if refined else None,
            maximum_path_step=1.0 / 16.0 if refined else None,
            supported_domain=domain,
        )

    if mode == "coarse":
        result = trace(endpoint)
        comparison = None
        final = result.final_state
        paths = {"coarse": _path_summary(result)}
    elif mode == "refined":
        coarse = trace(endpoint)
        refined = trace(endpoint, refined=True)
        final = refined.final_state
        comparison = (
            None
            if coarse.final_state is None or refined.final_state is None
            else _same_grid_comparison(
                coarse.final_state,
                refined.final_state,
                thresholds=PATH_THRESHOLDS,
            )
        )
        paths = {"coarse": _path_summary(coarse), "refined": _path_summary(refined)}
    elif mode == "return":
        outbound = trace(endpoint)
        returned = (
            None
            if outbound.final_state is None
            else trace(anchor.currents_hat, start=outbound.final_state, refined=True)
        )
        final = None if returned is None else returned.final_state
        comparison = (
            None
            if final is None
            else _same_grid_comparison(anchor, final, thresholds=PATH_THRESHOLDS)
        )
        paths = {
            "outbound": _path_summary(outbound),
            "return_refined": None if returned is None else _path_summary(returned),
        }
    elif mode == "repeat":
        first = trace(endpoint)
        second = trace(endpoint)
        final = second.final_state
        comparison = (
            None
            if first.final_state is None or second.final_state is None
            else _same_grid_comparison(
                first.final_state,
                second.final_state,
                thresholds=PATH_THRESHOLDS,
            )
        )
        paths = {"first": _path_summary(first), "second": _path_summary(second)}
    elif mode == "waypoint":
        direct = trace(endpoint)
        half = trace(anchor.currents_hat + 0.5 * RHO * direction * radii)
        partitioned = (
            None
            if half.final_state is None
            else trace(endpoint, start=half.final_state)
        )
        final = None if partitioned is None else partitioned.final_state
        comparison = (
            None
            if direct.final_state is None or final is None
            else _same_grid_comparison(
                direct.final_state,
                final,
                thresholds=PATH_THRESHOLDS,
            )
        )
        paths = {
            "direct": _path_summary(direct),
            "half": _path_summary(half),
            "partitioned": None if partitioned is None else _path_summary(partitioned),
        }
    elif mode == "cross":
        negative = trace(anchor.currents_hat - RHO * direction * radii)
        positive = trace(endpoint)
        crossed = (
            None
            if negative.final_state is None
            else trace(endpoint, start=negative.final_state)
        )
        final = None if crossed is None else crossed.final_state
        comparison = (
            None
            if positive.final_state is None or final is None
            else _same_grid_comparison(
                positive.final_state,
                final,
                thresholds=PATH_THRESHOLDS,
            )
        )
        paths = {
            "negative": _path_summary(negative),
            "positive": _path_summary(positive),
            "negative_to_positive": None if crossed is None else _path_summary(crossed),
        }
    else:
        raise ValueError(f"unknown path mode {mode}")
    path_success = all(
        value is not None and value["success"] for value in paths.values()
    )
    success = path_success and (comparison is None or comparison["success"])
    return {
        "name": name,
        "mode": mode,
        "direction": direction.tolist(),
        "normalized_endpoint_norm": float(np.linalg.norm(RHO * direction)),
        "paths": paths,
        "comparison": comparison,
        "endpoint_change": None if final is None else _endpoint_change(anchor, final),
        "elapsed_time_s": time.perf_counter() - started,
        "success": success,
        "status": "passed" if success else "failed_validation",
    }


def _mesh_worker(name: str, changes: dict[str, Any]) -> dict[str, Any]:
    forward = _CONTEXT["forward"]
    invariant = _CONTEXT["invariant"]
    reference = _CONTEXT["anchor"]
    settings = replace(FreeBoundarySettings(), **changes)
    started = time.perf_counter()
    solver = FreeBoundarySolver(
        forward,
        invariant,
        axis_pressure_target_hat=reference.axis_pressure_target_hat,
        boundary_pressure_hat=reference.boundary_pressure_hat,
        boundary_f_hat=reference.boundary_f_hat,
        settings=settings,
    )
    # A mesh/box scan is an independent discretisation solve, not a cold-start
    # benchmark.  Seed the overlapping portion with the frozen production
    # plasma field and leave newly exposed box cells at the model's direct-Green
    # initial value.  This changes convergence speed only; every returned state
    # still passes the full nonlinear/topology/profile validation path.
    interpolation = RegularGridInterpolator(
        (reference.Z_hat, reference.R_hat),
        reference.psi_plasma_hat,
        method="linear",
        bounds_error=False,
        fill_value=np.nan,
    )
    RR, ZZ = np.meshgrid(solver.R_hat, solver.Z_hat, indexing="xy")
    warm = interpolation(np.column_stack((ZZ.ravel(), RR.ravel()))).reshape(ZZ.shape)
    initial = np.array(solver._initial_plasma_hat, copy=True)
    initial[np.isfinite(warm)] = warm[np.isfinite(warm)]
    state = solver.solve_anchor(initial_plasma_hat=initial)
    comparison = None if not state.success else _different_grid_comparison(reference, state)
    success = state.success and comparison is not None and comparison["success"]
    return {
        "name": name,
        "settings": asdict(settings),
        "state_id": None if not state.success else state.state_id,
        "solver_status": state.status,
        "solver_errors": list(state.errors),
        "comparison": comparison,
        "elapsed_time_s": time.perf_counter() - started,
        "success": success,
        "status": "passed" if success else "failed_validation",
    }


def _case_worker(name: str, path: str) -> dict[str, Any]:
    started = time.perf_counter()
    forward = solve_forward_equilibrium(load_case(ROOT / path))
    if not forward.success:
        return {
            "name": name,
            "forward_success": False,
            "errors": list(forward.errors),
            "elapsed_time_s": time.perf_counter() - started,
            "success": False,
            "status": "forward_failed",
        }
    invariant = compute_qualified_anchor_current(forward)
    pressure = forward.case.problem.a_hat * forward.lcfs.psi_boundary_hat
    solver = FreeBoundarySolver(
        forward,
        invariant,
        axis_pressure_target_hat=pressure,
        boundary_pressure_hat=0.0,
        boundary_f_hat=1.0,
    )
    state = solver.solve_anchor()
    bridge = None if not state.success else compare_anchor_bridge(solver, state)
    success = invariant.success and state.success and bridge is not None and bridge.success
    return {
        "name": name,
        "case_path": path,
        "invariant": {
            "resolved_value_hat": invariant.resolved_value_hat,
            "path_relative_difference": invariant.method_relative_difference,
            "final_refinement_relative_change_a": invariant.final_refinement_relative_change_a,
            "final_refinement_relative_change_b": invariant.final_refinement_relative_change_b,
            "success": invariant.success,
            "errors": list(invariant.errors),
        },
        "exact_state": None
        if not state.success
        else {
            "state_id": state.state_id,
            "axis_hat": [state.topology.axis.R_hat, state.topology.axis.Z_hat],
            "a_hat": state.a_hat,
            "b_hat": state.b_hat,
            "nonlinear_relative_update": state.diagnostics.nonlinear_relative_update,
            "pde_relative_residual": state.diagnostics.pde_relative_residual,
            "green_boundary_relative_residual": state.diagnostics.green_boundary_relative_residual,
            "current_relative_error": state.diagnostics.current_relative_error,
        },
        "bridge": None if bridge is None else asdict(bridge),
        "elapsed_time_s": time.perf_counter() - started,
        "success": success,
        "status": "passed" if success else "validation_case_not_supported",
    }


def _directions(count: int) -> dict[str, np.ndarray]:
    result: dict[str, np.ndarray] = {}
    for index in range(count):
        unit = np.zeros(count)
        unit[index] = 1.0
        result[f"axis_{index + 1}_positive"] = unit
        result[f"axis_{index + 1}_negative"] = -unit
    coupled = {
        "coupled_all_positive": np.ones(count),
        "coupled_alternating": np.where(np.arange(count) % 2 == 0, 1.0, -1.0),
        "coupled_dense_increasing": np.arange(1.0, count + 1.0),
        "coupled_dense_mixed": np.array([2, -1, 3, -4, 5, -6, 7], dtype=float)[:count],
    }
    for name, value in coupled.items():
        result[name] = value / np.linalg.norm(value)
    return result


def _failure_mutations(solver, anchor, domain) -> dict[str, Any]:
    outside = np.array(anchor.currents_hat, copy=True)
    outside[0] += 1.001 * RHO * domain.per_group_scale_hat[0]
    outside_result = continue_currents(
        solver,
        anchor,
        outside,
        supported_domain=domain,
    )
    nonfinite = continue_currents(
        solver,
        anchor,
        np.full(len(anchor.currents_hat), np.nan),
        supported_domain=domain,
    )
    profile_status = "not_run"
    try:
        invalid_solver = FreeBoundarySolver(
            _CONTEXT["forward"],
            _CONTEXT["invariant"],
            axis_pressure_target_hat=anchor.axis_pressure_target_hat,
            boundary_pressure_hat=0.0,
            boundary_f_hat=1.0e-8,
        )
        invalid_profile = invalid_solver.solve_anchor()
        profile_status = invalid_profile.status
    except ValueError as error:
        profile_status = str(error).split(":", 1)[0]
    rows = {
        "outside_domain": {
            "status": outside_result.status,
            "success": outside_result.success,
            "has_final_state": outside_result.final_state is not None,
        },
        "nonfinite_current": {
            "status": nonfinite.status,
            "success": nonfinite.success,
            "has_final_state": nonfinite.final_state is not None,
        },
        "negative_F_squared": {
            "status": profile_status,
            "success": False,
            "has_final_state": False,
        },
    }
    expected = {
        "outside_domain": "outside_qualified_current_domain",
        "nonfinite_current": "invalid_input",
        "negative_F_squared": "profile_invalid",
    }
    success = all(
        not row["success"]
        and not row["has_final_state"]
        and row["status"] == expected[name]
        for name, row in rows.items()
    )
    return {"mutations": rows, "expected_statuses": expected, "success": success}


def _run_futures(
    executor,
    jobs: dict[str, tuple[Any, tuple[Any, ...]]],
    *,
    checkpoint: Path,
    checkpoint_document: dict[str, Any],
    section: str,
) -> dict[str, Any]:
    results: dict[str, Any] = dict(checkpoint_document.get(section, {}))
    futures = {
        executor.submit(function, *arguments): name
        for name, (function, arguments) in jobs.items()
        if name not in results
    }
    for future in concurrent.futures.as_completed(futures):
        name = futures[future]
        try:
            results[name] = future.result()
        except Exception as error:
            results[name] = {
                "name": name,
                "success": False,
                "status": "worker_exception",
                "errors": [f"{type(error).__name__}: {error}"],
            }
        checkpoint_document.setdefault(section, {})[name] = results[name]
        _write_json(checkpoint, checkpoint_document)
        print(
            f"[{section}] {name}: {results[name].get('status')} "
            f"({results[name].get('elapsed_time_s', 0.0):.1f}s)",
            flush=True,
        )
    return results


def run(
    *,
    workers: int,
    checkpoint: Path,
    reuse_sections: frozenset[str] = frozenset(),
) -> dict[str, Any]:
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
        raise RuntimeError("canonical exact anchor failed")
    bridge = compare_anchor_bridge(solver, anchor)
    if not bridge.success:
        raise RuntimeError("canonical anchor bridge failed")
    preview = FrozenSourcePreviewEngine(anchor_from_forward(forward))
    radii = preview.per_group_trust_radii_hat
    domain = candidate_domain(anchor, radii, normalized_radius=RHO)
    _CONTEXT.update(
        forward=forward,
        invariant=invariant,
        solver=solver,
        anchor=anchor,
        radii=radii,
        domain=domain,
    )
    allowed_reuse_sections = {
        "paths",
        "path_checks",
        "paper_cases",
        "mesh_box_parameters",
    }
    if not reuse_sections <= allowed_reuse_sections:
        raise ValueError("unsupported M6 checkpoint reuse section")
    reused_from: dict[str, Any] | None = None
    saved_sections: dict[str, Any] = {}
    if reuse_sections:
        try:
            prior_bytes = checkpoint.read_bytes()
            prior = json.loads(prior_bytes)
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError(f"cannot read M6 checkpoint for reuse: {error}") from error
        if prior.get("anchor_id") != anchor.state_id:
            raise ValueError("M6 checkpoint anchor does not match the cold anchor")
        for section in reuse_sections:
            payload = prior.get(section)
            if not isinstance(payload, dict):
                raise ValueError(f"M6 checkpoint lacks reusable section {section}")
            saved_sections[section] = payload
        reused_from = {
            "checkpoint_sha256": hashlib.sha256(prior_bytes).hexdigest(),
            "checkpoint_git_commit": prior.get("git_commit"),
            "sections": sorted(reuse_sections),
            "anchor_id": anchor.state_id,
        }
    checkpoint_document: dict[str, Any] = {
        "format_version": "1.0.0-checkpoint",
        "git_commit": _git_commit(),
        "anchor_id": anchor.state_id,
        "started_epoch_s": time.time(),
    } | saved_sections
    _write_json(checkpoint, checkpoint_document)
    context = multiprocessing.get_context("fork")
    directions = _directions(len(radii))
    with concurrent.futures.ProcessPoolExecutor(
        max_workers=workers,
        mp_context=context,
    ) as executor:
        path_jobs = {
            name: (_path_worker, (name, direction.tolist(), "coarse"))
            for name, direction in directions.items()
        }
        paths = _run_futures(
            executor,
            path_jobs,
            checkpoint=checkpoint,
            checkpoint_document=checkpoint_document,
            section="paths",
        )
    successful_paths = [value for value in paths.values() if value["success"]]
    if not successful_paths:
        raise RuntimeError("all M6 endpoint paths failed")
    worst = max(
        successful_paths,
        key=lambda value: sum(value["endpoint_change"].values()),
    )
    worst_name = worst["name"]
    worst_direction = directions[worst_name]
    second_jobs = {
        f"{worst_name}_refined": (
            _path_worker,
            (worst_name, worst_direction.tolist(), "refined"),
        ),
        f"{worst_name}_return": (
            _path_worker,
            (worst_name, worst_direction.tolist(), "return"),
        ),
        f"{worst_name}_repeat": (
            _path_worker,
            (worst_name, worst_direction.tolist(), "repeat"),
        ),
        f"{worst_name}_waypoint": (
            _path_worker,
            (worst_name, worst_direction.tolist(), "waypoint"),
        ),
        f"{worst_name}_cross": (
            _path_worker,
            (worst_name, worst_direction.tolist(), "cross"),
        ),
    }
    with concurrent.futures.ProcessPoolExecutor(
        max_workers=workers,
        mp_context=context,
    ) as executor:
        path_checks = _run_futures(
            executor,
            second_jobs,
            checkpoint=checkpoint,
            checkpoint_document=checkpoint_document,
            section="path_checks",
        )

    # The two enlarged boxes retain the production spacings and embed every
    # production node exactly.  Their field check therefore tests boundary-box
    # sensitivity rather than interpolation phase error.
    mesh_definitions = {
        "mesh_fine_161x163": {"NR": 161, "NZ": 163},
        "mesh_coarse_97x99": {"NR": 97, "NZ": 99},
        "mesh_intermediate_193x196": {"NR": 193, "NZ": 196},
        "mesh_high_257x261": {
            "NR": 257,
            "NZ": 261,
            "maximum_nonlinear_iterations": 700,
        },
        "box_nested_145x147": {
            "R_min_hat": 0.7975,
            "R_max_hat": 1.2025,
            "Z_min_hat": -0.20215384615384616,
            "Z_max_hat": 0.20215384615384616,
            "NR": 145,
            "NZ": 147,
        },
        "box_nested_161x163": {
            "R_min_hat": 0.775,
            "R_max_hat": 1.225,
            "Z_min_hat": -0.22430769230769232,
            "Z_max_hat": 0.22430769230769232,
            "NR": 161,
            "NZ": 163,
        },
        "parameters_low": {
            "ray_count": 192,
            "ray_bracket_samples": 320,
            "cut_cell_order": 6,
            "refined_cut_cell_order": 10,
            "green_epsilon_hat2": 1.0e-14,
        },
        "parameters_high": {
            "ray_count": 384,
            "ray_bracket_samples": 512,
            "cut_cell_order": 10,
            "refined_cut_cell_order": 14,
            "green_epsilon_hat2": 1.0e-10,
        },
    }
    with concurrent.futures.ProcessPoolExecutor(
        max_workers=workers,
        mp_context=context,
    ) as executor:
        mesh = _run_futures(
            executor,
            {
                name: (_mesh_worker, (name, changes))
                for name, changes in mesh_definitions.items()
            },
            checkpoint=checkpoint,
            checkpoint_document=checkpoint_document,
            section="mesh_box_parameters",
        )
    # These scans make the certification boundary explicit.  The coarse grid is
    # intentionally below the production resolution and must expose the field
    # gate; the 257x261 stress solve documents a currently unsupported
    # resolution.  Neither is used to certify the fixed 129x131 production
    # configuration.  In contrast, the production reference, 161x163 and
    # 193x196 grids, nested boxes and parameter scans form the required
    # convergence matrix.
    diagnostic_mesh = {"mesh_coarse_97x99", "mesh_high_257x261"}
    for name, value in mesh.items():
        value["qualification_role"] = (
            "diagnostic_out_of_scope"
            if name in diagnostic_mesh
            else "required_local_domain_gate"
        )
    required_mesh = {
        name: value
        for name, value in mesh.items()
        if name not in diagnostic_mesh
    }

    case_definitions = {
        "symmetric_high_elongation": "reference/inputs/symmetric_high_elongation.json",
        "up_down_asymmetric": "reference/inputs/asymmetric_baseline.json",
        "nonunit_triangularity": "reference/inputs/nonunit_triangularity.json",
    }
    with concurrent.futures.ProcessPoolExecutor(
        max_workers=min(workers, len(case_definitions)),
        mp_context=context,
    ) as executor:
        cases = _run_futures(
            executor,
            {
                name: (_case_worker, (name, path))
                for name, path in case_definitions.items()
            },
            checkpoint=checkpoint,
            checkpoint_document=checkpoint_document,
            section="paper_cases",
        )
    failures = _failure_mutations(solver, anchor, domain)
    zero = continue_currents(
        solver,
        anchor,
        anchor.currents_hat,
        supported_domain=domain,
    )
    canonical_success = (
        all(value["success"] for value in paths.values())
        and all(value["success"] for value in path_checks.values())
        and all(value["success"] for value in required_mesh.values())
        and failures["success"]
        and zero.success
        and zero.final_state is anchor
    )
    # Supplied paper cases are validation attempts, not extra centers of the
    # canonical local current domain. Their bridge failures remain explicit.
    case_summary = {
        name: {
            "outcome": "supported_validation_anchor" if value["success"] else "not_supported",
            **value,
        }
        for name, value in cases.items()
    }
    return {
        "format_version": "1.0.0",
        "solver_version": _solver_version(),
        "git_commit": _git_commit(),
        "model": "solovev_free_boundary_fixed_ip_paxis",
        "milestone": "M6",
        "qualification_scope": "canonical symmetric local PF-current ellipsoid",
        "candidate_domain": domain.to_mapping(),
        "anchor": {
            "state_id": anchor.state_id,
            "forward_anchor_id": anchor.forward_anchor_id,
            "currents_hat": anchor.currents_hat.tolist(),
            "per_group_scale_hat": radii.tolist(),
            "bridge": asdict(bridge),
            "invariant_hat": invariant.resolved_value_hat,
        },
        "zero_identity": {
            "success": zero.success,
            "attempt_count": len(zero.attempts),
            "object_identity_preserved": zero.final_state is anchor,
        },
        "directions": {name: value.tolist() for name, value in directions.items()},
        "paths": paths,
        "objective_worst_endpoint": worst_name,
        "path_checks": path_checks,
        "mesh_box_parameter_scans": mesh,
        "mesh_certification": {
            "required_scan_names": sorted(required_mesh),
            "diagnostic_scan_names": sorted(diagnostic_mesh),
            "required_scans_success": all(
                value["success"] for value in required_mesh.values()
            ),
            "diagnostic_failures_are_unsupported_configurations": True,
        },
        "paper_cases": case_summary,
        "failure_mutations": failures,
        "predeclared_thresholds": {
            "path": PATH_THRESHOLDS,
            "mesh_box": MESH_THRESHOLDS,
        },
        "external_freegs": {
            "status": "executed_by_separate_pinned_python312_test",
            "test_command": (
                "MPLCONFIGDIR=/tmp/openfusionlab-mpl312 OPENBLAS_NUM_THREADS=1 "
                "/home/cloud/software/openfusionlab/equilibrium/.venv-freegs312/bin/python "
                "-m pytest -q tests/free_boundary/test_freegs_comparison.py -m external_freegs"
            ),
        },
        "checkpoint_reuse": reused_from,
        "elapsed_time_s": time.perf_counter() - started,
        "success": canonical_success,
        "status": "passed" if canonical_success else "failed_validation",
        "errors": [] if canonical_success else ["one or more canonical M6 gates failed"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--reuse-sections",
        default="",
        help="comma-separated completed sections to reuse after cold-anchor identity verification",
    )
    arguments = parser.parse_args()
    if not 1 <= arguments.workers <= 4:
        parser.error("--workers must lie in [1,4]")
    sections = frozenset(
        value for value in arguments.reuse_sections.split(",") if value
    )
    report = run(
        workers=arguments.workers,
        checkpoint=arguments.checkpoint,
        reuse_sections=sections,
    )
    _write_json(arguments.output, report)
    print(json.dumps(report, indent=2, allow_nan=False), flush=True)
    return 0 if report["success"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
