"""Strict, explicit physical configuration for Stage 2.5 GEQDSK export."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import numpy as np
from numpy.typing import NDArray

from solver.geqdsk.profiles import FProfileConfig, PressureProfileConfig
from solver.geqdsk.q_profile import QProfileSettings
from solver.reference.flux_grid import GridSpec
from solver.reference.units import PhysicalScale


GEQDSK_CONFIG_VERSION = "1.0.0"
FLUX_CONVENTION = "poloidal_flux_wb_per_rad"
TWO_PI_CONVENTION = "psi_equals_poloidal_flux_over_2pi"


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _finite(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{label} must be finite") from error
    if not np.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _integer(value: Any, label: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be an integer")
    try:
        result = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{label} must be an integer") from error
    if result != value:
        raise ValueError(f"{label} must be an integer")
    return result


@dataclass(frozen=True)
class PhysicalGridConfig:
    R_min_m: float
    R_max_m: float
    Z_min_m: float
    Z_max_m: float
    NW: int
    NH: int

    def __post_init__(self) -> None:
        values = (self.R_min_m, self.R_max_m, self.Z_min_m, self.Z_max_m)
        if not all(np.isfinite(value) for value in values):
            raise ValueError("physical GEQDSK grid bounds must be finite")
        if not 0.0 < self.R_min_m < self.R_max_m:
            raise ValueError("physical GEQDSK grid requires 0 < R_min_m < R_max_m")
        if not self.Z_min_m < self.Z_max_m:
            raise ValueError("physical GEQDSK grid requires Z_min_m < Z_max_m")
        if self.NW < 5 or self.NH < 3:
            raise ValueError("physical GEQDSK grid requires NW>=5 and NH>=3")
        if self.NW > 9999 or self.NH > 9999:
            raise ValueError("NW and NH must fit GEQDSK i4 fields")

    def normalized_spec(self, scale: PhysicalScale) -> GridSpec:
        return GridSpec(
            R_min_hat=self.R_min_m / scale.reference_major_radius_m,
            R_max_hat=self.R_max_m / scale.reference_major_radius_m,
            Z_min_hat=self.Z_min_m / scale.reference_major_radius_m,
            Z_max_hat=self.Z_max_m / scale.reference_major_radius_m,
            NR=self.NW,
            NZ=self.NH,
        )


@dataclass(frozen=True)
class LimiterConfig:
    mode: str
    points_m: NDArray[np.float64]

    def __post_init__(self) -> None:
        if self.mode not in {"none", "user", "demonstration"}:
            raise ValueError("limiter.mode must be none, user, or demonstration")
        points = np.array(self.points_m, dtype=np.float64, copy=True)
        if points.ndim != 2 or points.shape[1:] != (2,):
            raise ValueError("limiter points must have shape (N,2)")
        if not np.all(np.isfinite(points)) or np.any(points[:, 0] <= 0.0):
            raise ValueError("limiter points must be finite with R_m > 0")
        if self.mode == "none" and len(points) != 0:
            raise ValueError("limiter.mode='none' cannot include points")
        if self.mode != "none" and len(points) < 3:
            raise ValueError("user/demonstration limiter requires at least three points")
        points.setflags(write=False)
        object.__setattr__(self, "points_m", points)


@dataclass(frozen=True)
class ExportValidationConfig:
    maximum_boundary_relative_flux_error: float
    maximum_axis_relative_flux_error: float
    maximum_interior_relative_flux_error: float
    current_normalization_relative_failure: float
    current_ampere_relative_failure: float
    f_boundary_relative_tolerance: float
    profile_derivative_relative_tolerance: float

    def __post_init__(self) -> None:
        values = tuple(self.__dict__.values())
        if not all(np.isfinite(value) and value > 0.0 for value in values):
            raise ValueError("all GEQDSK validation thresholds must be finite and positive")


@dataclass(frozen=True)
class GEQDSKConfig:
    format_version: str
    case_label: str
    scale: PhysicalScale
    rcentr_m: float
    bcentr_t: float
    toroidal_field_sign: int
    plasma_current_sign: int
    flux_convention: str
    two_pi_convention: str
    pressure: PressureProfileConfig
    f_profile: FProfileConfig
    grid: PhysicalGridConfig
    limiter: LimiterConfig
    q_profile: QProfileSettings
    validation: ExportValidationConfig
    raw_config: Mapping[str, Any]
    config_sha256: str
    source_path: Path | None = None

    def __post_init__(self) -> None:
        if self.format_version.split(".", 1)[0] != GEQDSK_CONFIG_VERSION.split(".", 1)[0]:
            raise ValueError(f"unsupported GEQDSK config version {self.format_version!r}")
        if not self.case_label:
            raise ValueError("case_label must be nonempty")
        if not np.isfinite(self.rcentr_m) or self.rcentr_m <= 0.0:
            raise ValueError("rcentr_m must be finite and positive")
        if not np.isfinite(self.bcentr_t) or self.bcentr_t == 0.0:
            raise ValueError("bcentr_t must be finite and nonzero")
        if self.toroidal_field_sign not in (-1, 1):
            raise ValueError("toroidal_field_sign must be -1 or +1")
        if self.plasma_current_sign not in (-1, 1):
            raise ValueError("plasma_current_sign must be -1 or +1")
        if int(np.sign(self.bcentr_t)) != self.toroidal_field_sign:
            raise ValueError("toroidal_field_sign must agree with bcentr_t")
        if self.f_profile.branch_sign != self.toroidal_field_sign:
            raise ValueError("F branch sign must agree with toroidal_field_sign")
        if self.flux_convention != FLUX_CONVENTION:
            raise ValueError(f"flux_convention must be {FLUX_CONVENTION!r}")
        if self.two_pi_convention != TWO_PI_CONVENTION:
            raise ValueError(f"two_pi_convention must be {TWO_PI_CONVENTION!r}")
        if len(self.config_sha256) != 64:
            raise ValueError("config_sha256 must be a SHA-256 hex digest")


def _reference_psi_si(
    value: Mapping[str, Any], scale: PhysicalScale, label: str
) -> float | None:
    if str(value.get("reference_surface")) != "explicit":
        if "reference_psi_hat" in value:
            raise ValueError(f"{label}.reference_psi_hat is allowed only for explicit surface")
        return None
    if "reference_psi_hat" not in value:
        raise ValueError(f"{label}.reference_psi_hat is required for explicit surface")
    return float(scale.flux_to_si(_finite(value["reference_psi_hat"], f"{label}.reference_psi_hat")))


def config_from_mapping(
    value: Mapping[str, Any], *, source_path: Path | None = None, raw_bytes: bytes | None = None
) -> GEQDSKConfig:
    mapping = _mapping(value, "GEQDSK config")
    scale = PhysicalScale(
        _finite(mapping.get("reference_major_radius_m"), "reference_major_radius_m"),
        _finite(mapping.get("reference_magnetic_field_t"), "reference_magnetic_field_t"),
    )
    pressure_value = _mapping(mapping.get("pressure"), "pressure")
    f_value = _mapping(mapping.get("f_profile"), "f_profile")
    grid_value = _mapping(mapping.get("grid"), "grid")
    limiter_value = _mapping(mapping.get("limiter"), "limiter")
    q_value = _mapping(mapping.get("q_profile"), "q_profile")
    validation_value = _mapping(mapping.get("validation"), "validation")
    pressure = PressureProfileConfig(
        reference_surface=str(pressure_value.get("reference_surface")),
        reference_pressure_pa=_finite(
            pressure_value.get("reference_pressure_pa"),
            "pressure.reference_pressure_pa",
        ),
        negative_policy=str(pressure_value.get("negative_policy")),
        reference_psi_wb_per_rad=_reference_psi_si(
            pressure_value, scale, "pressure"
        ),
    )
    f_profile = FProfileConfig(
        reference_surface=str(f_value.get("reference_surface")),
        reference_f_m_t=_finite(f_value.get("reference_f_m_t"), "f_profile.reference_f_m_t"),
        branch_sign=_integer(f_value.get("branch_sign"), "f_profile.branch_sign"),
        reference_psi_wb_per_rad=_reference_psi_si(f_value, scale, "f_profile"),
    )
    points = []
    for index, point in enumerate(limiter_value.get("points_m", [])):
        point_value = _mapping(point, f"limiter.points_m[{index}]")
        points.append(
            [
                _finite(point_value.get("R_m"), f"limiter.points_m[{index}].R_m"),
                _finite(point_value.get("Z_m"), f"limiter.points_m[{index}].Z_m"),
            ]
        )
    q_settings = QProfileSettings(
        ray_count=_integer(q_value.get("ray_count"), "q_profile.ray_count"),
        ray_bracket_samples=_integer(
            q_value.get("ray_bracket_samples"), "q_profile.ray_bracket_samples"
        ),
        contour_point_count=_integer(
            q_value.get("contour_point_count"), "q_profile.contour_point_count"
        ),
        segment_quadrature_order=_integer(
            q_value.get("segment_quadrature_order"),
            "q_profile.segment_quadrature_order",
        ),
        validation_fractions=tuple(
            _finite(item, f"q_profile.validation_fractions[{index}]")
            for index, item in enumerate(q_value.get("validation_fractions", []))
        ),
        root_flux_tolerance_hat=_finite(
            q_value.get("root_flux_tolerance_hat"),
            "q_profile.root_flux_tolerance_hat",
        ),
        contour_flux_tolerance_hat=_finite(
            q_value.get("contour_flux_tolerance_hat"),
            "q_profile.contour_flux_tolerance_hat",
        ),
        minimum_gradient_hat=_finite(
            q_value.get("minimum_gradient_hat"), "q_profile.minimum_gradient_hat"
        ),
        method_relative_tolerance=_finite(
            q_value.get("method_relative_tolerance"),
            "q_profile.method_relative_tolerance",
        ),
        axis_first_relative_tolerance=_finite(
            q_value.get("axis_first_relative_tolerance"),
            "q_profile.axis_first_relative_tolerance",
        ),
        maximum_adjacent_relative_jump=_finite(
            q_value.get("maximum_adjacent_relative_jump"),
            "q_profile.maximum_adjacent_relative_jump",
        ),
        boundary_extrapolation=str(q_value.get("boundary_extrapolation")),
        boundary_fit_count=_integer(
            q_value.get("boundary_fit_count"), "q_profile.boundary_fit_count"
        ),
    )
    canonical_bytes = (
        raw_bytes
        if raw_bytes is not None
        else (json.dumps(mapping, sort_keys=True, separators=(",", ":")) + "\n").encode()
    )
    return GEQDSKConfig(
        format_version=str(mapping.get("format_version")),
        case_label=str(mapping.get("case_label")),
        scale=scale,
        rcentr_m=_finite(mapping.get("rcentr_m"), "rcentr_m"),
        bcentr_t=_finite(mapping.get("bcentr_t"), "bcentr_t"),
        toroidal_field_sign=_integer(
            mapping.get("toroidal_field_sign"), "toroidal_field_sign"
        ),
        plasma_current_sign=_integer(
            mapping.get("plasma_current_sign"), "plasma_current_sign"
        ),
        flux_convention=str(mapping.get("flux_convention")),
        two_pi_convention=str(mapping.get("two_pi_convention")),
        pressure=pressure,
        f_profile=f_profile,
        grid=PhysicalGridConfig(
            R_min_m=_finite(grid_value.get("R_min_m"), "grid.R_min_m"),
            R_max_m=_finite(grid_value.get("R_max_m"), "grid.R_max_m"),
            Z_min_m=_finite(grid_value.get("Z_min_m"), "grid.Z_min_m"),
            Z_max_m=_finite(grid_value.get("Z_max_m"), "grid.Z_max_m"),
            NW=_integer(grid_value.get("NW"), "grid.NW"),
            NH=_integer(grid_value.get("NH"), "grid.NH"),
        ),
        limiter=LimiterConfig(
            mode=str(limiter_value.get("mode")),
            points_m=np.asarray(points, dtype=np.float64).reshape((-1, 2)),
        ),
        q_profile=q_settings,
        validation=ExportValidationConfig(
            maximum_boundary_relative_flux_error=_finite(
                validation_value.get("maximum_boundary_relative_flux_error"),
                "validation.maximum_boundary_relative_flux_error",
            ),
            maximum_axis_relative_flux_error=_finite(
                validation_value.get("maximum_axis_relative_flux_error"),
                "validation.maximum_axis_relative_flux_error",
            ),
            maximum_interior_relative_flux_error=_finite(
                validation_value.get("maximum_interior_relative_flux_error"),
                "validation.maximum_interior_relative_flux_error",
            ),
            current_normalization_relative_failure=_finite(
                validation_value.get("current_normalization_relative_failure"),
                "validation.current_normalization_relative_failure",
            ),
            current_ampere_relative_failure=_finite(
                validation_value.get("current_ampere_relative_failure"),
                "validation.current_ampere_relative_failure",
            ),
            f_boundary_relative_tolerance=_finite(
                validation_value.get("f_boundary_relative_tolerance"),
                "validation.f_boundary_relative_tolerance",
            ),
            profile_derivative_relative_tolerance=_finite(
                validation_value.get("profile_derivative_relative_tolerance"),
                "validation.profile_derivative_relative_tolerance",
            ),
        ),
        raw_config=mapping,
        config_sha256=hashlib.sha256(canonical_bytes).hexdigest(),
        source_path=source_path,
    )


def load_geqdsk_config(path: str | Path) -> GEQDSKConfig:
    source = Path(path)
    raw = source.read_bytes()
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError(f"invalid GEQDSK JSON config {source}: {error}") from error
    return config_from_mapping(value, source_path=source, raw_bytes=raw)
