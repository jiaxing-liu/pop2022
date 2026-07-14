"""Centralized normalized-to-SI conversions for the Solov'ev model.

The paper normalizes poloidal flux as ``psi_hat = psi / (R_ref**2 B_ref)``.
Here ``psi`` is ``R A_phi = Phi_p / (2*pi)`` and therefore has the GEQDSK
unit Wb/rad.  ``B_ref`` is deliberately a positive normalization magnitude;
field and current signs remain in the normalized solution and profile data.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.constants import mu_0


FloatArray = NDArray[np.float64]
MU0_SI = float(mu_0)
TWO_PI = 2.0 * np.pi


def _finite_array(value: ArrayLike, label: str) -> FloatArray:
    array = np.asarray(value, dtype=np.float64)
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{label} must be finite")
    return array


@dataclass(frozen=True)
class PhysicalScale:
    """Explicit paper normalization scales and reversible SI conversions."""

    reference_major_radius_m: float
    reference_magnetic_field_t: float

    def __post_init__(self) -> None:
        if (
            not np.isfinite(self.reference_major_radius_m)
            or self.reference_major_radius_m <= 0.0
        ):
            raise ValueError("reference_major_radius_m must be finite and positive")
        if (
            not np.isfinite(self.reference_magnetic_field_t)
            or self.reference_magnetic_field_t <= 0.0
        ):
            raise ValueError(
                "reference_magnetic_field_t is a normalization magnitude and must be positive"
            )

    @property
    def length_scale_m(self) -> float:
        return self.reference_major_radius_m

    @property
    def magnetic_field_scale_t(self) -> float:
        return self.reference_magnetic_field_t

    @property
    def flux_scale_wb_per_rad(self) -> float:
        return self.reference_major_radius_m**2 * self.reference_magnetic_field_t

    @property
    def pressure_scale_pa(self) -> float:
        return self.reference_magnetic_field_t**2 / MU0_SI

    @property
    def f_scale_m_t(self) -> float:
        return self.reference_major_radius_m * self.reference_magnetic_field_t

    @property
    def current_density_scale_a_per_m2(self) -> float:
        return self.reference_magnetic_field_t / (
            MU0_SI * self.reference_major_radius_m
        )

    @property
    def current_scale_a(self) -> float:
        return (
            self.reference_magnetic_field_t
            * self.reference_major_radius_m
            / MU0_SI
        )

    @property
    def area_scale_m2(self) -> float:
        return self.reference_major_radius_m**2

    @property
    def pprime_scale_pa_per_wb_per_rad(self) -> float:
        return self.reference_magnetic_field_t / (
            MU0_SI * self.reference_major_radius_m**2
        )

    @property
    def ffprim_scale_t(self) -> float:
        return self.reference_magnetic_field_t

    def length_to_si(self, value_hat: ArrayLike) -> FloatArray:
        return _finite_array(value_hat, "normalized length") * self.length_scale_m

    def length_to_hat(self, value_m: ArrayLike) -> FloatArray:
        return _finite_array(value_m, "SI length") / self.length_scale_m

    def magnetic_field_to_si(self, value_hat: ArrayLike) -> FloatArray:
        return _finite_array(value_hat, "normalized magnetic field") * self.magnetic_field_scale_t

    def magnetic_field_to_hat(self, value_t: ArrayLike) -> FloatArray:
        return _finite_array(value_t, "SI magnetic field") / self.magnetic_field_scale_t

    def flux_to_si(self, value_hat: ArrayLike) -> FloatArray:
        """Convert normalized ``psi`` to Wb/rad without a 2*pi factor."""

        return _finite_array(value_hat, "normalized flux") * self.flux_scale_wb_per_rad

    def flux_to_hat(self, value_wb_per_rad: ArrayLike) -> FloatArray:
        return _finite_array(value_wb_per_rad, "SI flux") / self.flux_scale_wb_per_rad

    def pressure_to_si(self, value_hat: ArrayLike) -> FloatArray:
        return _finite_array(value_hat, "normalized pressure") * self.pressure_scale_pa

    def pressure_to_hat(self, value_pa: ArrayLike) -> FloatArray:
        return _finite_array(value_pa, "SI pressure") / self.pressure_scale_pa

    def f_to_si(self, value_hat: ArrayLike) -> FloatArray:
        return _finite_array(value_hat, "normalized F") * self.f_scale_m_t

    def f_to_hat(self, value_m_t: ArrayLike) -> FloatArray:
        return _finite_array(value_m_t, "SI F") / self.f_scale_m_t

    def current_density_to_si(self, value_hat: ArrayLike) -> FloatArray:
        return (
            _finite_array(value_hat, "normalized current density")
            * self.current_density_scale_a_per_m2
        )

    def current_density_to_hat(self, value_a_per_m2: ArrayLike) -> FloatArray:
        return (
            _finite_array(value_a_per_m2, "SI current density")
            / self.current_density_scale_a_per_m2
        )

    def current_to_si(self, value_hat: ArrayLike) -> FloatArray:
        """Convert plasma or filament current; both use ``B_ref R_ref / mu0``."""

        return _finite_array(value_hat, "normalized current") * self.current_scale_a

    def current_to_hat(self, value_a: ArrayLike) -> FloatArray:
        return _finite_array(value_a, "SI current") / self.current_scale_a

    def area_to_si(self, value_hat2: ArrayLike) -> FloatArray:
        return _finite_array(value_hat2, "normalized area") * self.area_scale_m2

    def area_to_hat(self, value_m2: ArrayLike) -> FloatArray:
        return _finite_array(value_m2, "SI area") / self.area_scale_m2

    def pprime_to_si(self, value_hat: ArrayLike) -> FloatArray:
        """Convert ``d p_hat / d psi_hat`` to Pa/(Wb/rad)."""

        return _finite_array(value_hat, "normalized PPRIME") * self.pprime_scale_pa_per_wb_per_rad

    def pprime_to_hat(self, value_si: ArrayLike) -> FloatArray:
        return _finite_array(value_si, "SI PPRIME") / self.pprime_scale_pa_per_wb_per_rad

    def ffprim_to_si(self, value_hat: ArrayLike) -> FloatArray:
        """Convert ``F_hat dF_hat/dpsi_hat`` to GEQDSK FFPRIM units."""

        return _finite_array(value_hat, "normalized FFPRIM") * self.ffprim_scale_t

    def ffprim_to_hat(self, value_si: ArrayLike) -> FloatArray:
        return _finite_array(value_si, "SI FFPRIM") / self.ffprim_scale_t

    def solovev_pprime_si(self, a_hat: float) -> float:
        """Return ``dp/dpsi`` for the verified convention ``-dp_hat/dpsi_hat=a``."""

        if not np.isfinite(a_hat):
            raise ValueError("a_hat must be finite")
        return float(self.pprime_to_si(-a_hat))

    def solovev_ffprim_si(self, b_hat: float) -> float:
        """Return ``F dF/dpsi`` for ``-F_hat dF_hat/dpsi_hat=b``."""

        if not np.isfinite(b_hat):
            raise ValueError("b_hat must be finite")
        return float(self.ffprim_to_si(-b_hat))

    def summary(self) -> dict[str, Any]:
        return {
            "reference_major_radius_m": self.reference_major_radius_m,
            "reference_magnetic_field_t": self.reference_magnetic_field_t,
            "mu0_h_per_m": MU0_SI,
            "length_scale_m": self.length_scale_m,
            "flux_scale_wb_per_rad": self.flux_scale_wb_per_rad,
            "pressure_scale_pa": self.pressure_scale_pa,
            "f_scale_m_t": self.f_scale_m_t,
            "current_density_scale_a_per_m2": self.current_density_scale_a_per_m2,
            "current_scale_a": self.current_scale_a,
            "pprime_scale_pa_per_wb_per_rad": self.pprime_scale_pa_per_wb_per_rad,
            "ffprim_scale_t": self.ffprim_scale_t,
            "flux_convention": "poloidal_flux_wb_per_rad",
            "two_pi_convention": "psi_equals_poloidal_flux_over_2pi",
        }


def total_poloidal_flux_wb(psi_wb_per_rad: ArrayLike) -> FloatArray:
    """Convert ``psi = Phi_p/(2*pi)`` to total poloidal flux in Wb."""

    return _finite_array(psi_wb_per_rad, "psi in Wb/rad") * TWO_PI


def psi_wb_per_rad(total_flux_wb: ArrayLike) -> FloatArray:
    """Convert total poloidal flux to the GEQDSK ``psi`` convention."""

    return _finite_array(total_flux_wb, "total poloidal flux in Wb") / TWO_PI
