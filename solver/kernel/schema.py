"""Deterministic JSON Schema and transport-only TypeScript generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from solver.kernel.contracts import (
    CAPABILITIES_DATA,
    CONTRACT_VERSION,
    CONVENTIONS,
    KERNEL_VERSION,
    OPERATIONS,
    canonical_json_bytes,
)


SCHEMA_BASE = "https://openfusionlab.com/contracts/kernel/v1"


def _closed(required: list[str], properties: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "required": required,
        "properties": dict(properties),
        "additionalProperties": False,
    }


STRING = {"type": "string"}
NUMBER = {"type": "number"}
INTEGER = {"type": "integer"}
BOOLEAN = {"type": "boolean"}
SHA256 = {"type": "string", "pattern": "^[0-9a-f]{64}$"}
REQUEST_ID = {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$"}


def _definitions() -> dict[str, Any]:
    coordinate = _closed(["R_hat", "Z_hat"], {"R_hat": NUMBER, "Z_hat": NUMBER})
    grid_hat = _closed(
        ["R_min_hat", "R_max_hat", "Z_min_hat", "Z_max_hat", "NR", "NZ"],
        {
            "R_min_hat": NUMBER,
            "R_max_hat": NUMBER,
            "Z_min_hat": NUMBER,
            "Z_max_hat": NUMBER,
            "NR": INTEGER,
            "NZ": INTEGER,
        },
    )
    member = _closed(
        ["filament_id"],
        {"filament_id": STRING, "multiplier": NUMBER},
    )
    filament = _closed(
        ["id", "R_hat", "Z_hat"],
        {"id": STRING, "R_hat": NUMBER, "Z_hat": NUMBER},
    )
    current_group = _closed(
        ["id", "members"],
        {
            "id": STRING,
            "members": {"type": "array", "minItems": 1, "items": member},
        },
    )
    forward_case = _closed(
        [
            "format_version",
            "model",
            "case_id",
            "source",
            "shape",
            "coils",
            "geometry",
            "integration",
            "output_grid",
            "solver",
        ],
        {
            "format_version": STRING,
            "model": {"const": "solovev_fixed_boundary_green_pf"},
            "case_id": STRING,
            "source": _closed(
                ["a_hat", "b_hat"], {"a_hat": NUMBER, "b_hat": NUMBER}
            ),
            "shape": _closed(
                [
                    "family",
                    "basis_indices",
                    "flux_gauge",
                    "magnetic_axis",
                    "x_points",
                    "limiting_x_point_index",
                    "inner_midplane_R_hat",
                    "outer_midplane_R_hat",
                ],
                {
                    "family": STRING,
                    "basis_indices": {
                        "type": "array",
                        "minItems": 1,
                        "items": INTEGER,
                    },
                    "flux_gauge": STRING,
                    "magnetic_axis": coordinate,
                    "x_points": {
                        "type": "array",
                        "minItems": 1,
                        "items": coordinate,
                    },
                    "limiting_x_point_index": INTEGER,
                    "inner_midplane_R_hat": NUMBER,
                    "outer_midplane_R_hat": NUMBER,
                },
            ),
            "coils": _closed(
                ["filaments", "current_groups"],
                {
                    "filaments": {
                        "type": "array",
                        "minItems": 1,
                        "items": filament,
                    },
                    "current_groups": {
                        "type": "array",
                        "minItems": 1,
                        "items": current_group,
                    },
                },
            ),
            "geometry": _closed(
                [
                    "contour_grid",
                    "matching_eta",
                    "matching_point_count",
                    "matching_point_mode",
                    "canonical_curve_points",
                    "ray_count",
                    "lcfs_guide_eta",
                ],
                {
                    "contour_grid": grid_hat,
                    "matching_eta": NUMBER,
                    "matching_point_count": INTEGER,
                    "matching_point_mode": STRING,
                    "canonical_curve_points": INTEGER,
                    "ray_count": INTEGER,
                    "lcfs_guide_eta": NUMBER,
                },
            ),
            "integration": _closed(
                ["grid", "quadrature", "green_epsilon_hat2", "chunk_size"],
                {
                    "grid": grid_hat,
                    "quadrature": STRING,
                    "green_epsilon_hat2": NUMBER,
                    "chunk_size": INTEGER,
                },
            ),
            "output_grid": grid_hat,
            "solver": _closed(
                [
                    "sympy_digits",
                    "coefficient_condition_warning",
                    "coefficient_condition_failure",
                    "coefficient_relative_residual_failure",
                    "coefficient_agreement_absolute_failure",
                    "pf_condition_warning",
                    "pf_condition_failure",
                    "pf_relative_residual_failure",
                    "critical_gradient_failure",
                    "surface_max_relative_failure",
                ],
                {
                    "sympy_digits": INTEGER,
                    "coefficient_condition_warning": NUMBER,
                    "coefficient_condition_failure": NUMBER,
                    "coefficient_relative_residual_failure": NUMBER,
                    "coefficient_agreement_absolute_failure": NUMBER,
                    "pf_condition_warning": NUMBER,
                    "pf_condition_failure": NUMBER,
                    "pf_relative_residual_failure": NUMBER,
                    "critical_gradient_failure": NUMBER,
                    "surface_max_relative_failure": NUMBER,
                },
            ),
        },
    )
    physical_config = _closed(
        [
            "format_version",
            "case_label",
            "reference_major_radius_m",
            "reference_magnetic_field_t",
            "rcentr_m",
            "bcentr_t",
            "toroidal_field_sign",
            "plasma_current_sign",
            "flux_convention",
            "two_pi_convention",
            "pressure",
            "f_profile",
            "grid",
            "limiter",
            "q_profile",
            "validation",
        ],
        {
            "format_version": STRING,
            "case_label": STRING,
            "reference_major_radius_m": NUMBER,
            "reference_magnetic_field_t": NUMBER,
            "rcentr_m": NUMBER,
            "bcentr_t": NUMBER,
            "toroidal_field_sign": {"enum": [-1, 1]},
            "plasma_current_sign": {"enum": [-1, 1]},
            "flux_convention": {"const": "poloidal_flux_wb_per_rad"},
            "two_pi_convention": {
                "const": "psi_equals_poloidal_flux_over_2pi"
            },
            "pressure": _closed(
                ["reference_surface", "reference_pressure_pa", "negative_policy"],
                {
                    "reference_surface": STRING,
                    "reference_pressure_pa": NUMBER,
                    "negative_policy": STRING,
                    "reference_psi_hat": NUMBER,
                },
            ),
            "f_profile": _closed(
                ["reference_surface", "reference_f_m_t", "branch_sign"],
                {
                    "reference_surface": STRING,
                    "reference_f_m_t": NUMBER,
                    "branch_sign": {"enum": [-1, 1]},
                    "reference_psi_hat": NUMBER,
                },
            ),
            "grid": _closed(
                ["R_min_m", "R_max_m", "Z_min_m", "Z_max_m", "NW", "NH"],
                {
                    "R_min_m": NUMBER,
                    "R_max_m": NUMBER,
                    "Z_min_m": NUMBER,
                    "Z_max_m": NUMBER,
                    "NW": INTEGER,
                    "NH": INTEGER,
                },
            ),
            "limiter": _closed(
                ["mode", "points_m"],
                {
                    "mode": {"enum": ["none", "user", "demonstration"]},
                    "points_m": {
                        "type": "array",
                        "items": _closed(
                            ["R_m", "Z_m"], {"R_m": NUMBER, "Z_m": NUMBER}
                        ),
                    },
                },
            ),
            "q_profile": _closed(
                [
                    "ray_count",
                    "ray_bracket_samples",
                    "root_flux_tolerance_hat",
                    "contour_flux_tolerance_hat",
                    "minimum_gradient_hat",
                    "segment_quadrature_order",
                    "contour_point_count",
                    "method_relative_tolerance",
                    "axis_first_relative_tolerance",
                    "maximum_adjacent_relative_jump",
                    "boundary_fit_count",
                    "boundary_extrapolation",
                    "validation_fractions",
                ],
                {
                    "ray_count": INTEGER,
                    "ray_bracket_samples": INTEGER,
                    "root_flux_tolerance_hat": NUMBER,
                    "contour_flux_tolerance_hat": NUMBER,
                    "minimum_gradient_hat": NUMBER,
                    "segment_quadrature_order": INTEGER,
                    "contour_point_count": INTEGER,
                    "method_relative_tolerance": NUMBER,
                    "axis_first_relative_tolerance": NUMBER,
                    "maximum_adjacent_relative_jump": NUMBER,
                    "boundary_fit_count": INTEGER,
                    "boundary_extrapolation": STRING,
                    "validation_fractions": {
                        "type": "array",
                        "items": NUMBER,
                    },
                },
            ),
            "validation": _closed(
                [
                    "maximum_boundary_relative_flux_error",
                    "maximum_axis_relative_flux_error",
                    "maximum_interior_relative_flux_error",
                    "current_normalization_relative_failure",
                    "current_ampere_relative_failure",
                    "f_boundary_relative_tolerance",
                    "profile_derivative_relative_tolerance",
                ],
                {
                    "maximum_boundary_relative_flux_error": NUMBER,
                    "maximum_axis_relative_flux_error": NUMBER,
                    "maximum_interior_relative_flux_error": NUMBER,
                    "current_normalization_relative_failure": NUMBER,
                    "current_ampere_relative_failure": NUMBER,
                    "f_boundary_relative_tolerance": NUMBER,
                    "profile_derivative_relative_tolerance": NUMBER,
                },
            ),
        },
    )
    physical_export = _closed(
        [
            "format_version",
            "scale_mode",
            "reference_major_radius_m",
            "reference_magnetic_field_t",
            "target_plasma_current_a",
            "rcentr_over_r0",
            "bcentr_over_bref",
            "pressure",
            "grid_hat",
            "limiter_hat",
        ],
        {
            "format_version": {"const": "1.0.0"},
            "scale_mode": {"enum": ["reference_field", "target_plasma_current"]},
            "reference_major_radius_m": NUMBER,
            "reference_magnetic_field_t": {"oneOf": [NUMBER, {"type": "null"}]},
            "target_plasma_current_a": {"oneOf": [NUMBER, {"type": "null"}]},
            "rcentr_over_r0": NUMBER,
            "bcentr_over_bref": NUMBER,
            "pressure": _closed(
                ["reference_surface", "reference_pressure_pa", "negative_policy"],
                {
                    "reference_surface": {"enum": ["axis", "boundary"]},
                    "reference_pressure_pa": NUMBER,
                    "negative_policy": {"enum": ["error", "warn_experimental"]},
                },
            ),
            "grid_hat": grid_hat,
            "limiter_hat": _closed(
                ["mode", "points_hat"],
                {
                    "mode": {"enum": ["none", "user"]},
                    "points_hat": {"type": "array", "items": coordinate},
                },
            ),
        },
    )
    return {
        "forward_case": forward_case,
        "physical_config": physical_config,
        "physical_export": physical_export,
        "current_delta": {
            "type": "object",
            "minProperties": 1,
            "additionalProperties": NUMBER,
        },
    }


def request_schema() -> dict[str, Any]:
    definitions = _definitions()

    def envelope(operation: str, payload: dict[str, Any]) -> dict[str, Any]:
        return _closed(
            ["contract_version", "request_id", "operation", "payload"],
            {
                "contract_version": {"const": CONTRACT_VERSION},
                "request_id": REQUEST_ID,
                "operation": {"const": operation},
                "payload": payload,
            },
        )

    identity = {
        "domain_certificate_id": SHA256,
        "exact_anchor_id": SHA256,
        "delta_currents_hat": {"$ref": "#/$defs/current_delta"},
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"{SCHEMA_BASE}/kernel-request.schema.json",
        "title": "OpenFusionLab Kernel request v1",
        "$defs": definitions,
        "oneOf": [
            envelope("capabilities", _closed([], {})),
            envelope(
                "forward",
                _closed(
                    ["case"],
                    {
                        "case": {"$ref": "#/$defs/forward_case"},
                        "physical_config": {
                            "$ref": "#/$defs/physical_config"
                        },
                        "physical_export": {
                            "$ref": "#/$defs/physical_export"
                        },
                    },
                ),
            ),
            envelope(
                "preview",
                _closed(
                    [*identity, "include_response_jacobian"],
                    identity | {"include_response_jacobian": BOOLEAN},
                ),
            ),
            envelope("exact", _closed(list(identity), identity)),
            envelope(
                "exact_geqdsk",
                _closed(
                    [*identity, "physical_config"],
                    identity
                    | {"physical_config": {"$ref": "#/$defs/physical_config"}},
                ),
            ),
            envelope(
                "experimental_exact",
                _closed(
                    ["case", "delta_currents_hat"],
                    {
                        "case": {"$ref": "#/$defs/forward_case"},
                        "delta_currents_hat": {"$ref": "#/$defs/current_delta"},
                    },
                ),
            ),
        ],
    }


def _plain(value: Any) -> Any:
    return json.loads(canonical_json_bytes(value))


def _artifact_descriptor_schema() -> dict[str, Any]:
    return _closed(
        ["relative_path", "media_type", "size_bytes", "sha256"],
        {
            "relative_path": {
                "type": "string",
                "pattern": r"^(?!/)(?!.*//)(?!\.\.?(?:/|$))(?!.*\/\.\.?(?:/|$)).+$",
            },
            "media_type": STRING,
            "size_bytes": {"type": "integer", "minimum": 0},
            "sha256": SHA256,
        },
    )


def _vector(items: Mapping[str, Any] = NUMBER, *, nonempty: bool = False) -> dict[str, Any]:
    value: dict[str, Any] = {"type": "array", "items": dict(items)}
    if nonempty:
        value["minItems"] = 1
    return value


def _matrix(items: Mapping[str, Any] = NUMBER) -> dict[str, Any]:
    return {"type": "array", "items": _vector(items)}


def _point_pair() -> dict[str, Any]:
    return {
        "type": "array",
        "prefixItems": [NUMBER, NUMBER],
        "items": False,
        "minItems": 2,
        "maxItems": 2,
    }


def _critical_point() -> dict[str, Any]:
    return _closed(
        ["id", "classification", "R_hat", "Z_hat", "psi_hat", "gradient_norm"],
        {
            "id": {"oneOf": [STRING, {"type": "null"}]},
            "classification": STRING,
            "R_hat": NUMBER,
            "Z_hat": NUMBER,
            "psi_hat": NUMBER,
            "gradient_norm": NUMBER,
        },
    )


def _critical_points() -> dict[str, Any]:
    return _closed(
        ["magnetic_axis", "x_points", "limiting_x_point_index"],
        {
            "magnetic_axis": _critical_point(),
            "x_points": _vector(_critical_point(), nonempty=True),
            "limiting_x_point_index": INTEGER,
        },
    )


def _flux_grid(field_names: tuple[str, ...]) -> dict[str, Any]:
    properties: dict[str, Any] = {
        "axis_order": {"const": ["Z", "R"]},
        "shape": {
            "type": "array",
            "prefixItems": [INTEGER, INTEGER],
            "items": False,
            "minItems": 2,
            "maxItems": 2,
        },
        "R_hat": _vector(NUMBER, nonempty=True),
        "Z_hat": _vector(NUMBER, nonempty=True),
    }
    properties.update({name: _matrix() for name in field_names})
    return _closed(list(properties), properties)


def _numeric_object() -> dict[str, Any]:
    return {
        "type": "object",
        "minProperties": 1,
        "additionalProperties": NUMBER,
    }


def _forward_data() -> dict[str, Any]:
    hat_grid = _closed(
        ["R_min_hat", "R_max_hat", "Z_min_hat", "Z_max_hat", "NR", "NZ"],
        {
            "R_min_hat": NUMBER,
            "R_max_hat": NUMBER,
            "Z_min_hat": NUMBER,
            "Z_max_hat": NUMBER,
            "NR": INTEGER,
            "NZ": INTEGER,
        },
    )
    frozen_solver_fields = {
        "sympy_digits": INTEGER,
        "coefficient_condition_warning": NUMBER,
        "coefficient_condition_failure": NUMBER,
        "coefficient_relative_residual_failure": NUMBER,
        "coefficient_agreement_absolute_failure": NUMBER,
        "pf_condition_warning": NUMBER,
        "pf_condition_failure": NUMBER,
        "pf_relative_residual_failure": NUMBER,
        "critical_gradient_failure": NUMBER,
        "surface_max_relative_failure": NUMBER,
    }
    frozen_configuration = _closed(
        ["geometry", "integration", "output_grid", "solver"],
        {
            "geometry": _closed(
                [
                    "contour_grid",
                    "matching_point_mode",
                    "canonical_curve_points",
                    "ray_count",
                    "lcfs_guide_eta",
                ],
                {
                    "contour_grid": hat_grid,
                    "matching_point_mode": STRING,
                    "canonical_curve_points": INTEGER,
                    "ray_count": INTEGER,
                    "lcfs_guide_eta": NUMBER,
                },
            ),
            "integration": _closed(
                ["grid", "quadrature", "green_epsilon_hat2", "chunk_size"],
                {
                    "grid": hat_grid,
                    "quadrature": STRING,
                    "green_epsilon_hat2": NUMBER,
                    "chunk_size": INTEGER,
                },
            ),
            "output_grid": hat_grid,
            "solver": _closed(
                list(frozen_solver_fields), frozen_solver_fields
            ),
        },
    )
    geometry = _closed(
        [
            "lcfs_points_hat",
            "matching_surface_points_hat",
            "matching_points_hat",
            "psi_axis_hat",
            "psi_boundary_hat",
            "psi_match_hat",
        ],
        {
            "lcfs_points_hat": _vector(_point_pair(), nonempty=True),
            "matching_surface_points_hat": _vector(_point_pair(), nonempty=True),
            "matching_points_hat": _vector(_point_pair(), nonempty=True),
            "psi_axis_hat": NUMBER,
            "psi_boundary_hat": NUMBER,
            "psi_match_hat": NUMBER,
        },
    )
    diagnostics = _closed(
        [
            "matrix_rank",
            "condition_number",
            "relative_residual",
            "maximum_matching_error_hat",
            "lcfs_flux_error_hat",
            "maximum_decomposition_error_hat",
        ],
        {
            "matrix_rank": INTEGER,
            "condition_number": NUMBER,
            "relative_residual": NUMBER,
            "maximum_matching_error_hat": NUMBER,
            "lcfs_flux_error_hat": NUMBER,
            "maximum_decomposition_error_hat": NUMBER,
        },
    )
    numerics_fields = {
        "matching_point_count": INTEGER,
        "coil_unknown_count": INTEGER,
        "matching_eta": NUMBER,
        "matching_point_mode": STRING,
        "pf_method": STRING,
        "response_matrix_shape": _vector(INTEGER, nonempty=True),
        "singular_values": _vector(NUMBER, nonempty=True),
        "rank_tolerance": NUMBER,
        "fit_residual_norm": NUMBER,
        "fit_relative_residual": NUMBER,
        "fit_maximum_error_hat": NUMBER,
        "fit_rms_error_hat": NUMBER,
        "holdout_maximum_error_hat": NUMBER,
        "holdout_rms_error_hat": NUMBER,
        "holdout_relative_error": NUMBER,
        "current_vector_norm_hat": NUMBER,
        "coefficient_matrix_rank": INTEGER,
        "coefficient_condition_number": NUMBER,
        "coefficient_singular_values": _vector(NUMBER, nonempty=True),
        "coefficient_maximum_residual_hat": NUMBER,
        "coefficient_independent_maximum_difference_hat": NUMBER,
        "green_epsilon_hat2": NUMBER,
        "integration_grid_shape": _vector(INTEGER, nonempty=True),
        "contour_grid_shape": _vector(INTEGER, nonempty=True),
        "output_grid_shape": _vector(INTEGER, nonempty=True),
        "canonical_curve_points": INTEGER,
        "ray_count": INTEGER,
        "frozen_configuration": frozen_configuration,
    }
    summary_fields = {
        "plasma_current_hat": NUMBER,
        "plasma_area_hat2": NUMBER,
        "plasma_source_point_count": INTEGER,
        "lcfs_area_hat2": NUMBER,
        "lcfs_perimeter_hat": NUMBER,
        "matching_area_hat2": NUMBER,
        "matching_perimeter_hat": NUMBER,
        "stage_elapsed_time_s": _numeric_object(),
        "maximum_interior_analytic_error_hat": NUMBER,
        "rms_interior_analytic_error_hat": NUMBER,
    }
    nullable_number = {"oneOf": [NUMBER, {"type": "null"}]}
    export_request = _closed(
        [
            "scale_mode",
            "physical_export_request_sha256",
            "resolved_physical_config_sha256",
            "target_plasma_current_a",
            "calculated_plasma_current_a",
            "plasma_current_hat",
            "current_target_relative_error",
            "rcentr_over_r0",
            "bcentr_over_bref",
        ],
        {
            "scale_mode": STRING,
            "physical_export_request_sha256": SHA256,
            "resolved_physical_config_sha256": SHA256,
            "target_plasma_current_a": nullable_number,
            "calculated_plasma_current_a": NUMBER,
            "plasma_current_hat": NUMBER,
            "current_target_relative_error": nullable_number,
            "rcentr_over_r0": NUMBER,
            "bcentr_over_bref": NUMBER,
        },
    )
    unit_fields = {
        "reference_major_radius_m": NUMBER,
        "reference_magnetic_field_t": NUMBER,
        "mu0_h_per_m": NUMBER,
        "length_scale_m": NUMBER,
        "flux_scale_wb_per_rad": NUMBER,
        "pressure_scale_pa": NUMBER,
        "f_scale_m_t": NUMBER,
        "current_density_scale_a_per_m2": NUMBER,
        "current_scale_a": NUMBER,
        "pprime_scale_pa_per_wb_per_rad": NUMBER,
        "ffprim_scale_t": NUMBER,
        "flux_convention": STRING,
        "two_pi_convention": STRING,
    }
    geqdsk_fields = {
        "NW": INTEGER,
        "NH": INTEGER,
        "CURRENT_a": NUMBER,
        "SIMAG_wb_per_rad": NUMBER,
        "SIBRY_wb_per_rad": NUMBER,
        "RCENTR_m": NUMBER,
        "BCENTR_t": NUMBER,
        "q_validation_status": STRING,
        "build_status": STRING,
        "production_ready": {"const": False},
        "external_compatibility_status": STRING,
    }
    build_diagnostic_fields = {
        "axis_total_flux_error_hat": NUMBER,
        "axis_total_relative_flux_error": NUMBER,
        "boundary_maximum_flux_error_hat": NUMBER,
        "boundary_rms_flux_error_hat": NUMBER,
        "boundary_maximum_relative_flux_error": NUMBER,
        "maximum_interior_flux_error_hat": NUMBER,
        "maximum_interior_relative_flux_error": NUMBER,
        "maximum_decomposition_error_hat": NUMBER,
        "f_boundary_relative_error": NUMBER,
        "pressure_derivative_relative_error": NUMBER,
        "f_derivative_relative_error": NUMBER,
        "lcfs_point_count": INTEGER,
        "lcfs_orientation": STRING,
        "limiter_mode": STRING,
        "limiter_point_count": INTEGER,
        "array_axis_order": _vector(STRING, nonempty=True),
    }
    current_fields = {
        "current_hat": NUMBER,
        "current_a": NUMBER,
        "normalization_relative_error": NUMBER,
        "ampere_current_a": nullable_number,
        "ampere_relative_error": nullable_number,
        "computed_plasma_current_sign": INTEGER,
        "declared_plasma_current_sign": INTEGER,
        "status": STRING,
    }
    profile_fields = {
        "maximum_pressure_reconstruction_error_pa": NUMBER,
        "maximum_f_squared_reconstruction_error_m2_t2": NUMBER,
        "maximum_pprime_finite_difference_error": NUMBER,
        "maximum_ffprim_finite_difference_error": NUMBER,
    }
    q_fields = {
        "q_axis": NUMBER,
        "q_boundary": NUMBER,
        "boundary_method": STRING,
        "last_direct_profile_index": INTEGER,
        "maximum_formula_relative_difference": NUMBER,
        "maximum_ray_contour_relative_difference": NUMBER,
        "axis_first_relative_difference": NUMBER,
        "maximum_adjacent_relative_jump": NUMBER,
        "status": STRING,
    }
    physical_export = _closed(
        [
            "request",
            "resolved_physical_config",
            "physical_config_sha256",
            "unit_conversion",
            "pf_currents_a",
            "geqdsk",
            "diagnostics",
            "current_diagnostics",
            "profile_consistency",
            "q_diagnostics",
        ],
        {
            "request": {"oneOf": [export_request, {"type": "null"}]},
            "resolved_physical_config": _definitions()["physical_config"],
            "physical_config_sha256": SHA256,
            "unit_conversion": _closed(list(unit_fields), unit_fields),
            "pf_currents_a": _numeric_object(),
            "geqdsk": _closed(list(geqdsk_fields), geqdsk_fields),
            "diagnostics": _closed(list(build_diagnostic_fields), build_diagnostic_fields),
            "current_diagnostics": _closed(list(current_fields), current_fields),
            "profile_consistency": _closed(list(profile_fields), profile_fields),
            "q_diagnostics": _closed(list(q_fields), q_fields),
        },
    )
    response_baseline = _closed(
        [
            "available",
            "anchor_id",
            "group_ids",
            "baseline_currents_hat",
            "per_group_scale_hat",
            "qualified_normalized_radius",
        ],
        {
            "available": BOOLEAN,
            "anchor_id": {"oneOf": [SHA256, {"type": "null"}]},
            "group_ids": _vector(STRING, nonempty=True),
            "baseline_currents_hat": _vector(NUMBER, nonempty=True),
            "per_group_scale_hat": _vector(NUMBER),
            "qualified_normalized_radius": NUMBER,
        },
    )
    return _closed(
        [
            "case_id",
            "coefficients_hat",
            "pf_currents_hat",
            "critical_points",
            "geometry",
            "grid",
            "diagnostics",
            "numerics",
            "summary",
            "physical_export",
            "response_baseline",
        ],
        {
            "case_id": STRING,
            "coefficients_hat": _vector(NUMBER, nonempty=True),
            "pf_currents_hat": _numeric_object(),
            "critical_points": _critical_points(),
            "geometry": geometry,
            "grid": _flux_grid(
                ("psi_plasma_hat", "psi_coils_hat", "psi_total_hat")
            ),
            "diagnostics": diagnostics,
            "numerics": _closed(list(numerics_fields), numerics_fields),
            "summary": _closed(list(summary_fields), summary_fields),
            "physical_export": {"oneOf": [physical_export, {"type": "null"}]},
            "response_baseline": response_baseline,
        },
    )


def _preview_jacobian() -> dict[str, Any]:
    fields: dict[str, Any] = {
        "model": STRING,
        "is_equilibrium": {"const": False},
        "geqdsk_export_allowed": {"const": False},
        "anchor_id": SHA256,
        "group_ids": _vector(STRING, nonempty=True),
        "observable_names": _vector(STRING, nonempty=True),
        "implicit_hat_per_current": _matrix(
            {"oneOf": [NUMBER, {"type": "null"}]}
        ),
        "finite_difference_hat_per_current": _matrix(),
        "richardson_error_hat_per_current": _matrix(),
        "analytic_mask": _vector(BOOLEAN, nonempty=True),
        "finite_difference_steps_hat": _vector(NUMBER, nonempty=True),
        "per_group_trust_radii_hat": _vector(NUMBER, nonempty=True),
        "maximum_analytic_absolute_difference": NUMBER,
        "maximum_analytic_scaled_difference": NUMBER,
        "maximum_finite_difference_scaled_error": NUMBER,
        "success": BOOLEAN,
        "status": STRING,
        "warnings": _vector(STRING),
        "errors": _vector(STRING),
    }
    return _closed(list(fields), fields)


def _preview_data() -> dict[str, Any]:
    diagnostic_fields = {
        "candidate_count": INTEGER,
        "coil_flux_forcing_ratio": NUMBER,
        "displacement_trust_norm": NUMBER,
        "ellipsoidal_trust_norm": NUMBER,
        "extremum_candidate_count": INTEGER,
        "field_superposition_maximum_error_hat": NUMBER,
        "forcing_trust_norm": NUMBER,
        "interpolation_heldout_maximum_error_hat": NUMBER,
        "maximum_hessian_condition_number": NUMBER,
        "minimum_absolute_hessian_eigenvalue": NUMBER,
        "minimum_assignment_margin_ratio": NUMBER,
        "normalized_trust_norm": NUMBER,
        "per_group_trust_radii_hat": _vector(NUMBER, nonempty=True),
        "plasma_unchanged": BOOLEAN,
        "saddle_candidate_count": INTEGER,
        "within_linear_trust_region": BOOLEAN,
    }
    return _closed(
        [
            "case_id",
            "group_ids",
            "baseline_currents_hat",
            "delta_currents_hat",
            "currents_hat",
            "observables",
            "critical_points",
            "boundary",
            "grid",
            "diagnostics",
            "response_jacobian",
        ],
        {
            "case_id": STRING,
            "group_ids": _vector(STRING, nonempty=True),
            "baseline_currents_hat": _vector(NUMBER, nonempty=True),
            "delta_currents_hat": _vector(NUMBER, nonempty=True),
            "currents_hat": _vector(NUMBER, nonempty=True),
            "observables": _numeric_object(),
            "critical_points": _critical_points(),
            "boundary": _closed(
                ["points_hat", "psi_boundary_hat"],
                {
                    "points_hat": _vector(_point_pair(), nonempty=True),
                    "psi_boundary_hat": NUMBER,
                },
            ),
            "grid": _flux_grid(
                ("psi_anchor_hat", "psi_delta_coils_hat", "psi_preview_hat")
            ),
            "diagnostics": _closed(list(diagnostic_fields), diagnostic_fields),
            "response_jacobian": {
                "oneOf": [{"type": "null"}, _preview_jacobian()]
            },
        },
    )


def _exact_data(*, geqdsk: bool) -> dict[str, Any]:
    diagnostic_fields = {
        "nonlinear_relative_update": NUMBER,
        "pde_relative_residual": NUMBER,
        "green_boundary_relative_residual": NUMBER,
        "boundary_cache_relative_error": NUMBER,
        "current_relative_error": NUMBER,
        "plasma_current_hat": NUMBER,
        "plasma_current_target_hat": NUMBER,
    }
    properties: dict[str, Any] = {
        "case_id": STRING,
        "state_id": SHA256,
        "group_ids": _vector(STRING, nonempty=True),
        "currents_hat": _vector(NUMBER, nonempty=True),
        "source_parameters_hat": _closed(
            ["a_hat", "b_hat"], {"a_hat": NUMBER, "b_hat": NUMBER}
        ),
        "observables": _numeric_object(),
        "critical_points": _critical_points(),
        "lcfs": _closed(
            ["orientation", "points_hat", "psi_boundary_hat"],
            {
                "orientation": STRING,
                "points_hat": _vector(_point_pair(), nonempty=True),
                "psi_boundary_hat": NUMBER,
            },
        ),
        "grid": _flux_grid(
            ("psi_plasma_hat", "psi_coils_hat", "psi_total_hat")
        ),
        "diagnostics": _closed(list(diagnostic_fields), diagnostic_fields),
    }
    if geqdsk:
        properties["geqdsk"] = _closed(
            [
                "gfile_sha256",
                "NW",
                "NH",
                "CURRENT_a",
                "SIMAG_wb_per_rad",
                "SIBRY_wb_per_rad",
                "q_validation_status",
                "production_ready",
            ],
            {
                "gfile_sha256": SHA256,
                "NW": INTEGER,
                "NH": INTEGER,
                "CURRENT_a": NUMBER,
                "SIMAG_wb_per_rad": NUMBER,
                "SIBRY_wb_per_rad": NUMBER,
                "q_validation_status": STRING,
                "production_ready": {"const": True},
            },
        )
    return _closed(list(properties), properties)


_RESPONSE_FIELDS = [
    "contract_version",
    "kernel_version",
    "request_id",
    "request_sha256",
    "operation",
    "model",
    "success",
    "status",
    "truth",
    "conventions",
    "provenance",
    "data",
    "artifacts",
    "artifact_manifest_sha256",
    "elapsed_time_s",
    "warnings",
    "errors",
]


def _success_response(
    operation: str,
    *,
    model: str,
    truth: Mapping[str, Any],
    provenance: Mapping[str, Any],
    data: Mapping[str, Any],
    artifact_mode: str,
) -> dict[str, Any]:
    descriptor = _artifact_descriptor_schema()
    if artifact_mode == "none":
        artifact_schema = {"type": "array", "maxItems": 0}
        manifest_schema: Mapping[str, Any] = {"type": "null"}
        correlation = None
    elif artifact_mode == "required":
        artifact_schema = {"type": "array", "minItems": 1, "items": descriptor}
        manifest_schema = SHA256
        correlation = None
    else:
        artifact_schema = {"type": "array", "items": descriptor}
        manifest_schema = {"oneOf": [SHA256, {"type": "null"}]}
        correlation = {
            "oneOf": [
                {
                    "properties": {
                        "artifacts": {"maxItems": 0},
                        "artifact_manifest_sha256": {"type": "null"},
                    }
                },
                {
                    "properties": {
                        "artifacts": {"minItems": 1},
                        "artifact_manifest_sha256": SHA256,
                    }
                },
            ]
        }
    schema = _closed(
        _RESPONSE_FIELDS,
        {
            "contract_version": {"const": CONTRACT_VERSION},
            "kernel_version": {"const": KERNEL_VERSION},
            "request_id": REQUEST_ID,
            "request_sha256": SHA256,
            "operation": {"const": operation},
            "model": {"const": model},
            "success": {"const": True},
            "status": {"type": "string", "pattern": "^[a-z][a-z0-9_]{0,63}$"},
            "truth": truth,
            "conventions": {"const": _plain(CONVENTIONS)},
            "provenance": provenance,
            "data": data,
            "artifacts": artifact_schema,
            "artifact_manifest_sha256": manifest_schema,
            "elapsed_time_s": {"type": "number", "minimum": 0},
            "warnings": _vector(STRING),
            "errors": {"type": "array", "maxItems": 0},
        },
    )
    if correlation is not None:
        schema["allOf"] = [correlation]
    return schema


def response_schema() -> dict[str, Any]:
    truth = lambda equilibrium, export, qualification: _closed(
        ["is_equilibrium", "geqdsk_export_allowed", "qualification_status"],
        {
            "is_equilibrium": {"const": equilibrium},
            "geqdsk_export_allowed": {"const": export},
            "qualification_status": (
                STRING if qualification is None else {"const": qualification}
            ),
        },
    )
    capabilities = _success_response(
        "capabilities",
        model="openfusionlab_kernel",
        truth=truth(False, False, "not_applicable"),
        provenance={"const": {"contract_source": "solver.kernel.contracts"}},
        data={"const": _plain(CAPABILITIES_DATA)},
        artifact_mode="none",
    )
    forward = _success_response(
        "forward",
        model="solovev_fixed_boundary_green_pf",
        truth=truth(True, False, "numerically_validated_forward_only"),
        provenance=_closed(
            ["case_id", "input_sha256"],
            {
                "case_id": STRING,
                "input_sha256": SHA256,
                "physical_config_sha256": SHA256,
                "physical_export_request_sha256": SHA256,
            },
        ),
        data=_forward_data(),
        artifact_mode="optional",
    )
    preview = _success_response(
        "preview",
        model="frozen_source_preview",
        truth=truth(False, False, "non_equilibrium_preview"),
        provenance=_closed(
            ["case_id", "domain_certificate_id", "exact_anchor_id", "preview_anchor_id"],
            {
                "case_id": STRING,
                "domain_certificate_id": SHA256,
                "exact_anchor_id": SHA256,
                "preview_anchor_id": SHA256,
            },
        ),
        data=_preview_data(),
        artifact_mode="optional",
    )
    exact_provenance = _closed(
        ["domain_certificate_id", "exact_anchor_id", "state_id"],
        {
            "domain_certificate_id": SHA256,
            "exact_anchor_id": SHA256,
            "state_id": SHA256,
        },
    )
    exact = _success_response(
        "exact",
        model="solovev_free_boundary_fixed_ip_paxis",
        truth=truth(True, True, None),
        provenance=exact_provenance,
        data=_exact_data(geqdsk=False),
        artifact_mode="optional",
    )
    geqdsk_provenance = _closed(
        [
            "domain_certificate_id",
            "exact_anchor_id",
            "state_id",
            "physical_config_sha256",
        ],
        {
            "domain_certificate_id": SHA256,
            "exact_anchor_id": SHA256,
            "state_id": SHA256,
            "physical_config_sha256": SHA256,
        },
    )
    exact_geqdsk = _success_response(
        "exact_geqdsk",
        model="solovev_free_boundary_fixed_ip_paxis",
        truth=truth(True, True, None),
        provenance=geqdsk_provenance,
        data=_exact_data(geqdsk=True),
        artifact_mode="required",
    )
    experimental_exact = _success_response(
        "experimental_exact",
        model="solovev_free_boundary_fixed_ip_paxis",
        truth=truth(True, False, "experimental_unqualified"),
        provenance=_closed(
            [
                "case_id",
                "input_sha256",
                "qualification_status",
                "forward_anchor_id",
                "exact_anchor_id",
                "bridge_status",
                "state_id",
            ],
            {
                "case_id": STRING,
                "input_sha256": SHA256,
                "qualification_status": {"const": "experimental_unqualified"},
                "forward_anchor_id": SHA256,
                "exact_anchor_id": SHA256,
                "bridge_status": {"const": "success"},
                "state_id": SHA256,
            },
        ),
        data=_exact_data(geqdsk=False),
        artifact_mode="required",
    )
    failure = _closed(
        _RESPONSE_FIELDS,
        {
            "contract_version": {"const": CONTRACT_VERSION},
            "kernel_version": {"const": KERNEL_VERSION},
            "request_id": {"oneOf": [REQUEST_ID, {"type": "null"}]},
            "request_sha256": {"oneOf": [SHA256, {"type": "null"}]},
            "operation": {"oneOf": [{"enum": list(OPERATIONS)}, {"type": "null"}]},
            "model": STRING,
            "success": {"const": False},
            "status": {"type": "string", "pattern": "^[a-z][a-z0-9_]{0,63}$"},
            "truth": {"const": {
                "is_equilibrium": False,
                "geqdsk_export_allowed": False,
                "qualification_status": "failed",
            }},
            "conventions": {"const": _plain(CONVENTIONS)},
            "provenance": {"type": "object"},
            "data": _closed([], {}),
            "artifacts": {"type": "array", "maxItems": 0},
            "artifact_manifest_sha256": {"type": "null"},
            "elapsed_time_s": {"type": "number", "minimum": 0},
            "warnings": _vector(STRING),
            "errors": {"type": "array", "minItems": 1, "items": STRING},
        },
    )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"{SCHEMA_BASE}/kernel-response.schema.json",
        "title": "OpenFusionLab Kernel response v1",
        "oneOf": [
            capabilities,
            forward,
            preview,
            exact,
            exact_geqdsk,
            experimental_exact,
            failure,
        ],
    }


def artifact_manifest_schema() -> dict[str, Any]:
    descriptor = _artifact_descriptor_schema()
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"{SCHEMA_BASE}/artifact-manifest.schema.json",
        "title": "OpenFusionLab Kernel artifact manifest v1",
        **_closed(
            [
                "format_version",
                "kernel_version",
                "request_sha256",
                "operation",
                "artifacts",
            ],
            {
                "format_version": {"const": CONTRACT_VERSION},
                "kernel_version": {"const": KERNEL_VERSION},
                "request_sha256": SHA256,
                "operation": {
                    "enum": [
                        "forward",
                        "preview",
                        "exact",
                        "exact_geqdsk",
                        "experimental_exact",
                    ]
                },
                "artifacts": {"type": "array", "minItems": 1, "items": descriptor},
            },
        ),
    }


def typescript_declarations() -> str:
    return f"""// Generated by solver.kernel.schema; do not edit.
// Transport declarations only: this file contains no scientific algorithm.

export const CONTRACT_VERSION = {CONTRACT_VERSION!r} as const;
export const KERNEL_VERSION = {KERNEL_VERSION!r} as const;

export type JsonValue = null | boolean | number | string | JsonValue[] | {{ [key: string]: JsonValue }};
export type JsonObject = {{ [key: string]: JsonValue }};
export type KernelOperation = 'capabilities' | 'forward' | 'preview' | 'exact' | 'exact_geqdsk' | 'experimental_exact';
export type NumericVector = number[];
export type NumericMatrix = number[][];

export interface HatGridSpecV1 {{
  R_min_hat: number; R_max_hat: number; Z_min_hat: number; Z_max_hat: number;
  NR: number; NZ: number;
}}

export interface ForwardCaseV1 {{
  format_version: string;
  model: 'solovev_fixed_boundary_green_pf';
  case_id: string;
  source: {{ a_hat: number; b_hat: number }};
  shape: {{
    family: string; basis_indices: number[]; flux_gauge: string;
    magnetic_axis: {{ R_hat: number; Z_hat: number }};
    x_points: Array<{{ R_hat: number; Z_hat: number }}>;
    limiting_x_point_index: number;
    inner_midplane_R_hat: number; outer_midplane_R_hat: number;
  }};
  coils: {{
    filaments: Array<{{ id: string; R_hat: number; Z_hat: number }}>;
    current_groups: Array<{{ id: string; members: Array<{{ filament_id: string; multiplier?: number }}> }}>;
  }};
  geometry: {{
    contour_grid: HatGridSpecV1; matching_eta: number; matching_point_count: number;
    matching_point_mode: string; canonical_curve_points: number; ray_count: number;
    lcfs_guide_eta: number;
  }};
  integration: {{ grid: HatGridSpecV1; quadrature: string; green_epsilon_hat2: number; chunk_size: number }};
  output_grid: HatGridSpecV1;
  solver: {{
    sympy_digits: number; coefficient_condition_warning: number;
    coefficient_condition_failure: number; coefficient_relative_residual_failure: number;
    coefficient_agreement_absolute_failure: number; pf_condition_warning: number;
    pf_condition_failure: number; pf_relative_residual_failure: number;
    critical_gradient_failure: number; surface_max_relative_failure: number;
  }};
}}

export interface PhysicalConfigV1 {{
  format_version: string; case_label: string;
  reference_major_radius_m: number; reference_magnetic_field_t: number;
  rcentr_m: number; bcentr_t: number; toroidal_field_sign: number;
  plasma_current_sign: number; flux_convention: string; two_pi_convention: string;
  pressure: {{ reference_surface: string; reference_pressure_pa: number; negative_policy: string; reference_psi_hat?: number }};
  f_profile: {{ reference_surface: string; reference_f_m_t: number; branch_sign: number; reference_psi_hat?: number }};
  grid: {{ R_min_m: number; R_max_m: number; Z_min_m: number; Z_max_m: number; NW: number; NH: number }};
  limiter: {{ mode: string; points_m: Array<{{ R_m: number; Z_m: number }}> }};
  q_profile: {{
    ray_count: number; ray_bracket_samples: number; root_flux_tolerance_hat: number;
    contour_flux_tolerance_hat: number; minimum_gradient_hat: number;
    segment_quadrature_order: number; contour_point_count: number;
    method_relative_tolerance: number; axis_first_relative_tolerance: number;
    maximum_adjacent_relative_jump: number; boundary_fit_count: number;
    boundary_extrapolation: string; validation_fractions: number[];
  }};
  validation: {{
    maximum_boundary_relative_flux_error: number; maximum_axis_relative_flux_error: number;
    maximum_interior_relative_flux_error: number; current_normalization_relative_failure: number;
    current_ampere_relative_failure: number; f_boundary_relative_tolerance: number;
    profile_derivative_relative_tolerance: number;
  }};
}}

export interface PhysicalExportRequestV1 {{
  format_version: '1.0.0';
  scale_mode: 'reference_field' | 'target_plasma_current';
  reference_major_radius_m: number;
  reference_magnetic_field_t: number | null;
  target_plasma_current_a: number | null;
  rcentr_over_r0: number;
  bcentr_over_bref: number;
  pressure: {{ reference_surface: 'axis' | 'boundary'; reference_pressure_pa: number; negative_policy: 'error' | 'warn_experimental' }};
  grid_hat: HatGridSpecV1;
  limiter_hat: {{ mode: 'none' | 'user'; points_hat: Array<{{ R_hat: number; Z_hat: number }}> }};
}}

export interface CurrentIdentityV1 {{
  domain_certificate_id: string;
  exact_anchor_id: string;
  delta_currents_hat: Record<string, number>;
}}

export type KernelRequestV1 =
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'capabilities'; payload: Record<string, never> }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'forward'; payload: {{ case: ForwardCaseV1; physical_config?: PhysicalConfigV1; physical_export?: PhysicalExportRequestV1 }} }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'preview'; payload: CurrentIdentityV1 & {{ include_response_jacobian: boolean }} }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'exact'; payload: CurrentIdentityV1 }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'exact_geqdsk'; payload: CurrentIdentityV1 & {{ physical_config: PhysicalConfigV1 }} }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'experimental_exact'; payload: {{ case: ForwardCaseV1; delta_currents_hat: Record<string, number> }} }};

export interface ArtifactDescriptorV1 {{
  relative_path: string;
  media_type: string;
  size_bytes: number;
  sha256: string;
}}

export interface KernelTruthV1 {{
  is_equilibrium: boolean;
  geqdsk_export_allowed: boolean;
  qualification_status: string;
}}

export interface KernelConventionsV1 {{
  cocos: 3;
  coordinates: string;
  psi_definition: string;
  poloidal_field: {{ B_R: string; B_Z: string }};
  source_signs: {{ pprime_hat: string; ffprime_hat: string; Jphi_hat: string }};
  two_pi: string;
  normalization: {{ R_hat: string; Z_hat: string; psi_hat: string; current_hat: string }};
  array_order: {{ internal: ['Z', 'R']; shape: '(NZ,NR)'; geqdsk_psirz: 'R_index_fastest' }};
}}

export interface CriticalPointV1 {{
  id: string | null; classification: string; R_hat: number; Z_hat: number;
  psi_hat: number; gradient_norm: number;
}}

export interface CriticalPointsV1 {{
  magnetic_axis: CriticalPointV1;
  x_points: CriticalPointV1[];
  limiting_x_point_index: number;
}}

export interface FluxGridBaseV1 {{
  axis_order: ['Z', 'R']; shape: [number, number]; R_hat: NumericVector; Z_hat: NumericVector;
}}

export interface ForwardDataV1 {{
  case_id: string; coefficients_hat: NumericVector; pf_currents_hat: Record<string, number>;
  critical_points: CriticalPointsV1;
  geometry: {{
    lcfs_points_hat: number[][]; matching_surface_points_hat: number[][];
    matching_points_hat: number[][]; psi_axis_hat: number;
    psi_boundary_hat: number; psi_match_hat: number;
  }};
  grid: FluxGridBaseV1 & {{ psi_plasma_hat: NumericMatrix; psi_coils_hat: NumericMatrix; psi_total_hat: NumericMatrix }};
  diagnostics: {{
    matrix_rank: number; condition_number: number; relative_residual: number;
    maximum_matching_error_hat: number; lcfs_flux_error_hat: number;
    maximum_decomposition_error_hat: number;
  }};
  numerics: {{
    matching_point_count: number; coil_unknown_count: number; matching_eta: number;
    matching_point_mode: string; pf_method: string; response_matrix_shape: number[];
    singular_values: number[]; rank_tolerance: number; fit_residual_norm: number;
    fit_relative_residual: number; fit_maximum_error_hat: number; fit_rms_error_hat: number;
    holdout_maximum_error_hat: number; holdout_rms_error_hat: number; holdout_relative_error: number;
    current_vector_norm_hat: number; coefficient_matrix_rank: number;
    coefficient_condition_number: number; coefficient_singular_values: number[];
    coefficient_maximum_residual_hat: number; coefficient_independent_maximum_difference_hat: number;
    green_epsilon_hat2: number; integration_grid_shape: number[]; contour_grid_shape: number[];
    output_grid_shape: number[]; canonical_curve_points: number; ray_count: number;
    frozen_configuration: {{
      geometry: {{
        contour_grid: HatGridSpecV1; matching_point_mode: string;
        canonical_curve_points: number; ray_count: number; lcfs_guide_eta: number;
      }};
      integration: {{
        grid: HatGridSpecV1; quadrature: string; green_epsilon_hat2: number;
        chunk_size: number;
      }};
      output_grid: HatGridSpecV1;
      solver: {{
        sympy_digits: number; coefficient_condition_warning: number;
        coefficient_condition_failure: number; coefficient_relative_residual_failure: number;
        coefficient_agreement_absolute_failure: number; pf_condition_warning: number;
        pf_condition_failure: number; pf_relative_residual_failure: number;
        critical_gradient_failure: number; surface_max_relative_failure: number;
      }};
    }};
  }};
  summary: {{
    plasma_current_hat: number; plasma_area_hat2: number; plasma_source_point_count: number;
    lcfs_area_hat2: number; lcfs_perimeter_hat: number; matching_area_hat2: number;
    matching_perimeter_hat: number; stage_elapsed_time_s: Record<string, number>;
    maximum_interior_analytic_error_hat: number; rms_interior_analytic_error_hat: number;
  }};
  physical_export: null | {{
    request: null | {{
      scale_mode: string; physical_export_request_sha256: string;
      resolved_physical_config_sha256: string; target_plasma_current_a: number | null;
      calculated_plasma_current_a: number; plasma_current_hat: number;
      current_target_relative_error: number | null; rcentr_over_r0: number; bcentr_over_bref: number;
    }};
    resolved_physical_config: PhysicalConfigV1; physical_config_sha256: string;
    unit_conversion: {{
      reference_major_radius_m: number; reference_magnetic_field_t: number; mu0_h_per_m: number;
      length_scale_m: number; flux_scale_wb_per_rad: number; pressure_scale_pa: number;
      f_scale_m_t: number; current_density_scale_a_per_m2: number; current_scale_a: number;
      pprime_scale_pa_per_wb_per_rad: number; ffprim_scale_t: number;
      flux_convention: string; two_pi_convention: string;
    }};
    pf_currents_a: Record<string, number>;
    geqdsk: {{
      NW: number; NH: number; CURRENT_a: number; SIMAG_wb_per_rad: number;
      SIBRY_wb_per_rad: number; RCENTR_m: number; BCENTR_t: number;
      q_validation_status: string; build_status: string; production_ready: false;
      external_compatibility_status: string;
    }};
    diagnostics: JsonObject; current_diagnostics: JsonObject;
    profile_consistency: JsonObject; q_diagnostics: JsonObject;
  }};
  response_baseline: {{
    available: boolean; anchor_id: string | null; group_ids: string[];
    baseline_currents_hat: NumericVector; per_group_scale_hat: NumericVector;
    qualified_normalized_radius: number;
  }};
}}

export interface PreviewDiagnosticsV1 {{
  candidate_count: number; coil_flux_forcing_ratio: number; displacement_trust_norm: number;
  ellipsoidal_trust_norm: number; extremum_candidate_count: number;
  field_superposition_maximum_error_hat: number; forcing_trust_norm: number;
  interpolation_heldout_maximum_error_hat: number; maximum_hessian_condition_number: number;
  minimum_absolute_hessian_eigenvalue: number; minimum_assignment_margin_ratio: number;
  normalized_trust_norm: number; per_group_trust_radii_hat: NumericVector;
  plasma_unchanged: boolean; saddle_candidate_count: number; within_linear_trust_region: boolean;
}}

export interface ResponseJacobianV1 {{
  model: string; is_equilibrium: false; geqdsk_export_allowed: false; anchor_id: string;
  group_ids: string[]; observable_names: string[];
  implicit_hat_per_current: Array<Array<number | null>>; finite_difference_hat_per_current: NumericMatrix;
  richardson_error_hat_per_current: NumericMatrix; analytic_mask: boolean[];
  finite_difference_steps_hat: NumericVector; per_group_trust_radii_hat: NumericVector;
  maximum_analytic_absolute_difference: number; maximum_analytic_scaled_difference: number;
  maximum_finite_difference_scaled_error: number; success: boolean; status: string;
  warnings: string[]; errors: string[];
}}

export interface PreviewDataV1 {{
  case_id: string; group_ids: string[]; baseline_currents_hat: NumericVector;
  delta_currents_hat: NumericVector; currents_hat: NumericVector;
  observables: Record<string, number>; critical_points: CriticalPointsV1;
  boundary: {{ points_hat: number[][]; psi_boundary_hat: number }};
  grid: FluxGridBaseV1 & {{ psi_anchor_hat: NumericMatrix; psi_delta_coils_hat: NumericMatrix; psi_preview_hat: NumericMatrix }};
  diagnostics: PreviewDiagnosticsV1;
  response_jacobian: ResponseJacobianV1 | null;
}}

export interface ExactDataV1 {{
  case_id: string; state_id: string; group_ids: string[]; currents_hat: NumericVector;
  source_parameters_hat: {{ a_hat: number; b_hat: number }};
  observables: Record<string, number>; critical_points: CriticalPointsV1;
  lcfs: {{ orientation: string; points_hat: number[][]; psi_boundary_hat: number }};
  grid: FluxGridBaseV1 & {{ psi_plasma_hat: NumericMatrix; psi_coils_hat: NumericMatrix; psi_total_hat: NumericMatrix }};
  diagnostics: {{
    nonlinear_relative_update: number; pde_relative_residual: number;
    green_boundary_relative_residual: number; boundary_cache_relative_error: number;
    current_relative_error: number; plasma_current_hat: number; plasma_current_target_hat: number;
  }};
}}

export interface GEQDSKSummaryV1 {{
  gfile_sha256: string; NW: number; NH: number; CURRENT_a: number;
  SIMAG_wb_per_rad: number; SIBRY_wb_per_rad: number;
  q_validation_status: string; production_ready: true;
}}

export interface KernelResponseCommonV1 {{
  contract_version: '1.0.0';
  kernel_version: typeof KERNEL_VERSION;
  status: string;
  conventions: KernelConventionsV1;
  elapsed_time_s: number;
  warnings: string[];
}}

export type OptionalArtifactEnvelopeV1 =
  | {{ artifacts: []; artifact_manifest_sha256: null }}
  | {{ artifacts: [ArtifactDescriptorV1, ...ArtifactDescriptorV1[]]; artifact_manifest_sha256: string }};

export type CapabilitiesSuccessV1 = KernelResponseCommonV1 & {{
  request_id: string; request_sha256: string; operation: 'capabilities';
  model: 'openfusionlab_kernel'; success: true;
  truth: {{ is_equilibrium: false; geqdsk_export_allowed: false; qualification_status: 'not_applicable' }};
  provenance: {{ contract_source: 'solver.kernel.contracts' }};
  data: JsonObject;
  artifacts: []; artifact_manifest_sha256: null; errors: [];
}};

export type ForwardSuccessV1 = KernelResponseCommonV1 & OptionalArtifactEnvelopeV1 & {{
  request_id: string; request_sha256: string; operation: 'forward';
  model: 'solovev_fixed_boundary_green_pf'; success: true;
  truth: {{ is_equilibrium: true; geqdsk_export_allowed: false; qualification_status: 'numerically_validated_forward_only' }};
  provenance: {{ case_id: string; input_sha256: string; physical_config_sha256?: string; physical_export_request_sha256?: string }}; data: ForwardDataV1; errors: [];
}};

export type PreviewSuccessV1 = KernelResponseCommonV1 & OptionalArtifactEnvelopeV1 & {{
  request_id: string; request_sha256: string; operation: 'preview';
  model: 'frozen_source_preview'; success: true;
  truth: {{ is_equilibrium: false; geqdsk_export_allowed: false; qualification_status: 'non_equilibrium_preview' }};
  provenance: {{ case_id: string; domain_certificate_id: string; exact_anchor_id: string; preview_anchor_id: string }};
  data: PreviewDataV1; errors: [];
}};

export type ExactSuccessV1 = KernelResponseCommonV1 & OptionalArtifactEnvelopeV1 & {{
  request_id: string; request_sha256: string; operation: 'exact';
  model: 'solovev_free_boundary_fixed_ip_paxis'; success: true;
  truth: {{ is_equilibrium: true; geqdsk_export_allowed: true; qualification_status: string }};
  provenance: {{ domain_certificate_id: string; exact_anchor_id: string; state_id: string }};
  data: ExactDataV1; errors: [];
}};

export type ExactGEQDSKSuccessV1 = KernelResponseCommonV1 & {{
  request_id: string; request_sha256: string; operation: 'exact_geqdsk';
  model: 'solovev_free_boundary_fixed_ip_paxis'; success: true;
  truth: {{ is_equilibrium: true; geqdsk_export_allowed: true; qualification_status: string }};
  provenance: {{ domain_certificate_id: string; exact_anchor_id: string; state_id: string; physical_config_sha256: string }};
  data: ExactDataV1 & {{ geqdsk: GEQDSKSummaryV1 }};
  artifacts: [ArtifactDescriptorV1, ...ArtifactDescriptorV1[]]; artifact_manifest_sha256: string; errors: [];
}};

export type ExperimentalExactSuccessV1 = KernelResponseCommonV1 & OptionalArtifactEnvelopeV1 & {{
  request_id: string; request_sha256: string; operation: 'experimental_exact';
  model: 'solovev_free_boundary_fixed_ip_paxis'; success: true;
  truth: {{ is_equilibrium: true; geqdsk_export_allowed: false; qualification_status: 'experimental_unqualified' }};
  provenance: {{ case_id: string; input_sha256: string; qualification_status: 'experimental_unqualified'; forward_anchor_id: string; exact_anchor_id: string; bridge_status: 'success'; state_id: string }};
  data: ExactDataV1; errors: [];
}};

export type KernelFailureV1 = KernelResponseCommonV1 & {{
  request_id: string | null; request_sha256: string | null;
  operation: KernelOperation | null; model: string; success: false;
  truth: {{ is_equilibrium: false; geqdsk_export_allowed: false; qualification_status: 'failed' }};
  provenance: JsonObject; data: Record<string, never>;
  artifacts: []; artifact_manifest_sha256: null; errors: [string, ...string[]];
}};

export type KernelResponseV1 =
  | CapabilitiesSuccessV1 | ForwardSuccessV1 | PreviewSuccessV1
  | ExactSuccessV1 | ExactGEQDSKSuccessV1 | ExperimentalExactSuccessV1 | KernelFailureV1;
"""


def contract_artifacts() -> dict[str, bytes]:
    documents = {
        "kernel-request.schema.json": request_schema(),
        "kernel-response.schema.json": response_schema(),
        "artifact-manifest.schema.json": artifact_manifest_schema(),
    }
    result = {
        name: (
            json.dumps(
                value,
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
        for name, value in documents.items()
    }
    result["kernel-contracts.ts"] = typescript_declarations().encode("utf-8")
    return result


def write_contract_artifacts(directory: str | Path, *, check: bool = False) -> None:
    root = Path(directory)
    generated = contract_artifacts()
    if check:
        for name, content in generated.items():
            path = root / name
            if not path.is_file() or path.read_bytes() != content:
                raise ValueError(f"generated contract artifact is stale: {path}")
        extras = {path.name for path in root.iterdir() if path.is_file()} - set(generated)
        if extras:
            raise ValueError(f"unexpected generated contract artifacts: {sorted(extras)}")
        return
    root.mkdir(parents=True, exist_ok=True)
    for name, content in generated.items():
        (root / name).write_bytes(content)
