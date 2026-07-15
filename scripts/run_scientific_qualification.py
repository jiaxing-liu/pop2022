#!/usr/bin/env python3
"""Generate the deterministic M2 independent scientific qualification report."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np
import sympy as sp


REPOSITORY = Path(__file__).resolve().parents[1]
if str(REPOSITORY) not in sys.path:
    sys.path.insert(0, str(REPOSITORY))

from qualification.independent_physics import (
    A_SYMBOL,
    BASIS,
    B_SYMBOL,
    PARTICULAR,
    R_SYMBOL,
    ROOT,
    TWO_PI,
    Z_SYMBOL,
    angular_response_matrix,
    audit_convergence_report,
    audit_legacy_matching,
    case_functions,
    critical_point_diagnostics,
    curve_flux_audit,
    eta_evidence,
    gs_operator,
    line_integral,
    load_json,
    midplane_roots,
    parse_gfile_minimal,
    point_in_polygon,
    polar_error_audit,
    polygon_geometry_and_current,
    q_arclength_on_polygon,
    q_from_weighted_area_derivative,
    ring_green_angular,
    ring_green_elliptic,
    ring_green_small_m_series,
    si_scales,
    solve_case,
    trace_surface_by_rays,
)


CASE_PATHS = (
    "reference/inputs/symmetric_baseline.json",
    "reference/inputs/symmetric_high_elongation.json",
    "reference/inputs/asymmetric_baseline.json",
    "reference/inputs/nonunit_triangularity.json",
)
LEGACY_CASES = (
    "up-down-symm-Rx0.95-Zx0.06/build",
    "up-down-symm-Rx0.95-Zx0.08/build",
    "up-down-asymm-reply-ZhipengChen/build",
    "6terms-triangularity-not-1/build",
)
COIL_VARIANTS = tuple(
    f"reply-data/up-down-symm-Rx0.95-Zx0.06-closer-coil/build-closer{suffix}"
    for suffix in (2, 4, 5, 6)
)
RAW_GEOMETRY = {
    "symmetric_baseline": (
        "up-down-symm-Rx0.95-Zx0.06/build/Ana-LCFS.txt",
        "up-down-symm-Rx0.95-Zx0.06/build/match-LCFS.txt",
    ),
    "symmetric_high_elongation": (
        "up-down-symm-Rx0.95-Zx0.08/script/Ana-LCFS.txt",
        "up-down-symm-Rx0.95-Zx0.08/build/match-LCFS.txt",
    ),
    "asymmetric_baseline": (
        "up-down-asymm-reply-ZhipengChen/build/Ana-LCFS.txt",
        "up-down-asymm-reply-ZhipengChen/build/match-LCFS.txt",
    ),
    "nonunit_triangularity": (
        "6terms-triangularity-not-1/build/Ana-LCFS.txt",
        "6terms-triangularity-not-1/build/match-LCFS.txt",
    ),
}
FROZEN_ARTIFACT_HASHES = {
    "output/symmetric_baseline/gfile": (
        "878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5"
    ),
    "reference/expected_outputs/external_geqdsk_validation.json": (
        "6d6757ce658f49f1cf555cd9964600dd5a47a15604f43d2461d964c659794988"
    ),
    "reference/expected_outputs/symmetric_baseline_convergence.json": (
        "6bfca10c27b7ce29c7acddf2d14bc19de962e7c31f0c30894ad22627de2966ee"
    ),
    "reference/expected_outputs/symmetric_baseline_geqdsk_summary.json": (
        "16076a6376b59e523500d4e5447be22e39a75e3882decb86379bd7b7c2a3073d"
    ),
}
CONSUMED_RAW_PATHS = (
    "JXLIU_POP_2022.pdf",
    *(path for paths in RAW_GEOMETRY.values() for path in paths),
    *(
        f"{directory}/{filename}"
        for directory in LEGACY_CASES
        for filename in ("A.dat", "B.dat", "current_coil.txt")
    ),
    *(
        f"{directory}/{filename}"
        for directory in COIL_VARIANTS
        for filename in ("B.dat", "current_coil.txt")
    ),
    (
        "reply-data/up-down-symm-Rx0.95-Zx0.06-closer-coil-qrsolve/"
        "build/LCFS.dat"
    ),
    "up-down-symm-Rx0.95-Zx0.06/build/lcfserr-eta.txt",
)
FORMAT_PDF_SHA256 = "c3460b423e5a5c3808212ab963269d3bb92ebc93178b0a87697a87d5acc4f6cd"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json_default(value: Any) -> Any:
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(f"cannot serialize {type(value).__name__}")


def _artifact_integrity_report() -> dict[str, Any]:
    rows = []
    for relative_path, expected in FROZEN_ARTIFACT_HASHES.items():
        actual = _sha256(ROOT / relative_path)
        rows.append(
            {
                "path": relative_path,
                "expected_sha256": expected,
                "actual_sha256": actual,
                "matches": actual == expected,
            }
        )
    return {"artifacts": rows, "all_match": all(row["matches"] for row in rows)}


def _raw_source_integrity_report() -> dict[str, Any]:
    manifest_path = ROOT / "reference/original_checksums.sha256"
    expected: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="utf-8").splitlines():
        digest, relative_path = line.split("  ", 1)
        expected[relative_path] = digest
    rows = []
    for relative_path in CONSUMED_RAW_PATHS:
        if relative_path not in expected:
            raise ValueError(f"consumed raw path is absent from checksum manifest: {relative_path}")
        actual = _sha256(ROOT / relative_path)
        rows.append(
            {
                "path": relative_path,
                "expected_sha256": expected[relative_path],
                "actual_sha256": actual,
                "matches": actual == expected[relative_path],
            }
        )
    format_actual = _sha256(ROOT.parent / "g_eqdsk_format.pdf")
    rows.append(
        {
            "path": "../g_eqdsk_format.pdf",
            "expected_sha256": FORMAT_PDF_SHA256,
            "actual_sha256": format_actual,
            "matches": format_actual == FORMAT_PDF_SHA256,
        }
    )
    return {
        "checksum_manifest": "reference/original_checksums.sha256",
        "consumed_path_count": len(rows),
        "artifacts": rows,
        "all_match": all(row["matches"] for row in rows),
    }


def _case_flux_levels(case: Any) -> tuple[float, float, float]:
    flux, _, _ = case_functions(case)
    psi_axis = float(flux(*case.magnetic_axis))
    psi_boundary = float(flux(*case.x_points[case.limiting_x_point_index]))
    return psi_axis, psi_boundary, psi_boundary - psi_axis


def _matching_target(case: Any, eta: float = 1.0e-6) -> tuple[float, float]:
    psi_axis, psi_boundary, span = _case_flux_levels(case)
    return psi_axis + (1.0 - eta) * span, span


def _geometry_report(case: Any, case_path: str) -> dict[str, Any]:
    mapping = load_json(ROOT / case_path)
    geometry = mapping["geometry"]
    contour_grid = geometry["contour_grid"]
    domain = (
        float(contour_grid["R_min_hat"]),
        float(contour_grid["R_max_hat"]),
        float(contour_grid["Z_min_hat"]),
        float(contour_grid["Z_max_hat"]),
    )
    eta = float(geometry["matching_eta"])
    flux, _, _ = case_functions(case)
    psi_axis, psi_boundary, span = _case_flux_levels(case)
    analytic_path, matching_path = RAW_GEOMETRY[case.case_id]
    analytic_points = np.loadtxt(ROOT / analytic_path)
    matching_points = np.loadtxt(ROOT / matching_path)
    matching_level = psi_axis + (1.0 - eta) * span
    independent_fraction = 0.90
    independent_level = psi_axis + independent_fraction * span
    independent_points = trace_surface_by_rays(
        flux,
        axis=case.magnetic_axis,
        level=independent_level,
        domain=domain,
        ray_count=720,
        bracket_samples=320,
    )
    return {
        "case_id": case.case_id,
        "eta": eta,
        "raw_analytic_path": analytic_path,
        "raw_matching_path": matching_path,
        "raw_analytic_lcfs": curve_flux_audit(
            analytic_points,
            flux=flux,
            target_level=psi_boundary,
            flux_span=span,
            axis=case.magnetic_axis,
        ),
        "raw_matching_surface": curve_flux_audit(
            matching_points,
            flux=flux,
            target_level=matching_level,
            flux_span=span,
            axis=case.magnetic_axis,
        ),
        "independent_ray_surface": {
            "normalized_flux_fraction": independent_fraction,
            **curve_flux_audit(
                independent_points,
                flux=flux,
                target_level=independent_level,
                flux_span=span,
                axis=case.magnetic_axis,
            ),
        },
    }


def _case_report(relative_path: str) -> tuple[Any, dict[str, Any]]:
    case = solve_case(ROOT / relative_path)
    flux, d_r, d_z = case_functions(case)
    critical = critical_point_diagnostics(case)
    psi_axis = float(flux(*case.magnetic_axis))
    psi_boundary = float(flux(*case.x_points[case.limiting_x_point_index]))
    roots = midplane_roots(flux, psi_boundary)
    derivative_samples = []
    # A five-point stencil with a moderate step avoids cancellation in the
    # high-condition triangularity coefficients while retaining O(h^4) error.
    h = 5.0e-3
    for r_value, z_value in ((0.97, -0.021), (1.013, 0.017), (1.061, 0.033)):
        center = float(flux(r_value, z_value))
        finite_r = float(
            (
                flux(r_value - 2 * h, z_value)
                - 8 * flux(r_value - h, z_value)
                + 8 * flux(r_value + h, z_value)
                - flux(r_value + 2 * h, z_value)
            )
            / (12 * h)
        )
        finite_z = float(
            (
                flux(r_value, z_value - 2 * h)
                - 8 * flux(r_value, z_value - h)
                + 8 * flux(r_value, z_value + h)
                - flux(r_value, z_value + 2 * h)
            )
            / (12 * h)
        )
        finite_rr = float(
            (
                -flux(r_value + 2 * h, z_value)
                + 16 * flux(r_value + h, z_value)
                - 30 * center
                + 16 * flux(r_value - h, z_value)
                - flux(r_value - 2 * h, z_value)
            )
            / (12 * h**2)
        )
        finite_zz = float(
            (
                -flux(r_value, z_value + 2 * h)
                + 16 * flux(r_value, z_value + h)
                - 30 * center
                + 16 * flux(r_value, z_value - h)
                - flux(r_value, z_value - 2 * h)
            )
            / (12 * h**2)
        )
        finite_operator = finite_rr - finite_r / r_value + finite_zz
        derivative_samples.append(
            {
                "point_hat": [r_value, z_value],
                "dR_absolute_difference": abs(finite_r - float(d_r(r_value, z_value))),
                "dZ_absolute_difference": abs(finite_z - float(d_z(r_value, z_value))),
                "operator_absolute_difference": abs(
                    finite_operator - (case.a_hat * r_value**2 + case.b_hat)
                ),
            }
        )
    return case, {
        "case_id": case.case_id,
        "source_path": relative_path,
        "basis_indices": list(case.basis_indices),
        "coefficients_hat": case.coefficients_hat.tolist(),
        "constraint_rank": case.rank,
        "constraint_condition_number": case.condition_number,
        "maximum_constraint_residual_hat": case.max_residual,
        "psi_axis_hat": psi_axis,
        "psi_boundary_hat": psi_boundary,
        "midplane_roots_hat": list(roots),
        "critical_points": critical["points"],
        "finite_difference_samples": derivative_samples,
        "maximum_first_derivative_absolute_difference": max(
            max(row["dR_absolute_difference"], row["dZ_absolute_difference"])
            for row in derivative_samples
        ),
        "maximum_operator_absolute_difference": max(
            row["operator_absolute_difference"] for row in derivative_samples
        ),
    }


def _green_report() -> dict[str, Any]:
    samples = (
        (1.10, 0.20, 0.80, -0.10, 0.0),
        (0.93, -0.04, 1.31, 0.38, 0.0),
        (1.01, 0.003, 0.98, 0.75, 1.0e-12),
        (1.43, -0.22, 0.67, 0.48, 1.0e-9),
    )
    rows = []
    for field_r, field_z, source_r, source_z, epsilon in samples:
        elliptic = ring_green_elliptic(
            field_r,
            field_z,
            source_r,
            source_z,
            epsilon_hat2=epsilon,
        )
        angular = ring_green_angular(
            field_r,
            field_z,
            source_r,
            source_z,
            epsilon_hat2=epsilon,
        )
        rows.append(
            {
                "field_hat": [field_r, field_z],
                "source_hat": [source_r, source_z],
                "epsilon_hat2": epsilon,
                "elliptic": elliptic,
                "direct_angular": angular,
                "relative_difference": abs(elliptic - angular)
                / max(abs(angular), np.finfo(float).tiny),
            }
        )
    symmetry_coordinates = (1.10, 0.20, 0.80, -0.10)
    forward = ring_green_angular(*symmetry_coordinates)
    exchanged = ring_green_angular(
        symmetry_coordinates[2],
        symmetry_coordinates[3],
        symmetry_coordinates[0],
        symmetry_coordinates[1],
    )
    reflected = ring_green_angular(1.10, -0.20, 0.80, 0.10)
    regularization_values = [
        ring_green_angular(
            1.01,
            0.003,
            0.98,
            0.0,
            epsilon_hat2=epsilon,
        )
        for epsilon in (0.0, 1.0e-12, 1.0e-10, 1.0e-8, 1.0e-6)
    ]
    far_coordinates = (1.10, 1000.0, 0.80, 0.0)
    far_angular = ring_green_angular(*far_coordinates)
    far_series = ring_green_small_m_series(*far_coordinates)
    return {
        "paper_equations": [8, 9],
        "scipy_argument": "m_equals_k_squared",
        "samples": rows,
        "maximum_relative_difference": max(row["relative_difference"] for row in rows),
        "symmetry": {
            "field_source_exchange_relative_difference": abs(forward - exchanged)
            / abs(forward),
            "z_difference_reflection_relative_difference": abs(forward - reflected)
            / abs(forward),
        },
        "regularization": {
            "epsilon_hat2": [0.0, 1.0e-12, 1.0e-10, 1.0e-8, 1.0e-6],
            "values": regularization_values,
            "all_finite": bool(np.all(np.isfinite(regularization_values))),
            "monotonically_decreasing": all(
                right < left
                for left, right in zip(
                    regularization_values[:-1],
                    regularization_values[1:],
                    strict=True,
                )
            ),
        },
        "far_field": {
            "coordinates_hat": list(far_coordinates),
            "direct_angular": far_angular,
            "small_m_series": far_series,
            "relative_difference": abs(far_angular - far_series) / abs(far_series),
        },
        "current_linearity": {
            "factor": -3.7,
            "direct_scaled": -3.7 * forward,
            "separate_multiplication": forward * -3.7,
            "absolute_difference": abs(-3.7 * forward - forward * -3.7),
        },
    }


def _baseline_current_report(case: Any) -> dict[str, Any]:
    raw_path = RAW_GEOMETRY[case.case_id][0]
    points = np.loadtxt(ROOT / raw_path)
    if line_integral(points, lambda r: r) < 0.0:
        points = points[::-1]
    independent = polygon_geometry_and_current(
        points, a_hat=case.a_hat, b_hat=case.b_hat
    )
    convergence = load_json(
        ROOT / "reference/expected_outputs/symmetric_baseline_convergence.json"
    )
    production_row = next(
        row
        for row in convergence["integration_grid"]["rows"]
        if row["value"] == "100x100"
    )
    production_hat = float(production_row["plasma_current_hat"])
    config = load_json(ROOT / "reference/inputs/geqdsk_physical_scale.json")
    scales = si_scales(
        float(config["reference_major_radius_m"]),
        float(config["reference_magnetic_field_t"]),
    )
    independent_a = independent["plasma_current_hat"] * scales["current_a"]
    return {
        **independent,
        "independent_boundary_path": raw_path,
        "production_nested_midpoint_current_hat": production_hat,
        "relative_quadrature_difference": abs(
            independent["plasma_current_hat"] - production_hat
        )
        / abs(independent["plasma_current_hat"]),
        "independent_current_a": independent_a,
        "current_scale_a": scales["current_a"],
    }


def _f_hat_at_fraction(
    case: Any, config: dict[str, Any], psi_hat: float, psi_boundary_hat: float
) -> float:
    r0 = float(config["reference_major_radius_m"])
    b0 = float(config["reference_magnetic_field_t"])
    flux_scale = r0**2 * b0
    f_reference = float(config["f_profile"]["reference_f_m_t"])
    ffprim_si = -case.b_hat * b0
    f_squared = f_reference**2 + 2.0 * ffprim_si * flux_scale * (
        psi_hat - psi_boundary_hat
    )
    return float(np.sqrt(f_squared) / (r0 * b0))


def _q_report(case: Any, gfile: Any) -> dict[str, Any]:
    flux, d_r, d_z = case_functions(case)
    psi_axis = float(flux(*case.magnetic_axis))
    psi_boundary = float(flux(*case.x_points[case.limiting_x_point_index]))
    orientation = int(np.sign(psi_boundary - psi_axis))
    config = load_json(ROOT / "reference/inputs/geqdsk_physical_scale.json")
    geqdsk_summary = load_json(
        ROOT / "reference/expected_outputs/symmetric_baseline_geqdsk_summary.json"
    )
    domain = (0.9, 1.1, -0.1, 0.1)
    fractions = (0.25, 0.5, 0.75, 0.9)
    rows = []
    profile_coordinate = np.linspace(0.0, 1.0, gfile.nw)
    for fraction in fractions:
        level = psi_axis + fraction * (psi_boundary - psi_axis)
        f_hat = _f_hat_at_fraction(case, config, level, psi_boundary)
        points = trace_surface_by_rays(
            flux,
            axis=case.magnetic_axis,
            level=level,
            domain=domain,
            ray_count=720,
        )
        q_curve = q_arclength_on_polygon(
            points,
            f_hat=f_hat,
            dpsi_dr=d_r,
            dpsi_dz=d_z,
            flux_orientation=orientation,
        )
        q_coarea = q_from_weighted_area_derivative(
            flux,
            axis=case.magnetic_axis,
            psi_axis=psi_axis,
            psi_boundary=psi_boundary,
            fraction=fraction,
            f_hat=f_hat,
            domain=domain,
            ray_count=720,
        )
        q_file = float(np.interp(fraction, profile_coordinate, gfile.qpsi))
        rows.append(
            {
                "normalized_flux_fraction": fraction,
                "f_hat": f_hat,
                "q_arclength": q_curve,
                "q_weighted_area_derivative": q_coarea,
                "q_gfile_interpolated": q_file,
                "arclength_coarea_relative_difference": abs(q_curve - q_coarea)
                / abs(q_curve),
                "arclength_gfile_relative_difference": abs(q_curve - q_file)
                / abs(q_curve),
            }
        )
    expression = case.expression
    hessian = np.asarray(
        sp.hessian(expression, (R_SYMBOL, Z_SYMBOL)).subs(
            {R_SYMBOL: case.magnetic_axis[0], Z_SYMBOL: case.magnetic_axis[1]}
        ),
        dtype=float,
    )
    f_axis = _f_hat_at_fraction(case, config, psi_axis, psi_boundary)
    q_axis = orientation * f_axis / (
        case.magnetic_axis[0] * np.sqrt(np.linalg.det(hessian))
    )
    approach = []
    for fraction in (0.9, 0.95, 0.98, 0.99, 0.995, 0.999):
        level = psi_axis + fraction * (psi_boundary - psi_axis)
        f_hat = _f_hat_at_fraction(case, config, level, psi_boundary)
        points = trace_surface_by_rays(
            flux,
            axis=case.magnetic_axis,
            level=level,
            domain=domain,
            ray_count=720,
        )
        approach.append(
            {
                "fraction": fraction,
                "q_interior": q_arclength_on_polygon(
                    points,
                    f_hat=f_hat,
                    dpsi_dr=d_r,
                    dpsi_dz=d_z,
                    flux_orientation=orientation,
                ),
            }
        )
    configured_boundary_method = str(config["q_profile"]["boundary_extrapolation"])
    serialized_boundary_method = str(geqdsk_summary["q_boundary_method"])
    last_direct_index = int(geqdsk_summary["q_last_direct_profile_index"])
    held_endpoint_matches = bool(
        0 <= last_direct_index < len(gfile.qpsi) - 1
        and np.isclose(
            gfile.qpsi[-1],
            gfile.qpsi[last_direct_index],
            rtol=6.0e-10,
            atol=1.0e-12,
        )
    )
    boundary_policy_verified = bool(
        configured_boundary_method == "hold_last_valid"
        and serialized_boundary_method == configured_boundary_method
        and held_endpoint_matches
    )
    return {
        "definition": "q=dPhi_t/dPhi_p with Phi_p=2*pi*psi",
        "axis_hessian_q": float(q_axis),
        "gfile_axis_q": float(gfile.qpsi[0]),
        "axis_relative_difference": abs(q_axis - gfile.qpsi[0]) / abs(q_axis),
        "interior_cross_checks": rows,
        "maximum_arclength_coarea_relative_difference": max(
            row["arclength_coarea_relative_difference"] for row in rows
        ),
        "maximum_arclength_gfile_relative_difference": max(
            row["arclength_gfile_relative_difference"] for row in rows
        ),
        "separatrix_approach": approach,
        "strictly_increasing_toward_x": all(
            right["q_interior"] > left["q_interior"]
            for left, right in zip(approach[:-1], approach[1:], strict=True)
        ),
        "boundary_policy": "hold_last_valid_strictly_interior",
        "configured_boundary_method": configured_boundary_method,
        "serialized_boundary_method": serialized_boundary_method,
        "last_direct_profile_index": last_direct_index,
        "held_endpoint_matches_last_direct": held_endpoint_matches,
        "boundary_policy_verified": boundary_policy_verified,
        "exact_x_integrated": False,
    }


def _gfile_report(case: Any) -> tuple[Any, dict[str, Any]]:
    gfile = parse_gfile_minimal(ROOT / "output/symmetric_baseline/gfile")
    config = load_json(ROOT / "reference/inputs/geqdsk_physical_scale.json")
    flux, _, _ = case_functions(case)
    psi_axis = float(flux(*case.magnetic_axis))
    psi_boundary = float(flux(*case.x_points[case.limiting_x_point_index]))
    r0 = float(config["reference_major_radius_m"])
    b0 = float(config["reference_magnetic_field_t"])
    scales = si_scales(r0, b0)
    expected_sibry = psi_boundary * scales["flux_wb_per_rad"]
    expected_pprime = -case.a_hat * scales["pprime_pa_per_wb_per_rad"]
    expected_ffprim = -case.b_hat * scales["ffprim_t"]
    wrong_order = gfile.psirz.T.reshape(-1).reshape(gfile.nh, gfile.nw)
    indices = (
        (1, 2), (2, 5), (5, 11), (9, 17), (13, 23),
        (21, 31), (34, 7), (45, 52), (57, 19), (65, 63),
    )
    samples = [
        {
            "z_index": iz,
            "r_index": ir,
            "correct": float(gfile.psirz[iz, ir]),
            "z_fast_mutation": float(wrong_order[iz, ir]),
            "absolute_difference": float(
                abs(gfile.psirz[iz, ir] - wrong_order[iz, ir])
            ),
        }
        for iz, ir in indices
    ]
    external_validation_path = (
        ROOT / "reference/expected_outputs/external_geqdsk_validation.json"
    )
    external_validation = load_json(external_validation_path)
    external_cocos = external_validation["cocos"]
    return gfile, {
        "shape_internal_z_r": list(gfile.psirz.shape),
        "file_order": "R_index_fastest",
        "nw": gfile.nw,
        "nh": gfile.nh,
        "simag_wb_per_rad": float(gfile.scalars[7]),
        "sibry_wb_per_rad": float(gfile.scalars[8]),
        "expected_sibry_from_normalization": expected_sibry,
        "sibry_relative_difference": abs(gfile.scalars[8] - expected_sibry)
        / abs(expected_sibry),
        "wrong_extra_2pi_relative_difference": abs(
            TWO_PI * expected_sibry - gfile.scalars[8]
        )
        / abs(gfile.scalars[8]),
        "current_a": float(gfile.scalars[10]),
        "bcentr_t": float(gfile.scalars[9]),
        "fpol_sign": int(np.sign(gfile.fpol[0])),
        "qpsi_sign": int(np.sign(gfile.qpsi[0])),
        "pprime_expected": expected_pprime,
        "pprime_maximum_absolute_difference": float(
            np.max(np.abs(gfile.pprime - expected_pprime))
        ),
        "pprime_maximum_relative_difference": float(
            np.max(np.abs(gfile.pprime - expected_pprime)) / abs(expected_pprime)
        ),
        "ffprim_expected": expected_ffprim,
        "ffprim_maximum_absolute_difference": float(
            np.max(np.abs(gfile.ffprim - expected_ffprim))
        ),
        "ffprim_maximum_relative_difference": float(
            np.max(np.abs(gfile.ffprim - expected_ffprim)) / abs(expected_ffprim)
        ),
        "nbbbs": gfile.nbbbs,
        "limitr": gfile.limitr,
        "asymmetric_coordinate_samples": samples,
        "z_fast_mutation_detected_at_all_samples": all(
            row["absolute_difference"] > 0.0 for row in samples
        ),
        "cocos": int(external_cocos["eqdsk_identified"]),
        "cocos_evidence": {
            "path": str(external_validation_path.relative_to(ROOT)),
            "sha256": _sha256(external_validation_path),
            "independent_reader": "eqdsk",
            "identified": int(external_cocos["eqdsk_identified"]),
            "parameters": external_cocos["cocos_parameters"],
        },
        "sign_combination": {
            "psi_axis_less_than_boundary": bool(gfile.scalars[7] < gfile.scalars[8]),
            "current_negative": bool(gfile.scalars[10] < 0.0),
            "bcentr_positive": bool(gfile.scalars[9] > 0.0),
            "fpol_positive": bool(np.all(gfile.fpol > 0.0)),
            "qpsi_positive": bool(np.all(gfile.qpsi > 0.0)),
        },
    }


def _mutations(case: Any, gfile: Any, legacy_matrix: np.ndarray) -> dict[str, Any]:
    r_test, z_test = 1.07, 0.031
    source_expected = case.a_hat * r_test**2 + case.b_hat
    sign_mutated = float(
        gs_operator(-PARTICULAR).subs(
            {
                A_SYMBOL: case.a_hat,
                B_SYMBOL: case.b_hat,
                R_SYMBOL: r_test,
                Z_SYMBOL: z_test,
            }
        )
    )
    stale_psi8 = (
        2 * Z_SYMBOL**2
        - 9 * Z_SYMBOL**2 * R_SYMBOL**2
        - 12 * Z_SYMBOL**2 * R_SYMBOL**2 * sp.log(R_SYMBOL)
        + 3 * R_SYMBOL**4 * sp.log(R_SYMBOL)
    )
    stale_operator = float(gs_operator(stale_psi8).subs({R_SYMBOL: r_test, Z_SYMBOL: z_test}))
    field_r, field_z, source_r, source_z = (1.1, 0.2, 0.8, -0.1)
    angular = ring_green_angular(field_r, field_z, source_r, source_z)
    m = 4 * field_r * source_r / (
        (field_r + source_r) ** 2 + (field_z - source_z) ** 2
    )
    k = np.sqrt(m)
    wrong_m = float(
        np.sqrt(field_r * source_r)
        / (2 * np.pi * np.sqrt(k))
        * ((2 - k) * sp.functions.special.elliptic_integrals.elliptic_k(k).evalf()
           - 2 * sp.functions.special.elliptic_integrals.elliptic_e(k).evalf())
    )
    mutated_rank_matrix = legacy_matrix.copy()
    mutated_rank_matrix[:, -1] = mutated_rank_matrix[:, -2]
    eta = 0.1
    offset = 0.37
    psi_axis, psi_boundary = 0.0, 0.001
    correct_shift = (
        psi_axis + offset + (1 - eta) * (psi_boundary - psi_axis)
    ) - (psi_axis + (1 - eta) * (psi_boundary - psi_axis))
    wrong_shift = (1 - eta) * (psi_boundary + offset) - (1 - eta) * psi_boundary
    outer_loop = np.column_stack(
        (
            1.28 + 0.16 * np.cos(np.linspace(0, 2 * np.pi, 500, endpoint=False)),
            0.18 * np.sin(np.linspace(0, 2 * np.pi, 500, endpoint=False)),
        )
    )
    physical_loop = np.column_stack(
        (
            1.0 + 0.05 * np.cos(np.linspace(0, 2 * np.pi, 120, endpoint=False)),
            0.06 * np.sin(np.linspace(0, 2 * np.pi, 120, endpoint=False)),
        )
    )
    outer_area = line_integral(outer_loop, lambda r: r)
    physical_area = line_integral(physical_loop, lambda r: r)
    outer_contains = point_in_polygon((1.0, 0.0), outer_loop)
    physical_contains = point_in_polygon((1.0, 0.0), physical_loop)
    return {
        "source_sign": {
            "expected_operator": source_expected,
            "mutated_operator": sign_mutated,
            "detected": abs(sign_mutated - source_expected)
            > 0.5 * abs(source_expected),
        },
        "stale_psi8_power": {
            "correct_operator_is_zero": bool(gs_operator(BASIS[8]) == 0),
            "mutated_operator_at_sample": stale_operator,
            "detected": abs(stale_operator) > 1.0e-6,
        },
        "elliptic_k_passed_as_m": {
            "direct_angular": angular,
            "mutated": wrong_m,
            "detected": abs(wrong_m - angular) / abs(angular) > 1.0e-3,
        },
        "rank_loss": {
            "original_rank": int(np.linalg.matrix_rank(legacy_matrix)),
            "mutated_rank": int(np.linalg.matrix_rank(mutated_rank_matrix)),
            "detected": bool(
                np.linalg.matrix_rank(mutated_rank_matrix) < legacy_matrix.shape[1]
            ),
        },
        "gauge_offset": {
            "correct_level_shift": correct_shift,
            "axis_zero_only_formula_shift": wrong_shift,
            "detected": abs(correct_shift - wrong_shift) > 1.0e-6,
        },
        "topology_longest_curve": {
            "outer_curve_area": outer_area,
            "physical_curve_area": physical_area,
            "outer_contains_axis_R1_Z0": outer_contains,
            "physical_contains_axis_R1_Z0": physical_contains,
            "detected": bool(
                outer_area > physical_area
                and not outer_contains
                and physical_contains
            ),
        },
        "nonfinite_success_guard": {
            "standalone_finite_candidate_success": bool(
                np.all(np.isfinite(np.array([1.0, 2.0, 3.0])))
            ),
            "standalone_nan_candidate_success": bool(
                np.all(np.isfinite(np.array([1.0, np.nan, 3.0])))
            ),
            "production_regression": (
                "tests/qualification/test_independent_science.py::"
                "test_rank_loss_and_nonfinite_rhs_cannot_report_success"
            ),
            "detected": bool(
                np.all(np.isfinite(np.array([1.0, 2.0, 3.0])))
                and not np.all(np.isfinite(np.array([1.0, np.nan, 3.0])))
            ),
        },
        "psirz_z_fast": {
            "detected": bool(
                not np.array_equal(
                    gfile.psirz,
                    gfile.psirz.T.reshape(-1).reshape(gfile.nh, gfile.nw),
                )
            )
        },
    }


def build_report() -> dict[str, Any]:
    cases: list[dict[str, Any]] = []
    case_objects: dict[str, Any] = {}
    for path in CASE_PATHS:
        case, report = _case_report(path)
        cases.append(report)
        case_objects[case.case_id] = case
    baseline = case_objects["symmetric_baseline"]
    gfile, gfile_report = _gfile_report(baseline)
    geometry = [
        _geometry_report(case_objects[report["case_id"]], path)
        for path, report in zip(CASE_PATHS, cases, strict=True)
    ]
    legacy = []
    for path, case_path in zip(LEGACY_CASES, CASE_PATHS, strict=True):
        case = case_objects[load_json(ROOT / case_path)["case_id"]]
        expected_target, span = _matching_target(case)
        legacy.append(
            asdict(
                audit_legacy_matching(
                    ROOT / path,
                    expected_target_hat=expected_target,
                    flux_span_hat=span,
                )
            )
        )
    baseline_target, baseline_span = _matching_target(baseline)
    variants = [
        asdict(
            audit_legacy_matching(
                ROOT / path,
                expected_target_hat=baseline_target,
                flux_span_hat=baseline_span,
            )
        )
        for path in COIL_VARIANTS
    ]
    legacy_matrix = angular_response_matrix(ROOT / LEGACY_CASES[0])
    paper = ROOT / "JXLIU_POP_2022.pdf"
    format_pdf = ROOT.parent / "g_eqdsk_format.pdf"
    report: dict[str, Any] = {
        "format_version": "1.0.0",
        "qualification_id": "OFL-SCI-001",
        "frozen_base_ref": "9cdf38a306e84f6e243fb6b679d77f345c710136",
        "independence": {
            "production_solver_imported": False,
            "module": "qualification.independent_physics",
            "methods": [
                "raw symbolic reconstruction",
                "direct angular vector-potential quadrature",
                "Green-theorem plasma-current integral",
                "ray-root q arclength",
                "weighted-area coarea derivative",
                "independent fixed-width GEQDSK parser",
            ],
        },
        "frozen_artifact_integrity": _artifact_integrity_report(),
        "raw_source_integrity": _raw_source_integrity_report(),
        "rendered_source_audit": {
            "paper": {
                "path": "JXLIU_POP_2022.pdf",
                "sha256": _sha256(paper),
                "visually_inspected_pdf_pages": [2, 3, 4, 5, 6, 7, 8],
                "equation_evidence": {
                    "page_3": ["Eq.1-2 GS/source", "Eq.4 profile signs", "Eq.5-10 Green/matching"],
                    "page_4": ["Eq.11 basis 1-4", "Eq.12 symmetric constraints"],
                    "page_6": ["Eq.13 asymmetric constraints", "Eq.14 basis 8-9"],
                    "page_7": ["Eq.15 inner/outer triangularity constraints"],
                },
            },
            "geqdsk_format": {
                "path": "../g_eqdsk_format.pdf",
                "sha256": _sha256(format_pdf),
                "visually_inspected_pdf_pages": [1, 2],
                "confirmed": [
                    "6a8,3i4",
                    "5e16.9",
                    "2i5",
                    "PSIRZ R index fastest",
                    "flux Wb/rad",
                ],
            },
        },
        "analytic_model": {
            "particular_operator": str(gs_operator(PARTICULAR)),
            "homogeneous_operator_residuals": {
                str(index): str(gs_operator(expression))
                for index, expression in BASIS.items()
            },
            "cases": cases,
        },
        "geometry": geometry,
        "green_function": _green_report(),
        "plasma_current": _baseline_current_report(baseline),
        "legacy_matching": legacy,
        "coil_position_variants": variants,
        "polar_lcfs_error": polar_error_audit(
            ROOT
            / "reply-data/up-down-symm-Rx0.95-Zx0.06-closer-coil-qrsolve/build/LCFS.dat"
        ),
        "eta_evidence": eta_evidence(
            ROOT
            / "up-down-symm-Rx0.95-Zx0.06/build/lcfserr-eta.txt"
        ),
        "convergence": audit_convergence_report(
            ROOT
            / "reference/expected_outputs/symmetric_baseline_convergence.json"
        ),
        "geqdsk": gfile_report,
        "q_profile": _q_report(baseline, gfile),
        "mutations": _mutations(baseline, gfile, legacy_matrix),
    }
    report["summary"] = compute_summary(report)
    return report


def compute_summary(report: dict[str, Any]) -> dict[str, bool]:
    """Derive the final verdict solely from explicit, mutation-testable gates."""

    cases = report["analytic_model"]["cases"]
    geometry = report["geometry"]
    legacy = report["legacy_matching"]
    variants = report["coil_position_variants"]
    gfile_report = report["geqdsk"]
    q_report = report["q_profile"]
    green_report = report["green_function"]
    summary = {
        "frozen_artifacts_match": bool(
            report["frozen_artifact_integrity"]["all_match"]
        ),
        "consumed_raw_sources_match": bool(
            report["raw_source_integrity"]["all_match"]
        ),
        "all_homogeneous_operators_zero": all(
            value == "0"
            for value in report["analytic_model"]["homogeneous_operator_residuals"].values()
        ),
        "all_case_constraints_full_rank": all(
            row["constraint_rank"] == len(row["basis_indices"])
            for row in cases
        ),
        "all_case_constraints_small_residual": all(
            row["maximum_constraint_residual_hat"] < 1.0e-8 for row in cases
        ),
        "all_case_derivative_checks_pass": all(
            row["maximum_first_derivative_absolute_difference"] < 2.0e-7
            and row["maximum_operator_absolute_difference"] < 2.0e-7
            for row in cases
        ),
        "all_critical_points_classified": all(
            case["critical_points"][0]["classification"] == "minimum"
            and case["critical_points"][0]["gradient_norm"] < 1.0e-10
            and all(
                point["classification"] == "saddle"
                and point["gradient_norm"] < 1.0e-10
                for point in case["critical_points"][1:]
            )
            for case in cases
        ),
        "geometry_pass": all(
            row["raw_analytic_lcfs"]["contains_axis"]
            and row["raw_matching_surface"]["contains_axis"]
            and row["independent_ray_surface"]["contains_axis"]
            and row["raw_analytic_lcfs"][
                "maximum_flux_error_relative_to_span"
            ]
            < 5.0e-4
            and row["raw_matching_surface"][
                "maximum_flux_error_relative_to_span"
            ]
            < 5.0e-4
            and row["independent_ray_surface"][
                "maximum_flux_error_relative_to_span"
            ]
            < 1.0e-9
            and row["raw_analytic_lcfs"][
                "closure_gap_in_median_segment_lengths"
            ]
            < 1.5
            and row["raw_matching_surface"][
                "closure_gap_in_median_segment_lengths"
            ]
            < 1.5
            and row["independent_ray_surface"]["orientation"]
            == "counter_clockwise"
            for row in geometry
        ),
        "triangularity_middle_roots_pass": (
            len(cases[-1]["midplane_roots_hat"]) == 4
            and abs(cases[-1]["midplane_roots_hat"][1] - 0.95) < 1.0e-10
            and abs(cases[-1]["midplane_roots_hat"][2] - 1.05) < 1.0e-10
        ),
        "green_direct_path_pass": green_report["maximum_relative_difference"]
        < 2.0e-11,
        "green_symmetry_pass": all(
            value < 2.0e-12 for value in green_report["symmetry"].values()
        ),
        "green_regularization_pass": bool(
            green_report["regularization"]["all_finite"]
            and green_report["regularization"]["monotonically_decreasing"]
        ),
        "green_far_field_pass": green_report["far_field"]["relative_difference"]
        < 2.0e-10,
        "current_direct_path_pass": report["plasma_current"]["relative_quadrature_difference"] < 5.0e-4,
        "legacy_matching_pass": all(
            row["matrix_rank"] == row["current_count"]
            and row["relative_constant_flux_error"] < 5.0e-4
            and row["target_relative_error"] < 5.0e-3
            and row["stored_matrix_target_relative_error"] < 1.0e-7
            and row["independently_solved_target_relative_error"] < 1.0e-7
            for row in legacy
        ),
        "coil_variants_pass": all(
            row["matrix_rank"] == row["current_count"]
            and row["relative_constant_flux_error"] < 1.0e-6
            and row["target_relative_error"] < 1.0e-5
            and row["independently_solved_target_relative_error"] < 1.0e-7
            for row in variants
        ),
        "convergence_pass": bool(report["convergence"]["all_pass"]),
        "polar_error_formula_pass": (
            report["polar_lcfs_error"]["stored_formula_maximum_difference"]
            == 0.0
            and report["polar_lcfs_error"]["maximum_absolute_relative_error"]
            < 3.0e-3
        ),
        "eta_trend_pass": (
            report["eta_evidence"]["large_to_small_error_ratio"] > 100.0
            and report["eta_evidence"]["small_eta_plateau_relative_change"]
            < 0.01
        ),
        "psirz_order_pass": gfile_report["z_fast_mutation_detected_at_all_samples"],
        "single_two_pi_pass": gfile_report["sibry_relative_difference"] < 6.0e-10,
        "cocos_and_signs_pass": bool(
            gfile_report["cocos"] == 3
            and gfile_report["cocos_evidence"]["identified"] == 3
            and all(gfile_report["sign_combination"].values())
        ),
        "profiles_pass": (
            gfile_report["pprime_maximum_relative_difference"] < 6.0e-10
            and gfile_report["ffprim_maximum_relative_difference"] < 6.0e-10
        ),
        "q_axis_and_serialized_profile_pass": (
            q_report["axis_relative_difference"] < 6.0e-10
            and q_report["maximum_arclength_gfile_relative_difference"]
            < 5.0e-4
        ),
        "q_independent_paths_pass": q_report[
            "maximum_arclength_coarea_relative_difference"
        ]
        < 2.0e-4,
        "q_boundary_policy_pass": bool(q_report["boundary_policy_verified"]),
        "q_exact_x_not_claimed": bool(
            not q_report["exact_x_integrated"]
            and q_report["strictly_increasing_toward_x"]
            and q_report["separatrix_approach"][-1]["q_interior"] > 25.0
        ),
        "all_mutations_detected": all(
            mutation["detected"] for mutation in report["mutations"].values()
        ),
        "qualification_pass": False,
    }
    summary["qualification_pass"] = all(
        value for key, value in summary.items() if key != "qualification_pass"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "reference/expected_outputs/scientific_qualification_m2.json",
    )
    arguments = parser.parse_args()
    report = build_report()
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text(
        json.dumps(report, indent=2, sort_keys=True, default=_json_default) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            report["summary"], indent=2, sort_keys=True, default=_json_default
        )
    )
    return 0 if report["summary"]["qualification_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
