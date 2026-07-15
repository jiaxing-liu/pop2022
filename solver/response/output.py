"""Atomic, explicitly non-equilibrium frozen-source preview bundles."""

from __future__ import annotations

import csv
import json
import os
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from solver.reference.contour_geometry import without_duplicate_endpoint
from solver.response.model import FrozenSourcePreview, ResponseJacobian


OUTPUT_MARKER = ".openfusionlab-preview-output.json"


def _conventions_mapping() -> dict[str, Any]:
    return {
        "coordinate_system": "right-handed cylindrical (R,phi,Z)",
        "cocos": 3,
        "psi_definition": "psi=R*A_phi=Phi_p/(2*pi)",
        "psi_units": "dimensionless poloidal flux per radian",
        "B_R_relation": "B_R=-(1/R)*dpsi/dZ",
        "B_Z_relation": "B_Z=+(1/R)*dpsi/dR",
        "current_normalization": "I_hat=mu0*I/(B_ref*R_ref)",
        "length_normalization": "R_hat=R/R_ref; Z_hat=Z/R_ref",
        "flux_normalization": "psi_hat=psi/(R_ref^2*B_ref)",
        "extra_2pi_factor": False,
        "si_scale_present": False,
    }


def _finite(value: float) -> float | None:
    converted = float(value)
    return converted if np.isfinite(converted) else None


def _critical_mapping(point) -> dict[str, Any]:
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


def result_mapping(
    result: FrozenSourcePreview,
    jacobian: ResponseJacobian | None,
    *,
    generated_at: str,
) -> dict[str, Any]:
    document: dict[str, Any] = {
        "format_version": result.format_version,
        "generated_at_utc": generated_at,
        "model": result.model,
        "is_equilibrium": False,
        "geqdsk_export_allowed": False,
        "truth_notice": (
            "Frozen plasma/source preview only; this document is not a "
            "Grad-Shafranov equilibrium."
        ),
        "conventions": _conventions_mapping(),
        "anchor": {
            "id": result.anchor_id,
            "kind": result.anchor_kind,
            "case_id": result.case_id,
        },
        "current_groups": [
            {
                "id": identifier,
                "baseline_current_hat": float(baseline),
                "delta_current_hat": _finite(delta),
                "preview_current_hat": _finite(current),
            }
            for identifier, baseline, delta, current in zip(
                result.group_ids,
                result.baseline_currents_hat,
                result.delta_currents_hat,
                result.currents_hat,
                strict=True,
            )
        ],
        "axis_order": ["Z", "R"],
        "success": bool(result.success),
        "status": result.status,
        "warnings": list(result.warnings),
        "errors": list(result.errors),
    }
    if not result.success:
        document["artifacts"] = {}
        return document
    assert result.R_hat is not None and result.Z_hat is not None
    assert result.axis is not None and result.boundary is not None
    assert result.diagnostics is not None
    boundary = result.boundary
    diagnostics = result.diagnostics
    document.update(
        {
            "grid": {
                "shape": [len(result.Z_hat), len(result.R_hat)],
                "NR": len(result.R_hat),
                "NZ": len(result.Z_hat),
                "R_min_hat": float(result.R_hat[0]),
                "R_max_hat": float(result.R_hat[-1]),
                "Z_min_hat": float(result.Z_hat[0]),
                "Z_max_hat": float(result.Z_hat[-1]),
            },
            "critical_points": {
                "magnetic_axis": _critical_mapping(result.axis),
                "x_points": [
                    _critical_mapping(point)
                    | {"limiting": index == result.limiting_x_point_index}
                    for index, point in enumerate(result.x_points)
                ],
            },
            "boundary": {
                "point_count": len(boundary.curve.points_hat),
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
            "observables": dict(result.observables),
            "diagnostics": {
                "field_superposition_maximum_error_hat": (
                    diagnostics.field_superposition_maximum_error_hat
                ),
                "plasma_unchanged": bool(diagnostics.plasma_unchanged),
                "candidate_count": diagnostics.candidate_count,
                "extremum_candidate_count": diagnostics.extremum_candidate_count,
                "saddle_candidate_count": diagnostics.saddle_candidate_count,
                "minimum_absolute_hessian_eigenvalue": (
                    diagnostics.minimum_absolute_hessian_eigenvalue
                ),
                "maximum_hessian_condition_number": (
                    diagnostics.maximum_hessian_condition_number
                ),
                "minimum_assignment_margin_ratio": _finite(
                    diagnostics.minimum_assignment_margin_ratio
                ),
                "coil_flux_forcing_ratio": diagnostics.coil_flux_forcing_ratio,
                "per_group_trust_radii_hat": (
                    diagnostics.per_group_trust_radii_hat.tolist()
                ),
                "ellipsoidal_trust_norm": diagnostics.ellipsoidal_trust_norm,
                "forcing_trust_norm": diagnostics.forcing_trust_norm,
                "displacement_trust_norm": diagnostics.displacement_trust_norm,
                "normalized_trust_norm": diagnostics.normalized_trust_norm,
                "within_linear_trust_region": bool(
                    diagnostics.within_linear_trust_region
                ),
                "interpolation_heldout_maximum_error_hat": (
                    diagnostics.interpolation_heldout_maximum_error_hat
                ),
            },
            "response_jacobian": None
            if jacobian is None
            else {
                "success": bool(jacobian.success),
                "status": jacobian.status,
                "observable_names": list(jacobian.observable_names),
                "group_ids": list(jacobian.group_ids),
                "finite_difference_steps_hat": (
                    jacobian.finite_difference_steps_hat.tolist()
                ),
                "per_group_trust_radii_hat": (
                    jacobian.per_group_trust_radii_hat.tolist()
                ),
                "maximum_analytic_absolute_difference": (
                    jacobian.maximum_analytic_absolute_difference
                ),
                "maximum_analytic_scaled_difference": (
                    jacobian.maximum_analytic_scaled_difference
                ),
                "maximum_finite_difference_scaled_error": (
                    jacobian.maximum_finite_difference_scaled_error
                ),
                "warnings": list(jacobian.warnings),
                "errors": list(jacobian.errors),
            },
            "artifacts": {
                "grid_npz": "preview_grid.npz",
                "boundary_csv": "boundary.csv",
                "critical_points_csv": "critical_points.csv",
                "response_jacobian_csv": (
                    "response_jacobian.csv" if jacobian is not None else None
                ),
                "preview_png": "preview.png",
            },
        }
    )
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
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _prepare_destination(output: Path, *, overwrite: bool) -> Path:
    output = output.resolve()
    if output.exists():
        if not overwrite:
            raise FileExistsError(f"output directory already exists: {output}")
        if not (output / OUTPUT_MARKER).is_file():
            raise ValueError(
                "refusing to overwrite a directory without the preview-output marker"
            )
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


def _write_plot(path: Path, result: FrozenSourcePreview) -> None:
    from matplotlib.figure import Figure

    assert result.R_hat is not None and result.Z_hat is not None
    assert result.psi_preview_hat is not None and result.boundary is not None
    assert result.axis is not None
    figure = Figure(figsize=(7.2, 6.0), constrained_layout=True)
    axes = figure.subplots()
    levels = np.linspace(
        float(np.min(result.psi_preview_hat)),
        float(np.max(result.psi_preview_hat)),
        24,
    )
    axes.contour(
        result.R_hat,
        result.Z_hat,
        result.psi_preview_hat,
        levels=levels,
        linewidths=0.7,
    )
    points = result.boundary.curve.points_hat
    axes.plot(points[:, 0], points[:, 1], color="black", linewidth=2.0, label="proxy")
    axes.scatter(
        [result.axis.R_hat], [result.axis.Z_hat], color="tab:green", label="axis"
    )
    axes.scatter(
        [point.R_hat for point in result.x_points],
        [point.Z_hat for point in result.x_points],
        color="tab:purple",
        marker="x",
        label="tracked X",
    )
    axes.set(xlabel="R hat", ylabel="Z hat", title="Frozen-source PF preview (not equilibrium)")
    axes.set_aspect("equal", adjustable="box")
    axes.legend(loc="best")
    figure.savefig(path, dpi=160)
    figure.clear()


def write_preview_outputs(
    result: FrozenSourcePreview,
    jacobian: ResponseJacobian | None,
    output_directory: str | Path,
    *,
    request_document: Mapping[str, Any] | None = None,
    overwrite: bool = False,
) -> Path:
    """Write a complete success or diagnostics-only failure atomically."""

    if jacobian is not None:
        if not result.success or not jacobian.success:
            raise ValueError("refusing to write a failed Jacobian as a successful preview")
        if (
            jacobian.model != result.model
            or jacobian.anchor_id != result.anchor_id
            or jacobian.group_ids != result.group_ids
        ):
            raise ValueError("response Jacobian identity does not match preview result")
    output = Path(output_directory).resolve()
    temporary = _prepare_destination(output, overwrite=overwrite)
    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        mapping = result_mapping(result, jacobian, generated_at=generated_at)
        _write_json(temporary / "result.json", mapping)
        if request_document is not None:
            _write_json(temporary / "request.json", dict(request_document))
        _write_json(
            temporary / OUTPUT_MARKER,
            {
                "model": result.model,
                "success": bool(result.success),
                "generated_at_utc": generated_at,
            },
        )
        if result.success:
            assert result.R_hat is not None and result.Z_hat is not None
            assert result.psi_anchor_hat is not None
            assert result.psi_delta_coils_hat is not None
            assert result.psi_preview_hat is not None
            assert result.axis is not None and result.boundary is not None
            np.savez_compressed(
                temporary / "preview_grid.npz",
                R_hat=result.R_hat,
                Z_hat=result.Z_hat,
                psi_anchor_hat=result.psi_anchor_hat,
                psi_delta_coils_hat=result.psi_delta_coils_hat,
                psi_preview_hat=result.psi_preview_hat,
            )
            points = without_duplicate_endpoint(result.boundary.curve.points_hat)
            _write_rows(
                temporary / "boundary.csv",
                [
                    {"index": index, "R_hat": R_hat, "Z_hat": Z_hat}
                    for index, (R_hat, Z_hat) in enumerate(points)
                ],
            )
            criticals = (result.axis, *result.x_points)
            _write_rows(
                temporary / "critical_points.csv",
                [
                    {
                        "id": point.id,
                        "classification": point.classification,
                        "limiting": point.id
                        == f"x{result.limiting_x_point_index}",
                        "R_hat": point.R_hat,
                        "Z_hat": point.Z_hat,
                        "psi_hat": point.psi_hat,
                        "gradient_norm": point.gradient_norm,
                        "hessian_condition_number": point.hessian_condition_number,
                    }
                    for point in criticals
                ],
            )
            if jacobian is not None:
                rows: list[dict[str, Any]] = []
                for row, observable in enumerate(jacobian.observable_names):
                    for column, group in enumerate(jacobian.group_ids):
                        rows.append(
                            {
                                "observable": observable,
                                "group_id": group,
                                "analytic": bool(jacobian.analytic_mask[row]),
                                "implicit_hat_per_current": _finite(
                                    jacobian.implicit_hat_per_current[row, column]
                                ),
                                "finite_difference_hat_per_current": _finite(
                                    jacobian.finite_difference_hat_per_current[row, column]
                                ),
                                "richardson_error_hat_per_current": _finite(
                                    jacobian.richardson_error_hat_per_current[row, column]
                                ),
                            }
                        )
                _write_rows(temporary / "response_jacobian.csv", rows)
            _write_plot(temporary / "preview.png", result)
        _install_output(temporary, output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return output


def write_preview_error(
    error: Exception | str,
    output_directory: str | Path,
    *,
    status: str = "anchor_invalid",
    request_document: Mapping[str, Any] | None = None,
    overwrite: bool = False,
) -> Path:
    """Atomically publish a truth-labelled failure before an anchor exists."""

    output = Path(output_directory).resolve()
    temporary = _prepare_destination(output, overwrite=overwrite)
    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    try:
        document = {
            "format_version": "1.0.0",
            "generated_at_utc": generated_at,
            "model": "frozen_source_preview",
            "is_equilibrium": False,
            "geqdsk_export_allowed": False,
            "truth_notice": (
                "Frozen plasma/source preview only; this failed request is not "
                "a Grad-Shafranov equilibrium."
            ),
            "conventions": _conventions_mapping(),
            "anchor": None,
            "current_groups": [],
            "success": False,
            "status": status,
            "warnings": [],
            "errors": [str(error)],
            "artifacts": {},
        }
        _write_json(temporary / "result.json", document)
        if request_document is not None:
            _write_json(temporary / "request.json", dict(request_document))
        _write_json(
            temporary / OUTPUT_MARKER,
            {
                "model": "frozen_source_preview",
                "success": False,
                "generated_at_utc": generated_at,
            },
        )
        _install_output(temporary, output)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return output
