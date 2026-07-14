"""Reproducible convergence scans for the normalized forward solver."""

from __future__ import annotations

import time
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Iterable

import numpy as np

from solver.reference.coefficient_solver import solve_coefficients_numpy
from solver.reference.coil_response import unit_response_matrix
from solver.reference.contour_geometry import perimeter, resample_closed_curve, signed_area
from solver.reference.flux_grid import GridSpec, evaluate_analytic_flux_grid
from solver.reference.io import ReferenceCase
from solver.reference.lcfs import build_lcfs
from solver.reference.matching_surface import build_matching_surface
from solver.reference.pf_current_solver import matching_rhs, solve_pf_currents
from solver.reference.plasma_current import (
    PlasmaSource,
    build_nested_midpoint_source,
    build_tensor_trapezoid_source,
    plasma_flux_at_points,
)
from solver.reference.solovev_basis import flux
from solver.reference.total_flux import compute_flux_components, evaluate_surface_flux


def _provenance() -> dict[str, str]:
    try:
        solver_version = version("openfusionlab-equilibrium")
    except PackageNotFoundError:
        solver_version = "0.1.0+source"
    repository = Path(__file__).resolve().parents[2]
    completed = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repository,
        text=True,
        capture_output=True,
        check=False,
    )
    return {
        "solver_version": solver_version,
        "git_commit": completed.stdout.strip() if completed.returncode == 0 else "unknown",
        "generated_at_utc": datetime.now(timezone.utc)
        .isoformat()
        .replace("+00:00", "Z"),
    }


@dataclass(frozen=True)
class ConvergenceRow:
    scan: str
    value: float | int | str
    integration_NR: int
    integration_NZ: int
    eta: float
    matching_point_count: int
    canonical_curve_points: int
    green_epsilon_hat2: float
    coefficients_hat: tuple[float, ...]
    plasma_current_hat: float
    plasma_area_hat2: float
    pf_currents_hat: tuple[float, ...]
    matrix_rank: int
    condition_number: float
    fit_relative_residual: float
    fit_maximum_error_hat: float
    matching_maximum_relative_to_span: float
    lcfs_maximum_relative_to_span: float
    lcfs_area_hat2: float
    lcfs_perimeter_hat: float
    matching_area_hat2: float
    contour_ray_maximum_distance_hat: float
    total_flux_minimum_hat: float
    total_flux_maximum_hat: float
    total_flux_mean_hat: float
    interior_maximum_error_hat: float
    elapsed_time_s: float
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def mapping(self) -> dict:
        value = asdict(self)
        value["warnings"] = list(self.warnings)
        value["errors"] = list(self.errors)
        value["coefficients_hat"] = list(self.coefficients_hat)
        value["pf_currents_hat"] = list(self.pf_currents_hat)
        return value


class ConvergenceRunner:
    """Cache invariant geometry while reevaluating every scanned numerical stage."""

    def __init__(self, case: ReferenceCase) -> None:
        self.case = case
        settings = case.solver
        self.coefficients = solve_coefficients_numpy(
            case.problem,
            condition_warning=settings.coefficient_condition_warning,
            condition_failure=settings.coefficient_condition_failure,
            residual_failure=settings.coefficient_relative_residual_failure,
        )
        self.analytic_grid = evaluate_analytic_flux_grid(
            case.problem, self.coefficients, case.geometry.contour_grid
        )
        self.lcfs = build_lcfs(
            case.problem,
            self.coefficients,
            self.analytic_grid,
            guide_eta=case.geometry.lcfs_guide_eta,
            curve_point_count=case.geometry.canonical_curve_points,
            ray_count=case.geometry.ray_count,
        )
        self._source_cache: dict[tuple[int, int], PlasmaSource] = {}
        self._matching_cache = {}

    def _flux(self, R, Z):
        return flux(
            R,
            Z,
            self.case.problem.a_hat,
            self.case.problem.b_hat,
            self.coefficients.coefficients_hat,
            self.case.problem.basis_indices,
        )

    def _source(self, NR: int, NZ: int) -> PlasmaSource:
        key = (NR, NZ)
        if key not in self._source_cache:
            base = self.case.integration.grid
            grid = GridSpec(
                base.R_min_hat,
                base.R_max_hat,
                base.Z_min_hat,
                base.Z_max_hat,
                NR,
                NZ,
            )
            if self.case.integration.quadrature == "nested_midpoint":
                source = build_nested_midpoint_source(
                    self.case.problem,
                    self.lcfs.exact_curve,
                    radial_count=NR,
                    vertical_count=NZ,
                    R_min_hat=grid.R_min_hat,
                    R_max_hat=grid.R_max_hat,
                )
            else:
                source = build_tensor_trapezoid_source(
                    self.case.problem, self.lcfs.exact_curve, grid
                )
            self._source_cache[key] = source
        return self._source_cache[key]

    def _matching(self, eta: float, canonical_curve_points: int):
        key = (eta, canonical_curve_points)
        if key not in self._matching_cache:
            self._matching_cache[key] = build_matching_surface(
                self.analytic_grid,
                self._flux,
                axis=self.case.problem.magnetic_axis,
                psi_axis_hat=self.lcfs.psi_axis_hat,
                psi_boundary_hat=self.lcfs.psi_boundary_hat,
                eta=eta,
                curve_point_count=canonical_curve_points,
                ray_count=self.case.geometry.ray_count,
            )
        return self._matching_cache[key]

    def evaluate(
        self,
        *,
        scan: str,
        value: float | int | str,
        integration_NR: int | None = None,
        integration_NZ: int | None = None,
        eta: float | None = None,
        matching_point_count: int | None = None,
        canonical_curve_points: int | None = None,
        green_epsilon_hat2: float | None = None,
    ) -> ConvergenceRow:
        started = time.perf_counter()
        integration_NR = (
            self.case.integration.grid.NR if integration_NR is None else integration_NR
        )
        integration_NZ = (
            self.case.integration.grid.NZ if integration_NZ is None else integration_NZ
        )
        eta = self.case.geometry.matching_eta if eta is None else eta
        matching_point_count = (
            self.case.geometry.matching_point_count
            if matching_point_count is None
            else matching_point_count
        )
        canonical_curve_points = (
            self.case.geometry.canonical_curve_points
            if canonical_curve_points is None
            else canonical_curve_points
        )
        epsilon = (
            self.case.integration.green_epsilon_hat2
            if green_epsilon_hat2 is None
            else green_epsilon_hat2
        )
        if matching_point_count < len(self.case.current_groups):
            raise ValueError("convergence matching-point count is below unknown count")
        source = self._source(integration_NR, integration_NZ)
        matching = self._matching(eta, canonical_curve_points)
        fit_curve = resample_closed_curve(matching.ray_curve, matching_point_count)
        fit_R = fit_curve.points_hat[:, 0]
        fit_Z = fit_curve.points_hat[:, 1]
        plasma_fit = plasma_flux_at_points(
            source,
            fit_R,
            fit_Z,
            epsilon_hat2=epsilon,
            chunk_size=self.case.integration.chunk_size,
        )
        matrix = unit_response_matrix(
            fit_R,
            fit_Z,
            self.case.filaments,
            self.case.current_groups,
        )
        flux_span = self.lcfs.psi_boundary_hat - self.lcfs.psi_axis_hat
        solution = solve_pf_currents(
            matrix,
            matching_rhs(matching.psi_match_hat, plasma_fit),
            flux_span_hat=flux_span,
            condition_warning=self.case.solver.pf_condition_warning,
            condition_failure=self.case.solver.pf_condition_failure,
            relative_residual_failure=self.case.solver.pf_relative_residual_failure,
        )
        holdout = evaluate_surface_flux(
            "matching_surface_holdout",
            matching.ray_curve,
            target_hat=matching.psi_match_hat,
            flux_span_hat=flux_span,
            source=source,
            filaments=self.case.filaments,
            groups=self.case.current_groups,
            currents_hat=solution.currents_hat,
            epsilon_hat2=epsilon,
            chunk_size=self.case.integration.chunk_size,
        )
        lcfs_validation = evaluate_surface_flux(
            "lcfs",
            self.lcfs.exact_curve,
            target_hat=self.lcfs.psi_boundary_hat,
            flux_span_hat=flux_span,
            source=source,
            filaments=self.case.filaments,
            groups=self.case.current_groups,
            currents_hat=solution.currents_hat,
            epsilon_hat2=epsilon,
            chunk_size=self.case.integration.chunk_size,
        )
        output = self.case.output_grid
        diagnostic_grid = GridSpec(
            output.R_min_hat,
            output.R_max_hat,
            output.Z_min_hat,
            output.Z_max_hat,
            11,
            9,
        )
        components = compute_flux_components(
            self.case.problem,
            self.coefficients,
            source,
            self.case.filaments,
            self.case.current_groups,
            solution.currents_hat,
            self.lcfs.exact_curve,
            diagnostic_grid,
            epsilon_hat2=epsilon,
            chunk_size=self.case.integration.chunk_size,
        )
        errors = list(solution.errors)
        if holdout.maximum_relative_to_span > self.case.solver.surface_max_relative_failure:
            errors.append("matching holdout exceeds configured surface threshold")
        if lcfs_validation.maximum_relative_to_span > self.case.solver.surface_max_relative_failure:
            errors.append("LCFS validation exceeds configured surface threshold")
        success = not errors
        warnings = tuple(dict.fromkeys(solution.warnings))
        status = (
            "success_with_warnings"
            if success and warnings
            else "success"
            if success
            else "failed_numerics"
        )
        return ConvergenceRow(
            scan=scan,
            value=value,
            integration_NR=integration_NR,
            integration_NZ=integration_NZ,
            eta=eta,
            matching_point_count=matching_point_count,
            canonical_curve_points=canonical_curve_points,
            green_epsilon_hat2=epsilon,
            coefficients_hat=tuple(float(item) for item in self.coefficients.coefficients_hat),
            plasma_current_hat=source.plasma_current_hat,
            plasma_area_hat2=source.plasma_area_hat2,
            pf_currents_hat=tuple(float(item) for item in solution.currents_hat),
            matrix_rank=solution.matrix_rank,
            condition_number=solution.condition_number,
            fit_relative_residual=solution.relative_residual,
            fit_maximum_error_hat=solution.maximum_matching_error,
            matching_maximum_relative_to_span=holdout.maximum_relative_to_span,
            lcfs_maximum_relative_to_span=lcfs_validation.maximum_relative_to_span,
            lcfs_area_hat2=abs(signed_area(self.lcfs.exact_curve.points_hat)),
            lcfs_perimeter_hat=perimeter(self.lcfs.exact_curve.points_hat),
            matching_area_hat2=abs(signed_area(matching.ray_curve.points_hat)),
            contour_ray_maximum_distance_hat=matching.comparison.maximum_bidirectional_distance_hat,
            total_flux_minimum_hat=float(np.min(components.psi_total_hat)),
            total_flux_maximum_hat=float(np.max(components.psi_total_hat)),
            total_flux_mean_hat=float(np.mean(components.psi_total_hat)),
            interior_maximum_error_hat=components.maximum_interior_analytic_error_hat,
            elapsed_time_s=time.perf_counter() - started,
            success=success,
            status=status,
            warnings=warnings,
            errors=tuple(dict.fromkeys(errors)),
        )


def _series_mapping(
    rows: list[ConvergenceRow],
    *,
    reference_index: int = -1,
    comparison_index: int = -2,
    thresholds: dict[str, float],
    compare_all_rows: bool = False,
) -> dict:
    reference = rows[reference_index]
    reference_currents = np.asarray(reference.pf_currents_hat)
    reference_coefficients = np.asarray(reference.coefficients_hat)
    enriched = []
    for row in rows:
        mapping = row.mapping()
        currents = np.asarray(row.pf_currents_hat)
        coefficients = np.asarray(row.coefficients_hat)
        mapping["change_from_reference"] = {
            "coefficient_maximum_absolute": float(
                np.max(np.abs(coefficients - reference_coefficients))
            ),
            "plasma_current_absolute": abs(
                row.plasma_current_hat - reference.plasma_current_hat
            ),
            "plasma_current_relative": abs(
                row.plasma_current_hat - reference.plasma_current_hat
            )
            / max(abs(reference.plasma_current_hat), np.finfo(float).tiny),
            "pf_current_l2_absolute": float(np.linalg.norm(currents - reference_currents)),
            "pf_current_l2_relative": float(
                np.linalg.norm(currents - reference_currents)
                / max(np.linalg.norm(reference_currents), np.finfo(float).tiny)
            ),
            "lcfs_area_absolute": abs(row.lcfs_area_hat2 - reference.lcfs_area_hat2),
            "matching_area_absolute": abs(
                row.matching_area_hat2 - reference.matching_area_hat2
            ),
        }
        enriched.append(mapping)
    compared = enriched if compare_all_rows else [enriched[comparison_index]]
    observed = {
        metric: max(item["change_from_reference"][metric] for item in compared)
        for metric in thresholds
    }
    converged = all(observed[metric] <= threshold for metric, threshold in thresholds.items())
    return {
        "reference_value": reference.value,
        "all_success": all(row.success for row in rows),
        "converged": converged,
        "convergence_criteria": thresholds,
        "observed_change": observed,
        "comparison_values": [item["value"] for item in compared],
        "rows": enriched,
    }


def run_standard_convergence(case: ReferenceCase) -> dict:
    started = time.perf_counter()
    runner = ConvergenceRunner(case)
    integration_rows = [
        runner.evaluate(
            scan="integration_grid",
            value=f"{count}x{count}",
            integration_NR=count,
            integration_NZ=count,
        )
        for count in (50, 100, 200)
    ]
    eta_values = (1.0e-2, 1.0e-3, 1.0e-4, 1.0e-5, 1.0e-6)
    eta_rows = [runner.evaluate(scan="eta", value=eta, eta=eta) for eta in eta_values]
    matching_values = (14, 28, 50, 100, 200)
    matching_rows = [
        runner.evaluate(
            scan="matching_point_count",
            value=count,
            matching_point_count=count,
        )
        for count in matching_values
    ]
    contour_values = (128, 256, 512, 720)
    contour_rows = [
        runner.evaluate(
            scan="canonical_curve_points",
            value=count,
            canonical_curve_points=count,
        )
        for count in contour_values
    ]
    epsilon_values = (0.0, 1.0e-14, 1.0e-12, 1.0e-10, 1.0e-8)
    epsilon_rows = [
        runner.evaluate(
            scan="green_epsilon_hat2",
            value=epsilon,
            green_epsilon_hat2=epsilon,
        )
        for epsilon in epsilon_values
    ]
    report = {
        "format_version": case.format_version,
        **_provenance(),
        "model": case.model,
        "case_id": case.case_id,
        "input_sha256": case.input_sha256,
        "elapsed_time_s": time.perf_counter() - started,
        "scan_order": [
            "integration_grid",
            "eta",
            "matching_point_count",
            "canonical_curve_points",
            "green_epsilon_hat2",
        ],
        "integration_grid": _series_mapping(
            integration_rows,
            thresholds={
                "plasma_current_relative": 5.0e-4,
                "pf_current_l2_relative": 5.0e-2,
            },
        ),
        "eta": _series_mapping(
            eta_rows,
            thresholds={"pf_current_l2_relative": 5.0e-3},
        ),
        "matching_point_count": _series_mapping(
            matching_rows,
            thresholds={"pf_current_l2_relative": 1.0e-2},
        ),
        "canonical_curve_points": _series_mapping(
            contour_rows,
            thresholds={
                "pf_current_l2_relative": 1.0e-10,
                "matching_area_absolute": 1.0e-10,
            },
        ),
        "green_epsilon_hat2": _series_mapping(
            epsilon_rows,
            reference_index=2,
            thresholds={"pf_current_l2_relative": 1.0e-3},
            compare_all_rows=True,
        ),
    }
    report["success"] = all(
        report[key]["all_success"] and report[key]["converged"]
        for key in report["scan_order"]
    )
    return report


def run_custom_series(
    case: ReferenceCase,
    variants: Iterable[dict],
) -> list[ConvergenceRow]:
    runner = ConvergenceRunner(case)
    return [runner.evaluate(**variant) for variant in variants]
