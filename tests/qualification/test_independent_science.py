from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from qualification.independent_physics import (
    _lexical_repository_path,
    audit_convergence_report,
    case_functions,
    midplane_roots,
    point_in_polygon,
    ring_green_angular,
    solve_case,
)
from scripts.run_scientific_qualification import compute_summary
from solver.geqdsk.q_profile import axis_q_from_hessian
from solver.reference.coefficient_solver import solve_coefficients_numpy
from solver.reference.green_function import ring_green_hat
from solver.reference.io import load_case
from solver.reference.matching_surface import matching_level
from solver.reference.pf_current_solver import solve_pf_currents


ROOT = Path(__file__).resolve().parents[2]
REPORT_PATH = ROOT / "reference/expected_outputs/scientific_qualification_m2.json"
CASE_PATHS = (
    "symmetric_baseline.json",
    "symmetric_high_elongation.json",
    "asymmetric_baseline.json",
    "nonunit_triangularity.json",
)


@pytest.fixture(scope="module")
def report() -> dict:
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def test_independent_module_has_no_production_import() -> None:
    source = (ROOT / "qualification/independent_physics.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.append(node.module)
    assert not [name for name in imported if name == "solver" or name.startswith("solver.")]


@pytest.mark.parametrize("filename", CASE_PATHS)
def test_raw_reconstruction_matches_production_coefficient_path(filename: str) -> None:
    path = ROOT / "reference/inputs" / filename
    independent = solve_case(path)
    production = solve_coefficients_numpy(load_case(path).problem)
    assert independent.rank == len(independent.basis_indices)
    assert independent.max_residual < 1.0e-8
    np.testing.assert_allclose(
        independent.coefficients_hat,
        production.coefficients_hat,
        rtol=0.0,
        atol=1.0e-7,
    )


@pytest.mark.parametrize(
    "coordinates,epsilon",
    [
        ((1.10, 0.20, 0.80, -0.10), 0.0),
        ((0.93, -0.04, 1.31, 0.38), 0.0),
        ((1.01, 0.003, 0.98, 0.75), 1.0e-12),
        ((1.43, -0.22, 0.67, 0.48), 1.0e-9),
    ],
)
def test_direct_angular_green_path_matches_production(
    coordinates: tuple[float, float, float, float], epsilon: float
) -> None:
    direct = ring_green_angular(*coordinates, epsilon_hat2=epsilon)
    production = float(ring_green_hat(*coordinates, epsilon_hat2=epsilon))
    assert production == pytest.approx(direct, rel=2.0e-11, abs=2.0e-14)


def test_direct_angular_far_field_attacks_production_small_m_branch() -> None:
    coordinates = (1.10, 1000.0, 0.80, 0.0)
    direct = ring_green_angular(*coordinates)
    production = float(ring_green_hat(*coordinates))
    assert production == pytest.approx(direct, rel=2.0e-10, abs=1.0e-22)


def test_report_qualifies_all_independent_paths_and_mutations(report: dict) -> None:
    assert report["summary"]["qualification_pass"] is True
    assert report["summary"]["all_mutations_detected"] is True
    assert all(item["detected"] for item in report["mutations"].values())
    assert all(
        residual == "0"
        for residual in report["analytic_model"][
            "homogeneous_operator_residuals"
        ].values()
    )
    for case in report["analytic_model"]["cases"]:
        assert case["maximum_first_derivative_absolute_difference"] < 2.0e-7
        assert case["maximum_operator_absolute_difference"] < 2.0e-7


def test_every_critical_report_field_controls_final_verdict(report: dict) -> None:
    mutations = (
        (
            "frozen_artifacts_match",
            lambda value: value["frozen_artifact_integrity"].update(all_match=False),
        ),
        (
            "consumed_raw_sources_match",
            lambda value: value["raw_source_integrity"].update(all_match=False),
        ),
        (
            "all_case_derivative_checks_pass",
            lambda value: value["analytic_model"]["cases"][0].update(
                maximum_operator_absolute_difference=1.0
            ),
        ),
        (
            "all_critical_points_classified",
            lambda value: value["analytic_model"]["cases"][0]["critical_points"][
                1
            ].update(classification="minimum"),
        ),
        (
            "geometry_pass",
            lambda value: value["geometry"][0]["raw_analytic_lcfs"].update(
                contains_axis=False
            ),
        ),
        (
            "legacy_matching_pass",
            lambda value: value["legacy_matching"][0].update(
                independently_solved_target_relative_error=1.0
            ),
        ),
        (
            "convergence_pass",
            lambda value: value["convergence"].update(all_pass=False),
        ),
        (
            "cocos_and_signs_pass",
            lambda value: value["geqdsk"].update(cocos=11),
        ),
        (
            "profiles_pass",
            lambda value: value["geqdsk"].update(
                pprime_maximum_relative_difference=1.0
            ),
        ),
        (
            "q_axis_and_serialized_profile_pass",
            lambda value: value["q_profile"].update(
                maximum_arclength_gfile_relative_difference=1.0
            ),
        ),
        (
            "q_boundary_policy_pass",
            lambda value: value["q_profile"].update(
                boundary_policy_verified=False
            ),
        ),
    )
    assert compute_summary(copy.deepcopy(report))["qualification_pass"] is True
    for gate, mutate in mutations:
        candidate = copy.deepcopy(report)
        mutate(candidate)
        summary = compute_summary(candidate)
        assert summary[gate] is False, gate
        assert summary["qualification_pass"] is False, gate


def test_plasma_current_boundary_integral_is_independent_and_converged(
    report: dict,
) -> None:
    current = report["plasma_current"]
    assert current["signed_area_hat2"] == pytest.approx(
        0.007901641542000088, rel=2.0e-13
    )
    assert current["plasma_current_hat"] == pytest.approx(
        -0.0013925928649024463, rel=2.0e-12
    )
    assert current["relative_quadrature_difference"] < 5.0e-4
    assert current["independent_current_a"] < 0.0


def test_legacy_and_coil_position_evidence_is_numerical(report: dict) -> None:
    for row in report["legacy_matching"]:
        assert row["matrix_rank"] == row["current_count"]
        assert row["relative_constant_flux_error"] < 5.0e-4
        assert row["stored_matrix_maximum_relative_difference"] < 5.0e-8
        assert row["target_relative_error"] < 5.0e-3
        assert row["stored_matrix_target_relative_error"] < 1.0e-7
        assert row["independently_solved_target_relative_error"] < 1.0e-7
    assert len(report["coil_position_variants"]) == 4
    conditions = []
    for row in report["coil_position_variants"]:
        assert row["matrix_rank"] == row["current_count"]
        assert row["relative_constant_flux_error"] < 1.0e-6
        assert row["target_relative_error"] < 1.0e-5
        assert row["independently_solved_target_relative_error"] < 1.0e-7
        conditions.append(row["condition_number"])
    assert max(conditions) / min(conditions) > 50.0


def test_raw_polar_error_and_eta_trend_are_reconstructed(report: dict) -> None:
    polar = report["polar_lcfs_error"]
    assert polar["stored_formula_maximum_difference"] == 0.0
    assert polar["maximum_absolute_relative_error"] == pytest.approx(
        0.0023591770544698935, rel=1.0e-13
    )
    peak_theta = sorted(
        sample["theta_normalized"] for sample in polar["peak_samples"][:4]
    )
    assert peak_theta[0] == pytest.approx(0.3632183908045977, abs=0.004)
    assert peak_theta[-1] == pytest.approx(0.6390804597701149, abs=0.004)
    eta = report["eta_evidence"]
    assert eta["large_to_small_error_ratio"] > 100.0
    assert eta["small_eta_plateau_relative_change"] < 0.01


def test_four_case_raw_and_ray_geometry_is_explicitly_gated(report: dict) -> None:
    assert len(report["geometry"]) == 4
    for row in report["geometry"]:
        assert row["raw_analytic_lcfs"]["contains_axis"] is True
        assert row["raw_matching_surface"]["contains_axis"] is True
        assert row["independent_ray_surface"]["contains_axis"] is True
        assert (
            row["raw_analytic_lcfs"]["maximum_flux_error_relative_to_span"]
            < 5.0e-4
        )
        assert (
            row["raw_matching_surface"]["maximum_flux_error_relative_to_span"]
            < 5.0e-4
        )
        assert (
            row["independent_ray_surface"]["maximum_flux_error_relative_to_span"]
            < 1.0e-9
        )


def test_convergence_metrics_are_recomputed_from_raw_rows(report: dict) -> None:
    convergence = report["convergence"]
    assert convergence["all_pass"] is True
    assert set(convergence["series"]) == {
        "integration_grid",
        "eta",
        "matching_point_count",
        "canonical_curve_points",
        "green_epsilon_hat2",
    }
    assert convergence["maximum_stored_metric_absolute_difference"] < 1.0e-14
    direct = audit_convergence_report(
        ROOT / "reference/expected_outputs/symmetric_baseline_convergence.json"
    )
    assert direct == convergence


def test_triangularity_level_has_extra_roots_but_targets_middle_pair() -> None:
    case = solve_case(ROOT / "reference/inputs/nonunit_triangularity.json")
    flux, _, _ = case_functions(case)
    boundary = float(flux(*case.x_points[case.limiting_x_point_index]))
    roots = midplane_roots(flux, boundary)
    assert len(roots) == 4
    assert roots[1] == pytest.approx(case.inner_midplane_R_hat, abs=1.0e-11)
    assert roots[2] == pytest.approx(case.outer_midplane_R_hat, abs=1.0e-11)
    assert roots[0] < roots[1] < case.magnetic_axis[0] < roots[2] < roots[3]


def test_axis_containment_mutation_uses_computed_polygon_predicate() -> None:
    theta = np.linspace(0.0, 2.0 * np.pi, 200, endpoint=False)
    physical = np.column_stack((1.0 + 0.05 * np.cos(theta), 0.06 * np.sin(theta)))
    larger_but_wrong = np.column_stack(
        (1.28 + 0.16 * np.cos(theta), 0.18 * np.sin(theta))
    )
    assert point_in_polygon((1.0, 0.0), physical)
    assert not point_in_polygon((1.0, 0.0), larger_but_wrong)


def test_geqdsk_conventions_and_rectangular_order_are_falsifiable(
    report: dict,
) -> None:
    gfile = report["geqdsk"]
    assert gfile["shape_internal_z_r"] == [67, 65]
    assert gfile["z_fast_mutation_detected_at_all_samples"] is True
    assert len(gfile["asymmetric_coordinate_samples"]) == 10
    assert gfile["sibry_relative_difference"] < 6.0e-10
    assert gfile["wrong_extra_2pi_relative_difference"] > 5.0
    assert gfile["cocos"] == 3
    assert gfile["cocos_evidence"]["identified"] == 3
    assert all(gfile["sign_combination"].values())
    assert gfile["pprime_maximum_relative_difference"] < 6.0e-10
    assert gfile["ffprim_maximum_relative_difference"] < 6.0e-10
    assert report["frozen_artifact_integrity"]["all_match"] is True
    assert report["raw_source_integrity"]["all_match"] is True
    assert report["raw_source_integrity"]["consumed_path_count"] == 32


def test_q_has_axis_and_coarea_checks_but_never_claims_exact_x(report: dict) -> None:
    q = report["q_profile"]
    assert q["axis_relative_difference"] < 6.0e-10
    assert q["maximum_arclength_coarea_relative_difference"] < 2.0e-4
    assert q["maximum_arclength_gfile_relative_difference"] < 5.0e-4
    assert q["strictly_increasing_toward_x"] is True
    assert q["separatrix_approach"][-1]["q_interior"] > 25.0
    assert q["boundary_policy"] == "hold_last_valid_strictly_interior"
    assert q["configured_boundary_method"] == "hold_last_valid"
    assert q["serialized_boundary_method"] == "hold_last_valid"
    assert q["last_direct_profile_index"] == 63
    assert q["held_endpoint_matches_last_direct"] is True
    assert q["boundary_policy_verified"] is True
    assert q["exact_x_integrated"] is False


def test_axis_q_sign_formula_reverses_with_f_or_flux_orientation() -> None:
    positive = axis_q_from_hessian(
        axis_R_hat=1.0,
        f_axis_hat=1.1,
        psi_RR_hat=0.01,
        psi_RZ_hat=0.0,
        psi_ZZ_hat=0.02,
        flux_orientation=1,
    )
    negative_f = axis_q_from_hessian(
        axis_R_hat=1.0,
        f_axis_hat=-1.1,
        psi_RR_hat=0.01,
        psi_RZ_hat=0.0,
        psi_ZZ_hat=0.02,
        flux_orientation=1,
    )
    negative_orientation = axis_q_from_hessian(
        axis_R_hat=1.0,
        f_axis_hat=1.1,
        psi_RR_hat=-0.01,
        psi_RZ_hat=0.0,
        psi_ZZ_hat=-0.02,
        flux_orientation=-1,
    )
    assert positive == -negative_f
    assert positive == -negative_orientation


def test_matching_level_is_gauge_invariant_and_axis_zero_shortcut_is_not() -> None:
    axis, boundary, eta, offset = -0.07, 0.13, 0.1, 0.37
    original = matching_level(axis, boundary, eta)
    shifted = matching_level(axis + offset, boundary + offset, eta)
    assert shifted - original == pytest.approx(offset)
    wrong_shifted = (1.0 - eta) * (boundary + offset)
    wrong_original = (1.0 - eta) * boundary
    assert wrong_shifted - wrong_original != pytest.approx(offset)


def test_rank_loss_and_nonfinite_rhs_cannot_report_success() -> None:
    matrix = np.eye(4)
    matrix[:, -1] = matrix[:, -2]
    rank_loss = solve_pf_currents(
        matrix,
        np.ones(4),
        flux_span_hat=1.0,
        condition_failure=1.0e16,
    )
    assert rank_loss.success is False
    assert rank_loss.status == "failed_numerics"
    nonfinite = solve_pf_currents(
        np.eye(3), np.array([1.0, np.nan, 2.0]), flux_span_hat=1.0
    )
    assert nonfinite.success is False
    assert nonfinite.status == "failed_numerics"
    assert any("NaN/Inf" in message for message in nonfinite.errors)


def test_lexical_source_path_survives_a_relocated_symlink(tmp_path: Path) -> None:
    repository = tmp_path / "worktree"
    repository.mkdir()
    source = tmp_path / "outside-source"
    source.mkdir()
    linked = repository / "raw-case"
    linked.symlink_to(source, target_is_directory=True)
    assert _lexical_repository_path(linked, root=repository) == "raw-case"


def test_report_regeneration_is_byte_deterministic(tmp_path: Path) -> None:
    output = tmp_path / "qualification.json"
    subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/run_scientific_qualification.py"),
            "--output",
            str(output),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert output.read_bytes() == REPORT_PATH.read_bytes()
