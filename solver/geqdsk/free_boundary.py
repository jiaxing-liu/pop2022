"""Physical GEQDSK construction from an accepted exact free-boundary state."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path
import time
from typing import Any, Mapping

import numpy as np
from scipy.interpolate import RectBivariateSpline

from solver.free_boundary.domain import SupportedCurrentDomain, load_supported_domain
from solver.free_boundary.model import FreeBoundaryState
from solver.geqdsk.config import GEQDSKConfig
from solver.geqdsk.current import PlasmaCurrentDiagnostics, ampere_current_hat_from_boundary
from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.output import GEQDSKOutputResult, write_geqdsk_outputs
from solver.geqdsk.profiles import build_solovev_profiles
from solver.geqdsk.q_profile import build_q_profile
from solver.geqdsk.validation import (
    GEQDSKBuildDiagnostics,
    GEQDSKBuildResult,
    _limiter_points,
    _profile_derivative_relative_errors,
    _relative,
)
from solver.reference.contour_geometry import Curve, point_in_polygon, signed_area, without_duplicate_endpoint
from solver.reference.flux_grid import AnalyticFluxGrid, GridSpec
from solver.reference.plasma_current import points_in_polygon
from solver.reference.green_function import ring_field_hat
from solver.reference.total_flux import FluxComponents


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_json_object(path: str | Path, *, evidence_name: str) -> tuple[Path, dict[str, Any]]:
    source = Path(path)
    try:
        value = json.loads(
            source.read_text(encoding="utf-8"),
            parse_constant=lambda token: (_ for _ in ()).throw(
                ValueError(f"nonstandard JSON constant {token}"),
            ),
        )
    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise ValueError(f"cannot read {evidence_name} {source}: {error}") from error
    if not isinstance(value, dict):
        raise ValueError(f"{evidence_name} must be a JSON object")
    return source, value


def _require_exact_sequence(name: str, actual: Any, expected: np.ndarray) -> None:
    value = np.asarray(actual, dtype=np.float64)
    if value.shape != expected.shape or not np.array_equal(value, expected):
        raise ValueError(f"export evidence {name} does not match the accepted domain")


def _local_only_certificate_id(domain: SupportedCurrentDomain) -> str:
    """Return the content ID of the prerequisite local-only M6 certificate."""

    return replace(
        domain,
        exact_geqdsk_qualified=False,
        production_ready=False,
        certificate_id="",
    ).certificate_id


def _validated_export_context(
    state: FreeBoundaryState,
    domain: SupportedCurrentDomain,
    *,
    domain_certificate_path: str | Path,
    qualification_report_path: str | Path,
    external_validation_path: str | Path,
) -> dict[str, Any]:
    """Validate immutable M6 and external-reader evidence for one production export.

    A :class:`SupportedCurrentDomain` is a data value and can be cloned by a
    caller.  Its ``production_ready`` flag is therefore *not* authorization by
    itself.  This verifier binds the clone to the committed local qualification
    and to the separately recorded two-reader validation before the generic
    writer is allowed to label an artifact ``qualified_exact``.
    """

    certificate_path = Path(domain_certificate_path)
    try:
        persisted_domain = load_supported_domain(certificate_path)
    except ValueError as error:
        raise ValueError(f"cannot load export domain certificate {certificate_path}: {error}") from error
    if persisted_domain.to_mapping() != domain.to_mapping():
        raise ValueError("supplied export domain does not match its persisted certificate")
    if not persisted_domain.production_ready or not persisted_domain.exact_geqdsk_qualified:
        raise ValueError("persisted domain certificate is not export-enabled")

    report_path, report = _read_json_object(
        qualification_report_path, evidence_name="M6 qualification report"
    )
    report_sha256 = _sha256_file(report_path)
    if report_sha256 != domain.qualification_report_sha256:
        raise ValueError("M6 qualification report SHA-256 does not match the domain")
    if (
        report.get("milestone") != "M6"
        or report.get("model") != domain.model
        or report.get("success") is not True
        or report.get("mesh_certification", {}).get("required_scans_success") is not True
        or report.get("git_commit") != domain.qualification_commit
    ):
        raise ValueError("M6 qualification report is not a passed matching certificate")
    anchor = report.get("anchor")
    candidate = report.get("candidate_domain")
    if not isinstance(anchor, Mapping) or not isinstance(candidate, Mapping):
        raise ValueError("M6 qualification report lacks anchor/domain identity")
    if (
        anchor.get("state_id") != domain.exact_anchor_id
        or anchor.get("forward_anchor_id") != domain.forward_anchor_id
        or domain.exact_anchor_id != state.exact_anchor_id
        or domain.forward_anchor_id != state.forward_anchor_id
        or not np.isclose(
            float(candidate.get("normalized_radius")), domain.normalized_radius, rtol=0.0, atol=0.0
        )
    ):
        raise ValueError("M6 qualification report anchor/domain identity mismatch")
    _require_exact_sequence("anchor.currents_hat", anchor.get("currents_hat"), domain.baseline_currents_hat)
    _require_exact_sequence("anchor.per_group_scale_hat", anchor.get("per_group_scale_hat"), domain.per_group_scale_hat)

    validation_path, validation = _read_json_object(
        external_validation_path, evidence_name="external GEQDSK validation"
    )
    local = validation.get("local_domain")
    external = validation.get("external_validation")
    cocos = external.get("cocos") if isinstance(external, Mapping) else None
    if not isinstance(local, Mapping) or not isinstance(cocos, Mapping):
        raise ValueError("external GEQDSK validation lacks domain or COCOS evidence")
    if (
        validation.get("success") is not True
        or validation.get("validation_only") is not True
        or validation.get("production_ready") is not False
        or validation.get("qualification_report_sha256") != domain.qualification_report_sha256
        or validation.get("qualification_commit") != domain.qualification_commit
        or local.get("certificate_id") != _local_only_certificate_id(domain)
        or validation.get("ephemeral_validation_domain_certificate_id") != domain.certificate_id
        or local.get("exact_geqdsk_qualified") is not False
        or local.get("production_ready") is not False
        or external.get("compatibility_checks_passed") is not True
        or cocos.get("eqdsk_identified") != 3
        or cocos.get("selected_with_frozen_inputs") != 3
    ):
        raise ValueError("external GEQDSK validation does not authorize this M6 domain")

    return {
        "state_id": state.state_id,
        "exact_anchor_id": state.exact_anchor_id,
        "forward_anchor_id": state.forward_anchor_id,
        "domain_certificate_id": domain.certificate_id,
        "domain_status": domain.status,
        "domain_normalized_radius": domain.normalized_radius,
        "domain_qualification_report_sha256": domain.qualification_report_sha256,
        "domain_qualification_commit": domain.qualification_commit,
        "current_norm": domain.norm(state.currents_hat),
        "cocos": 3,
        "two_pi_convention": "psi_equals_poloidal_flux_over_2pi",
        "m6_qualification_evidence": {
            "path": str(report_path),
            "sha256": report_sha256,
        },
        "domain_certificate_evidence": {
            "path": str(certificate_path),
            "sha256": _sha256_file(certificate_path),
        },
        "external_geqdsk_evidence": {
            "path": str(validation_path),
            "sha256": _sha256_file(validation_path),
            "status": external.get("status"),
            "validation_only": True,
        },
        "external_compatibility_status": {
            "independent_project_parser": "passed",
            "freeqdsk_0.5.2": "passed_by_bound_external_validation",
            "eqdsk_0.8.0": "passed_by_bound_external_validation",
            "third_party_write_back": "passed_by_bound_external_validation",
        },
    }


def _spline_function(spline: RectBivariateSpline, *, dz: int, dr: int):
    def evaluate(R, Z):
        R_array, Z_array = np.broadcast_arrays(
            np.asarray(R, dtype=np.float64), np.asarray(Z, dtype=np.float64)
        )
        values = spline.ev(Z_array.ravel(), R_array.ravel(), dx=dz, dy=dr)
        return np.asarray(values, dtype=np.float64).reshape(R_array.shape)

    return evaluate


def _interpolated_components(
    state: FreeBoundaryState,
    spec: GridSpec,
) -> tuple[FluxComponents, RectBivariateSpline]:
    if (
        spec.R_min_hat < state.R_hat[0]
        or spec.R_max_hat > state.R_hat[-1]
        or spec.Z_min_hat < state.Z_hat[0]
        or spec.Z_max_hat > state.Z_hat[-1]
    ):
        raise ValueError("exact GEQDSK grid lies outside the solved free-boundary box")
    R = spec.R_hat
    Z = spec.Z_hat
    RR, ZZ = np.meshgrid(R, Z, indexing="xy")
    splines = {
        name: RectBivariateSpline(state.Z_hat, state.R_hat, field, kx=3, ky=3, s=0.0)
        for name, field in (
            ("plasma", state.psi_plasma_hat),
            ("coils", state.psi_coils_hat),
            ("total", state.psi_total_hat),
        )
    }
    plasma = splines["plasma"].ev(ZZ.ravel(), RR.ravel()).reshape(RR.shape)
    coils = splines["coils"].ev(ZZ.ravel(), RR.ravel()).reshape(RR.shape)
    total_direct = splines["total"].ev(ZZ.ravel(), RR.ravel()).reshape(RR.shape)
    total = plasma + coils
    decomposition_error = float(np.max(np.abs(total - total_direct)))
    boundary = state.topology.boundary.curve.points_hat
    inside = points_in_polygon(RR, ZZ, boundary)

    # A held-at-knots spline audit is independent of the requested export grid.
    # This is interpolation fidelity to the exact numerical state, not a claim
    # that the state is the original analytic fixed-boundary solution.
    mask_R = (state.R_hat >= spec.R_min_hat) & (state.R_hat <= spec.R_max_hat)
    mask_Z = (state.Z_hat >= spec.Z_min_hat) & (state.Z_hat <= spec.Z_max_hat)
    knot_R = state.R_hat[mask_R]
    knot_Z = state.Z_hat[mask_Z]
    KRR, KZZ = np.meshgrid(knot_R, knot_Z, indexing="xy")
    reconstructed = splines["total"].ev(KZZ.ravel(), KRR.ravel()).reshape(KRR.shape)
    source = state.psi_total_hat[np.ix_(mask_Z, mask_R)]
    knot_error = np.abs(reconstructed - source)
    return (
        FluxComponents(
            spec=spec,
            R_hat=R,
            Z_hat=Z,
            psi_plasma_hat=np.asarray(plasma, dtype=np.float64),
            psi_coils_hat=np.asarray(coils, dtype=np.float64),
            psi_total_hat=np.asarray(total, dtype=np.float64),
            psi_analytic_hat=np.asarray(total_direct, dtype=np.float64),
            inside_lcfs=np.asarray(inside, dtype=bool),
            maximum_decomposition_error_hat=decomposition_error,
            maximum_interior_analytic_error_hat=float(np.max(knot_error)),
            rms_interior_analytic_error_hat=float(np.sqrt(np.mean(knot_error**2))),
        ),
        splines["total"],
    )


class _DirectPlasmaDerivatives:
    """Direct loop-field Ampere oracle for the accepted cut-cell source."""

    def __init__(self, state: FreeBoundaryState, *, epsilon_hat2: float = 1.0e-12):
        cell_R = 0.5 * (state.R_hat[:-1] + state.R_hat[1:])
        cell_Z = 0.5 * (state.Z_hat[:-1] + state.Z_hat[1:])
        source_R, source_Z = np.meshgrid(cell_R, cell_Z, indexing="xy")
        self.source_R = source_R.ravel()
        self.source_Z = source_Z.ravel()
        self.weighted_current = state.source_weighted_current_hat.ravel()
        self.epsilon_hat2 = float(epsilon_hat2)
        self._last_R = None
        self._last_Z = None
        self._last_dR = None
        self._last_dZ = None

    def _evaluate(self, R, Z):
        if R is self._last_R and Z is self._last_Z:
            return self._last_dR, self._last_dZ
        R_values, Z_values = np.broadcast_arrays(
            np.asarray(R, dtype=np.float64), np.asarray(Z, dtype=np.float64)
        )
        flat_R = R_values.ravel()
        flat_Z = Z_values.ravel()
        total_BR = np.empty_like(flat_R)
        total_BZ = np.empty_like(flat_R)
        for start in range(0, len(flat_R), 16):
            stop = min(start + 16, len(flat_R))
            B_R, B_Z = ring_field_hat(
                flat_R[start:stop, None],
                flat_Z[start:stop, None],
                self.source_R[None, :],
                self.source_Z[None, :],
                epsilon_hat2=self.epsilon_hat2,
            )
            total_BR[start:stop] = B_R @ self.weighted_current
            total_BZ[start:stop] = B_Z @ self.weighted_current
        dR = (flat_R * total_BZ).reshape(R_values.shape)
        dZ = (-flat_R * total_BR).reshape(R_values.shape)
        self._last_R = R
        self._last_Z = Z
        self._last_dR = dR
        self._last_dZ = dZ
        return dR, dZ

    def dR(self, R, Z):
        return self._evaluate(R, Z)[0]

    def dZ(self, R, Z):
        return self._evaluate(R, Z)[1]


def _source_enclosure_curve(state: FreeBoundaryState, *, points_per_edge: int = 129) -> Curve:
    """Rectangle enclosing every discrete cut-cell ring source.

    Partial cut-cell current is represented at cell centers for the Green solve;
    a few such centers may lie just outside the geometric LCFS. The independent
    Ampere loop therefore encloses the actual discrete sources rather than
    pretending the LCFS encloses their center representation.
    """

    if points_per_edge < 16:
        raise ValueError("source-enclosure edge sampling is too small")
    cell_R = 0.5 * (state.R_hat[:-1] + state.R_hat[1:])
    cell_Z = 0.5 * (state.Z_hat[:-1] + state.Z_hat[1:])
    RR, ZZ = np.meshgrid(cell_R, cell_Z, indexing="xy")
    active = state.source_weighted_current_hat != 0.0
    if not np.any(active):
        raise ValueError("exact-state source enclosure found no active current")
    dR = float(state.R_hat[1] - state.R_hat[0])
    dZ = float(state.Z_hat[1] - state.Z_hat[0])
    lower_R = max(float(state.R_hat[1]), float(np.min(RR[active]) - 2.0 * dR))
    upper_R = min(float(state.R_hat[-2]), float(np.max(RR[active]) + 2.0 * dR))
    lower_Z = max(float(state.Z_hat[1]), float(np.min(ZZ[active]) - 2.0 * dZ))
    upper_Z = min(float(state.Z_hat[-2]), float(np.max(ZZ[active]) + 2.0 * dZ))
    if not 0.0 < lower_R < upper_R or not lower_Z < upper_Z:
        raise ValueError("exact-state source enclosure is invalid")
    bottom = np.column_stack(
        (np.linspace(lower_R, upper_R, points_per_edge, endpoint=False), np.full(points_per_edge, lower_Z))
    )
    right = np.column_stack(
        (np.full(points_per_edge, upper_R), np.linspace(lower_Z, upper_Z, points_per_edge, endpoint=False))
    )
    top = np.column_stack(
        (np.linspace(upper_R, lower_R, points_per_edge, endpoint=False), np.full(points_per_edge, upper_Z))
    )
    left = np.column_stack(
        (np.full(points_per_edge, lower_R), np.linspace(upper_Z, lower_Z, points_per_edge, endpoint=False))
    )
    return Curve(
        points_hat=np.vstack((bottom, right, top, left)),
        level_hat=0.0,
        method="discrete_source_enclosure",
        is_closed=True,
        orientation="counter_clockwise",
    )


def _state_current(
    state: FreeBoundaryState,
    config: GEQDSKConfig,
) -> PlasmaCurrentDiagnostics:
    current_hat = float(np.sum(state.source_weighted_current_hat, dtype=np.float64))
    current_a = float(config.scale.current_to_si(current_hat))
    direct_si = float(
        np.sum(config.scale.current_to_si(state.source_weighted_current_hat), dtype=np.float64)
    )
    normalization_absolute = abs(direct_si - current_a)
    normalization_relative = normalization_absolute / max(abs(current_a), 1.0)
    direct = _DirectPlasmaDerivatives(state)
    ampere_hat = ampere_current_hat_from_boundary(
        _source_enclosure_curve(state),
        direct.dR,
        direct.dZ,
        segment_quadrature_order=4,
    )
    ampere_a = float(config.scale.current_to_si(ampere_hat))
    ampere_absolute = abs(ampere_a - current_a)
    ampere_relative = ampere_absolute / max(abs(ampere_a), abs(current_a), 1.0)
    errors: list[str] = []
    computed_sign = 0 if current_a == 0.0 else int(np.sign(current_a))
    if computed_sign != config.plasma_current_sign:
        errors.append("computed plasma-current sign disagrees with plasma_current_sign")
    if normalization_relative > config.validation.current_normalization_relative_failure:
        errors.append("normalized and direct-SI current integrals disagree")
    if ampere_relative > config.validation.current_ampere_relative_failure:
        errors.append("J_phi area integral and independent Ampere-loop current disagree")
    return PlasmaCurrentDiagnostics(
        current_hat=current_hat,
        current_a=current_a,
        current_from_si_quadrature_a=direct_si,
        normalization_absolute_error_a=normalization_absolute,
        normalization_relative_error=normalization_relative,
        ampere_current_hat=ampere_hat,
        ampere_current_a=ampere_a,
        ampere_absolute_error_a=ampere_absolute,
        ampere_relative_error=ampere_relative,
        declared_plasma_current_sign=config.plasma_current_sign,
        computed_plasma_current_sign=computed_sign,
        success=not errors,
        status="success" if not errors else "failed_validation",
        warnings=(),
        errors=tuple(errors),
    )


def build_free_boundary_geqdsk(
    state: FreeBoundaryState,
    domain: SupportedCurrentDomain,
    config: GEQDSKConfig,
) -> GEQDSKBuildResult:
    """Build physical fields from the actual exact state, never the forward oracle."""

    started = time.perf_counter()
    if domain.status != "qualified_local_v1" or not domain.exact_geqdsk_qualified:
        raise ValueError("exact GEQDSK requires a qualified export-enabled current domain")
    domain.require_state(state)
    if not state.success or not state.is_equilibrium:
        raise ValueError("exact GEQDSK requires a successful equilibrium state")
    boundary = state.topology.boundary.curve
    boundary_points = without_duplicate_endpoint(boundary.points_hat)
    if signed_area(boundary_points) <= 0.0:
        raise ValueError("exact GEQDSK LCFS must be counter-clockwise")
    axis = (state.topology.axis.R_hat, state.topology.axis.Z_hat)
    if not point_in_polygon(axis, boundary_points):
        raise ValueError("exact GEQDSK LCFS does not contain the magnetic axis")
    spec = config.grid.normalized_spec(config.scale)
    if (
        np.min(boundary_points[:, 0]) < spec.R_min_hat
        or np.max(boundary_points[:, 0]) > spec.R_max_hat
        or np.min(boundary_points[:, 1]) < spec.Z_min_hat
        or np.max(boundary_points[:, 1]) > spec.Z_max_hat
    ):
        raise ValueError("physical exact-GEQDSK grid does not contain the LCFS")

    components, total_spline = _interpolated_components(state, spec)
    value = _spline_function(total_spline, dz=0, dr=0)
    dpsi_dR = _spline_function(total_spline, dz=0, dr=1)
    dpsi_dZ = _spline_function(total_spline, dz=1, dr=0)
    psi_axis_hat = float(state.topology.axis.psi_hat)
    psi_boundary_hat = float(state.topology.boundary.psi_boundary_hat)
    flux_span_hat = psi_boundary_hat - psi_axis_hat
    if flux_span_hat <= 0.0:
        raise ValueError("exact GEQDSK supports only the qualified positive-span branch")
    simag = float(config.scale.flux_to_si(psi_axis_hat))
    sibry = float(config.scale.flux_to_si(psi_boundary_hat))
    profiles = build_solovev_profiles(
        simag_wb_per_rad=simag,
        sibry_wb_per_rad=sibry,
        nw=config.grid.NW,
        a_hat=state.a_hat,
        b_hat=state.b_hat,
        scale=config.scale,
        pressure=config.pressure,
        f_profile=config.f_profile,
    )
    expected_boundary_f = config.rcentr_m * config.bcentr_t
    f_boundary_relative = _relative(
        profiles.fpol_m_t[-1] - expected_boundary_f, expected_boundary_f
    )
    full_spec = GridSpec(
        R_min_hat=float(state.R_hat[0]),
        R_max_hat=float(state.R_hat[-1]),
        Z_min_hat=float(state.Z_hat[0]),
        Z_max_hat=float(state.Z_hat[-1]),
        NR=4 * (len(state.R_hat) - 1) + 1,
        NZ=4 * (len(state.Z_hat) - 1) + 1,
    )
    q_R = full_spec.R_hat
    q_Z = full_spec.Z_hat
    q_RR, q_ZZ = np.meshgrid(q_R, q_Z, indexing="xy")
    q_grid = AnalyticFluxGrid(
        full_spec,
        q_R,
        q_Z,
        np.asarray(value(q_RR, q_ZZ), dtype=np.float64),
    )
    q_profile = build_q_profile(
        grid=q_grid,
        flux_function=value,
        dpsi_dR_hat=dpsi_dR,
        dpsi_dZ_hat=dpsi_dZ,
        axis=axis,
        psi_axis_hat=psi_axis_hat,
        psi_boundary_hat=psi_boundary_hat,
        axis_hessian_hat=state.topology.axis.hessian_hat,
        fpol_m_t=profiles.fpol_m_t,
        scale=config.scale,
        settings=config.q_profile,
    )
    current = _state_current(state, config)

    axis_error = float(value(*axis) - psi_axis_hat)
    boundary_flux = np.asarray(value(boundary_points[:, 0], boundary_points[:, 1]))
    boundary_errors = boundary_flux - psi_boundary_hat
    boundary_max = float(np.max(np.abs(boundary_errors)))
    boundary_rms = float(np.sqrt(np.mean(boundary_errors**2)))
    axis_relative = _relative(axis_error, flux_span_hat)
    boundary_relative = _relative(boundary_max, flux_span_hat)
    interior_relative = _relative(
        components.maximum_interior_analytic_error_hat, flux_span_hat
    )
    pressure_relative, f_derivative_relative = _profile_derivative_relative_errors(profiles)
    limiter = _limiter_points(config)
    boundary_m = config.scale.length_to_si(boundary_points)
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
        rmaxis_m=float(config.scale.length_to_si(axis[0])),
        zmaxis_m=float(config.scale.length_to_si(axis[1])),
        simag_wb_per_rad=simag,
        sibry_wb_per_rad=sibry,
        bcentr_t=config.bcentr_t,
        current_a=current.current_a,
        fpol_m_t=profiles.fpol_m_t,
        pres_pa=profiles.pres_pa,
        ffprim_t=profiles.ffprim_t,
        pprime_pa_per_wb_per_rad=profiles.pprime_pa_per_wb_per_rad,
        psirz_wb_per_rad=config.scale.flux_to_si(components.psi_total_hat),
        qpsi=q_profile.qpsi,
        rbbbs_m=boundary_m[:, 0],
        zbbbs_m=boundary_m[:, 1],
        rlim_m=limiter[:, 0] if len(limiter) else np.array([]),
        zlim_m=limiter[:, 1] if len(limiter) else np.array([]),
    )
    diagnostics = GEQDSKBuildDiagnostics(
        axis_total_flux_error_hat=axis_error,
        axis_total_relative_flux_error=axis_relative,
        boundary_maximum_flux_error_hat=boundary_max,
        boundary_rms_flux_error_hat=boundary_rms,
        boundary_maximum_relative_flux_error=boundary_relative,
        maximum_interior_flux_error_hat=components.maximum_interior_analytic_error_hat,
        maximum_interior_relative_flux_error=interior_relative,
        maximum_decomposition_error_hat=components.maximum_decomposition_error_hat,
        f_boundary_relative_error=f_boundary_relative,
        pressure_derivative_relative_error=pressure_relative,
        f_derivative_relative_error=f_derivative_relative,
        lcfs_point_count=len(boundary_points),
        lcfs_orientation="counter_clockwise",
        limiter_mode=config.limiter.mode,
        limiter_point_count=len(limiter),
        array_axis_order=("Z", "R"),
    )
    errors: list[str] = []
    warnings = list(profiles.warnings) + list(q_profile.warnings)
    if axis_relative > config.validation.maximum_axis_relative_flux_error:
        errors.append("exact total flux at magnetic axis exceeds tolerance")
    if boundary_relative > config.validation.maximum_boundary_relative_flux_error:
        errors.append("exact total LCFS flux error exceeds tolerance")
    if interior_relative > config.validation.maximum_interior_relative_flux_error:
        errors.append("exact-state interpolation fidelity exceeds tolerance")
    if components.maximum_decomposition_error_hat > 64.0 * np.finfo(float).eps * max(
        1.0, float(np.max(np.abs(components.psi_total_hat)))
    ):
        errors.append("exact GEQDSK total flux is not plasma-plus-coil")
    if f_boundary_relative > config.validation.f_boundary_relative_tolerance:
        errors.append("boundary FPOL disagrees with RCENTR*BCENTR")
    if max(pressure_relative, f_derivative_relative) > config.validation.profile_derivative_relative_tolerance:
        errors.append("exact GEQDSK profile derivative consistency exceeds tolerance")
    if not current.success:
        errors.extend(current.errors)
    if not q_profile.success:
        errors.extend(q_profile.errors)
    if config.limiter.mode == "demonstration":
        warnings.append("limiter is a labelled demonstration contour")
    success = not errors
    return GEQDSKBuildResult(
        data=data,
        profiles=profiles,
        current=current,
        q_profile=q_profile,
        flux_components=components,
        diagnostics=diagnostics,
        elapsed_time_s=time.perf_counter() - started,
        external_compatibility_status="requires_M6_two_reader_certificate",
        production_ready=bool(success and domain.production_ready),
        success=success,
        status="qualified_exact" if success else "failed_validation",
        warnings=tuple(warnings),
        errors=tuple(errors),
    )


def write_free_boundary_geqdsk_outputs(
    state: FreeBoundaryState,
    domain: SupportedCurrentDomain,
    build: GEQDSKBuildResult,
    config: GEQDSKConfig,
    destination,
    *,
    domain_certificate_path: str | Path,
    qualification_report_path: str | Path,
    external_validation_path: str | Path,
    result_path=None,
    overwrite: bool = False,
) -> GEQDSKOutputResult:
    """Atomically write an exact file bound to its accepted M6 certificate."""

    domain.require_state(state)
    if (
        domain.status != "qualified_local_v1"
        or not domain.production_ready
        or not domain.exact_geqdsk_qualified
    ):
        raise ValueError("exact GEQDSK output requires a production-ready domain")
    if not build.success or not build.production_ready or build.status != "qualified_exact":
        raise ValueError("exact GEQDSK output requires a qualified exact build")
    context = _validated_export_context(
        state,
        domain,
        domain_certificate_path=domain_certificate_path,
        qualification_report_path=qualification_report_path,
        external_validation_path=external_validation_path,
    )
    return write_geqdsk_outputs(
        build,
        config,
        destination,
        result_path=result_path,
        result_input_sha256=state.state_id,
        overwrite=overwrite,
        qualification_context=context,
    )
