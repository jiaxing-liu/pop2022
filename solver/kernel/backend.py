"""Adapter from v1 Kernel operations to the accepted scientific modules."""

from __future__ import annotations

import csv
from dataclasses import dataclass, fields, is_dataclass
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from solver.free_boundary.domain import SupportedCurrentDomain, load_supported_domain
from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.nonlinear import FreeBoundarySolver, compare_anchor_bridge
from solver.free_boundary.qualified_response import (
    QualifiedResponseEngine,
    exact_observables,
)
from solver.geqdsk.config import config_from_mapping
from solver.geqdsk.output import write_geqdsk_outputs
from solver.geqdsk.free_boundary import (
    build_free_boundary_geqdsk,
    write_free_boundary_geqdsk_outputs,
)
from solver.geqdsk.writer import serialize_geqdsk
from solver.geqdsk.validation import GEQDSKBuildResult, build_geqdsk
from solver.kernel.contracts import ContractError, OperationOutcome
from solver.kernel.physical_export import resolve_physical_export
from solver.reference.contour_geometry import perimeter, signed_area, without_duplicate_endpoint
from solver.reference.forward_solver import ForwardEquilibrium, solve_forward_equilibrium
from solver.reference.io import case_from_mapping, load_case
from solver.reference.output import write_forward_outputs
from solver.response.exact_anchor import exact_preview_anchor
from solver.response.anchor import anchor_from_forward
from solver.response.output import write_preview_outputs
from solver.response.preview import FrozenSourcePreviewEngine


@dataclass(frozen=True)
class KernelResources:
    repository: Path
    canonical_case: Path
    domain_certificate: Path
    qualification_report: Path
    external_geqdsk_validation: Path
    target_design_geqdsk_config: Path

    @classmethod
    def defaults(cls, repository: str | Path | None = None) -> "KernelResources":
        root = (
            Path(repository).resolve()
            if repository is not None
            else Path(__file__).resolve().parents[2]
        )
        return cls(
            repository=root,
            canonical_case=root / "reference/inputs/symmetric_baseline.json",
            domain_certificate=root
            / "reference/expected_outputs/supported_current_domain.json",
            qualification_report=root
            / "reference/expected_outputs/free_boundary_m6_qualification.json",
            external_geqdsk_validation=root
            / "reference/expected_outputs/free_boundary_m6_geqdsk_validation/validation.json",
            target_design_geqdsk_config=root
            / "reference/inputs/target_design_geqdsk_physical_scale.json",
        )

    def _validate(self, *paths: Path) -> None:
        repository = self.repository.resolve()
        if not repository.is_dir():
            raise ValueError("kernel_unavailable:trusted_repository_missing")
        for path in paths:
            resolved = path.resolve()
            try:
                resolved.relative_to(repository)
            except ValueError as error:
                raise ValueError("kernel_unavailable:trusted_resource_escape") from error
            if not resolved.is_file():
                raise ValueError("kernel_unavailable:trusted_resource_missing")

    def validate_exact(self) -> None:
        self._validate(self.canonical_case, self.domain_certificate)

    def validate_geqdsk(self) -> None:
        self._validate(
            self.canonical_case,
            self.domain_certificate,
            self.qualification_report,
            self.external_geqdsk_validation,
        )

    def validate_target_design_geqdsk(self) -> None:
        self._validate(self.target_design_geqdsk_config)


def _jsonify(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return {field.name: _jsonify(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, Mapping):
        return {str(key): _jsonify(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_jsonify(item) for item in value]
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    raise TypeError(f"cannot expose Kernel value {type(value).__name__}")


def _critical(point: Any) -> dict[str, Any]:
    return {
        "id": getattr(point, "id", None),
        "classification": point.classification,
        "R_hat": float(point.R_hat),
        "Z_hat": float(point.Z_hat),
        "psi_hat": float(point.psi_hat),
        "gradient_norm": float(point.gradient_norm),
    }


def _hat_grid_spec(grid: Any) -> dict[str, Any]:
    return {
        "R_min_hat": float(grid.R_min_hat),
        "R_max_hat": float(grid.R_max_hat),
        "Z_min_hat": float(grid.Z_min_hat),
        "Z_max_hat": float(grid.Z_max_hat),
        "NR": int(grid.NR),
        "NZ": int(grid.NZ),
    }


def _frozen_forward_configuration(case: Any) -> dict[str, Any]:
    """Expose accepted numerical settings without making them editable."""

    solver = case.solver
    return {
        "geometry": {
            "contour_grid": _hat_grid_spec(case.geometry.contour_grid),
            "matching_point_mode": case.geometry.matching_point_mode,
            "canonical_curve_points": case.geometry.canonical_curve_points,
            "ray_count": case.geometry.ray_count,
            "lcfs_guide_eta": case.geometry.lcfs_guide_eta,
        },
        "integration": {
            "grid": _hat_grid_spec(case.integration.grid),
            "quadrature": case.integration.quadrature,
            "green_epsilon_hat2": case.integration.green_epsilon_hat2,
            "chunk_size": case.integration.chunk_size,
        },
        "output_grid": _hat_grid_spec(case.output_grid),
        "solver": {
            "sympy_digits": solver.sympy_digits,
            "coefficient_condition_warning": solver.coefficient_condition_warning,
            "coefficient_condition_failure": solver.coefficient_condition_failure,
            "coefficient_relative_residual_failure": (
                solver.coefficient_relative_residual_failure
            ),
            "coefficient_agreement_absolute_failure": (
                solver.coefficient_agreement_absolute_failure
            ),
            "pf_condition_warning": solver.pf_condition_warning,
            "pf_condition_failure": solver.pf_condition_failure,
            "pf_relative_residual_failure": solver.pf_relative_residual_failure,
            "critical_gradient_failure": solver.critical_gradient_failure,
            "surface_max_relative_failure": solver.surface_max_relative_failure,
        },
    }


def _response_jacobian_data(jacobian: Any) -> dict[str, Any]:
    data = _jsonify(jacobian)
    implicit = np.asarray(jacobian.implicit_hat_per_current, dtype=np.float64)
    analytic = np.asarray(jacobian.analytic_mask, dtype=bool)
    allowed_missing = np.broadcast_to((~analytic)[:, None], implicit.shape)
    finite = np.isfinite(implicit)
    if np.any(np.isinf(implicit)) or np.any((~finite) & (~allowed_missing)):
        raise ValueError(
            "nonfinite_response:analytic Jacobian entries contain nonfinite values"
        )
    data["implicit_hat_per_current"] = [
        [None if not finite[row, column] else float(implicit[row, column])
         for column in range(implicit.shape[1])]
        for row in range(implicit.shape[0])
    ]
    return data


def _stable_status(value: str, *, fallback: str = "failed_validation") -> str:
    prefix = value.split(":", 1)[0]
    if prefix and prefix[0].isalpha() and all(
        character.islower() or character.isdigit() or character == "_"
        for character in prefix
    ) and len(prefix) <= 64:
        return prefix
    return fallback


def _failed(
    model: str,
    status: str,
    errors: tuple[str, ...] | list[str],
    *,
    warnings: tuple[str, ...] | list[str] = (),
    provenance: Mapping[str, Any] | None = None,
) -> OperationOutcome:
    messages = tuple(str(value) for value in errors) or (status,)
    return OperationOutcome(
        model=model,
        success=False,
        status=_stable_status(status),
        is_equilibrium=False,
        geqdsk_export_allowed=False,
        qualification_status="failed",
        provenance={} if provenance is None else dict(provenance),
        data={},
        warnings=tuple(str(value) for value in warnings),
        errors=messages,
        artifact_writer=None,
    )


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def _write_csv(path: Path, fieldnames: list[str], rows: list[Mapping[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _exact_data(state: Any) -> dict[str, Any]:
    boundary = without_duplicate_endpoint(state.topology.boundary.curve.points_hat)
    return {
        "case_id": state.case_id,
        "state_id": state.state_id,
        "group_ids": list(state.group_ids),
        "currents_hat": state.currents_hat.tolist(),
        "source_parameters_hat": {"a_hat": state.a_hat, "b_hat": state.b_hat},
        "observables": dict(exact_observables(state)),
        "critical_points": {
            "magnetic_axis": _critical(state.topology.axis),
            "x_points": [_critical(point) for point in state.topology.x_points],
            "limiting_x_point_index": state.topology.limiting_x_point_index,
        },
        "lcfs": {
            "orientation": state.topology.boundary.curve.orientation,
            "points_hat": boundary.tolist(),
            "psi_boundary_hat": state.topology.boundary.psi_boundary_hat,
        },
        "grid": {
            "axis_order": ["Z", "R"],
            "shape": [len(state.Z_hat), len(state.R_hat)],
            "R_hat": state.R_hat.tolist(),
            "Z_hat": state.Z_hat.tolist(),
            "psi_plasma_hat": state.psi_plasma_hat.tolist(),
            "psi_coils_hat": state.psi_coils_hat.tolist(),
            "psi_total_hat": state.psi_total_hat.tolist(),
        },
        "diagnostics": {
            "nonlinear_relative_update": state.diagnostics.nonlinear_relative_update,
            "pde_relative_residual": state.diagnostics.pde_relative_residual,
            "green_boundary_relative_residual": (
                state.diagnostics.green_boundary_relative_residual
            ),
            "boundary_cache_relative_error": (
                state.diagnostics.boundary_cache_relative_error
            ),
            "current_relative_error": state.diagnostics.current_relative_error,
            "plasma_current_hat": state.plasma_current_hat,
            "plasma_current_target_hat": state.plasma_current_target_hat,
        },
    }


def _write_exact_files(root: Path, state: Any, data: Mapping[str, Any]) -> None:
    directory = root / "exact"
    directory.mkdir(parents=True, exist_ok=False)
    _write_json(directory / "result.json", data)
    np.savez_compressed(
        directory / "equilibrium_grid.npz",
        R_hat=state.R_hat,
        Z_hat=state.Z_hat,
        psi_plasma_hat=state.psi_plasma_hat,
        psi_coils_hat=state.psi_coils_hat,
        psi_total_hat=state.psi_total_hat,
    )
    boundary = without_duplicate_endpoint(state.topology.boundary.curve.points_hat)
    _write_csv(
        directory / "lcfs.csv",
        ["index", "R_hat", "Z_hat"],
        [
            {"index": index, "R_hat": float(point[0]), "Z_hat": float(point[1])}
            for index, point in enumerate(boundary)
        ],
    )
    criticals = (state.topology.axis, *state.topology.x_points)
    _write_csv(
        directory / "critical_points.csv",
        ["id", "classification", "limiting", "R_hat", "Z_hat", "psi_hat"],
        [
            {
                "id": point.id,
                "classification": point.classification,
                "limiting": point.id == f"x{state.topology.limiting_x_point_index}",
                "R_hat": point.R_hat,
                "Z_hat": point.Z_hat,
                "psi_hat": point.psi_hat,
            }
            for point in criticals
        ],
    )
    _write_csv(
        directory / "coil_currents.csv",
        ["group_id", "current_hat"],
        [
            {"group_id": group, "current_hat": current}
            for group, current in zip(state.group_ids, state.currents_hat, strict=True)
        ],
    )


class ScientificBackend:
    """Lazy owner of accepted scientific state; it has no service concerns."""

    def __init__(
        self,
        resources: KernelResources | None = None,
        *,
        forward: Any | None = None,
        invariant: Any | None = None,
        solver: Any | None = None,
        anchor: Any | None = None,
        bridge: Any | None = None,
    ) -> None:
        self.resources = resources or KernelResources.defaults()
        self._forward = forward
        self._invariant = invariant
        self._solver = solver
        self._anchor = anchor
        self._bridge = bridge
        self._domain: SupportedCurrentDomain | None = None
        self._exact_engine: QualifiedResponseEngine | None = None
        self._preview_engine: FrozenSourcePreviewEngine | None = None

    @property
    def prepared(self) -> bool:
        return self._exact_engine is not None and self._preview_engine is not None

    def _load_domain(self) -> SupportedCurrentDomain:
        if self._domain is None:
            self.resources.validate_exact()
            self._domain = load_supported_domain(self.resources.domain_certificate)
        return self._domain

    def _prepare(self) -> None:
        if self.prepared:
            return
        domain = self._load_domain()
        if self._forward is None:
            self._forward = solve_forward_equilibrium(load_case(self.resources.canonical_case))
        if not self._forward.success:
            raise ValueError(f"kernel_unavailable:forward:{self._forward.errors}")
        if self._invariant is None:
            self._invariant = compute_anchor_current(self._forward)
        if not self._invariant.success:
            raise ValueError(f"kernel_unavailable:invariant:{self._invariant.errors}")
        if self._solver is None:
            self._solver = FreeBoundarySolver(
                self._forward,
                self._invariant,
                axis_pressure_target_hat=0.00012338151786210893,
                boundary_pressure_hat=0.0,
                boundary_f_hat=1.0,
            )
        if self._anchor is None:
            self._anchor = self._solver.solve_anchor()
        if not self._anchor.success:
            raise ValueError(f"kernel_unavailable:anchor:{self._anchor.errors}")
        if self._anchor.state_id != domain.exact_anchor_id:
            raise ValueError("kernel_unavailable:anchor_identity_mismatch")
        if self._bridge is None:
            self._bridge = compare_anchor_bridge(self._solver, self._anchor)
        if not self._bridge.success:
            raise ValueError(f"kernel_unavailable:bridge:{self._bridge.errors}")
        self._exact_engine = QualifiedResponseEngine(
            self._solver, self._anchor, self.resources.domain_certificate
        )
        preview_anchor = exact_preview_anchor(
            self._solver, self._anchor, self.resources.domain_certificate
        )
        self._preview_engine = FrozenSourcePreviewEngine(preview_anchor)

    @property
    def domain(self) -> SupportedCurrentDomain:
        return self._load_domain()

    def _check_identity(self, payload: Mapping[str, Any]) -> None:
        domain = self._load_domain()
        if payload["domain_certificate_id"] != domain.certificate_id:
            raise ContractError(
                "certificate_mismatch", "request domain certificate ID is not active"
            )
        if payload["exact_anchor_id"] != domain.exact_anchor_id:
            raise ContractError("anchor_mismatch", "request exact anchor ID is not active")
        self._prepare()

    def execute(self, operation: str, payload: Mapping[str, Any]) -> OperationOutcome:
        if operation == "forward":
            return self._forward_operation(payload)
        if operation == "preview":
            return self._preview_operation(payload)
        if operation == "exact":
            return self._exact_operation(payload)
        if operation == "exact_geqdsk":
            return self._exact_geqdsk_operation(payload)
        if operation == "experimental_exact":
            return self._experimental_exact_operation(payload)
        raise ContractError("unsupported_operation", f"unsupported backend operation {operation}")

    def _forward_operation(self, payload: Mapping[str, Any]) -> OperationOutcome:
        case_mapping = payload["case"]
        raw = json.dumps(
            case_mapping, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        case = case_from_mapping(case_mapping, raw_bytes=raw)
        result: ForwardEquilibrium = solve_forward_equilibrium(case)
        provenance = {"case_id": case.case_id, "input_sha256": case.input_sha256}
        if not result.success:
            return _failed(
                case.model,
                result.status,
                list(result.errors),
                warnings=list(result.warnings),
                provenance=provenance,
            )
        geqdsk_build: GEQDSKBuildResult | None = None
        geqdsk_config = None
        physical_export_summary: dict[str, Any] | None = None
        if "physical_config" in payload:
            config_mapping = payload["physical_config"]
            config_raw = json.dumps(
                config_mapping,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
            geqdsk_config = config_from_mapping(
                config_mapping,
                raw_bytes=config_raw,
            )
            provenance["physical_config_sha256"] = geqdsk_config.config_sha256
            geqdsk_build = build_geqdsk(result, geqdsk_config)
            if not geqdsk_build.success:
                return _failed(
                    case.model,
                    geqdsk_build.status,
                    list(geqdsk_build.errors),
                    warnings=list(
                        dict.fromkeys((*result.warnings, *geqdsk_build.warnings))
                    ),
                    provenance=provenance,
                )
        elif "physical_export" in payload:
            self.resources.validate_target_design_geqdsk()
            request_mapping = payload["physical_export"]
            _, geqdsk_config, physical_export_summary = resolve_physical_export(
                result,
                request_mapping,
                template_path=self.resources.target_design_geqdsk_config,
            )
            provenance["physical_export_request_sha256"] = physical_export_summary[
                "physical_export_request_sha256"
            ]
            provenance["physical_config_sha256"] = geqdsk_config.config_sha256
            geqdsk_build = build_geqdsk(result, geqdsk_config)
            if not geqdsk_build.success:
                return _failed(
                    case.model,
                    geqdsk_build.status,
                    list(geqdsk_build.errors),
                    warnings=list(
                        dict.fromkeys((*result.warnings, *geqdsk_build.warnings))
                    ),
                    provenance=provenance,
                )
        components = result.flux_components
        response_baseline_warning: str | None = None
        try:
            response_preview = FrozenSourcePreviewEngine(anchor_from_forward(result))
            response_baseline: dict[str, Any] = {
                "available": True,
                "anchor_id": response_preview.anchor.anchor_id,
                "group_ids": list(response_preview.group_ids),
                "baseline_currents_hat": result.pf_solution.currents_hat.tolist(),
                "per_group_scale_hat": response_preview.per_group_trust_radii_hat.tolist(),
                "qualified_normalized_radius": (
                    self.domain.normalized_radius
                    if case.case_id == self.domain.case_id
                    and tuple(response_preview.group_ids) == self.domain.group_ids
                    else 0.0
                ),
            }
        except ValueError as error:
            response_baseline_warning = (
                "PF response baseline is unavailable: " + str(error)
            )
            response_baseline = {
                "available": False,
                "anchor_id": None,
                "group_ids": [group.id for group in case.current_groups],
                "baseline_currents_hat": result.pf_solution.currents_hat.tolist(),
                "per_group_scale_hat": [],
                "qualified_normalized_radius": 0.0,
            }
        lcfs = without_duplicate_endpoint(result.lcfs.exact_curve.points_hat)
        matching = without_duplicate_endpoint(result.matching_surface.ray_curve.points_hat)
        data = {
            "case_id": case.case_id,
            "coefficients_hat": result.coefficient_numpy.coefficients_hat.tolist(),
            "pf_currents_hat": {
                group.id: float(current)
                for group, current in zip(
                    case.current_groups, result.pf_solution.currents_hat, strict=True
                )
            },
            "critical_points": {
                "magnetic_axis": _critical(result.axis_diagnostics),
                "x_points": [_critical(point) for point in result.x_point_diagnostics],
                "limiting_x_point_index": case.problem.limiting_x_point_index,
            },
            "geometry": {
                "lcfs_points_hat": lcfs.tolist(),
                "matching_surface_points_hat": matching.tolist(),
                "matching_points_hat": result.matching_points.points_hat.tolist(),
                "psi_axis_hat": result.lcfs.psi_axis_hat,
                "psi_boundary_hat": result.lcfs.psi_boundary_hat,
                "psi_match_hat": result.matching_surface.psi_match_hat,
            },
            "grid": {
                "axis_order": ["Z", "R"],
                "shape": [components.spec.NZ, components.spec.NR],
                "R_hat": components.R_hat.tolist(),
                "Z_hat": components.Z_hat.tolist(),
                "psi_plasma_hat": components.psi_plasma_hat.tolist(),
                "psi_coils_hat": components.psi_coils_hat.tolist(),
                "psi_total_hat": components.psi_total_hat.tolist(),
            },
            "diagnostics": {
                "matrix_rank": result.pf_solution.matrix_rank,
                "condition_number": result.pf_solution.condition_number,
                "relative_residual": result.pf_solution.relative_residual,
                "maximum_matching_error_hat": result.matching_validation.maximum_error_hat,
                "lcfs_flux_error_hat": result.lcfs_validation.maximum_error_hat,
                "maximum_decomposition_error_hat": components.maximum_decomposition_error_hat,
            },
            "numerics": {
                "matching_point_count": len(result.matching_points.points_hat),
                "coil_unknown_count": len(case.current_groups),
                "matching_eta": result.matching_surface.eta,
                "matching_point_mode": case.geometry.matching_point_mode,
                "pf_method": result.pf_solution.method,
                "response_matrix_shape": list(result.pf_solution.response_matrix.shape),
                "singular_values": result.pf_solution.singular_values.tolist(),
                "rank_tolerance": result.pf_solution.rank_tolerance,
                "fit_residual_norm": result.pf_solution.residual_norm,
                "fit_relative_residual": result.pf_solution.relative_residual,
                "fit_maximum_error_hat": result.pf_solution.maximum_matching_error,
                "fit_rms_error_hat": result.pf_solution.rms_matching_error,
                "holdout_maximum_error_hat": result.matching_validation.maximum_error_hat,
                "holdout_rms_error_hat": result.matching_validation.rms_error_hat,
                "holdout_relative_error": result.matching_validation.maximum_relative_to_span,
                "current_vector_norm_hat": float(np.linalg.norm(result.pf_solution.currents_hat)),
                "coefficient_matrix_rank": result.coefficient_numpy.matrix_rank,
                "coefficient_condition_number": result.coefficient_numpy.condition_number,
                "coefficient_singular_values": result.coefficient_numpy.singular_values.tolist(),
                "coefficient_maximum_residual_hat": result.coefficient_numpy.max_abs_residual,
                "coefficient_independent_maximum_difference_hat": result.maximum_coefficient_difference_hat,
                "green_epsilon_hat2": case.integration.green_epsilon_hat2,
                "integration_grid_shape": [case.integration.grid.NZ, case.integration.grid.NR],
                "contour_grid_shape": [case.geometry.contour_grid.NZ, case.geometry.contour_grid.NR],
                "output_grid_shape": [case.output_grid.NZ, case.output_grid.NR],
                "canonical_curve_points": case.geometry.canonical_curve_points,
                "ray_count": case.geometry.ray_count,
                "frozen_configuration": _frozen_forward_configuration(case),
            },
            "summary": {
                "plasma_current_hat": result.plasma_source.plasma_current_hat,
                "plasma_area_hat2": result.plasma_source.plasma_area_hat2,
                "plasma_source_point_count": len(result.plasma_source.R_hat),
                "lcfs_area_hat2": abs(signed_area(result.lcfs.exact_curve.points_hat)),
                "lcfs_perimeter_hat": perimeter(result.lcfs.exact_curve.points_hat),
                "matching_area_hat2": abs(signed_area(result.matching_surface.ray_curve.points_hat)),
                "matching_perimeter_hat": perimeter(result.matching_surface.ray_curve.points_hat),
                "stage_elapsed_time_s": dict(result.stage_elapsed_time_s),
                "maximum_interior_analytic_error_hat": components.maximum_interior_analytic_error_hat,
                "rms_interior_analytic_error_hat": components.rms_interior_analytic_error_hat,
            },
            "physical_export": None,
            "response_baseline": response_baseline,
        }
        if geqdsk_build is not None and geqdsk_config is not None:
            scale = geqdsk_config.scale
            data["physical_export"] = {
                "request": (
                    None
                    if physical_export_summary is None
                    else {
                        key: value
                        for key, value in physical_export_summary.items()
                        if key not in {"resolved_physical_config", "unit_conversion"}
                    }
                ),
                "resolved_physical_config": _jsonify(geqdsk_config.raw_config),
                "physical_config_sha256": geqdsk_config.config_sha256,
                "unit_conversion": scale.summary(),
                "pf_currents_a": {
                    group.id: float(scale.current_to_si(current))
                    for group, current in zip(
                        case.current_groups, result.pf_solution.currents_hat, strict=True
                    )
                },
                "geqdsk": {
                    "NW": geqdsk_build.data.nw,
                    "NH": geqdsk_build.data.nh,
                    "CURRENT_a": geqdsk_build.data.current_a,
                    "SIMAG_wb_per_rad": geqdsk_build.data.simag_wb_per_rad,
                    "SIBRY_wb_per_rad": geqdsk_build.data.sibry_wb_per_rad,
                    "RCENTR_m": geqdsk_build.data.rcentr_m,
                    "BCENTR_t": geqdsk_build.data.bcentr_t,
                    "q_validation_status": geqdsk_build.q_profile.status,
                    "build_status": geqdsk_build.status,
                    "production_ready": False,
                    "external_compatibility_status": geqdsk_build.external_compatibility_status,
                },
                "diagnostics": _jsonify(geqdsk_build.diagnostics),
                "current_diagnostics": {
                    "current_hat": geqdsk_build.current.current_hat,
                    "current_a": geqdsk_build.current.current_a,
                    "normalization_relative_error": geqdsk_build.current.normalization_relative_error,
                    "ampere_current_a": geqdsk_build.current.ampere_current_a,
                    "ampere_relative_error": geqdsk_build.current.ampere_relative_error,
                    "computed_plasma_current_sign": geqdsk_build.current.computed_plasma_current_sign,
                    "declared_plasma_current_sign": geqdsk_build.current.declared_plasma_current_sign,
                    "status": geqdsk_build.current.status,
                },
                "profile_consistency": _jsonify(geqdsk_build.profiles.consistency),
                "q_diagnostics": {
                    "q_axis": geqdsk_build.q_profile.q_axis,
                    "q_boundary": geqdsk_build.q_profile.q_boundary,
                    "boundary_method": geqdsk_build.q_profile.boundary_method,
                    "last_direct_profile_index": geqdsk_build.q_profile.last_direct_profile_index,
                    "maximum_formula_relative_difference": geqdsk_build.q_profile.maximum_formula_relative_difference,
                    "maximum_ray_contour_relative_difference": geqdsk_build.q_profile.maximum_ray_contour_relative_difference,
                    "axis_first_relative_difference": geqdsk_build.q_profile.axis_first_relative_difference,
                    "maximum_adjacent_relative_jump": geqdsk_build.q_profile.maximum_adjacent_relative_jump,
                    "status": geqdsk_build.q_profile.status,
                },
            }

        def writer(root: Path) -> None:
            write_forward_outputs(
                result,
                root / "forward",
                repository=self.resources.repository,
                physical_scale=(
                    None if geqdsk_config is None else geqdsk_config.scale
                ),
            )
            if geqdsk_build is not None and geqdsk_config is not None:
                write_geqdsk_outputs(
                    geqdsk_build,
                    geqdsk_config,
                    root / "experimental_geqdsk/gfile",
                    result_path=None,
                    result_input_sha256=case.input_sha256,
                    repository=self.resources.repository,
                    overwrite=False,
                )

        warnings = list(result.warnings)
        if response_baseline_warning is not None:
            warnings.append(response_baseline_warning)
        if geqdsk_build is not None:
            warnings.extend(geqdsk_build.warnings)
            warnings.append(
                "experimental GEQDSK uses an explicit user-submitted or Kernel-derived SI scale and is not production-ready"
            )
        unique_warnings = tuple(dict.fromkeys(warnings))

        return OperationOutcome(
            model=case.model,
            success=True,
            status=("success_with_warnings" if unique_warnings else result.status),
            is_equilibrium=True,
            geqdsk_export_allowed=False,
            qualification_status="numerically_validated_forward_only",
            provenance=provenance,
            data=data,
            warnings=unique_warnings,
            errors=(),
            artifact_writer=writer,
        )

    def _experimental_exact_operation(
        self, payload: Mapping[str, Any]
    ) -> OperationOutcome:
        case_mapping = payload["case"]
        raw = json.dumps(
            case_mapping, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        case = case_from_mapping(case_mapping, raw_bytes=raw)
        group_ids = tuple(group.id for group in case.current_groups)
        deltas = payload["delta_currents_hat"]
        if set(deltas) != set(group_ids) or len(deltas) != len(group_ids):
            raise ContractError(
                "topology_mismatch",
                "experimental current groups do not match the submitted case",
            )
        forward: ForwardEquilibrium = solve_forward_equilibrium(case)
        provenance: dict[str, Any] = {
            "case_id": case.case_id,
            "input_sha256": case.input_sha256,
            "qualification_status": "experimental_unqualified",
        }
        if not forward.success:
            return _failed(
                case.model,
                forward.status,
                list(forward.errors),
                warnings=list(forward.warnings),
                provenance=provenance,
            )
        invariant = compute_anchor_current(
            forward,
            legacy_grid_value_hat=float(forward.plasma_source.plasma_current_hat),
        )
        invariant_refined = False
        refinable_invariant_errors = {
            "area/ray invariant did not converge",
            "Green-theorem invariant did not converge",
            "independent invariant paths disagree",
        }
        if (
            not invariant.success
            and invariant.errors
            and set(invariant.errors) <= refinable_invariant_errors
        ):
            invariant = compute_anchor_current(
                forward,
                ray_counts_a=(1024, 2048, 4096),
                ray_counts_b=(64, 128, 256),
                legacy_grid_value_hat=float(
                    forward.plasma_source.plasma_current_hat
                ),
            )
            invariant_refined = invariant.success
        if not invariant.success:
            return _failed(
                "solovev_free_boundary_fixed_ip_paxis",
                invariant.status,
                list(invariant.errors),
                provenance=provenance,
            )
        pressure_target = float(
            case.problem.a_hat
            * (forward.lcfs.psi_boundary_hat - forward.lcfs.psi_axis_hat)
        )
        solver = FreeBoundarySolver(
            forward,
            invariant,
            axis_pressure_target_hat=pressure_target,
            boundary_pressure_hat=0.0,
            boundary_f_hat=1.0,
        )
        anchor = solver.solve_anchor()
        if not anchor.success:
            return _failed(
                "solovev_free_boundary_fixed_ip_paxis",
                anchor.status,
                list(anchor.errors),
                provenance=provenance,
            )
        bridge = compare_anchor_bridge(solver, anchor)
        provenance.update(
            {
                "forward_anchor_id": solver.forward_anchor_id,
                "exact_anchor_id": anchor.state_id,
                "bridge_status": bridge.status,
            }
        )
        if not bridge.success:
            return _failed(
                "solovev_free_boundary_fixed_ip_paxis",
                bridge.status,
                list(bridge.errors),
                provenance=provenance,
            )
        requested = anchor.currents_hat + np.asarray(
            [float(deltas[group]) for group in group_ids], dtype=np.float64
        )
        result = continue_currents(solver, anchor, requested)
        if not result.success or result.final_state is None:
            return _failed(
                result.model,
                result.status,
                list(result.errors),
                warnings=list(result.warnings),
                provenance=provenance,
            )
        state = result.final_state
        provenance["state_id"] = state.state_id
        data = _exact_data(state)

        def writer(root: Path) -> None:
            _write_exact_files(root, state, data)

        warnings = tuple(
            dict.fromkeys(
                (
                    *forward.warnings,
                    *result.warnings,
                    *(
                        (
                            "continuum current invariant required refined independent quadrature",
                        )
                        if invariant_refined
                        else ()
                    ),
                    "experimental prescribed-current equilibrium; outside the frozen production qualification certificate",
                )
            )
        )
        return OperationOutcome(
            model=result.model,
            success=True,
            status="experimental_exact",
            is_equilibrium=True,
            geqdsk_export_allowed=False,
            qualification_status="experimental_unqualified",
            provenance=provenance,
            data=data,
            warnings=warnings,
            errors=(),
            artifact_writer=writer,
        )

    def _preview_operation(self, payload: Mapping[str, Any]) -> OperationOutcome:
        self._check_identity(payload)
        assert self._preview_engine is not None and self._anchor is not None
        result = self._preview_engine.evaluate(payload["delta_currents_hat"])
        provenance = {
            "case_id": self._anchor.case_id,
            "domain_certificate_id": self.domain.certificate_id,
            "exact_anchor_id": self._anchor.state_id,
            "preview_anchor_id": self._preview_engine.anchor.anchor_id,
        }
        if not result.success:
            return _failed(
                result.model,
                result.status,
                list(result.errors),
                warnings=list(result.warnings),
                provenance=provenance,
            )
        jacobian = None
        if payload["include_response_jacobian"]:
            jacobian = self._preview_engine.response_jacobian()
            if not jacobian.success:
                return _failed(
                    result.model,
                    jacobian.status,
                    list(jacobian.errors),
                    warnings=list(jacobian.warnings),
                    provenance=provenance,
                )
        assert result.axis is not None and result.boundary is not None
        assert result.R_hat is not None and result.Z_hat is not None
        assert result.psi_anchor_hat is not None
        assert result.psi_delta_coils_hat is not None
        assert result.psi_preview_hat is not None
        data = {
            "case_id": result.case_id,
            "group_ids": list(result.group_ids),
            "baseline_currents_hat": result.baseline_currents_hat.tolist(),
            "delta_currents_hat": result.delta_currents_hat.tolist(),
            "currents_hat": result.currents_hat.tolist(),
            "observables": dict(result.observables),
            "critical_points": {
                "magnetic_axis": _critical(result.axis),
                "x_points": [_critical(point) for point in result.x_points],
                "limiting_x_point_index": result.limiting_x_point_index,
            },
            "boundary": {
                "points_hat": without_duplicate_endpoint(
                    result.boundary.curve.points_hat
                ).tolist(),
                "psi_boundary_hat": result.boundary.psi_boundary_hat,
            },
            "grid": {
                "axis_order": ["Z", "R"],
                "shape": [len(result.Z_hat), len(result.R_hat)],
                "R_hat": result.R_hat.tolist(),
                "Z_hat": result.Z_hat.tolist(),
                "psi_anchor_hat": result.psi_anchor_hat.tolist(),
                "psi_delta_coils_hat": result.psi_delta_coils_hat.tolist(),
                "psi_preview_hat": result.psi_preview_hat.tolist(),
            },
            "diagnostics": _jsonify(result.diagnostics),
            "response_jacobian": (
                None if jacobian is None else _response_jacobian_data(jacobian)
            ),
        }

        def writer(root: Path) -> None:
            write_preview_outputs(
                result,
                jacobian,
                root / "preview",
                request_document=None,
            )

        return OperationOutcome(
            model=result.model,
            success=True,
            status=result.status,
            is_equilibrium=False,
            geqdsk_export_allowed=False,
            qualification_status="non_equilibrium_preview",
            provenance=provenance,
            data=data,
            warnings=tuple(result.warnings),
            errors=(),
            artifact_writer=writer,
        )

    def _solve_exact(self, payload: Mapping[str, Any]):
        self._check_identity(payload)
        assert self._exact_engine is not None
        return self._exact_engine.solve(payload["delta_currents_hat"])

    def _exact_operation(self, payload: Mapping[str, Any]) -> OperationOutcome:
        result = self._solve_exact(payload)
        provenance = {
            "domain_certificate_id": result.domain_certificate_id,
            "exact_anchor_id": self.domain.exact_anchor_id,
        }
        if not result.success or result.state is None:
            return _failed(
                result.model,
                result.status,
                list(result.errors),
                warnings=list(result.warnings),
                provenance=provenance,
            )
        data = _exact_data(result.state)
        provenance["state_id"] = result.state.state_id

        def writer(root: Path) -> None:
            _write_exact_files(root, result.state, data)

        return OperationOutcome(
            model=result.model,
            success=True,
            status=result.status,
            is_equilibrium=True,
            geqdsk_export_allowed=True,
            qualification_status=result.qualification_status,
            provenance=provenance,
            data=data,
            warnings=tuple(result.warnings),
            errors=(),
            artifact_writer=writer,
        )

    def _exact_geqdsk_operation(self, payload: Mapping[str, Any]) -> OperationOutcome:
        self.resources.validate_geqdsk()
        result = self._solve_exact(payload)
        provenance = {
            "domain_certificate_id": result.domain_certificate_id,
            "exact_anchor_id": self.domain.exact_anchor_id,
        }
        if not result.success or result.state is None:
            return _failed(
                result.model,
                result.status,
                list(result.errors),
                warnings=list(result.warnings),
                provenance=provenance,
            )
        config_mapping = payload["physical_config"]
        raw = json.dumps(
            config_mapping, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        config = config_from_mapping(config_mapping, raw_bytes=raw)
        build = build_free_boundary_geqdsk(result.state, self.domain, config)
        provenance.update(
            {
                "state_id": result.state.state_id,
                "physical_config_sha256": config.config_sha256,
            }
        )
        if not build.success or not build.production_ready:
            return _failed(
                result.model,
                build.status,
                list(build.errors),
                warnings=list(build.warnings),
                provenance=provenance,
            )
        data = _exact_data(result.state)
        serialized = serialize_geqdsk(build.data).encode("ascii")
        data["geqdsk"] = {
            "gfile_sha256": hashlib.sha256(serialized).hexdigest(),
            "NW": build.data.nw,
            "NH": build.data.nh,
            "CURRENT_a": build.data.current_a,
            "SIMAG_wb_per_rad": build.data.simag_wb_per_rad,
            "SIBRY_wb_per_rad": build.data.sibry_wb_per_rad,
            "q_validation_status": build.q_profile.status,
            "production_ready": build.production_ready,
        }

        def writer(root: Path) -> None:
            _write_exact_files(root, result.state, data)
            write_free_boundary_geqdsk_outputs(
                result.state,
                self.domain,
                build,
                config,
                root / "geqdsk/gfile",
                domain_certificate_path=self.resources.domain_certificate,
                qualification_report_path=self.resources.qualification_report,
                external_validation_path=self.resources.external_geqdsk_validation,
                overwrite=False,
            )

        return OperationOutcome(
            model=result.model,
            success=True,
            status="qualified_exact",
            is_equilibrium=True,
            geqdsk_export_allowed=True,
            qualification_status=result.qualification_status,
            provenance=provenance,
            data=data,
            warnings=tuple(dict.fromkeys((*result.warnings, *build.warnings))),
            errors=(),
            artifact_writer=writer,
        )
