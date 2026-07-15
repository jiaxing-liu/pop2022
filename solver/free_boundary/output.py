"""Atomic M5 equilibrium/failure bundles with explicit experimental truth labels."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from solver.free_boundary.model import (
    AnchorCurrentInvariant,
    BridgeDiagnostics,
    ContinuationResult,
    FreeBoundaryFailure,
    FreeBoundaryState,
)
from solver.reference.contour_geometry import without_duplicate_endpoint


OUTPUT_MARKER = ".openfusionlab-free-boundary-output.json"


def _solver_version() -> str:
    try:
        return version("openfusionlab-equilibrium")
    except PackageNotFoundError:
        return "0.1.0+source"


def _git_commit() -> str:
    root = Path(__file__).resolve().parents[2]
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=root,
        text=True,
        capture_output=True,
        check=False,
    )
    return completed.stdout.strip() if completed.returncode == 0 else "unknown"


def _canonical_document_hash(value: Mapping[str, Any]) -> str:
    encoded = json.dumps(
        dict(value), sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _conventions() -> dict[str, Any]:
    return {
        "coordinate_system": "right-handed cylindrical (R,phi,Z)",
        "cocos": 3,
        "psi_definition": "psi=R*A_phi=Phi_p/(2*pi)",
        "B_R_relation": "B_R=-(1/R)*dpsi/dZ",
        "B_Z_relation": "B_Z=+(1/R)*dpsi/dR",
        "current_normalization": "I_hat=mu0*I/(B_ref*R_ref)",
        "length_normalization": "R_hat=R/R_ref; Z_hat=Z/R_ref",
        "flux_normalization": "psi_hat=psi/(R_ref^2*B_ref)",
        "extra_2pi_factor": False,
        "array_order": ["Z", "R"],
        "si_scale_present": False,
    }


def _finite(value: float) -> float | None:
    converted = float(value)
    return converted if np.isfinite(converted) else None


def _critical(point) -> dict[str, Any]:
    return {
        "id": point.id,
        "R_hat": point.R_hat,
        "Z_hat": point.Z_hat,
        "psi_hat": point.psi_hat,
        "gradient_hat": point.gradient_hat.tolist(),
        "gradient_norm": point.gradient_norm,
        "hessian_hat": point.hessian_hat.tolist(),
        "hessian_eigenvalues": point.hessian_eigenvalues.tolist(),
        "hessian_determinant": point.hessian_determinant,
        "hessian_condition_number": _finite(point.hessian_condition_number),
        "classification": point.classification,
        "seed_distance_hat": point.seed_distance_hat,
        "assignment_margin_ratio": _finite(point.assignment_margin_ratio),
    }


def _state_mapping(state: FreeBoundaryState) -> dict[str, Any]:
    topology = state.topology
    boundary = topology.boundary
    diagnostics = state.diagnostics
    return {
        "state_id": state.state_id,
        "anchor_kind": state.anchor_kind,
        "forward_anchor_id": state.forward_anchor_id,
        "exact_anchor_id": state.exact_anchor_id,
        "parent_state_id": state.parent_state_id,
        "case_id": state.case_id,
        "current_groups": [
            {"id": name, "current_hat": float(current)}
            for name, current in zip(state.group_ids, state.currents_hat, strict=True)
        ],
        "grid": {
            "shape": [len(state.Z_hat), len(state.R_hat)],
            "NR": len(state.R_hat),
            "NZ": len(state.Z_hat),
            "R_min_hat": float(state.R_hat[0]),
            "R_max_hat": float(state.R_hat[-1]),
            "Z_min_hat": float(state.Z_hat[0]),
            "Z_max_hat": float(state.Z_hat[-1]),
            "axis_order": ["Z", "R"],
        },
        "source": {
            "a_hat": state.a_hat,
            "b_hat": state.b_hat,
            "plasma_current_target_hat": state.plasma_current_target_hat,
            "plasma_current_hat": state.plasma_current_hat,
            "axis_pressure_target_hat": state.axis_pressure_target_hat,
            "boundary_pressure_hat": state.boundary_pressure_hat,
            "boundary_f_hat": state.boundary_f_hat,
        },
        "presentation_gauge": {
            "raw_axis_offset_hat": state.presentation_gauge_offset_hat,
            "presented_psi_axis_hat": 0.0,
            "raw_arrays_preserved": True,
        },
        "critical_points": {
            "magnetic_axis": _critical(topology.axis),
            "x_points": [
                _critical(point)
                | {"limiting": index == topology.limiting_x_point_index}
                for index, point in enumerate(topology.x_points)
            ],
            "candidate_count": len(topology.all_candidates),
        },
        "boundary": {
            "point_count": len(without_duplicate_endpoint(boundary.curve.points_hat)),
            "method": boundary.curve.method,
            "orientation": boundary.curve.orientation,
            "psi_axis_hat": boundary.psi_axis_hat,
            "psi_boundary_hat": boundary.psi_boundary_hat,
            "flux_span_hat": boundary.flux_span_hat,
            "inner_midplane_R_hat": boundary.inner_midplane_R_hat,
            "outer_midplane_R_hat": boundary.outer_midplane_R_hat,
            "top_point_hat": list(boundary.top_point_hat),
            "bottom_point_hat": list(boundary.bottom_point_hat),
            "major_radius_hat": boundary.major_radius_hat,
            "minor_radius_hat": boundary.minor_radius_hat,
            "elongation": boundary.elongation,
            "upper_triangularity": boundary.upper_triangularity,
            "lower_triangularity": boundary.lower_triangularity,
            "area_hat2": boundary.area_hat2,
            "perimeter_hat": boundary.perimeter_hat,
            "maximum_flux_error_hat": boundary.maximum_flux_error_hat,
            "domain_margin_cells": boundary.domain_margin_cells,
        },
        "diagnostics": {
            "nonlinear_iterations": diagnostics.nonlinear_iterations,
            "nonlinear_relative_update": diagnostics.nonlinear_relative_update,
            "pde_residual_numerator": diagnostics.pde_residual_numerator,
            "pde_residual_denominator": diagnostics.pde_residual_denominator,
            "pde_relative_residual": diagnostics.pde_relative_residual,
            "green_boundary_residual_numerator": diagnostics.green_boundary_residual_numerator,
            "green_boundary_residual_denominator": diagnostics.green_boundary_residual_denominator,
            "green_boundary_relative_residual": diagnostics.green_boundary_relative_residual,
            "boundary_cache_relative_error": diagnostics.boundary_cache_relative_error,
            "current_absolute_error_hat": diagnostics.current_absolute_error_hat,
            "current_relative_error": diagnostics.current_relative_error,
            "pde_source_current_hat": diagnostics.pde_source_current_hat,
            "cut_cell_current_hat": diagnostics.cut_cell_current_hat,
            "boundary_moment_current_hat": diagnostics.boundary_moment_current_hat,
            "boundary_moment_current_relative_error": diagnostics.boundary_moment_current_relative_error,
            "pressure_absolute_error_hat": diagnostics.pressure_absolute_error_hat,
            "pressure_relative_error": diagnostics.pressure_relative_error,
            "lcfs_maximum_flux_error_hat": diagnostics.lcfs_maximum_flux_error_hat,
            "lcfs_relative_flux_error": diagnostics.lcfs_relative_flux_error,
            "source_support_area_mismatch_hat2": diagnostics.source_support_area_mismatch_hat2,
            "source_support_relative_area_mismatch": diagnostics.source_support_relative_area_mismatch,
            "minimum_lcfs_margin_cells": diagnostics.minimum_lcfs_margin_cells,
            "cut_cell_refinement_relative_area": diagnostics.cut_cell_refinement_relative_area,
            "cut_cell_refinement_relative_current": diagnostics.cut_cell_refinement_relative_current,
            "linear_solve_relative_residual": diagnostics.linear_solve_relative_residual,
            "up_down_symmetry_enforced": diagnostics.up_down_symmetry_enforced,
            "anderson_accepted_steps": diagnostics.anderson_accepted_steps,
            "anderson_rejected_steps": diagnostics.anderson_rejected_steps,
            "iteration_history": [
                {
                    "iteration": row.iteration,
                    "fixed_point_relative_update": row.fixed_point_relative_update,
                    "damping": row.damping,
                    "psi_axis_hat": row.psi_axis_hat,
                    "psi_boundary_hat": row.psi_boundary_hat,
                    "flux_span_hat": row.flux_span_hat,
                    "a_hat": row.a_hat,
                    "b_hat": row.b_hat,
                    "plasma_current_hat": row.plasma_current_hat,
                    "axis_R_hat": row.axis_R_hat,
                    "axis_Z_hat": row.axis_Z_hat,
                    "limiting_x_R_hat": row.limiting_x_R_hat,
                    "limiting_x_Z_hat": row.limiting_x_Z_hat,
                    "update_method": row.update_method,
                    "accelerated_candidate_accepted": row.accelerated_candidate_accepted,
                    "anderson_history_size": row.anderson_history_size,
                }
                for row in diagnostics.iteration_history
            ],
        },
    }


def _invariant_mapping(value: AnchorCurrentInvariant) -> dict[str, Any]:
    return {
        "method_a": value.method_a,
        "method_b": value.method_b,
        "ray_counts_a": list(value.ray_counts_a),
        "ray_counts_b": list(value.ray_counts_b),
        "values_a_hat": value.values_a_hat.tolist(),
        "values_b_hat": value.values_b_hat.tolist(),
        "final_value_a_hat": value.final_value_a_hat,
        "final_value_b_hat": value.final_value_b_hat,
        "resolved_value_hat": value.resolved_value_hat,
        "final_refinement_relative_change_a": value.final_refinement_relative_change_a,
        "final_refinement_relative_change_b": value.final_refinement_relative_change_b,
        "method_relative_difference": value.method_relative_difference,
        "legacy_grid_value_hat": value.legacy_grid_value_hat,
        "legacy_relative_difference": value.legacy_relative_difference,
        "maximum_relative_tolerance": value.maximum_relative_tolerance,
        "success": value.success,
        "status": value.status,
        "errors": list(value.errors),
    }


def _bridge_mapping(value: BridgeDiagnostics) -> dict[str, Any]:
    return {
        "forward_anchor_id": value.forward_anchor_id,
        "free_boundary_anchor_id": value.free_boundary_anchor_id,
        "axis_displacement_hat": value.axis_displacement_hat,
        "limiting_saddle_displacement_hat": value.limiting_saddle_displacement_hat,
        "lcfs_bidirectional_distance_hat": value.lcfs_bidirectional_distance_hat,
        "lcfs_relative_area_difference": value.lcfs_relative_area_difference,
        "core_field_difference_over_forward_span": value.core_field_difference_over_forward_span,
        "a_relative_change": value.a_relative_change,
        "b_relative_change": value.b_relative_change,
        "success": value.success,
        "status": value.status,
        "errors": list(value.errors),
    }


def result_mapping(
    result: FreeBoundaryState | FreeBoundaryFailure | ContinuationResult,
    *,
    generated_at: str,
    invariant: AnchorCurrentInvariant | None = None,
    bridge: BridgeDiagnostics | None = None,
) -> dict[str, Any]:
    if isinstance(result, ContinuationResult):
        state = result.final_state
        failure = result.failure
        attempts = [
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
        ]
        progress = result.completed_progress
        success = result.success
        status = result.status
        warnings = result.warnings
        errors = result.errors
        anchor_id = result.anchor_id
    elif isinstance(result, FreeBoundaryState):
        state = result
        failure = None
        attempts = []
        progress = 1.0
        success = True
        status = result.status
        warnings = result.warnings
        errors = result.errors
        anchor_id = result.exact_anchor_id
    else:
        state = None
        failure = result
        attempts = []
        progress = result.path_progress
        success = False
        status = result.status
        warnings = result.warnings
        errors = result.errors
        anchor_id = result.last_accepted_state_id
    if success:
        if state is None or invariant is None or bridge is None:
            raise ValueError(
                "successful M5 output requires invariant and bridge evidence"
            )
        if not invariant.success or not bridge.success:
            raise ValueError("successful M5 output evidence must pass")
        if (
            bridge.forward_anchor_id != state.forward_anchor_id
            or bridge.free_boundary_anchor_id != anchor_id
            or state.exact_anchor_id != anchor_id
            or invariant.resolved_value_hat != state.plasma_current_target_hat
        ):
            raise ValueError("successful M5 output evidence identity mismatch")
    document: dict[str, Any] = {
        "format_version": "1.0.0",
        "solver_version": _solver_version(),
        "git_commit": _git_commit(),
        "generated_at_utc": generated_at,
        "model": "solovev_free_boundary_fixed_ip_paxis",
        "is_equilibrium": bool(success),
        "qualification_status": "experimental_unqualified",
        "exact_geqdsk_qualified": False,
        "geqdsk_export_allowed": False,
        "truth_notice": (
            "Self-consistent M5 equilibrium, but its nonzero current domain and "
            "exact GEQDSK export are unqualified until M6."
            if success
            else "Failed M5 request; no equilibrium arrays are published."
        ),
        "conventions": _conventions(),
        "anchor_id": anchor_id,
        "completed_progress": progress,
        "continuation_attempts": attempts,
        "success": bool(success),
        "status": status,
        "warnings": list(warnings),
        "errors": list(errors),
        "bridge": None if bridge is None else _bridge_mapping(bridge),
        "state": None if state is None else _state_mapping(state),
        "failure": None
        if failure is None
        else {
            "attempted_currents_hat": [
                _finite(value) for value in failure.attempted_currents_hat
            ],
            "path_progress": failure.path_progress,
            "last_accepted_state_id": failure.last_accepted_state_id,
            "attempted_iterations": failure.attempted_iterations,
        },
        "artifacts": {},
    }
    if state is not None:
        document["artifacts"] = {
            "grid_npz": "equilibrium_grid.npz",
            "lcfs_csv": "lcfs.csv",
            "critical_points_csv": "critical_points.csv",
            "coil_currents_csv": "coil_currents.csv",
            "iteration_history_csv": "iteration_history.csv",
            "preview_png": "equilibrium.png",
        }
    return document


def _write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"cannot write empty CSV {path.name}")
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=list(rows[0]), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def _prepare(output: Path, overwrite: bool) -> Path:
    output = output.resolve()
    if output.exists():
        if not overwrite:
            raise FileExistsError(f"output directory already exists: {output}")
        if not (output / OUTPUT_MARKER).is_file():
            raise ValueError("refusing to overwrite a directory without the M5 marker")
    output.parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=output.parent))


def _install(temporary: Path, output: Path) -> None:
    backup: Path | None = None
    if output.exists():
        backup = Path(tempfile.mkdtemp(prefix=f".{output.name}.old-", dir=output.parent))
        backup.rmdir()
        os.replace(output, backup)
    try:
        os.replace(temporary, output)
    except Exception:
        if backup is not None and backup.exists() and not output.exists():
            os.replace(backup, output)
        raise
    if backup is not None:
        shutil.rmtree(backup)


def _plot(path: Path, state: FreeBoundaryState) -> None:
    from matplotlib.figure import Figure

    figure = Figure(figsize=(7.2, 6.0), constrained_layout=True)
    axes = figure.subplots()
    axes.contour(state.R_hat, state.Z_hat, state.psi_total_hat, levels=24, linewidths=0.65)
    points = state.topology.boundary.curve.points_hat
    axes.plot(points[:, 0], points[:, 1], color="#ef7d32", linewidth=2.2, label="LCFS")
    axes.scatter([state.topology.axis.R_hat], [state.topology.axis.Z_hat], color="#20a486", label="axis")
    axes.scatter(
        [point.R_hat for point in state.topology.x_points],
        [point.Z_hat for point in state.topology.x_points],
        color="#6b4c9a",
        marker="x",
        label="X points",
    )
    axes.set(
        xlabel="R hat",
        ylabel="Z hat",
        title="Experimental exact free-boundary equilibrium (M5)",
    )
    axes.set_aspect("equal", adjustable="box")
    axes.legend(loc="best")
    figure.savefig(path, dpi=160)
    figure.clear()


def write_free_boundary_outputs(
    result: FreeBoundaryState | FreeBoundaryFailure | ContinuationResult,
    output_directory: str | Path,
    *,
    invariant: AnchorCurrentInvariant | None = None,
    bridge: BridgeDiagnostics | None = None,
    request_document: Mapping[str, Any] | None = None,
    overwrite: bool = False,
) -> Path:
    output = Path(output_directory).resolve()
    temporary = _prepare(output, overwrite)
    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    state = result.final_state if isinstance(result, ContinuationResult) else (
        result if isinstance(result, FreeBoundaryState) else None
    )
    try:
        mapping = result_mapping(
            result,
            generated_at=generated_at,
            invariant=invariant,
            bridge=bridge,
        )
        mapping["provenance"] = {
            "request_canonical_sha256": (
                None
                if request_document is None
                else _canonical_document_hash(request_document)
            ),
            "forward_anchor_id": (
                None if state is None else state.forward_anchor_id
            ),
            "exact_anchor_id": None if state is None else state.exact_anchor_id,
        }
        _write_json(temporary / "result.json", mapping)
        if request_document is not None:
            _write_json(temporary / "request.json", dict(request_document))
        if invariant is not None:
            _write_json(temporary / "anchor_invariant.json", _invariant_mapping(invariant))
        if bridge is not None:
            _write_json(temporary / "anchor_bridge.json", _bridge_mapping(bridge))
        _write_json(
            temporary / OUTPUT_MARKER,
            {
                "model": "solovev_free_boundary_fixed_ip_paxis",
                "solver_version": mapping["solver_version"],
                "success": bool(mapping["success"]),
                "generated_at_utc": generated_at,
            },
        )
        if state is not None:
            np.savez_compressed(
                temporary / "equilibrium_grid.npz",
                R_hat=state.R_hat,
                Z_hat=state.Z_hat,
                psi_plasma_hat=state.psi_plasma_hat,
                psi_coils_hat=state.psi_coils_hat,
                psi_total_hat=state.psi_total_hat,
                psi_total_presentation_hat=(
                    state.psi_total_hat - state.presentation_gauge_offset_hat
                ),
                source_cell_weights_hat2=state.source_cell_weights_hat2,
                source_nodal_fraction=state.source_nodal_fraction,
                source_weighted_current_hat=state.source_weighted_current_hat,
            )
            points = without_duplicate_endpoint(state.topology.boundary.curve.points_hat)
            _write_rows(
                temporary / "lcfs.csv",
                [
                    {"index": index, "R_hat": R, "Z_hat": Z}
                    for index, (R, Z) in enumerate(points)
                ],
            )
            criticals = (state.topology.axis, *state.topology.x_points)
            _write_rows(
                temporary / "critical_points.csv",
                [
                    {
                        "id": point.id,
                        "classification": point.classification,
                        "limiting": point.id
                        == f"x{state.topology.limiting_x_point_index}",
                        "R_hat": point.R_hat,
                        "Z_hat": point.Z_hat,
                        "psi_hat": point.psi_hat,
                        "gradient_norm": point.gradient_norm,
                    }
                    for point in criticals
                ],
            )
            _write_rows(
                temporary / "coil_currents.csv",
                [
                    {"group_id": name, "current_hat": current}
                    for name, current in zip(state.group_ids, state.currents_hat, strict=True)
                ],
            )
            _write_rows(
                temporary / "iteration_history.csv",
                [
                    {
                        "iteration": row.iteration,
                        "fixed_point_relative_update": row.fixed_point_relative_update,
                        "update_method": row.update_method,
                        "accelerated_candidate_accepted": row.accelerated_candidate_accepted,
                        "a_hat": row.a_hat,
                        "b_hat": row.b_hat,
                        "axis_R_hat": row.axis_R_hat,
                        "axis_Z_hat": row.axis_Z_hat,
                    }
                    for row in state.diagnostics.iteration_history
                ],
            )
            _plot(temporary / "equilibrium.png", state)
        _install(temporary, output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return output


def write_free_boundary_error(
    error: Exception | str,
    output_directory: str | Path,
    *,
    status: str,
    request_document: Mapping[str, Any] | None = None,
    overwrite: bool = False,
) -> Path:
    """Atomically publish diagnostics when construction failed before a model result."""

    output = Path(output_directory).resolve()
    temporary = _prepare(output, overwrite)
    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        document = {
            "format_version": "1.0.0",
            "solver_version": _solver_version(),
            "git_commit": _git_commit(),
            "generated_at_utc": generated_at,
            "model": "solovev_free_boundary_fixed_ip_paxis",
            "is_equilibrium": False,
            "qualification_status": "experimental_unqualified",
            "exact_geqdsk_qualified": False,
            "geqdsk_export_allowed": False,
            "truth_notice": "Failed M5 request; no equilibrium arrays are published.",
            "conventions": _conventions(),
            "anchor_id": None,
            "completed_progress": 0.0,
            "continuation_attempts": [],
            "success": False,
            "status": status,
            "warnings": [],
            "errors": [str(error)],
            "bridge": None,
            "state": None,
            "failure": None,
            "artifacts": {},
            "provenance": {
                "request_canonical_sha256": (
                    None
                    if request_document is None
                    else _canonical_document_hash(request_document)
                ),
                "forward_anchor_id": None,
                "exact_anchor_id": None,
            },
        }
        _write_json(temporary / "result.json", document)
        if request_document is not None:
            _write_json(temporary / "request.json", dict(request_document))
        _write_json(
            temporary / OUTPUT_MARKER,
            {
                "model": "solovev_free_boundary_fixed_ip_paxis",
                "solver_version": document["solver_version"],
                "success": False,
                "generated_at_utc": generated_at,
            },
        )
        _install(temporary, output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return output


def load_free_boundary_bundle(path: str | Path) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    directory = Path(path)
    marker = json.loads((directory / OUTPUT_MARKER).read_text(encoding="utf-8"))
    document = json.loads((directory / "result.json").read_text(encoding="utf-8"))
    if marker.get("model") != document.get("model") or document.get("model") != "solovev_free_boundary_fixed_ip_paxis":
        raise ValueError("free-boundary output model/marker mismatch")
    if marker.get("success") is not document.get("success"):
        raise ValueError("free-boundary output success/marker mismatch")
    if marker.get("solver_version") != document.get("solver_version"):
        raise ValueError("free-boundary output version/marker mismatch")
    arrays: dict[str, np.ndarray] = {}
    grid_path = directory / "equilibrium_grid.npz"
    if document.get("success"):
        if (
            not grid_path.is_file()
            or document.get("state") is None
            or document.get("bridge") is None
            or document.get("provenance", {}).get("exact_anchor_id")
            != document.get("anchor_id")
        ):
            raise ValueError("successful free-boundary bundle is incomplete")
        with np.load(grid_path, allow_pickle=False) as values:
            arrays = {name: np.array(values[name], copy=True) for name in values.files}
        expected = tuple(document["state"]["grid"]["shape"])
        if arrays["psi_total_hat"].shape != expected:
            raise ValueError("free-boundary bundle grid shape mismatch")
    elif grid_path.exists() or document.get("state") is not None:
        raise ValueError("failed free-boundary bundle contains stale arrays")
    return document, arrays
