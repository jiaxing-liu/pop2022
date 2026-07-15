"""Deterministic JSON Schema and transport-only TypeScript generation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from solver.kernel.contracts import CONTRACT_VERSION, KERNEL_VERSION, OPERATIONS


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
    return {
        "forward_case": forward_case,
        "physical_config": physical_config,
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
                    ["case"], {"case": {"$ref": "#/$defs/forward_case"}}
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
        ],
    }


def response_schema() -> dict[str, Any]:
    descriptor = _closed(
        ["relative_path", "media_type", "size_bytes", "sha256"],
        {
            "relative_path": STRING,
            "media_type": STRING,
            "size_bytes": {"type": "integer", "minimum": 0},
            "sha256": SHA256,
        },
    )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"{SCHEMA_BASE}/kernel-response.schema.json",
        "title": "OpenFusionLab Kernel response v1",
        **_closed(
            [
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
            ],
            {
                "contract_version": {"const": CONTRACT_VERSION},
                "kernel_version": {"const": KERNEL_VERSION},
                "request_id": {"oneOf": [REQUEST_ID, {"type": "null"}]},
                "request_sha256": {"oneOf": [SHA256, {"type": "null"}]},
                "operation": {
                    "oneOf": [{"enum": list(OPERATIONS)}, {"type": "null"}]
                },
                "model": STRING,
                "success": BOOLEAN,
                "status": {"type": "string", "pattern": "^[a-z][a-z0-9_]{0,63}$"},
                "truth": _closed(
                    [
                        "is_equilibrium",
                        "geqdsk_export_allowed",
                        "qualification_status",
                    ],
                    {
                        "is_equilibrium": BOOLEAN,
                        "geqdsk_export_allowed": BOOLEAN,
                        "qualification_status": STRING,
                    },
                ),
                "conventions": {"type": "object"},
                "provenance": {"type": "object"},
                "data": {"type": "object"},
                "artifacts": {"type": "array", "items": descriptor},
                "artifact_manifest_sha256": {
                    "oneOf": [SHA256, {"type": "null"}]
                },
                "elapsed_time_s": {"type": "number", "minimum": 0},
                "warnings": {"type": "array", "items": STRING},
                "errors": {"type": "array", "items": STRING},
            },
        ),
    }


def artifact_manifest_schema() -> dict[str, Any]:
    descriptor = response_schema()["properties"]["artifacts"]["items"]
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
                "operation": {"enum": list(OPERATIONS)},
                "artifacts": {"type": "array", "items": descriptor},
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
export type KernelOperation = 'capabilities' | 'forward' | 'preview' | 'exact' | 'exact_geqdsk';

export interface CurrentIdentityV1 {{
  domain_certificate_id: string;
  exact_anchor_id: string;
  delta_currents_hat: Record<string, number>;
}}

export type KernelRequestV1 =
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'capabilities'; payload: Record<string, never> }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'forward'; payload: {{ case: JsonObject }} }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'preview'; payload: CurrentIdentityV1 & {{ include_response_jacobian: boolean }} }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'exact'; payload: CurrentIdentityV1 }}
  | {{ contract_version: '1.0.0'; request_id: string; operation: 'exact_geqdsk'; payload: CurrentIdentityV1 & {{ physical_config: JsonObject }} }};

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

export interface KernelResponseV1 {{
  contract_version: '1.0.0';
  kernel_version: '1.0.0';
  request_id: string | null;
  request_sha256: string | null;
  operation: KernelOperation | null;
  model: string;
  success: boolean;
  status: string;
  truth: KernelTruthV1;
  conventions: JsonObject;
  provenance: JsonObject;
  data: JsonObject;
  artifacts: ArtifactDescriptorV1[];
  artifact_manifest_sha256: string | null;
  elapsed_time_s: number;
  warnings: string[];
  errors: string[];
}}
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
