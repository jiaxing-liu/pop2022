"""Reproducible Stage-2 JSON/CSV/NPZ/PNG output bundle."""

from __future__ import annotations

import csv
import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import re
from typing import Any

import numpy as np

from solver.reference.contour_geometry import Curve, perimeter, signed_area, without_duplicate_endpoint
from solver.reference.forward_solver import ForwardEquilibrium
from solver.reference.solovev_basis import flux
from solver.reference.units import PhysicalScale


OUTPUT_MARKER = ".openfusionlab-output.json"


def _solver_version() -> str:
    try:
        return version("openfusionlab-equilibrium")
    except PackageNotFoundError:
        return "0.1.0+source"


def _git_commit(repository: Path) -> str:
    packaged = os.environ.get("OFL_BUILD_GIT_COMMIT", "").strip()
    if packaged:
        if packaged != "unknown" and re.fullmatch(r"[0-9a-f]{40}", packaged) is None:
            raise ValueError(
                "OFL_BUILD_GIT_COMMIT must be unknown or a full lowercase Git SHA"
            )
        return packaged
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repository,
            text=True,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError:
        return "unknown"
    return completed.stdout.strip() if completed.returncode == 0 else "unknown"


def _array_statistics(values: np.ndarray) -> dict[str, float]:
    array = np.asarray(values, dtype=np.float64)
    return {
        "minimum": float(np.min(array)),
        "maximum": float(np.max(array)),
        "mean": float(np.mean(array)),
        "rms": float(np.sqrt(np.mean(array**2))),
    }


def _critical_mapping(diagnostic) -> dict[str, Any]:
    return {
        "R_hat": diagnostic.R_hat,
        "Z_hat": diagnostic.Z_hat,
        "psi_hat": diagnostic.psi_hat,
        "gradient_hat": diagnostic.gradient_hat.tolist(),
        "gradient_norm": diagnostic.gradient_norm,
        "hessian_hat": diagnostic.hessian_hat.tolist(),
        "hessian_eigenvalues": diagnostic.hessian_eigenvalues.tolist(),
        "hessian_determinant": diagnostic.hessian_determinant,
        "classification": diagnostic.classification,
        "stationary": diagnostic.stationary,
    }


def _surface_mapping(surface) -> dict[str, Any]:
    return {
        "name": surface.name,
        "target_hat": surface.target_hat,
        "point_count": len(surface.R_hat),
        "residual_norm": surface.residual_norm,
        "relative_residual": surface.relative_residual,
        "maximum_error_hat": surface.maximum_error_hat,
        "maximum_relative_to_flux_span": surface.maximum_relative_to_span,
        "rms_error_hat": surface.rms_error_hat,
    }


def result_mapping(
    result: ForwardEquilibrium, *, repository: Path, generated_at: str
) -> dict[str, Any]:
    coefficient = result.coefficient_numpy
    pf = result.pf_solution
    components = result.flux_components
    lcfs_points = without_duplicate_endpoint(result.lcfs.exact_curve.points_hat)
    matching_points = without_duplicate_endpoint(result.matching_surface.ray_curve.points_hat)
    flux_span = result.lcfs.psi_boundary_hat - result.lcfs.psi_axis_hat
    diagnostics = {
        "success": result.success,
        "status": result.status,
        "residual_norm": pf.residual_norm,
        "relative_residual": pf.relative_residual,
        "matrix_rank": pf.matrix_rank,
        "condition_number": pf.condition_number,
        "maximum_matching_error": result.matching_validation.maximum_error_hat,
        "rms_matching_error": result.matching_validation.rms_error_hat,
        "lcfs_flux_error": result.lcfs_validation.maximum_error_hat,
        "grid_size": {"NR": components.spec.NR, "NZ": components.spec.NZ},
        "eta": result.matching_surface.eta,
        "green_epsilon_hat2": result.case.integration.green_epsilon_hat2,
        "number_of_matching_points": len(result.matching_points.points_hat),
        "number_of_coil_unknowns": len(result.case.current_groups),
        "elapsed_time_s": result.elapsed_time_s,
        "warnings": list(result.warnings),
        "errors": list(result.errors),
    }
    return {
        "format_version": result.case.format_version,
        "solver_version": _solver_version(),
        "git_commit": _git_commit(repository),
        "generated_at_utc": generated_at,
        "model": result.case.model,
        "case_id": result.case.case_id,
        "input_sha256": result.case.input_sha256,
        "normalization": {
            "state": "dimensionless_only",
            "R": "R/R0",
            "Z": "Z/R0",
            "psi": "psi/(R0^2 B0), poloidal flux per radian",
            "current": "mu0 I/(R0 B0)",
            "si_scale_present": False,
        },
        "input": result.case.raw_input,
        "coefficient_solution": {
            "basis_indices": list(result.case.problem.basis_indices),
            "constraint_labels": [
                constraint.label for constraint in result.case.problem.constraints
            ],
            "coefficients_hat": coefficient.coefficients_hat.tolist(),
            "sympy_coefficients_hat": result.coefficient_sympy.coefficients_hat.tolist(),
            "maximum_numpy_sympy_difference_hat": result.maximum_coefficient_difference_hat,
            "matrix": coefficient.matrix.tolist(),
            "rhs": coefficient.rhs.tolist(),
            "residual": coefficient.residual.tolist(),
            "matrix_rank": coefficient.matrix_rank,
            "condition_number": coefficient.condition_number,
            "singular_values": coefficient.singular_values.tolist(),
            "maximum_constraint_residual_hat": coefficient.max_abs_residual,
            "method_numpy": coefficient.method,
            "method_sympy": result.coefficient_sympy.method,
        },
        "critical_points": {
            "magnetic_axis": _critical_mapping(result.axis_diagnostics),
            "x_points": [
                _critical_mapping(value) | {"limiting": index == result.case.problem.limiting_x_point_index}
                for index, value in enumerate(result.x_point_diagnostics)
            ],
        },
        "flux_levels_hat": {
            "psi_axis": result.lcfs.psi_axis_hat,
            "psi_boundary": result.lcfs.psi_boundary_hat,
            "psi_match": result.matching_surface.psi_match_hat,
            "flux_span": flux_span,
        },
        "geometry": {
            "lcfs": {
                "point_count": len(lcfs_points),
                "area_hat2": abs(signed_area(lcfs_points)),
                "perimeter_hat": perimeter(lcfs_points),
                "orientation": result.lcfs.exact_curve.orientation,
                "maximum_analytic_flux_error_hat": result.lcfs.maximum_exact_flux_error_hat,
                "maximum_required_x_distance_hat": result.lcfs.maximum_x_distance_hat,
                "guide_exact_comparison": result.lcfs.guide_exact_comparison.__dict__,
            },
            "matching_surface": {
                "point_count": len(matching_points),
                "area_hat2": abs(signed_area(matching_points)),
                "perimeter_hat": perimeter(matching_points),
                "orientation": result.matching_surface.ray_curve.orientation,
                "eta": result.matching_surface.eta,
                "contour_ray_comparison": result.matching_surface.comparison.__dict__,
            },
        },
        "plasma": {
            "quadrature_method": result.plasma_source.method,
            "source_point_count": len(result.plasma_source.R_hat),
            "nominal_shape": list(result.plasma_source.nominal_shape),
            "plasma_area_hat2": result.plasma_source.plasma_area_hat2,
            "plasma_current_hat": result.plasma_source.plasma_current_hat,
        },
        "pf_matching": {
            "method": pf.method,
            "group_ids": [group.id for group in result.case.current_groups],
            "currents_hat": pf.currents_hat.tolist(),
            "response_matrix_shape": list(pf.response_matrix.shape),
            "matrix_rank": pf.matrix_rank,
            "condition_number": pf.condition_number,
            "singular_values": pf.singular_values.tolist(),
            "fit_residual_norm": pf.residual_norm,
            "fit_relative_residual": pf.relative_residual,
            "fit_maximum_error_hat": pf.maximum_matching_error,
            "fit_rms_error_hat": pf.rms_matching_error,
            "holdout": _surface_mapping(result.matching_validation),
            "lcfs": _surface_mapping(result.lcfs_validation),
        },
        "flux_grid": {
            "axis_order": ["Z", "R"],
            "shape": [components.spec.NZ, components.spec.NR],
            "R_hat": {
                "minimum": components.spec.R_min_hat,
                "maximum": components.spec.R_max_hat,
                "count": components.spec.NR,
            },
            "Z_hat": {
                "minimum": components.spec.Z_min_hat,
                "maximum": components.spec.Z_max_hat,
                "count": components.spec.NZ,
            },
            "psi_plasma_hat": _array_statistics(components.psi_plasma_hat),
            "psi_coils_hat": _array_statistics(components.psi_coils_hat),
            "psi_total_hat": _array_statistics(components.psi_total_hat),
            "psi_analytic_hat": _array_statistics(components.psi_analytic_hat),
            "maximum_decomposition_error_hat": components.maximum_decomposition_error_hat,
            "maximum_interior_analytic_error_hat": components.maximum_interior_analytic_error_hat,
            "rms_interior_analytic_error_hat": components.rms_interior_analytic_error_hat,
        },
        "stage_elapsed_time_s": dict(result.stage_elapsed_time_s),
        "diagnostics": diagnostics,
        "artifacts": {
            "coefficients_csv": "coefficients.csv",
            "coil_currents_csv": "coil_currents.csv",
            "lcfs_csv": "lcfs.csv",
            "matching_surface_csv": "matching_surface.csv",
            "matching_points_csv": "matching_points.csv",
            "flux_grid_npz": "flux_grid.npz",
            "flux_grid_csv": "flux_grid.csv",
            "preview_png": "equilibrium.png",
        },
        "success": result.success,
        "status": result.status,
        "warnings": list(result.warnings),
        "errors": list(result.errors),
    }


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _curve_rows(result: ForwardEquilibrium, curve: Curve):
    points = without_duplicate_endpoint(curve.points_hat)
    closed = np.vstack([points, points[0]])
    segment_lengths = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    cumulative = np.r_[0.0, np.cumsum(segment_lengths[:-1])]
    total_length = float(np.sum(segment_lengths))
    values = np.asarray(
        flux(
            points[:, 0],
            points[:, 1],
            result.case.problem.a_hat,
            result.case.problem.b_hat,
            result.coefficient_numpy.coefficients_hat,
            result.case.problem.basis_indices,
        ),
        dtype=np.float64,
    )
    for index, ((R_hat, Z_hat), arc, value) in enumerate(
        zip(points, cumulative, values, strict=True)
    ):
        yield {
            "index": index,
            "R_hat": R_hat,
            "Z_hat": Z_hat,
            "arc_length_hat": arc,
            "normalized_arc": arc / total_length,
            "psi_hat": value,
            "flux_error_hat": value - curve.level_hat,
            "level_hat": curve.level_hat,
            "method": curve.method,
            "orientation": curve.orientation,
        }


def _write_dict_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"cannot write empty CSV {path.name}")
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _write_coefficients(path: Path, result: ForwardEquilibrium) -> None:
    rows = []
    for basis_index, numpy_value, sympy_value in zip(
        result.case.problem.basis_indices,
        result.coefficient_numpy.coefficients_hat,
        result.coefficient_sympy.coefficients_hat,
        strict=True,
    ):
        rows.append(
            {
                "basis_index": basis_index,
                "coefficient_hat": numpy_value,
                "sympy_value_hat": sympy_value,
                "absolute_difference": abs(numpy_value - sympy_value),
            }
        )
    _write_dict_csv(path, rows)


def _write_coils(
    path: Path,
    result: ForwardEquilibrium,
    *,
    physical_scale: PhysicalScale | None = None,
) -> None:
    filament_map = {filament.id: filament for filament in result.case.filaments}
    rows = []
    for group, current in zip(
        result.case.current_groups, result.pf_solution.currents_hat, strict=True
    ):
        members = [filament_map[member.filament_id] for member in group.members]
        rows.append(
            {
                "group_id": group.id,
                "filament_ids": ";".join(member.id for member in members),
                "R_hat_summary": ";".join(f"{member.R_hat:.17g}" for member in members),
                "Z_hat_summary": ";".join(f"{member.Z_hat:.17g}" for member in members),
                "multipliers": ";".join(
                    f"{member.multiplier:.17g}" for member in group.members
                ),
                "current_hat": current,
                "current_a_if_scaled": (
                    ""
                    if physical_scale is None
                    else float(physical_scale.current_to_si(current))
                ),
                "symmetry_relation": "shared_group" if len(group.members) > 1 else "independent",
            }
        )
    _write_dict_csv(path, rows)


def _critical_rows(result: ForwardEquilibrium, *, axis: bool) -> list[dict[str, Any]]:
    diagnostics = (
        (result.axis_diagnostics, True, True),
    ) if axis else tuple(
        (
            value,
            False,
            index == result.case.problem.limiting_x_point_index,
        )
        for index, value in enumerate(result.x_point_diagnostics)
    )
    rows = []
    for index, (value, is_axis, limiting) in enumerate(diagnostics):
        rows.append(
            {
                "index": index,
                "is_axis": is_axis,
                "limiting": limiting,
                "R_hat": value.R_hat,
                "Z_hat": value.Z_hat,
                "psi_hat": value.psi_hat,
                "dpsi_dR_hat": value.gradient_hat[0],
                "dpsi_dZ_hat": value.gradient_hat[1],
                "gradient_norm": value.gradient_norm,
                "d2psi_dR2_hat": value.hessian_hat[0, 0],
                "d2psi_dRdZ_hat": value.hessian_hat[0, 1],
                "d2psi_dZ2_hat": value.hessian_hat[1, 1],
                "hessian_determinant": value.hessian_determinant,
                "classification": value.classification,
                "stationary": value.stationary,
            }
        )
    return rows


def _write_flux_grid(path: Path, result: ForwardEquilibrium) -> None:
    fields = result.flux_components
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "z_index",
                "r_index",
                "Z_hat",
                "R_hat",
                "psi_plasma_hat",
                "psi_coils_hat",
                "psi_total_hat",
                "psi_analytic_hat",
                "inside_lcfs",
            ]
        )
        for z_index, Z_hat in enumerate(fields.Z_hat):
            for r_index, R_hat in enumerate(fields.R_hat):
                writer.writerow(
                    [
                        z_index,
                        r_index,
                        Z_hat,
                        R_hat,
                        fields.psi_plasma_hat[z_index, r_index],
                        fields.psi_coils_hat[z_index, r_index],
                        fields.psi_total_hat[z_index, r_index],
                        fields.psi_analytic_hat[z_index, r_index],
                        int(fields.inside_lcfs[z_index, r_index]),
                    ]
                )


def _write_preview(path: Path, result: ForwardEquilibrium) -> None:
    from matplotlib.figure import Figure

    fields = result.flux_components
    figure = Figure(figsize=(12.0, 5.6), constrained_layout=True)
    flux_axes, coil_axes = figure.subplots(1, 2)
    levels = np.linspace(
        float(np.min(fields.psi_total_hat)), float(np.max(fields.psi_total_hat)), 24
    )
    flux_axes.contour(
        fields.R_hat, fields.Z_hat, fields.psi_total_hat, levels=levels, linewidths=0.7
    )
    for axes in (flux_axes, coil_axes):
        axes.plot(
            result.lcfs.exact_curve.points_hat[:, 0],
            result.lcfs.exact_curve.points_hat[:, 1],
            color="black",
            linewidth=2.0,
            label="LCFS",
        )
        axes.plot(
            result.matching_surface.ray_curve.points_hat[:, 0],
            result.matching_surface.ray_curve.points_hat[:, 1],
            color="tab:orange",
            linewidth=1.5,
            label="matching surface",
        )
        axes.scatter(
            result.matching_points.points_hat[:, 0],
            result.matching_points.points_hat[:, 1],
            s=8,
            color="tab:red",
            label="matching points",
        )
        axes.scatter(
            *result.case.problem.magnetic_axis,
            marker="o",
            s=45,
            color="limegreen",
            label="axis",
        )
        axes.scatter(
            [point[0] for point in result.case.problem.x_points],
            [point[1] for point in result.case.problem.x_points],
            marker="x",
            s=55,
            color="magenta",
            label="target X points",
        )
        axes.set_xlabel("R hat")
        axes.set_ylabel("Z hat")
        axes.set_aspect("equal", adjustable="box")
    flux_axes.set_xlim(fields.spec.R_min_hat, fields.spec.R_max_hat)
    flux_axes.set_ylim(fields.spec.Z_min_hat, fields.spec.Z_max_hat)
    flux_axes.set_title("total flux and validated surfaces")
    coil_axes.scatter(
        [filament.R_hat for filament in result.case.filaments],
        [filament.Z_hat for filament in result.case.filaments],
        marker="s",
        s=24,
        color="tab:blue",
        label="PF filaments",
    )
    coil_axes.set_title("PF filament configuration")
    coil_axes.legend(loc="best", fontsize="small")
    figure.suptitle(f"{result.case.case_id}: normalized Solov'ev equilibrium")
    figure.savefig(path, dpi=160)
    figure.clear()


def _prepare_destination(output: Path, *, overwrite: bool) -> Path:
    output = output.resolve()
    if output.exists():
        if not overwrite:
            raise FileExistsError(f"output directory already exists: {output}")
        marker = output / OUTPUT_MARKER
        if not marker.is_file():
            raise ValueError("refusing to overwrite a directory without the generated-output marker")
    output.parent.mkdir(parents=True, exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=output.parent))


def _install_output(temporary: Path, output: Path) -> None:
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


def write_forward_outputs(
    result: ForwardEquilibrium,
    output_directory: str | Path,
    *,
    overwrite: bool = False,
    repository: str | Path | None = None,
    physical_scale: PhysicalScale | None = None,
) -> Path:
    output = Path(output_directory).resolve()
    repository_path = (
        Path(repository).resolve()
        if repository is not None
        else Path(__file__).resolve().parents[2]
    )
    temporary = _prepare_destination(output, overwrite=overwrite)
    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        if result.case.source_path is not None:
            (temporary / "input.json").write_bytes(result.case.source_path.read_bytes())
        else:
            _write_json(temporary / "input.json", result.case.raw_input)
        mapping = result_mapping(result, repository=repository_path, generated_at=generated_at)
        _write_json(temporary / "result.json", mapping)
        _write_json(temporary / "diagnostics.json", mapping["diagnostics"])
        _write_json(
            temporary / "convergence_summary.json",
            {
                "format_version": result.case.format_version,
                "case_id": result.case.case_id,
                "status": "not_run_by_single_case_cli",
                "success": False,
                "message": "Run scripts/run_convergence.py for the frozen convergence report.",
            },
        )
        _write_json(
            temporary / OUTPUT_MARKER,
            {"case_id": result.case.case_id, "generated_at_utc": generated_at},
        )
        _write_coefficients(temporary / "coefficients.csv", result)
        _write_coils(
            temporary / "coil_currents.csv",
            result,
            physical_scale=physical_scale,
        )
        _write_dict_csv(temporary / "magnetic_axis.csv", _critical_rows(result, axis=True))
        _write_dict_csv(temporary / "x_points.csv", _critical_rows(result, axis=False))
        lcfs_raw = result.lcfs.guide_selection.raw_segments[
            result.lcfs.guide_selection.selected_index
        ]
        raw_lcfs_curve = Curve(
            lcfs_raw,
            result.lcfs.guide_level_hat,
            "matplotlib_lcfs_interior_guide_raw",
            True,
            "engine_order",
        )
        _write_dict_csv(temporary / "lcfs_raw.csv", list(_curve_rows(result, raw_lcfs_curve)))
        _write_dict_csv(temporary / "lcfs.csv", list(_curve_rows(result, result.lcfs.exact_curve)))
        matching_raw = result.matching_surface.contour_selection.raw_segments[
            result.matching_surface.contour_selection.selected_index
        ]
        raw_matching_curve = Curve(
            matching_raw,
            result.matching_surface.psi_match_hat,
            "matplotlib_matching_surface_raw",
            True,
            "engine_order",
        )
        _write_dict_csv(
            temporary / "matching_surface_raw.csv",
            list(_curve_rows(result, raw_matching_curve)),
        )
        _write_dict_csv(
            temporary / "matching_surface.csv",
            list(_curve_rows(result, result.matching_surface.ray_curve)),
        )
        _write_dict_csv(
            temporary / "matching_points.csv",
            list(_curve_rows(result, result.matching_points)),
        )
        fields = result.flux_components
        np.savez_compressed(
            temporary / "flux_grid.npz",
            R_hat=fields.R_hat,
            Z_hat=fields.Z_hat,
            psi_plasma_hat=fields.psi_plasma_hat,
            psi_coils_hat=fields.psi_coils_hat,
            psi_total_hat=fields.psi_total_hat,
            psi_analytic_hat=fields.psi_analytic_hat,
            inside_lcfs=fields.inside_lcfs,
        )
        _write_flux_grid(temporary / "flux_grid.csv", result)
        _write_preview(temporary / "equilibrium.png", result)
        _install_output(temporary, output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return output
