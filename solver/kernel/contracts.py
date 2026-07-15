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
KERNEL_VERSION = "1.0.0"
KERNEL_MODEL = "openfusionlab_kernel"
OPERATIONS = (
    "capabilities",
    "forward",
    "preview",
    "exact",
    "exact_geqdsk",
)
REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
STATUS_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


CONVENTIONS: Mapping[str, Any] = MappingProxyType(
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
    _exact_fields(case["source"], label="case.source", required=("a_hat", "b_hat"))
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
    _exact_fields(
        shape["magnetic_axis"],
        label="case.shape.magnetic_axis",
        required=("R_hat", "Z_hat"),
    )
    if not isinstance(shape["x_points"], list):
        raise ContractError("invalid_request", "case.shape.x_points must be an array")
    for index, point in enumerate(shape["x_points"]):
        _exact_fields(
            point,
            label=f"case.shape.x_points[{index}]",
            required=("R_hat", "Z_hat"),
        )
    coils = _exact_fields(
        case["coils"],
        label="case.coils",
        required=("filaments", "current_groups"),
    )
    if not isinstance(coils["filaments"], list) or not isinstance(
        coils["current_groups"], list
    ):
        raise ContractError(
            "invalid_request", "case coil filaments/current_groups must be arrays"
        )
    for index, filament in enumerate(coils["filaments"]):
        _exact_fields(
            filament,
            label=f"case.coils.filaments[{index}]",
            required=("id", "R_hat", "Z_hat"),
        )
    for index, group in enumerate(coils["current_groups"]):
        group_value = _exact_fields(
            group,
            label=f"case.coils.current_groups[{index}]",
            required=("id", "members"),
        )
        if not isinstance(group_value["members"], list):
            raise ContractError(
                "invalid_request", f"case.coils.current_groups[{index}].members must be an array"
            )
        for member_index, member in enumerate(group_value["members"]):
            _exact_fields(
                member,
                label=(
                    f"case.coils.current_groups[{index}].members[{member_index}]"
                ),
                required=("filament_id",),
                optional=("multiplier",),
            )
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
    _exact_fields(
        geometry["contour_grid"],
        label="case.geometry.contour_grid",
        required=_GRID_FIELDS,
    )
    integration = _exact_fields(
        case["integration"],
        label="case.integration",
        required=("grid", "quadrature", "green_epsilon_hat2", "chunk_size"),
    )
    _exact_fields(
        integration["grid"], label="case.integration.grid", required=_GRID_FIELDS
    )
    _exact_fields(case["output_grid"], label="case.output_grid", required=_GRID_FIELDS)
    _exact_fields(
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
    _exact_fields(
        config["pressure"],
        label="physical_config.pressure",
        required=("reference_surface", "reference_pressure_pa", "negative_policy"),
        optional=("reference_psi_hat",),
    )
    _exact_fields(
        config["f_profile"],
        label="physical_config.f_profile",
        required=("reference_surface", "reference_f_m_t", "branch_sign"),
        optional=("reference_psi_hat",),
    )
    _exact_fields(
        config["grid"],
        label="physical_config.grid",
        required=("R_min_m", "R_max_m", "Z_min_m", "Z_max_m", "NW", "NH"),
    )
    limiter = _exact_fields(
        config["limiter"],
        label="physical_config.limiter",
        required=("mode", "points_m"),
    )
    if not isinstance(limiter["points_m"], list):
        raise ContractError(
            "invalid_request", "physical_config.limiter.points_m must be an array"
        )
    for index, point in enumerate(limiter["points_m"]):
        _exact_fields(
            point,
            label=f"physical_config.limiter.points_m[{index}]",
            required=("R_m", "Z_m"),
        )
    _exact_fields(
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
    _exact_fields(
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
            payload = _exact_fields(payload, label="payload", required=("case",))
            _validate_case_structure(payload["case"])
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
        identity = {
            "contract_version": version,
            "operation": operation,
            "payload": payload,
        }
        return cls(
            contract_version=version,
            request_id=request_id,
            operation=operation,
            payload=MappingProxyType(dict(payload)),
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
        path = PurePosixPath(self.relative_path)
        if (
            not self.relative_path
            or path.is_absolute()
            or ".." in path.parts
            or path.as_posix() != self.relative_path
        ):
            raise ValueError("artifact relative_path is unsafe or non-canonical")
        if not self.media_type or self.size_bytes < 0 or not SHA256_RE.fullmatch(self.sha256):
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
        if self.contract_version != CONTRACT_VERSION or self.kernel_version != KERNEL_VERSION:
            raise ValueError("Kernel response version mismatch")
        if self.operation is not None and self.operation not in OPERATIONS:
            raise ValueError("Kernel response operation is invalid")
        if self.request_sha256 is not None and not SHA256_RE.fullmatch(self.request_sha256):
            raise ValueError("Kernel response request hash is invalid")
        if not STATUS_RE.fullmatch(self.status):
            raise ValueError("Kernel response status is invalid")
        if not math.isfinite(self.elapsed_time_s) or self.elapsed_time_s < 0.0:
            raise ValueError("Kernel response elapsed time is invalid")
        equilibrium = self.truth.get("is_equilibrium")
        export_allowed = self.truth.get("geqdsk_export_allowed")
        if not isinstance(equilibrium, bool) or not isinstance(export_allowed, bool):
            raise ValueError("Kernel response truth booleans are missing")
        if self.success:
            if self.errors:
                raise ValueError("successful Kernel response carries errors")
            if self.artifacts and self.artifact_manifest_sha256 is None:
                raise ValueError("artifact response lacks manifest identity")
        else:
            if (
                equilibrium
                or export_allowed
                or self.data
                or self.artifacts
                or self.artifact_manifest_sha256 is not None
                or not self.errors
            ):
                raise ValueError("failed Kernel response carries stale/false-success data")
        if self.artifact_manifest_sha256 is not None and not SHA256_RE.fullmatch(
            self.artifact_manifest_sha256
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
        if not STATUS_RE.fullmatch(self.status):
            raise ValueError("outcome status is invalid")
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
