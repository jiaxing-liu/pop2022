"""Computed GEQDSK plasma CURRENT and an independent Ampere-loop check."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.reference.contour_geometry import Curve, signed_area, without_duplicate_endpoint
from solver.reference.plasma_current import PlasmaSource
from solver.reference.units import PhysicalScale


FloatArray = NDArray[np.float64]
DerivativeFunction = Callable[[FloatArray, FloatArray], ArrayLike]


@dataclass(frozen=True)
class PlasmaCurrentDiagnostics:
    current_hat: float
    current_a: float
    current_from_si_quadrature_a: float
    normalization_absolute_error_a: float
    normalization_relative_error: float
    ampere_current_hat: float | None
    ampere_current_a: float | None
    ampere_absolute_error_a: float | None
    ampere_relative_error: float | None
    declared_plasma_current_sign: int
    computed_plasma_current_sign: int
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]


def ampere_current_hat_from_boundary(
    curve: Curve,
    dpsi_dR_hat: DerivativeFunction,
    dpsi_dZ_hat: DerivativeFunction,
    *,
    segment_quadrature_order: int = 4,
) -> float:
    """Return enclosed toroidal current from the normalized poloidal field.

    Positive signed area means counter-clockwise in the plotted ``(R,Z)``
    plane. Its Stokes normal is ``-e_phi`` because ``e_R x e_Z = -e_phi``;
    this orientation is accounted for explicitly.
    """

    points = without_duplicate_endpoint(curve.points_hat)
    area = signed_area(points)
    if area == 0.0:
        raise ValueError("Ampere boundary has zero signed area")
    if (
        not isinstance(segment_quadrature_order, int)
        or isinstance(segment_quadrature_order, bool)
        or not 2 <= segment_quadrature_order <= 16
    ):
        raise ValueError("segment_quadrature_order must be an integer from 2 to 16")
    closed = np.vstack((points, points[0]))
    if np.any(closed[:, 0] <= 0.0) or not np.all(np.isfinite(closed)):
        raise ValueError("Ampere boundary coordinates must be finite with R_hat > 0")
    delta = np.diff(closed, axis=0)
    nodes, weights = np.polynomial.legendre.leggauss(segment_quadrature_order)
    fractions = 0.5 * (nodes + 1.0)
    quadrature_weights = 0.5 * weights
    R = closed[:-1, 0, None] + delta[:, 0, None] * fractions[None, :]
    Z = closed[:-1, 1, None] + delta[:, 1, None] * fractions[None, :]
    dpsi_dR = np.asarray(dpsi_dR_hat(R, Z), dtype=np.float64)
    dpsi_dZ = np.asarray(dpsi_dZ_hat(R, Z), dtype=np.float64)
    if dpsi_dR.shape != R.shape or dpsi_dZ.shape != R.shape:
        raise ValueError("flux derivative functions must preserve boundary shape")
    if not np.all(np.isfinite(dpsi_dR)) or not np.all(np.isfinite(dpsi_dZ)):
        raise ValueError("flux derivatives on Ampere boundary contain NaN or Inf")
    B_R = -dpsi_dZ / R
    B_Z = dpsi_dR / R
    line_integral = float(
        np.sum(
            quadrature_weights[None, :]
            * (
                B_R * delta[:, 0, None]
                + B_Z * delta[:, 1, None]
            )
        )
    )
    return -float(np.sign(area)) * line_integral


def compute_plasma_current(
    source: PlasmaSource,
    scale: PhysicalScale,
    *,
    declared_plasma_current_sign: int,
    ampere_current_hat: float | None = None,
    normalization_relative_failure: float = 2.0e-14,
    ampere_relative_failure: float = 5.0e-3,
) -> PlasmaCurrentDiagnostics:
    """Compute CURRENT from the stored LCFS current-density quadrature.

    The sign declaration is an assertion. It never multiplies or otherwise
    changes the computed current.
    """

    if declared_plasma_current_sign not in (-1, 1):
        raise ValueError("declared_plasma_current_sign must be -1 or +1")
    for value, label in (
        (normalization_relative_failure, "normalization_relative_failure"),
        (ampere_relative_failure, "ampere_relative_failure"),
    ):
        if not np.isfinite(value) or value <= 0.0:
            raise ValueError(f"{label} must be finite and positive")
    recomputed_hat = float(
        np.sum(source.j_phi_hat * source.area_weights_hat2, dtype=np.float64)
    )
    if not np.isclose(
        recomputed_hat,
        source.plasma_current_hat,
        rtol=2.0e-14,
        atol=2.0e-16,
    ):
        raise ValueError("PlasmaSource stored current does not equal its J_phi quadrature")
    current_hat = float(source.plasma_current_hat)
    current_a = float(scale.current_to_si(current_hat))
    current_from_si_quadrature = float(
        np.sum(
            scale.current_density_to_si(source.j_phi_hat)
            * scale.area_to_si(source.area_weights_hat2),
            dtype=np.float64,
        )
    )
    normalization_absolute_error = abs(current_from_si_quadrature - current_a)
    normalization_relative_error = normalization_absolute_error / max(abs(current_a), 1.0)

    errors: list[str] = []
    warnings: list[str] = []
    if current_a == 0.0:
        computed_sign = 0
        errors.append("computed plasma current is exactly zero and has no declared direction")
    else:
        computed_sign = int(np.sign(current_a))
        if computed_sign != declared_plasma_current_sign:
            errors.append(
                "computed plasma-current sign disagrees with plasma_current_sign"
            )
    if normalization_relative_error > normalization_relative_failure:
        errors.append("normalized and direct-SI current integrals disagree")

    ampere_a: float | None = None
    ampere_absolute_error: float | None = None
    ampere_relative_error: float | None = None
    if ampere_current_hat is None:
        warnings.append("independent Ampere-loop current was not supplied")
    else:
        if not np.isfinite(ampere_current_hat):
            raise ValueError("ampere_current_hat must be finite")
        ampere_a = float(scale.current_to_si(ampere_current_hat))
        ampere_absolute_error = abs(ampere_a - current_a)
        ampere_relative_error = ampere_absolute_error / max(
            abs(current_a), abs(ampere_a), 1.0
        )
        if ampere_relative_error > ampere_relative_failure:
            errors.append(
                "J_phi area integral and independent Ampere-loop current disagree"
            )

    success = not errors
    return PlasmaCurrentDiagnostics(
        current_hat=current_hat,
        current_a=current_a,
        current_from_si_quadrature_a=current_from_si_quadrature,
        normalization_absolute_error_a=normalization_absolute_error,
        normalization_relative_error=normalization_relative_error,
        ampere_current_hat=None if ampere_current_hat is None else float(ampere_current_hat),
        ampere_current_a=ampere_a,
        ampere_absolute_error_a=ampere_absolute_error,
        ampere_relative_error=ampere_relative_error,
        declared_plasma_current_sign=declared_plasma_current_sign,
        computed_plasma_current_sign=computed_sign,
        success=success,
        status="success" if success else "failed_validation",
        warnings=tuple(warnings),
        errors=tuple(errors),
    )
