"""Construction and validation of a physical GEQDSK from a forward equilibrium."""

from __future__ import annotations

from dataclasses import dataclass
import re
import time

import numpy as np
from numpy.typing import NDArray
from scipy.interpolate import RegularGridInterpolator

from solver.geqdsk.config import GEQDSKConfig
from solver.geqdsk.current import (
    PlasmaCurrentDiagnostics,
    ampere_current_hat_from_boundary,
    compute_plasma_current,
)
from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.profiles import SolovevProfiles, build_solovev_profiles
from solver.geqdsk.q_profile import QProfileResult, build_q_profile
from solver.reference.coil_response import coil_flux_at_points
from solver.reference.contour_geometry import (
    point_in_polygon,
    signed_area,
    without_duplicate_endpoint,
)
from solver.reference.forward_solver import ForwardEquilibrium
from solver.reference.plasma_current import plasma_flux_at_points
from solver.reference.solovev_basis import derivative, flux
from solver.reference.total_flux import FluxComponents, compute_flux_components


@dataclass(frozen=True)
class GEQDSKBuildDiagnostics:
    axis_total_flux_error_hat: float
    axis_total_relative_flux_error: float
    boundary_maximum_flux_error_hat: float
    boundary_rms_flux_error_hat: float
    boundary_maximum_relative_flux_error: float
    maximum_interior_flux_error_hat: float
    maximum_interior_relative_flux_error: float
    maximum_decomposition_error_hat: float
    f_boundary_relative_error: float
    pressure_derivative_relative_error: float
    f_derivative_relative_error: float
    lcfs_point_count: int
    lcfs_orientation: str
    limiter_mode: str
    limiter_point_count: int
    array_axis_order: tuple[str, str]


@dataclass(frozen=True)
class GEQDSKBuildResult:
    data: GEQDSKData
    profiles: SolovevProfiles
    current: PlasmaCurrentDiagnostics
    q_profile: QProfileResult
    flux_components: FluxComponents
    diagnostics: GEQDSKBuildDiagnostics
    elapsed_time_s: float
    external_compatibility_status: str
    production_ready: bool
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]


@dataclass(frozen=True)
class GEQDSKValidationResult:
    success: bool
    status: str
    maximum_boundary_relative_flux_error: float
    maximum_pprime_relative_error: float
    maximum_ffprim_relative_error: float
    profile_quantization_relative_bound: float
    effective_profile_derivative_tolerance: float
    maximum_q_adjacent_relative_jump: float
    boundary_signed_area_m2: float
    boundary_contains_axis: bool
    warnings: tuple[str, ...]
    errors: tuple[str, ...]


@dataclass(frozen=True)
class IndependentFormatResult:
    success: bool
    nw: int
    nh: int
    nbbbs: int
    limitr: int
    psirz_maximum_absolute_difference: float
    message: str


def _analytic_functions(equilibrium: ForwardEquilibrium):
    problem = equilibrium.case.problem
    solution = equilibrium.coefficient_numpy

    def value(R, Z):
        return flux(
            R,
            Z,
            problem.a_hat,
            problem.b_hat,
            solution.coefficients_hat,
            problem.basis_indices,
        )

    def differentiated(operator: str):
        return lambda R, Z: derivative(
            operator,
            R,
            Z,
            problem.a_hat,
            problem.b_hat,
            solution.coefficients_hat,
            problem.basis_indices,
        )

    return value, differentiated("dR"), differentiated("dZ")


def _relative(error: float, scale: float) -> float:
    return abs(error) / max(abs(scale), np.finfo(float).tiny)


def _profile_derivative_relative_errors(profiles: SolovevProfiles) -> tuple[float, float]:
    p_scale = max(
        float(np.max(np.abs(profiles.pprime_pa_per_wb_per_rad))),
        np.finfo(float).tiny,
    )
    f_scale = max(float(np.max(np.abs(profiles.ffprim_t))), np.finfo(float).tiny)
    return (
        profiles.consistency.maximum_pprime_finite_difference_error / p_scale,
        profiles.consistency.maximum_ffprim_finite_difference_error / f_scale,
    )


def _limiter_points(config: GEQDSKConfig) -> NDArray[np.float64]:
    points = np.array(config.limiter.points_m, copy=True)
    if len(points) > 3 and np.linalg.norm(points[0] - points[-1]) <= 1e-12:
        points = points[:-1]
    return points


def build_geqdsk(
    equilibrium: ForwardEquilibrium, config: GEQDSKConfig
) -> GEQDSKBuildResult:
    started = time.perf_counter()
    if not equilibrium.success:
        raise ValueError("cannot export a forward equilibrium whose success flag is false")
    scale = config.scale
    flux_span_hat = equilibrium.lcfs.psi_boundary_hat - equilibrium.lcfs.psi_axis_hat
    if flux_span_hat == 0.0:
        raise ValueError("cannot export a zero-span equilibrium")
    lcfs_points_hat = without_duplicate_endpoint(equilibrium.lcfs.exact_curve.points_hat)
    if signed_area(lcfs_points_hat) <= 0.0:
        raise ValueError("validated LCFS must be counter-clockwise for GEQDSK export")
    if not point_in_polygon(equilibrium.case.problem.magnetic_axis, lcfs_points_hat):
        raise ValueError("validated LCFS does not contain the magnetic axis")
    normalized_grid = config.grid.normalized_spec(scale)
    if (
        np.min(lcfs_points_hat[:, 0]) < normalized_grid.R_min_hat
        or np.max(lcfs_points_hat[:, 0]) > normalized_grid.R_max_hat
        or np.min(lcfs_points_hat[:, 1]) < normalized_grid.Z_min_hat
        or np.max(lcfs_points_hat[:, 1]) > normalized_grid.Z_max_hat
    ):
        raise ValueError("physical GEQDSK grid does not contain the validated LCFS")

    flux_components = compute_flux_components(
        equilibrium.case.problem,
        equilibrium.coefficient_numpy,
        equilibrium.plasma_source,
        equilibrium.case.filaments,
        equilibrium.case.current_groups,
        equilibrium.pf_solution.currents_hat,
        equilibrium.lcfs.exact_curve,
        normalized_grid,
        epsilon_hat2=equilibrium.case.integration.green_epsilon_hat2,
        chunk_size=equilibrium.case.integration.chunk_size,
    )
    simag_si = float(scale.flux_to_si(equilibrium.lcfs.psi_axis_hat))
    sibry_si = float(scale.flux_to_si(equilibrium.lcfs.psi_boundary_hat))
    profiles = build_solovev_profiles(
        simag_wb_per_rad=simag_si,
        sibry_wb_per_rad=sibry_si,
        nw=config.grid.NW,
        a_hat=equilibrium.case.problem.a_hat,
        b_hat=equilibrium.case.problem.b_hat,
        scale=scale,
        pressure=config.pressure,
        f_profile=config.f_profile,
    )
    expected_boundary_f = config.rcentr_m * config.bcentr_t
    f_boundary_relative_error = _relative(
        profiles.fpol_m_t[-1] - expected_boundary_f, expected_boundary_f
    )

    flux_function, dpsi_dR, dpsi_dZ = _analytic_functions(equilibrium)
    q_profile = build_q_profile(
        grid=equilibrium.analytic_grid,
        flux_function=flux_function,
        dpsi_dR_hat=dpsi_dR,
        dpsi_dZ_hat=dpsi_dZ,
        axis=equilibrium.case.problem.magnetic_axis,
        psi_axis_hat=equilibrium.lcfs.psi_axis_hat,
        psi_boundary_hat=equilibrium.lcfs.psi_boundary_hat,
        axis_hessian_hat=equilibrium.axis_diagnostics.hessian_hat,
        fpol_m_t=profiles.fpol_m_t,
        scale=scale,
        settings=config.q_profile,
    )
    ampere_hat = ampere_current_hat_from_boundary(
        equilibrium.lcfs.exact_curve, dpsi_dR, dpsi_dZ
    )
    current = compute_plasma_current(
        equilibrium.plasma_source,
        scale,
        declared_plasma_current_sign=config.plasma_current_sign,
        ampere_current_hat=ampere_hat,
        normalization_relative_failure=(
            config.validation.current_normalization_relative_failure
        ),
        ampere_relative_failure=config.validation.current_ampere_relative_failure,
    )

    axis_R, axis_Z = equilibrium.case.problem.magnetic_axis
    plasma_axis = float(
        np.asarray(
            plasma_flux_at_points(
                equilibrium.plasma_source,
                np.array([axis_R]),
                np.array([axis_Z]),
                epsilon_hat2=equilibrium.case.integration.green_epsilon_hat2,
                chunk_size=equilibrium.case.integration.chunk_size,
            )
        )[0]
    )
    coil_axis = float(
        np.asarray(
            coil_flux_at_points(
                np.array([axis_R]),
                np.array([axis_Z]),
                equilibrium.case.filaments,
                equilibrium.case.current_groups,
                equilibrium.pf_solution.currents_hat,
            )
        )[0]
    )
    axis_error_hat = plasma_axis + coil_axis - equilibrium.lcfs.psi_axis_hat
    axis_relative = _relative(axis_error_hat, flux_span_hat)
    boundary = equilibrium.lcfs_validation
    interior_relative = _relative(
        flux_components.maximum_interior_analytic_error_hat, flux_span_hat
    )
    pressure_derivative_relative, f_derivative_relative = (
        _profile_derivative_relative_errors(profiles)
    )
    limiter_points = _limiter_points(config)
    lcfs_points_m = scale.length_to_si(lcfs_points_hat)

    data = GEQDSKData(
        case_label=config.case_label,
        idum=0,
        nw=config.grid.NW,
        nh=config.grid.NH,
        rdim_m=config.grid.R_max_m - config.grid.R_min_m,
        zdim_m=config.grid.Z_max_m - config.grid.Z_min_m,
        rcentr_m=config.rcentr_m,
        rleft_m=config.grid.R_min_m,
        zmid_m=0.5 * (config.grid.Z_min_m + config.grid.Z_max_m),
        rmaxis_m=float(scale.length_to_si(axis_R)),
        zmaxis_m=float(scale.length_to_si(axis_Z)),
        simag_wb_per_rad=simag_si,
        sibry_wb_per_rad=sibry_si,
        bcentr_t=config.bcentr_t,
        current_a=current.current_a,
        fpol_m_t=profiles.fpol_m_t,
        pres_pa=profiles.pres_pa,
        ffprim_t=profiles.ffprim_t,
        pprime_pa_per_wb_per_rad=profiles.pprime_pa_per_wb_per_rad,
        psirz_wb_per_rad=scale.flux_to_si(flux_components.psi_total_hat),
        qpsi=q_profile.qpsi,
        rbbbs_m=lcfs_points_m[:, 0],
        zbbbs_m=lcfs_points_m[:, 1],
        rlim_m=limiter_points[:, 0] if len(limiter_points) else np.array([]),
        zlim_m=limiter_points[:, 1] if len(limiter_points) else np.array([]),
    )
    diagnostics = GEQDSKBuildDiagnostics(
        axis_total_flux_error_hat=axis_error_hat,
        axis_total_relative_flux_error=axis_relative,
        boundary_maximum_flux_error_hat=boundary.maximum_error_hat,
        boundary_rms_flux_error_hat=boundary.rms_error_hat,
        boundary_maximum_relative_flux_error=boundary.maximum_relative_to_span,
        maximum_interior_flux_error_hat=(
            flux_components.maximum_interior_analytic_error_hat
        ),
        maximum_interior_relative_flux_error=interior_relative,
        maximum_decomposition_error_hat=flux_components.maximum_decomposition_error_hat,
        f_boundary_relative_error=f_boundary_relative_error,
        pressure_derivative_relative_error=pressure_derivative_relative,
        f_derivative_relative_error=f_derivative_relative,
        lcfs_point_count=len(lcfs_points_hat),
        lcfs_orientation="counter_clockwise",
        limiter_mode=config.limiter.mode,
        limiter_point_count=len(limiter_points),
        array_axis_order=("Z", "R"),
    )
    errors: list[str] = []
    warnings = list(profiles.warnings) + list(q_profile.warnings) + list(current.warnings)
    if axis_relative > config.validation.maximum_axis_relative_flux_error:
        errors.append("total flux at the analytic magnetic axis exceeds tolerance")
    if (
        boundary.maximum_relative_to_span
        > config.validation.maximum_boundary_relative_flux_error
    ):
        errors.append("total LCFS flux error exceeds GEQDSK export tolerance")
    if interior_relative > config.validation.maximum_interior_relative_flux_error:
        errors.append("interior total/analytic flux error exceeds export tolerance")
    if flux_components.maximum_decomposition_error_hat != 0.0:
        errors.append("GEQDSK total flux is not the exact plasma-plus-coil sum")
    if f_boundary_relative_error > config.validation.f_boundary_relative_tolerance:
        errors.append("boundary FPOL disagrees with RCENTR*BCENTR")
    if (
        max(pressure_derivative_relative, f_derivative_relative)
        > config.validation.profile_derivative_relative_tolerance
    ):
        errors.append("GEQDSK profile finite-difference consistency exceeds tolerance")
    if not current.success:
        errors.extend(current.errors)
    if not q_profile.success:
        errors.extend(q_profile.errors)
    if config.limiter.mode == "demonstration":
        warnings.append("limiter is explicitly a demonstration contour, not device geometry")
    warnings.append(
        "no supplied external g-file sample or third-party parser has been validated; "
        "project-independent fixed-width parsing is checked at serialization"
    )
    success = not errors
    production_ready = False
    status = "experimental_unvalidated" if success else "failed_validation"
    return GEQDSKBuildResult(
        data=data,
        profiles=profiles,
        current=current,
        q_profile=q_profile,
        flux_components=flux_components,
        diagnostics=diagnostics,
        elapsed_time_s=time.perf_counter() - started,
        external_compatibility_status="pending_independent_serialization_check",
        production_ready=production_ready,
        success=success,
        status=status,
        warnings=tuple(warnings),
        errors=tuple(errors),
    )


def validate_geqdsk_data(
    data: GEQDSKData,
    *,
    maximum_boundary_relative_flux_error: float = 5e-2,
    maximum_profile_derivative_relative_error: float = 5e-5,
    maximum_q_adjacent_relative_jump: float = 0.75,
) -> GEQDSKValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    if data.nbbbs < 3:
        errors.append("GEQDSK boundary has fewer than three points")
        boundary_area = 0.0
        contains_axis = False
        boundary_relative = float("inf")
    else:
        points = np.column_stack((data.rbbbs_m, data.zbbbs_m))
        if np.linalg.norm(points[0] - points[-1]) <= 1e-12:
            errors.append("GEQDSK boundary includes a duplicate terminal point")
        boundary_area = signed_area(points)
        if boundary_area <= 0.0:
            errors.append("GEQDSK boundary is not counter-clockwise")
        contains_axis = point_in_polygon((data.rmaxis_m, data.zmaxis_m), points)
        if not contains_axis:
            errors.append("GEQDSK boundary does not contain magnetic axis")
        interpolator = RegularGridInterpolator(
            (data.z_grid_m, data.r_grid_m),
            data.psirz_wb_per_rad,
            bounds_error=False,
            fill_value=np.nan,
        )
        boundary_flux = interpolator(np.column_stack((data.zbbbs_m, data.rbbbs_m)))
        span = data.sibry_wb_per_rad - data.simag_wb_per_rad
        if not np.all(np.isfinite(boundary_flux)):
            boundary_relative = float("inf")
            errors.append("GEQDSK boundary lies outside PSIRZ grid")
        else:
            boundary_relative = float(
                np.max(np.abs(boundary_flux - data.sibry_wb_per_rad)) / abs(span)
            )
            if boundary_relative > maximum_boundary_relative_flux_error:
                errors.append("interpolated PSIRZ boundary error exceeds tolerance")

    psi = np.linspace(data.simag_wb_per_rad, data.sibry_wb_per_rad, data.nw)
    pprime_fd = np.gradient(data.pres_pa, psi, edge_order=2)
    ffprim_fd = np.gradient(0.5 * data.fpol_m_t**2, psi, edge_order=2)
    pprime_relative = float(
        np.max(np.abs(pprime_fd - data.pprime_pa_per_wb_per_rad))
        / max(float(np.max(np.abs(data.pprime_pa_per_wb_per_rad))), 1.0)
    )
    ffprim_relative = float(
        np.max(np.abs(ffprim_fd - data.ffprim_t))
        / max(float(np.max(np.abs(data.ffprim_t))), 1.0)
    )
    # e16.9 has ten significant decimal digits.  Differentiating adjacent
    # profile records amplifies their unavoidable quantization, especially for
    # nearly constant F.  The one-sided edge_order=2 stencil has absolute
    # coefficient sum 4/dpsi, which gives a conservative file-format bound.
    nonzero_pressure = np.abs(data.pres_pa[np.nonzero(data.pres_pa)])
    pressure_magnitude = (
        float(np.max(nonzero_pressure)) if len(nonzero_pressure) else 1.0
    )
    pressure_half_step = 0.5 * 10.0 ** (np.floor(np.log10(pressure_magnitude)) - 9.0)
    f_magnitude = float(np.max(np.abs(data.fpol_m_t)))
    f_half_step = 0.5 * 10.0 ** (np.floor(np.log10(f_magnitude)) - 9.0)
    half_f_squared_error = f_magnitude * f_half_step + 0.5 * f_half_step**2
    dpsi = abs(psi[1] - psi[0])
    p_quantization_relative = (4.0 * pressure_half_step / dpsi) / max(
        float(np.max(np.abs(data.pprime_pa_per_wb_per_rad))), 1.0
    )
    f_quantization_relative = (4.0 * half_f_squared_error / dpsi) / max(
        float(np.max(np.abs(data.ffprim_t))), 1.0
    )
    quantization_bound = 1.05 * max(
        p_quantization_relative, f_quantization_relative
    )
    effective_profile_tolerance = max(
        maximum_profile_derivative_relative_error, quantization_bound
    )
    if quantization_bound > maximum_profile_derivative_relative_error:
        warnings.append(
            "e16.9 profile quantization bound exceeds the nominal derivative tolerance"
        )
    if max(pprime_relative, ffprim_relative) > effective_profile_tolerance:
        errors.append("PRES/PPRIME or FPOL/FFPRIM consistency exceeds tolerance")
    if np.any(data.pres_pa < 0.0):
        errors.append("GEQDSK pressure profile contains negative values")
    if np.any(data.fpol_m_t == 0.0) or np.any(np.sign(data.fpol_m_t) != np.sign(data.fpol_m_t[0])):
        errors.append("GEQDSK FPOL changes branch or reaches zero")
    if np.any(data.qpsi == 0.0) or np.any(np.sign(data.qpsi) != np.sign(data.qpsi[0])):
        errors.append("GEQDSK QPSI is zero or changes sign")
    q_jumps = np.abs(np.diff(data.qpsi)) / np.maximum(
        np.maximum(np.abs(data.qpsi[:-1]), np.abs(data.qpsi[1:])),
        np.finfo(float).tiny,
    )
    q_jump = float(np.max(q_jumps))
    if q_jump > maximum_q_adjacent_relative_jump:
        errors.append("GEQDSK QPSI has an excessive adjacent-point jump")
    if data.current_a == 0.0:
        errors.append("GEQDSK CURRENT is zero")
    if data.limitr and data.limitr < 3:
        errors.append("nonempty limiter has fewer than three points")
    warnings.append("external physical provenance/sign assertions require the JSON sidecar")
    return GEQDSKValidationResult(
        success=not errors,
        status="success_with_warnings" if not errors else "failed_validation",
        maximum_boundary_relative_flux_error=boundary_relative,
        maximum_pprime_relative_error=pprime_relative,
        maximum_ffprim_relative_error=ffprim_relative,
        profile_quantization_relative_bound=quantization_bound,
        effective_profile_derivative_tolerance=effective_profile_tolerance,
        maximum_q_adjacent_relative_jump=q_jump,
        boundary_signed_area_m2=boundary_area,
        boundary_contains_axis=contains_axis,
        warnings=tuple(warnings),
        errors=tuple(errors),
    )


def independent_fixed_width_check(
    text: str, expected: GEQDSKData
) -> IndependentFormatResult:
    """Parse canonical writer output without using production reader/tokenization."""

    lines = text.splitlines()
    if not lines or len(lines[0]) != 60:
        return IndependentFormatResult(False, 0, 0, 0, 0, float("inf"), "bad header width")
    try:
        idum = int(lines[0][48:52])
        nw = int(lines[0][52:56])
        nh = int(lines[0][56:60])
    except ValueError:
        return IndependentFormatResult(False, 0, 0, 0, 0, float("inf"), "bad header integers")
    if (idum, nw, nh) != (expected.idum, expected.nw, expected.nh):
        return IndependentFormatResult(False, nw, nh, 0, 0, float("inf"), "header mismatch")
    needed = 20 + 5 * nw + nw * nh
    values: list[float] = []
    line_index = 1
    try:
        while len(values) < needed:
            line = lines[line_index]
            line_index += 1
            if not line or len(line) > 80 or len(line) % 16:
                raise ValueError("bad e16.9 record width")
            for start in range(0, len(line), 16):
                field = line[start : start + 16]
                if not re.fullmatch(r"[ +-]\d\.\d{9}E[+-]\d{2}", field):
                    raise ValueError("bad e16.9 field")
                values.append(float(field))
        if len(values) != needed:
            raise ValueError("float count crossed boundary-count record")
        count_line = lines[line_index]
        line_index += 1
        if len(count_line) != 10:
            raise ValueError("bad 2i5 record width")
        nbbbs, limitr = int(count_line[:5]), int(count_line[5:])
        coordinates: list[float] = []
        coordinate_count = 2 * (nbbbs + limitr)
        while len(coordinates) < coordinate_count:
            line = lines[line_index]
            line_index += 1
            if not line or len(line) > 80 or len(line) % 16:
                raise ValueError("bad boundary e16.9 record width")
            coordinates.extend(
                float(line[start : start + 16])
                for start in range(0, len(line), 16)
            )
        if len(coordinates) != coordinate_count or line_index != len(lines):
            raise ValueError("trailing or missing boundary fields")
    except (IndexError, ValueError) as error:
        return IndependentFormatResult(False, nw, nh, 0, 0, float("inf"), str(error))
    psirz_start = 20 + 4 * nw
    parsed_psirz = np.asarray(values[psirz_start : psirz_start + nw * nh])
    expected_psirz = expected.psirz_wb_per_rad.reshape(-1, order="C")
    difference = float(np.max(np.abs(parsed_psirz - expected_psirz)))
    success = nbbbs == expected.nbbbs and limitr == expected.limitr and np.allclose(
        parsed_psirz, expected_psirz, rtol=6e-10, atol=6e-10
    )
    return IndependentFormatResult(
        success=bool(success),
        nw=nw,
        nh=nh,
        nbbbs=nbbbs,
        limitr=limitr,
        psirz_maximum_absolute_difference=difference,
        message="passed" if success else "count or PSIRZ mismatch",
    )
