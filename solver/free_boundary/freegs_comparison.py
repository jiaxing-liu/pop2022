"""Validation-only comparison with the independently maintained FreeGS solver.

FreeGS is deliberately imported inside :func:`run_freegs_static_equilibrium`.
It remains an optional development dependency and is never used by the
OpenFusionLab production solver.
"""

from __future__ import annotations

import importlib.metadata
import platform
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.integrate import romb
from scipy.interpolate import RectBivariateSpline, RegularGridInterpolator

from solver.free_boundary.model import FreeBoundaryState, readonly
from solver.reference.contour_geometry import (
    Curve,
    canonicalize_curve,
    compare_curves,
)
from solver.reference.green_function import ring_green_hat
from solver.reference.io import ReferenceCase


FloatArray = NDArray[np.float64]


@dataclass(frozen=True)
class FreeGSValidationSettings:
    """Frozen settings for the M6 independent-solver comparison."""

    grid_size: int = 257
    maximum_iterations: int = 40
    convergence_relative_flux: float = 5.0e-8
    required_consecutive_converged_maps: int = 2
    # An odd count avoids placing either symmetric X-point ray exactly on the
    # saddle.  FreeGS 0.8.2 only shifts away from its first X point.
    separatrix_points: int = 721

    def __post_init__(self) -> None:
        cells = self.grid_size - 1
        if (
            self.grid_size < 129
            or cells & (cells - 1)
            or self.maximum_iterations < 2
            or not 0.0 < self.convergence_relative_flux < 1.0e-4
            or self.required_consecutive_converged_maps < 2
            or self.separatrix_points < 180
        ):
            raise ValueError("invalid FreeGS validation settings")


@dataclass(frozen=True)
class FreeGSStaticResult:
    """A normalized, axis-order-explicit result returned by FreeGS."""

    freegs_version: str
    python_version: str
    numpy_version: str
    invocation: str
    R_hat: FloatArray
    Z_hat: FloatArray
    psi_total_hat: FloatArray
    axis_hat: tuple[float, float]
    x_points_hat: tuple[tuple[float, float], ...]
    lcfs_points_hat: FloatArray
    separatrix_raw_point_count: int
    separatrix_rejected_point_count: int
    separatrix_retained_maximum_relative_flux_error: float
    plasma_current_hat: float
    a_hat: float
    b_hat: float
    fixed_point_relative_history: tuple[float, ...]
    unit_green_maximum_absolute_error: float
    symmetry_projection_applied: bool
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        R = readonly(self.R_hat)
        Z = readonly(self.Z_hat)
        psi = readonly(self.psi_total_hat)
        lcfs = readonly(self.lcfs_points_hat)
        object.__setattr__(self, "R_hat", R)
        object.__setattr__(self, "Z_hat", Z)
        object.__setattr__(self, "psi_total_hat", psi)
        object.__setattr__(self, "lcfs_points_hat", lcfs)
        if psi.shape != (len(Z), len(R)):
            raise ValueError("FreeGS result must use internal (NZ,NR) ordering")
        if lcfs.ndim != 2 or lcfs.shape[1] != 2 or len(lcfs) < 16:
            raise ValueError("FreeGS LCFS has invalid shape")
        scalars = (
            self.plasma_current_hat,
            self.a_hat,
            self.b_hat,
            self.unit_green_maximum_absolute_error,
            self.separatrix_retained_maximum_relative_flux_error,
            *self.fixed_point_relative_history,
            *self.axis_hat,
            *(value for point in self.x_points_hat for value in point),
        )
        if not all(np.isfinite(value) for value in scalars):
            raise ValueError("FreeGS result contains nonfinite diagnostics")
        if self.success != (self.status == "converged" and not self.errors):
            raise ValueError("FreeGS success/status fields disagree")


@dataclass(frozen=True)
class FreeGSComparison:
    field_maximum_relative_to_span: float
    field_rms_relative_to_span: float
    gauge_offset_hat: float
    axis_distance_hat: float
    limiting_x_distance_hat: float
    lcfs_bidirectional_distance_hat: float
    lcfs_relative_area_difference: float
    plasma_current_relative_difference: float
    a_relative_difference: float
    b_relative_difference: float
    thresholds: dict[str, float]
    success: bool
    status: str
    errors: tuple[str, ...]


def _relative(first: float, second: float) -> float:
    return abs(first - second) / max(abs(first), abs(second), np.finfo(float).tiny)


def _select_nearest(
    candidates: list[tuple[float, float, float]],
    seed: tuple[float, float],
    *,
    label: str,
    maximum_distance: float = 0.03,
) -> tuple[float, float, float]:
    if not candidates:
        raise ValueError(f"FreeGS did not find a candidate {label}")
    ranked = sorted(
        candidates,
        key=lambda point: (point[0] - seed[0]) ** 2 + (point[1] - seed[1]) ** 2,
    )
    distance = float(np.hypot(ranked[0][0] - seed[0], ranked[0][1] - seed[1]))
    if distance > maximum_distance:
        raise ValueError(f"FreeGS {label} left the tracked topology branch")
    if len(ranked) > 1:
        second = float(np.hypot(ranked[1][0] - seed[0], ranked[1][1] - seed[1]))
        if abs(second - distance) <= 64.0 * np.finfo(float).eps:
            raise ValueError(f"FreeGS has multiple equally plausible {label} candidates")
    return tuple(float(value) for value in ranked[0])


class _FixedIpPaxisConstantProfile:
    """Exact M5 closure expressed through FreeGS profile hooks.

    The profile selects the already-declared topology branch without using
    FreeGS's optional monotonic-X filter.  FreeGS still supplies critical-point
    candidates, the core flood fill, the Green boundary and the elliptic solve.
    """

    def __init__(
        self,
        critical_module: Any,
        mu0: float,
        *,
        axis_seed: tuple[float, float],
        x_seeds: tuple[tuple[float, float], ...],
        paxis_si: float,
        plasma_current_si: float,
        fvac_si: float,
    ) -> None:
        self.critical = critical_module
        self.mu0 = float(mu0)
        self.axis_seed = axis_seed
        self.x_seeds = x_seeds
        self.paxis_si = float(paxis_si)
        self.plasma_current_si = float(plasma_current_si)
        self._fvac = float(fvac_si)
        self._pprime = np.nan
        self._ffprime = np.nan
        self.psi_axis = np.nan
        self.psi_bndry = np.nan
        self.selected_axis: tuple[float, float, float] | None = None
        self.selected_x_points: tuple[tuple[float, float, float], ...] = ()

    def Jtor(self, R, Z, psi, psi_bndry=None):  # noqa: N802 - FreeGS API
        del psi_bndry
        opoints, xpoints = self.critical.find_critical(
            R, Z, psi, discard_xpoints=False
        )
        axis = _select_nearest(opoints, self.axis_seed, label="magnetic axis")
        selected = tuple(
            _select_nearest(xpoints, seed, label=f"X point {index}")
            for index, seed in enumerate(self.x_seeds)
        )
        if len({(point[0], point[1]) for point in selected}) != len(selected):
            raise ValueError("FreeGS mapped distinct X seeds to the same candidate")
        boundary_flux = float(np.mean([point[2] for point in selected]))
        x_flux_spread = max(abs(point[2] - boundary_flux) for point in selected)
        span = boundary_flux - axis[2]
        if span <= 0.0 or x_flux_spread > 2.0e-5 * span:
            raise ValueError("FreeGS X-point fluxes do not define one separatrix")
        mask = self.critical.core_mask(
            R, Z, psi, [axis], list(selected), boundary_flux
        )
        dR = float(R[1, 0] - R[0, 0])
        dZ = float(Z[0, 1] - Z[0, 0])
        radial_moment = float(romb(romb(mask * R)) * dR * dZ)
        inverse_radial_moment = float(romb(romb(mask / R)) * dR * dZ)
        pprime = self.paxis_si / (axis[2] - boundary_flux)
        ffprime = self.mu0 * (
            self.plasma_current_si - pprime * radial_moment
        ) / inverse_radial_moment
        current = mask * (R * pprime + ffprime / (self.mu0 * R))
        if not np.all(np.isfinite(current)):
            raise ValueError("FreeGS profile produced nonfinite current")
        self._pprime = float(pprime)
        self._ffprime = float(ffprime)
        self.psi_axis = float(axis[2])
        self.psi_bndry = boundary_flux
        self.selected_axis = axis
        self.selected_x_points = selected
        self.mask = mask
        return current

    def pprime(self, psinorm):
        return np.zeros_like(psinorm, dtype=float) + self._pprime

    def ffprime(self, psinorm):
        return np.zeros_like(psinorm, dtype=float) + self._ffprime

    def pressure(self, psinorm, out=None):
        del out
        return self.paxis_si * (1.0 - np.asarray(psinorm))

    def fpol(self, psinorm, out=None):
        del out
        normalized = np.asarray(psinorm)
        delta = (normalized - 1.0) * (self.psi_bndry - self.psi_axis)
        return np.sqrt(self._fvac**2 + 2.0 * self._ffprime * delta)

    def fvac(self):
        return self._fvac


def _freegs_machine(state: FreeBoundaryState, case: ReferenceCase, machine, mu0):
    filament_map = {filament.id: filament for filament in case.filaments}
    coils = []
    for group_index, group in enumerate(case.current_groups):
        for member in group.members:
            filament = filament_map[member.filament_id]
            current_si = (
                state.currents_hat[group_index] * member.multiplier / mu0
            )
            coils.append(
                (
                    filament.id,
                    machine.Coil(
                        filament.R_hat,
                        filament.Z_hat,
                        current=float(current_si),
                        control=False,
                    ),
                )
            )
    return machine.Machine(coils)


def _unit_green_check(machine, mu0: float, case: ReferenceCase) -> float:
    filament = case.filaments[0]
    coil = machine.Coil(
        filament.R_hat,
        filament.Z_hat,
        current=1.0 / mu0,
        control=False,
    )
    R = np.array([0.847, 0.913, 0.991, 1.037, 1.163])
    Z = np.array([-0.133, 0.071, -0.019, 0.149, -0.097])
    external = np.asarray(coil.psi(R, Z), dtype=np.float64)
    internal = ring_green_hat(R, Z, filament.R_hat, filament.Z_hat)
    return float(np.max(np.abs(external - internal)))


def run_freegs_static_equilibrium(
    state: FreeBoundaryState,
    case: ReferenceCase,
    *,
    settings: FreeGSValidationSettings | None = None,
) -> FreeGSStaticResult:
    """Solve the same static fixed-Ip/fixed-paxis problem using FreeGS."""

    settings = settings or FreeGSValidationSettings()
    if not state.success or state.case_id != case.case_id:
        raise ValueError("FreeGS comparison requires a matching successful state")
    if state.group_ids != tuple(group.id for group in case.current_groups):
        raise ValueError("FreeGS comparison current-group identity mismatch")
    total_odd = np.max(np.abs(state.psi_total_hat - state.psi_total_hat[::-1]))
    total_scale = max(float(np.max(np.abs(state.psi_total_hat))), np.finfo(float).tiny)
    # The M5 nonlinear residual permits a sub-nanoflux odd roundoff component;
    # the exact source/coil configuration is nevertheless symmetry-qualified.
    if total_odd / total_scale > 2.0e-9:
        raise ValueError("FreeGS M6 adapter currently requires exact up/down symmetry")

    try:
        from freegs import critical, equilibrium, machine
        from freegs.gradshafranov import mu0
    except ImportError as error:  # pragma: no cover - exercised by optional env
        raise RuntimeError("FreeGS 0.8.2 is not installed") from error
    version = importlib.metadata.version("FreeGS")
    if version != "0.8.2":
        raise RuntimeError(f"expected FreeGS 0.8.2, found {version}")

    tokamak = _freegs_machine(state, case, machine, mu0)
    R = np.linspace(state.R_hat[0], state.R_hat[-1], settings.grid_size)
    Z = np.linspace(state.Z_hat[0], state.Z_hat[-1], settings.grid_size)
    RR, ZZ = np.meshgrid(R, Z, indexing="ij")
    interpolator = RegularGridInterpolator(
        (state.Z_hat, state.R_hat),
        state.psi_plasma_hat,
        method="linear",
        bounds_error=True,
    )
    plasma = interpolator(
        np.column_stack((ZZ.ravel(), RR.ravel()))
    ).reshape(settings.grid_size, settings.grid_size)
    eq = equilibrium.Equilibrium(
        tokamak,
        Rmin=float(R[0]),
        Rmax=float(R[-1]),
        Zmin=float(Z[0]),
        Zmax=float(Z[-1]),
        nx=settings.grid_size,
        ny=settings.grid_size,
        psi=plasma,
        order=2,
    )
    profile = _FixedIpPaxisConstantProfile(
        critical,
        mu0,
        axis_seed=(state.topology.axis.R_hat, state.topology.axis.Z_hat),
        x_seeds=tuple((point.R_hat, point.Z_hat) for point in state.topology.x_points),
        paxis_si=state.axis_pressure_target_hat / mu0,
        plasma_current_si=state.plasma_current_target_hat / mu0,
        fvac_si=state.boundary_f_hat,
    )
    span = state.topology.boundary.flux_span_hat
    history: list[float] = []
    consecutive = 0
    for _ in range(settings.maximum_iterations):
        before = np.asarray(eq.psi(), dtype=np.float64)
        eq.solve(profile, psi=before)
        # The supplied machine and physical state are exactly symmetric.  This
        # projection prevents FreeGS's grid-level X-candidate tie from injecting
        # an unphysical odd component into an otherwise independent solve.
        symmetric_plasma = 0.5 * (eq.plasma_psi + eq.plasma_psi[:, ::-1])
        eq._updatePlasmaPsi(symmetric_plasma)
        after = np.asarray(eq.psi(), dtype=np.float64)
        difference = after - before
        difference -= float(np.mean(difference))
        relative = float(np.max(np.abs(difference)) / span)
        history.append(relative)
        if relative <= settings.convergence_relative_flux:
            consecutive += 1
        else:
            consecutive = 0
        if consecutive >= settings.required_consecutive_converged_maps:
            break
    else:
        raise RuntimeError(
            "FreeGS validation fixed-point iteration did not reach the frozen threshold"
        )

    final_total = np.asarray(eq.psi(), dtype=np.float64)
    final_current = profile.Jtor(eq.R, eq.Z, final_total)
    if profile.selected_axis is None or not profile.selected_x_points:
        raise RuntimeError("FreeGS validation profile did not retain topology")
    eq.psi_axis = profile.psi_axis
    eq.psi_bndry = profile.psi_bndry
    raw_separatrix = np.asarray(
        critical.find_separatrix(
            eq,
            opoint=[profile.selected_axis],
            xpoint=list(profile.selected_x_points),
            ntheta=settings.separatrix_points,
            psi=final_total,
        ),
        dtype=np.float64,
    )[:, :2]
    # FreeGS 0.8.2's ray root returns the magnetic-axis endpoint for a ray
    # sufficiently close to either X point.  Its built-in guard only handles
    # the first X point.  Reject only points that fail FreeGS's *own* isoflux
    # equation; the retained curve remains entirely third-party generated.
    flux_spline = RectBivariateSpline(R, Z, final_total)
    separatrix_flux = flux_spline.ev(
        raw_separatrix[:, 0], raw_separatrix[:, 1]
    )
    separatrix_relative_error = np.abs(
        separatrix_flux - profile.psi_bndry
    ) / (profile.psi_bndry - profile.psi_axis)
    retained = separatrix_relative_error <= 1.0e-3
    rejected_count = int(np.count_nonzero(~retained))
    if rejected_count > 2 * len(profile.selected_x_points):
        raise RuntimeError("FreeGS separatrix returned too many non-isoflux rays")
    separatrix = raw_separatrix[retained]
    if len(separatrix) < settings.separatrix_points - 2 * len(profile.selected_x_points):
        raise RuntimeError("FreeGS separatrix retained too few verified rays")
    retained_flux_error = float(np.max(separatrix_relative_error[retained]))
    dR = float(R[1] - R[0])
    dZ = float(Z[1] - Z[0])
    current_hat = float(romb(romb(final_current)) * dR * dZ * mu0)
    errors: list[str] = []
    if _relative(current_hat, state.plasma_current_target_hat) > 5.0e-12:
        errors.append("FreeGS normalized plasma current does not match the target")
    green_error = _unit_green_check(machine, mu0, case)
    if green_error > 5.0e-15:
        errors.append("FreeGS and OpenFusionLab unit Green functions disagree")
    axis = profile.selected_axis
    x_points = profile.selected_x_points
    return FreeGSStaticResult(
        freegs_version=version,
        python_version=platform.python_version(),
        numpy_version=np.__version__,
        invocation=(
            "FreeGS Equilibrium(order=2) + validation-only fixed-Ip/fixed-paxis "
            "constant-profile adapter + FreeGS freeBoundary/critical/find_separatrix"
        ),
        R_hat=R,
        Z_hat=Z,
        psi_total_hat=final_total.T,
        axis_hat=(axis[0], axis[1]),
        x_points_hat=tuple((point[0], point[1]) for point in x_points),
        lcfs_points_hat=separatrix,
        separatrix_raw_point_count=len(raw_separatrix),
        separatrix_rejected_point_count=rejected_count,
        separatrix_retained_maximum_relative_flux_error=retained_flux_error,
        plasma_current_hat=current_hat,
        a_hat=float(-profile._pprime * mu0),
        b_hat=float(-profile._ffprime),
        fixed_point_relative_history=tuple(history),
        unit_green_maximum_absolute_error=green_error,
        symmetry_projection_applied=True,
        success=not errors,
        status="converged" if not errors else "failed_validation",
        warnings=(
            "FreeGS 0.8.2 requires Python 3.12/NumPy 1.26 for this validation; "
            "its critical-point scalar assignment is incompatible with NumPy 2.",
            "FreeGS 0.8.2 separatrix rays that failed its own isoflux equation "
            f"were rejected ({rejected_count}/{len(raw_separatrix)} points).",
        ),
        errors=tuple(errors),
    )


def compare_freegs_state(
    state: FreeBoundaryState,
    external: FreeGSStaticResult,
) -> FreeGSComparison:
    """Compare independent fields/geometries using predeclared M6 thresholds."""

    if not external.success:
        raise ValueError("cannot compare a failed FreeGS result")
    interpolator = RegularGridInterpolator(
        (external.Z_hat, external.R_hat),
        external.psi_total_hat,
        method="linear",
        bounds_error=True,
    )
    RR, ZZ = np.meshgrid(state.R_hat, state.Z_hat, indexing="xy")
    external_on_internal = interpolator(
        np.column_stack((ZZ.ravel(), RR.ravel()))
    ).reshape(state.psi_total_hat.shape)
    normalized = (
        state.psi_total_hat - state.topology.axis.psi_hat
    ) / state.topology.boundary.flux_span_hat
    core = normalized <= 0.9
    difference = external_on_internal - state.psi_total_hat
    gauge = float(np.median(difference[core]))
    aligned = difference - gauge
    span = state.topology.boundary.flux_span_hat
    field_max = float(np.max(np.abs(aligned[core])) / span)
    field_rms = float(np.sqrt(np.mean(aligned[core] ** 2)) / span)
    axis_distance = float(
        np.hypot(
            external.axis_hat[0] - state.topology.axis.R_hat,
            external.axis_hat[1] - state.topology.axis.Z_hat,
        )
    )
    limiting = state.topology.x_points[state.topology.limiting_x_point_index]
    x_distance = min(
        float(np.hypot(point[0] - limiting.R_hat, point[1] - limiting.Z_hat))
        for point in external.x_points_hat
    )
    internal_curve = Curve(
        state.topology.boundary.curve.points_hat,
        state.topology.boundary.psi_boundary_hat,
        "openfusionlab_exact",
        True,
        "counter_clockwise",
    )
    external_curve = canonicalize_curve(
        external.lcfs_points_hat,
        level_hat=0.0,
        method="freegs_0.8.2_find_separatrix",
        axis_Z_hat=external.axis_hat[1],
    )
    geometry = compare_curves(internal_curve, external_curve, sample_count=1440)
    thresholds = {
        "field_maximum_relative_to_span": 2.0e-2,
        "axis_distance_hat": 3.0e-3,
        "limiting_x_distance_hat": 3.0e-3,
        "lcfs_bidirectional_distance_hat": 5.0e-3,
        "plasma_current_relative_difference": 5.0e-10,
        "a_relative_difference": 3.0e-3,
        "b_relative_difference": 3.0e-3,
    }
    values = {
        "field_maximum_relative_to_span": field_max,
        "axis_distance_hat": axis_distance,
        "limiting_x_distance_hat": x_distance,
        "lcfs_bidirectional_distance_hat": geometry.maximum_bidirectional_distance_hat,
        "plasma_current_relative_difference": _relative(
            external.plasma_current_hat, state.plasma_current_target_hat
        ),
        "a_relative_difference": _relative(external.a_hat, state.a_hat),
        "b_relative_difference": _relative(external.b_hat, state.b_hat),
    }
    errors = tuple(
        f"FreeGS {name} exceeds frozen threshold: {value:.9g} > {thresholds[name]:.9g}"
        for name, value in values.items()
        if value > thresholds[name]
    )
    return FreeGSComparison(
        field_maximum_relative_to_span=field_max,
        field_rms_relative_to_span=field_rms,
        gauge_offset_hat=gauge,
        axis_distance_hat=axis_distance,
        limiting_x_distance_hat=x_distance,
        lcfs_bidirectional_distance_hat=geometry.maximum_bidirectional_distance_hat,
        lcfs_relative_area_difference=geometry.relative_area_difference,
        plasma_current_relative_difference=values[
            "plasma_current_relative_difference"
        ],
        a_relative_difference=values["a_relative_difference"],
        b_relative_difference=values["b_relative_difference"],
        thresholds=thresholds,
        success=not errors,
        status="passed" if not errors else "failed_validation",
        errors=errors,
    )
