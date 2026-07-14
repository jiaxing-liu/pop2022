"""Physical Solov'ev pressure and toroidal-field profiles for GEQDSK."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from solver.reference.units import PhysicalScale


FloatArray = NDArray[np.float64]
REFERENCE_SURFACES = frozenset({"axis", "boundary", "explicit"})
NEGATIVE_PRESSURE_POLICIES = frozenset({"error", "warn_experimental"})


def _finite(value: float, label: str) -> float:
    result = float(value)
    if not np.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _validate_reference_surface(surface: str, explicit_flux: float | None) -> None:
    if surface not in REFERENCE_SURFACES:
        raise ValueError(
            f"reference_surface must be one of {sorted(REFERENCE_SURFACES)}"
        )
    if surface == "explicit":
        if explicit_flux is None or not np.isfinite(explicit_flux):
            raise ValueError(
                "reference_psi_wb_per_rad is required and finite for an explicit surface"
            )
    elif explicit_flux is not None:
        raise ValueError(
            "reference_psi_wb_per_rad is allowed only when reference_surface='explicit'"
        )


@dataclass(frozen=True)
class PressureProfileConfig:
    reference_surface: str
    reference_pressure_pa: float
    negative_policy: str
    reference_psi_wb_per_rad: float | None = None

    def __post_init__(self) -> None:
        _validate_reference_surface(
            self.reference_surface, self.reference_psi_wb_per_rad
        )
        _finite(self.reference_pressure_pa, "reference_pressure_pa")
        if self.negative_policy not in NEGATIVE_PRESSURE_POLICIES:
            raise ValueError(
                "negative_policy must be 'error' or 'warn_experimental'"
            )


@dataclass(frozen=True)
class FProfileConfig:
    reference_surface: str
    reference_f_m_t: float
    branch_sign: int
    reference_psi_wb_per_rad: float | None = None

    def __post_init__(self) -> None:
        _validate_reference_surface(
            self.reference_surface, self.reference_psi_wb_per_rad
        )
        reference_f = _finite(self.reference_f_m_t, "reference_f_m_t")
        if reference_f == 0.0:
            raise ValueError("reference_f_m_t must be nonzero")
        if self.branch_sign not in (-1, 1):
            raise ValueError("branch_sign must be -1 or +1")
        if int(np.sign(reference_f)) != self.branch_sign:
            raise ValueError(
                "branch_sign must agree with the sign of reference_f_m_t"
            )


@dataclass(frozen=True)
class ProfileConsistency:
    maximum_pressure_reconstruction_error_pa: float
    maximum_f_squared_reconstruction_error_m2_t2: float
    maximum_pprime_finite_difference_error: float
    maximum_ffprim_finite_difference_error: float


@dataclass(frozen=True)
class SolovevProfiles:
    psi_wb_per_rad: FloatArray
    fpol_m_t: FloatArray
    pres_pa: FloatArray
    ffprim_t: FloatArray
    pprime_pa_per_wb_per_rad: FloatArray
    pressure_reference_psi_wb_per_rad: float
    f_reference_psi_wb_per_rad: float
    f_squared_m2_t2: FloatArray
    consistency: ProfileConsistency
    production_ready: bool
    warnings: tuple[str, ...]

    def __post_init__(self) -> None:
        length = len(self.psi_wb_per_rad)
        if length < 3:
            raise ValueError("profile arrays require at least three points")
        arrays = (
            self.psi_wb_per_rad,
            self.fpol_m_t,
            self.pres_pa,
            self.ffprim_t,
            self.pprime_pa_per_wb_per_rad,
            self.f_squared_m2_t2,
        )
        if any(np.asarray(array).shape != (length,) for array in arrays):
            raise ValueError("all GEQDSK profile arrays must be one-dimensional and equal length")
        if not all(np.all(np.isfinite(array)) for array in arrays):
            raise ValueError("GEQDSK profiles contain NaN or Inf")


def _resolve_reference_flux(
    surface: str,
    explicit_flux: float | None,
    simag_wb_per_rad: float,
    sibry_wb_per_rad: float,
) -> float:
    if surface == "axis":
        return simag_wb_per_rad
    if surface == "boundary":
        return sibry_wb_per_rad
    assert explicit_flux is not None
    lower = min(simag_wb_per_rad, sibry_wb_per_rad)
    upper = max(simag_wb_per_rad, sibry_wb_per_rad)
    tolerance = 64.0 * np.finfo(float).eps * max(1.0, abs(lower), abs(upper))
    if explicit_flux < lower - tolerance or explicit_flux > upper + tolerance:
        raise ValueError(
            "explicit profile reference flux must lie between SIMAG and SIBRY"
        )
    return float(explicit_flux)


def _finite_difference_error(
    values: FloatArray, coordinates: FloatArray, expected: FloatArray
) -> float:
    derivative = np.gradient(values, coordinates, edge_order=2)
    return float(np.max(np.abs(derivative - expected)))


def build_solovev_profiles(
    *,
    simag_wb_per_rad: float,
    sibry_wb_per_rad: float,
    nw: int,
    a_hat: float,
    b_hat: float,
    scale: PhysicalScale,
    pressure: PressureProfileConfig,
    f_profile: FProfileConfig,
) -> SolovevProfiles:
    """Integrate the verified constant Solov'ev profile derivatives.

    The returned grid always runs from magnetic axis to boundary, even when the
    numerical flux decreases in that direction.
    """

    simag = _finite(simag_wb_per_rad, "SIMAG")
    sibry = _finite(sibry_wb_per_rad, "SIBRY")
    if simag == sibry:
        raise ValueError("SIMAG and SIBRY must be distinct")
    if nw < 3:
        raise ValueError("NW must be at least three")
    a_value = _finite(a_hat, "a_hat")
    b_value = _finite(b_hat, "b_hat")
    psi = np.linspace(simag, sibry, int(nw), dtype=np.float64)

    pressure_reference_psi = _resolve_reference_flux(
        pressure.reference_surface,
        pressure.reference_psi_wb_per_rad,
        simag,
        sibry,
    )
    f_reference_psi = _resolve_reference_flux(
        f_profile.reference_surface,
        f_profile.reference_psi_wb_per_rad,
        simag,
        sibry,
    )
    pprime_value = scale.solovev_pprime_si(a_value)
    ffprim_value = scale.solovev_ffprim_si(b_value)
    pprime = np.full(nw, pprime_value, dtype=np.float64)
    ffprim = np.full(nw, ffprim_value, dtype=np.float64)
    pressure_reference_value = float(pressure.reference_pressure_pa)
    pres = pressure_reference_value + pprime_value * (psi - pressure_reference_psi)

    reference_f = float(f_profile.reference_f_m_t)
    f_squared = reference_f**2 + 2.0 * ffprim_value * (psi - f_reference_psi)
    if np.any(f_squared < 0.0):
        index = int(np.argmin(f_squared))
        raise ValueError(
            "integrated Solov'ev F^2 is negative: "
            f"minimum {f_squared[index]:.16g} at profile index {index}"
        )
    fpol = f_profile.branch_sign * np.sqrt(f_squared)

    warnings: list[str] = []
    production_ready = True
    if np.any(f_squared == 0.0):
        warnings.append(
            "F^2 reaches zero; the selected F branch is singular in dF/dpsi"
        )
        production_ready = False
    if np.any(pres < 0.0):
        minimum_pressure = float(np.min(pres))
        message = f"integrated pressure is negative (minimum {minimum_pressure:.16g} Pa)"
        if pressure.negative_policy == "error":
            raise ValueError(message)
        warnings.append(message + "; profile is experimental by explicit policy")
        production_ready = False

    pressure_reconstructed = pressure_reference_value + pprime * (
        psi - pressure_reference_psi
    )
    f_squared_reconstructed = reference_f**2 + 2.0 * ffprim * (
        psi - f_reference_psi
    )
    consistency = ProfileConsistency(
        maximum_pressure_reconstruction_error_pa=float(
            np.max(np.abs(pres - pressure_reconstructed))
        ),
        maximum_f_squared_reconstruction_error_m2_t2=float(
            np.max(np.abs(fpol**2 - f_squared_reconstructed))
        ),
        maximum_pprime_finite_difference_error=_finite_difference_error(
            pres, psi, pprime
        ),
        maximum_ffprim_finite_difference_error=_finite_difference_error(
            0.5 * fpol**2, psi, ffprim
        ),
    )
    return SolovevProfiles(
        psi_wb_per_rad=psi,
        fpol_m_t=fpol,
        pres_pa=pres,
        ffprim_t=ffprim,
        pprime_pa_per_wb_per_rad=pprime,
        pressure_reference_psi_wb_per_rad=pressure_reference_psi,
        f_reference_psi_wb_per_rad=f_reference_psi,
        f_squared_m2_t2=f_squared,
        consistency=consistency,
        production_ready=production_ready,
        warnings=tuple(warnings),
    )
