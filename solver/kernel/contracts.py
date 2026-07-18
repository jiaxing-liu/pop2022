"""Strict v1 request/result contracts with no scientific or service imports."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import PurePosixPath
import re
from types import MappingProxyType
from typing import Any, Callable, Mapping, Sequence


CONTRACT_VERSION = "1.0.0"
KERNEL_VERSION = "1.2.0"
KERNEL_MODEL = "openfusionlab_kernel"
OPERATIONS = (
    "capabilities",
    "forward",
    "preview",
    "exact",
    "exact_geqdsk",
    "experimental_exact",
)
REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
STATUS_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


class ContractError(ValueError):
    """A stable, user-correctable request/contract failure."""

    def __init__(self, code: str, message: str) -> None:
        if not STATUS_RE.fullmatch(code):
            raise ValueError(f"invalid contract error code {code!r}")
        super().__init__(message)
        self.code = code
        self.message = message


def _duplicate_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ContractError("invalid_request", f"duplicate JSON key: {key}")
        result[key] = value
    return result


def loads_strict(text: str | bytes) -> Mapping[str, Any]:
    """Parse standard JSON while rejecting duplicate keys and NaN/Infinity."""

    try:
        value = json.loads(
            text,
            object_pairs_hook=_duplicate_object,
            parse_constant=lambda token: (_ for _ in ()).throw(
                ContractError(
                    "invalid_request", f"nonstandard JSON constant: {token}"
                )
            ),
        )
    except ContractError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as error:
        raise ContractError("invalid_request", f"invalid JSON: {error}") from error
    if not isinstance(value, Mapping):
        raise ContractError("invalid_request", "request must be a JSON object")
    return value


def _json_copy(value: Any, path: str = "$") -> Any:
    if value is None or isinstance(value, (str, bool)):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ContractError("invalid_request", f"non-finite number at {path}")
        return value
    if isinstance(value, Mapping):
        result: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise ContractError("invalid_request", f"non-string key at {path}")
            result[key] = _json_copy(item, f"{path}.{key}")
        return result
    if isinstance(value, (list, tuple)):
        return [_json_copy(item, f"{path}[{index}]") for index, item in enumerate(value)]
    raise ContractError(
        "invalid_request", f"unsupported JSON value {type(value).__name__} at {path}"
    )


def _freeze_copied_json(value: Any) -> Any:
    if isinstance(value, dict):
        return MappingProxyType(
            {key: _freeze_copied_json(item) for key, item in value.items()}
        )
    if isinstance(value, list):
        return tuple(_freeze_copied_json(item) for item in value)
    return value


def freeze_json(value: Any) -> Any:
    """Return a recursively immutable, validated JSON value."""

    return _freeze_copied_json(_json_copy(value))


CONVENTIONS: Mapping[str, Any] = freeze_json(
    {
        "cocos": 3,
        "coordinates": "right_handed_cylindrical_R_phi_Z",
        "psi_definition": "psi=R*A_phi=Phi_p/(2*pi)",
        "poloidal_field": {
            "B_R": "-(1/R)*dpsi/dZ",
            "B_Z": "+(1/R)*dpsi/dR",
        },
        "source_signs": {
            "pprime_hat": "-a_hat",
            "ffprime_hat": "-b_hat",
            "Jphi_hat": "-a_hat*R_hat-b_hat/R_hat",
        },
        "two_pi": "no_extra_2pi; psi_is_poloidal_flux_per_radian",
        "normalization": {
            "R_hat": "R/R0",
            "Z_hat": "Z/R0",
            "psi_hat": "psi/(R0^2*B0)",
            "current_hat": "mu0*I/(R0*B0)",
        },
        "array_order": {
            "internal": ["Z", "R"],
            "shape": "(NZ,NR)",
            "geqdsk_psirz": "R_index_fastest",
        },
    }
)


CAPABILITIES_DATA: Mapping[str, Any] = freeze_json(
    {
        "supported_contract_versions": [CONTRACT_VERSION],
        "operations": {
            "capabilities": {"execution": "synchronous", "artifacts": False},
            "forward": {"execution": "synchronous_kernel_call", "artifacts": True},
            "preview": {
                "execution": "prepared_synchronous_kernel_call",
                "artifacts": True,
                "is_equilibrium": False,
            },
            "exact": {
                "execution": "synchronous_kernel_call_async_at_service_boundary",
                "artifacts": True,
            },
            "exact_geqdsk": {
                "execution": "synchronous_kernel_call_async_at_service_boundary",
                "artifacts": True,
                "artifact_output_required": True,
            },
            "experimental_exact": {
                "execution": "synchronous_kernel_call_async_at_service_boundary",
                "artifacts": True,
                "artifact_output_required": True,
                "is_equilibrium_on_success": True,
                "production_qualified": False,
            },
        },
        "models": {
            "forward": "solovev_fixed_boundary_green_pf",
            "preview": "frozen_source_preview",
            "exact": "solovev_free_boundary_fixed_ip_paxis",
        },
        "scientific_kernel_count": 1,
        "browser_scientific_implementation": False,
    }
)


def canonical_json_bytes(value: Any) -> bytes:
    copied = _json_copy(value)
    return json.dumps(
        copied,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def canonical_sha256(value: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _object(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ContractError("invalid_request", f"{label} must be an object")
    return value


def _exact_fields(
    value: Any,
    *,
    label: str,
    required: Sequence[str],
    optional: Sequence[str] = (),
) -> Mapping[str, Any]:
    mapping = _object(value, label)
    allowed = set(required) | set(optional)
    missing = sorted(set(required) - set(mapping))
    unknown = sorted(set(mapping) - allowed)
    if missing:
        raise ContractError("invalid_request", f"{label} missing fields: {missing}")
    if unknown:
        raise ContractError("invalid_request", f"{label} unknown fields: {unknown}")
    return mapping


_GRID_FIELDS = (
    "R_min_hat",
    "R_max_hat",
    "Z_min_hat",
    "Z_max_hat",
    "NR",
    "NZ",
)


def _string_field(mapping: Mapping[str, Any], field: str, label: str) -> str:
    value = mapping[field]
    if not isinstance(value, str):
        raise ContractError("invalid_request", f"{label}.{field} must be a string")
    return value


def _number_field(mapping: Mapping[str, Any], field: str, label: str) -> float | int:
    value = mapping[field]
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
    ):
        raise ContractError(
            "invalid_request", f"{label}.{field} must be a finite number"
        )
    return value


def _integer_field(mapping: Mapping[str, Any], field: str, label: str) -> int | float:
    value = _number_field(mapping, field, label)
    if not float(value).is_integer():
        raise ContractError("invalid_request", f"{label}.{field} must be an integer")
    return value


def _array_field(
    mapping: Mapping[str, Any], field: str, label: str, *, nonempty: bool = False
) -> list[Any]:
    value = mapping[field]
    if not isinstance(value, list) or (nonempty and not value):
        qualifier = "a nonempty array" if nonempty else "an array"
        raise ContractError("invalid_request", f"{label}.{field} must be {qualifier}")
    return value


def _validate_coordinate(value: Any, label: str, *, physical: bool = False) -> None:
    fields = ("R_m", "Z_m") if physical else ("R_hat", "Z_hat")
    coordinate = _exact_fields(value, label=label, required=fields)
    for field in fields:
        _number_field(coordinate, field, label)


def _validate_grid(value: Any, label: str, *, physical: bool = False) -> None:
    if physical:
        fields = ("R_min_m", "R_max_m", "Z_min_m", "Z_max_m", "NW", "NH")
        integers = ("NW", "NH")
    else:
        fields = _GRID_FIELDS
        integers = ("NR", "NZ")
    grid = _exact_fields(value, label=label, required=fields)
    for field in fields:
        if field in integers:
            _integer_field(grid, field, label)
        else:
            _number_field(grid, field, label)


def _validate_case_structure(value: Any) -> None:
    case = _exact_fields(
        value,
        label="payload.case",
        required=(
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
        ),
    )
    for field in ("format_version", "model", "case_id"):
        _string_field(case, field, "payload.case")
    if case["model"] != "solovev_fixed_boundary_green_pf":
        raise ContractError("invalid_request", "payload.case.model is unsupported")
    source = _exact_fields(
        case["source"], label="case.source", required=("a_hat", "b_hat")
    )
    for field in ("a_hat", "b_hat"):
        _number_field(source, field, "case.source")
    shape = _exact_fields(
        case["shape"],
        label="case.shape",
        required=(
            "family",
            "basis_indices",
            "flux_gauge",
            "magnetic_axis",
            "x_points",
            "limiting_x_point_index",
            "inner_midplane_R_hat",
            "outer_midplane_R_hat",
        ),
    )
    for field in ("family", "flux_gauge"):
        _string_field(shape, field, "case.shape")
    for field in ("limiting_x_point_index",):
        _integer_field(shape, field, "case.shape")
    for field in ("inner_midplane_R_hat", "outer_midplane_R_hat"):
        _number_field(shape, field, "case.shape")
    basis = _array_field(shape, "basis_indices", "case.shape", nonempty=True)
    for index, item in enumerate(basis):
        _integer_field({"value": item}, "value", f"case.shape.basis_indices[{index}]")
    _validate_coordinate(shape["magnetic_axis"], "case.shape.magnetic_axis")
    x_points = _array_field(shape, "x_points", "case.shape", nonempty=True)
    for index, point in enumerate(x_points):
        _validate_coordinate(point, f"case.shape.x_points[{index}]")
    coils = _exact_fields(
        case["coils"],
        label="case.coils",
        required=("filaments", "current_groups"),
    )
    filaments = _array_field(coils, "filaments", "case.coils", nonempty=True)
    groups = _array_field(coils, "current_groups", "case.coils", nonempty=True)
    for index, filament_value in enumerate(filaments):
        filament = _exact_fields(
            filament_value,
            label=f"case.coils.filaments[{index}]",
            required=("id", "R_hat", "Z_hat"),
        )
        _string_field(filament, "id", f"case.coils.filaments[{index}]")
        for field in ("R_hat", "Z_hat"):
            _number_field(filament, field, f"case.coils.filaments[{index}]")
    for index, group in enumerate(groups):
        group_value = _exact_fields(
            group,
            label=f"case.coils.current_groups[{index}]",
            required=("id", "members"),
        )
        group_label = f"case.coils.current_groups[{index}]"
        _string_field(group_value, "id", group_label)
        members = _array_field(group_value, "members", group_label, nonempty=True)
        for member_index, member_value in enumerate(members):
            member = _exact_fields(
                member_value,
                label=(
                    f"case.coils.current_groups[{index}].members[{member_index}]"
                ),
                required=("filament_id",),
                optional=("multiplier",),
            )
            member_label = f"{group_label}.members[{member_index}]"
            _string_field(member, "filament_id", member_label)
            if "multiplier" in member:
                _number_field(member, "multiplier", member_label)
    geometry = _exact_fields(
        case["geometry"],
        label="case.geometry",
        required=(
            "contour_grid",
            "matching_eta",
            "matching_point_count",
            "matching_point_mode",
            "canonical_curve_points",
            "ray_count",
            "lcfs_guide_eta",
        ),
    )
    _validate_grid(geometry["contour_grid"], "case.geometry.contour_grid")
    for field in ("matching_eta", "lcfs_guide_eta"):
        _number_field(geometry, field, "case.geometry")
    for field in ("matching_point_count", "canonical_curve_points", "ray_count"):
        _integer_field(geometry, field, "case.geometry")
    _string_field(geometry, "matching_point_mode", "case.geometry")
    integration = _exact_fields(
        case["integration"],
        label="case.integration",
        required=("grid", "quadrature", "green_epsilon_hat2", "chunk_size"),
    )
    _validate_grid(integration["grid"], "case.integration.grid")
    _string_field(integration, "quadrature", "case.integration")
    _number_field(integration, "green_epsilon_hat2", "case.integration")
    _integer_field(integration, "chunk_size", "case.integration")
    _validate_grid(case["output_grid"], "case.output_grid")
    solver = _exact_fields(
        case["solver"],
        label="case.solver",
        required=(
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
        ),
    )
    _integer_field(solver, "sympy_digits", "case.solver")
    for field in set(solver) - {"sympy_digits"}:
        _number_field(solver, field, "case.solver")


def _validate_current_payload(
    payload: Mapping[str, Any], *, include_jacobian: bool, include_config: bool
) -> None:
    required = ["domain_certificate_id", "exact_anchor_id", "delta_currents_hat"]
    if include_jacobian:
        required.append("include_response_jacobian")
    if include_config:
        required.append("physical_config")
    _exact_fields(payload, label="payload", required=required)
    for field in ("domain_certificate_id", "exact_anchor_id"):
        if not isinstance(payload[field], str) or not SHA256_RE.fullmatch(payload[field]):
            raise ContractError("invalid_request", f"payload.{field} must be SHA-256")
    currents = _object(payload["delta_currents_hat"], "payload.delta_currents_hat")
    if not currents or not all(isinstance(key, str) for key in currents):
        raise ContractError(
            "invalid_request", "payload.delta_currents_hat must be a nonempty object"
        )
    for group, value in currents.items():
        _number_field(
            {"value": value}, "value", f"payload.delta_currents_hat[{group!r}]"
        )
    if include_jacobian and not isinstance(payload["include_response_jacobian"], bool):
        raise ContractError(
            "invalid_request", "payload.include_response_jacobian must be boolean"
        )
    if include_config:
        _validate_physical_config_structure(payload["physical_config"])


def _validate_physical_config_structure(value: Any) -> None:
    config = _exact_fields(
        value,
        label="payload.physical_config",
        required=(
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
        ),
    )
    for field in (
        "format_version",
        "case_label",
        "flux_convention",
        "two_pi_convention",
    ):
        _string_field(config, field, "physical_config")
    for field in (
        "reference_major_radius_m",
        "reference_magnetic_field_t",
        "rcentr_m",
        "bcentr_t",
    ):
        _number_field(config, field, "physical_config")
    for field in ("toroidal_field_sign", "plasma_current_sign"):
        _integer_field(config, field, "physical_config")
    pressure = _exact_fields(
        config["pressure"],
        label="physical_config.pressure",
        required=("reference_surface", "reference_pressure_pa", "negative_policy"),
        optional=("reference_psi_hat",),
    )
    for field in ("reference_surface", "negative_policy"):
        _string_field(pressure, field, "physical_config.pressure")
    _number_field(pressure, "reference_pressure_pa", "physical_config.pressure")
    if "reference_psi_hat" in pressure:
        _number_field(pressure, "reference_psi_hat", "physical_config.pressure")
    f_profile = _exact_fields(
        config["f_profile"],
        label="physical_config.f_profile",
        required=("reference_surface", "reference_f_m_t", "branch_sign"),
        optional=("reference_psi_hat",),
    )
    _string_field(f_profile, "reference_surface", "physical_config.f_profile")
    _number_field(f_profile, "reference_f_m_t", "physical_config.f_profile")
    _integer_field(f_profile, "branch_sign", "physical_config.f_profile")
    if "reference_psi_hat" in f_profile:
        _number_field(f_profile, "reference_psi_hat", "physical_config.f_profile")
    _validate_grid(config["grid"], "physical_config.grid", physical=True)
    limiter = _exact_fields(
        config["limiter"],
        label="physical_config.limiter",
        required=("mode", "points_m"),
    )
    _string_field(limiter, "mode", "physical_config.limiter")
    points = _array_field(limiter, "points_m", "physical_config.limiter")
    for index, point in enumerate(points):
        _validate_coordinate(
            point, f"physical_config.limiter.points_m[{index}]", physical=True
        )
    q_profile = _exact_fields(
        config["q_profile"],
        label="physical_config.q_profile",
        required=(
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
        ),
    )
    for field in (
        "ray_count",
        "ray_bracket_samples",
        "segment_quadrature_order",
        "contour_point_count",
        "boundary_fit_count",
    ):
        _integer_field(q_profile, field, "physical_config.q_profile")
    for field in (
        "root_flux_tolerance_hat",
        "contour_flux_tolerance_hat",
        "minimum_gradient_hat",
        "method_relative_tolerance",
        "axis_first_relative_tolerance",
        "maximum_adjacent_relative_jump",
    ):
        _number_field(q_profile, field, "physical_config.q_profile")
    _string_field(q_profile, "boundary_extrapolation", "physical_config.q_profile")
    fractions = _array_field(
        q_profile, "validation_fractions", "physical_config.q_profile"
    )
    for index, value in enumerate(fractions):
        _number_field(
            {"value": value},
            "value",
            f"physical_config.q_profile.validation_fractions[{index}]",
        )
    validation = _exact_fields(
        config["validation"],
        label="physical_config.validation",
        required=(
            "maximum_boundary_relative_flux_error",
            "maximum_axis_relative_flux_error",
            "maximum_interior_relative_flux_error",
            "current_normalization_relative_failure",
            "current_ampere_relative_failure",
            "f_boundary_relative_tolerance",
            "profile_derivative_relative_tolerance",
        ),
    )
    for field in validation:
        _number_field(validation, field, "physical_config.validation")


def _validate_physical_export_structure(value: Any) -> None:
    export = _exact_fields(
        value,
        label="physical_export",
        required=(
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
        ),
    )
    for field in ("format_version", "scale_mode"):
        _string_field(export, field, "physical_export")
    for field in ("reference_major_radius_m", "rcentr_over_r0", "bcentr_over_bref"):
        _number_field(export, field, "physical_export")
    for field in ("reference_magnetic_field_t", "target_plasma_current_a"):
        if export[field] is not None:
            _number_field(export, field, "physical_export")
    pressure = _exact_fields(
        export["pressure"],
        label="physical_export.pressure",
        required=("reference_surface", "reference_pressure_pa", "negative_policy"),
    )
    for field in ("reference_surface", "negative_policy"):
        _string_field(pressure, field, "physical_export.pressure")
    _number_field(pressure, "reference_pressure_pa", "physical_export.pressure")
    grid = _exact_fields(
        export["grid_hat"], label="physical_export.grid_hat", required=_GRID_FIELDS
    )
    for field in _GRID_FIELDS[:4]:
        _number_field(grid, field, "physical_export.grid_hat")
    for field in _GRID_FIELDS[4:]:
        _integer_field(grid, field, "physical_export.grid_hat")
    limiter = _exact_fields(
        export["limiter_hat"],
        label="physical_export.limiter_hat",
        required=("mode", "points_hat"),
    )
    _string_field(limiter, "mode", "physical_export.limiter_hat")
    points = _array_field(limiter, "points_hat", "physical_export.limiter_hat")
    for index, point in enumerate(points):
        _validate_coordinate(point, f"physical_export.limiter_hat.points_hat[{index}]")


@dataclass(frozen=True)
class KernelRequest:
    contract_version: str
    request_id: str
    operation: str
    payload: Mapping[str, Any]
    request_sha256: str

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "KernelRequest":
        document = _json_copy(value)
        mapping = _exact_fields(
            document,
            label="request",
            required=("contract_version", "request_id", "operation", "payload"),
        )
        version = mapping["contract_version"]
        if version != CONTRACT_VERSION:
            raise ContractError(
                "unsupported_contract_version",
                f"contract version {version!r} is unsupported; expected {CONTRACT_VERSION}",
            )
        request_id = mapping["request_id"]
        if not isinstance(request_id, str) or not REQUEST_ID_RE.fullmatch(request_id):
            raise ContractError("invalid_request", "request_id has invalid syntax")
        operation = mapping["operation"]
        if operation not in OPERATIONS:
            raise ContractError(
                "unsupported_operation", f"unsupported operation {operation!r}"
            )
        payload = _object(mapping["payload"], "payload")
        if operation == "capabilities":
            _exact_fields(payload, label="payload", required=())
        elif operation == "forward":
            payload = _exact_fields(
                payload,
                label="payload",
                required=("case",),
                optional=("physical_config", "physical_export"),
            )
            _validate_case_structure(payload["case"])
            if "physical_config" in payload and "physical_export" in payload:
                raise ContractError(
                    "invalid_request",
                    "forward payload cannot include both physical_config and physical_export",
                )
            if "physical_config" in payload:
                _validate_physical_config_structure(payload["physical_config"])
            if "physical_export" in payload:
                _validate_physical_export_structure(payload["physical_export"])
        elif operation == "preview":
            _validate_current_payload(
                payload, include_jacobian=True, include_config=False
            )
        elif operation == "exact":
            _validate_current_payload(
                payload, include_jacobian=False, include_config=False
            )
        elif operation == "exact_geqdsk":
            _validate_current_payload(
                payload, include_jacobian=False, include_config=True
            )
        elif operation == "experimental_exact":
            payload = _exact_fields(
                payload,
                label="payload",
                required=("case", "delta_currents_hat"),
            )
            _validate_case_structure(payload["case"])
            currents = _object(
                payload["delta_currents_hat"], "payload.delta_currents_hat"
            )
            if not currents or not all(isinstance(key, str) for key in currents):
                raise ContractError(
                    "invalid_request",
                    "payload.delta_currents_hat must be a nonempty object",
                )
            for group, current in currents.items():
                value = float(
                    _number_field(
                        {"value": current},
                        "value",
                        f"payload.delta_currents_hat[{group!r}]",
                    )
                )
                if abs(value) > 1000.0:
                    raise ContractError(
                        "invalid_request",
                        "experimental current delta exceeds the absolute admission bound",
                    )
        identity = {
            "contract_version": version,
            "operation": operation,
            "payload": payload,
        }
        return cls(
            contract_version=version,
            request_id=request_id,
            operation=operation,
            payload=freeze_json(payload),
            request_sha256=canonical_sha256(identity),
        )

    def to_mapping(self) -> dict[str, Any]:
        return {
            "contract_version": self.contract_version,
            "request_id": self.request_id,
            "operation": self.operation,
            "payload": _json_copy(self.payload),
        }


@dataclass(frozen=True)
class ArtifactDescriptor:
    relative_path: str
    media_type: str
    size_bytes: int
    sha256: str

    def __post_init__(self) -> None:
        if not isinstance(self.relative_path, str):
            raise ValueError("artifact relative_path must be a string")
        path = PurePosixPath(self.relative_path)
        if (
            not self.relative_path
            or path.is_absolute()
            or ".." in path.parts
            or path.as_posix() != self.relative_path
        ):
            raise ValueError("artifact relative_path is unsafe or non-canonical")
        if (
            not isinstance(self.media_type, str)
            or not self.media_type
            or isinstance(self.size_bytes, bool)
            or not isinstance(self.size_bytes, int)
            or self.size_bytes < 0
            or not isinstance(self.sha256, str)
            or not SHA256_RE.fullmatch(self.sha256)
        ):
            raise ValueError("artifact descriptor metadata is invalid")

    def to_mapping(self) -> dict[str, Any]:
        return {
            "relative_path": self.relative_path,
            "media_type": self.media_type,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
        }


@dataclass(frozen=True)
class KernelResponse:
    contract_version: str
    kernel_version: str
    request_id: str | None
    request_sha256: str | None
    operation: str | None
    model: str
    success: bool
    status: str
    truth: Mapping[str, Any]
    conventions: Mapping[str, Any]
    provenance: Mapping[str, Any]
    data: Mapping[str, Any]
    artifacts: tuple[ArtifactDescriptor, ...]
    artifact_manifest_sha256: str | None
    elapsed_time_s: float
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.success, bool):
            raise ValueError("Kernel response success flag is invalid")
        if not isinstance(self.model, str) or not self.model:
            raise ValueError("Kernel response model is invalid")
        for name in ("truth", "conventions", "provenance", "data"):
            value = getattr(self, name)
            if not isinstance(value, Mapping):
                raise ValueError(f"Kernel response {name} must be an object")
            object.__setattr__(self, name, freeze_json(value))
        object.__setattr__(self, "artifacts", tuple(self.artifacts))
        object.__setattr__(self, "warnings", tuple(self.warnings))
        object.__setattr__(self, "errors", tuple(self.errors))
        if self.contract_version != CONTRACT_VERSION or self.kernel_version != KERNEL_VERSION:
            raise ValueError("Kernel response version mismatch")
        if self.request_id is not None and (
            not isinstance(self.request_id, str)
            or not REQUEST_ID_RE.fullmatch(self.request_id)
        ):
            raise ValueError("Kernel response request ID is invalid")
        if self.operation is not None and self.operation not in OPERATIONS:
            raise ValueError("Kernel response operation is invalid")
        if self.request_sha256 is not None and (
            not isinstance(self.request_sha256, str)
            or not SHA256_RE.fullmatch(self.request_sha256)
        ):
            raise ValueError("Kernel response request hash is invalid")
        if not isinstance(self.status, str) or not STATUS_RE.fullmatch(self.status):
            raise ValueError("Kernel response status is invalid")
        if (
            isinstance(self.elapsed_time_s, bool)
            or not isinstance(self.elapsed_time_s, (int, float))
            or not math.isfinite(self.elapsed_time_s)
            or self.elapsed_time_s < 0.0
        ):
            raise ValueError("Kernel response elapsed time is invalid")
        equilibrium = self.truth.get("is_equilibrium")
        export_allowed = self.truth.get("geqdsk_export_allowed")
        if set(self.truth) != {
            "is_equilibrium",
            "geqdsk_export_allowed",
            "qualification_status",
        }:
            raise ValueError("Kernel response truth fields are invalid")
        qualification = self.truth.get("qualification_status")
        if (
            not isinstance(equilibrium, bool)
            or not isinstance(export_allowed, bool)
            or not isinstance(qualification, str)
            or not qualification
        ):
            raise ValueError("Kernel response truth values are invalid")
        if _json_copy(self.conventions) != _json_copy(CONVENTIONS):
            raise ValueError("Kernel response conventions differ from the frozen contract")
        if not all(isinstance(value, str) for value in (*self.warnings, *self.errors)):
            raise ValueError("Kernel response warnings/errors must be strings")
        if not all(isinstance(value, ArtifactDescriptor) for value in self.artifacts):
            raise ValueError("Kernel response artifacts are invalid")
        if self.success:
            if self.errors:
                raise ValueError("successful Kernel response carries errors")
        else:
            if (
                equilibrium
                or export_allowed
                or qualification != "failed"
                or self.data
                or self.artifacts
                or self.artifact_manifest_sha256 is not None
                or not self.errors
            ):
                raise ValueError("failed Kernel response carries stale/false-success data")
        if bool(self.artifacts) != bool(self.artifact_manifest_sha256):
            raise ValueError("artifact descriptors and manifest identity must correlate")
        if self.artifact_manifest_sha256 is not None and (
            not isinstance(self.artifact_manifest_sha256, str)
            or not SHA256_RE.fullmatch(self.artifact_manifest_sha256)
        ):
            raise ValueError("artifact manifest hash is invalid")
        paths = [item.relative_path for item in self.artifacts]
        if len(paths) != len(set(paths)):
            raise ValueError("duplicate artifact paths")
        _json_copy(self.to_mapping())

    def to_mapping(self) -> dict[str, Any]:
        return {
            "contract_version": self.contract_version,
            "kernel_version": self.kernel_version,
            "request_id": self.request_id,
            "request_sha256": self.request_sha256,
            "operation": self.operation,
            "model": self.model,
            "success": self.success,
            "status": self.status,
            "truth": _json_copy(self.truth),
            "conventions": _json_copy(self.conventions),
            "provenance": _json_copy(self.provenance),
            "data": _json_copy(self.data),
            "artifacts": [item.to_mapping() for item in self.artifacts],
            "artifact_manifest_sha256": self.artifact_manifest_sha256,
            "elapsed_time_s": self.elapsed_time_s,
            "warnings": list(self.warnings),
            "errors": list(self.errors),
        }


ArtifactWriter = Callable[[Any], None]


@dataclass(frozen=True)
class OperationOutcome:
    model: str
    success: bool
    status: str
    is_equilibrium: bool
    geqdsk_export_allowed: bool
    qualification_status: str
    provenance: Mapping[str, Any]
    data: Mapping[str, Any]
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    artifact_writer: ArtifactWriter | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.success, bool):
            raise ValueError("outcome success flag is invalid")
        if not isinstance(self.provenance, Mapping) or not isinstance(self.data, Mapping):
            raise ValueError("outcome provenance/data must be objects")
        object.__setattr__(self, "provenance", freeze_json(self.provenance))
        object.__setattr__(self, "data", freeze_json(self.data))
        object.__setattr__(self, "warnings", tuple(self.warnings))
        object.__setattr__(self, "errors", tuple(self.errors))
        if not isinstance(self.status, str) or not STATUS_RE.fullmatch(self.status):
            raise ValueError("outcome status is invalid")
        if not all(isinstance(value, str) for value in (*self.warnings, *self.errors)):
            raise ValueError("outcome warnings/errors must be strings")
        if self.success:
            if self.errors:
                raise ValueError("successful outcome carries errors")
        elif (
            self.is_equilibrium
            or self.geqdsk_export_allowed
            or self.data
            or self.artifact_writer is not None
            or not self.errors
        ):
            raise ValueError("failed outcome carries stale/false-success data")


def failure_response(
    *,
    code: str,
    message: str,
    elapsed_time_s: float,
    request: KernelRequest | None = None,
) -> KernelResponse:
    return KernelResponse(
        contract_version=CONTRACT_VERSION,
        kernel_version=KERNEL_VERSION,
        request_id=None if request is None else request.request_id,
        request_sha256=None if request is None else request.request_sha256,
        operation=None if request is None else request.operation,
        model=KERNEL_MODEL,
        success=False,
        status=code,
        truth={
            "is_equilibrium": False,
            "geqdsk_export_allowed": False,
            "qualification_status": "failed",
        },
        conventions=CONVENTIONS,
        provenance={},
        data={},
        artifacts=(),
        artifact_manifest_sha256=None,
        elapsed_time_s=elapsed_time_s,
        warnings=(),
        errors=(message,),
    )
