from __future__ import annotations

import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[2]
MODEL_DOC = (ROOT / "docs/PF_CURRENT_RESPONSE_MODEL.md").read_text()
NUMERICAL_DOC = (ROOT / "docs/INVERSE_EQUILIBRIUM_NUMERICAL_SPEC.md").read_text()
ADR = (ROOT / "docs/ADR-001-PF-RESPONSE-MODEL.md").read_text()
BENCHMARK = (ROOT / "docs/M3_BENCHMARK_PLAN.md").read_text()
PHYSICS = (ROOT / "docs/PHYSICS_MODEL.md").read_text()
IO_SCHEMA = (ROOT / "docs/INPUT_OUTPUT_SCHEMA.md").read_text()
VALIDATION = (ROOT / "docs/VALIDATION_PLAN.md").read_text()
DISCREPANCIES = (ROOT / "docs/DISCREPANCIES.md").read_text()
FIXTURE = json.loads((ROOT / "reference/inputs/pf_response_model_v1.json").read_text())


def test_preview_cannot_be_mislabeled_or_exported() -> None:
    assert "`frozen_source_preview`" in MODEL_DOC
    assert "`is_equilibrium=false`" in MODEL_DOC
    assert "`geqdsk_export_allowed=false`" in MODEL_DOC
    assert "preview always has" in MODEL_DOC.lower()
    assert "never GEQDSK-exportable" in ADR


def test_exact_model_has_two_explicit_global_constraints() -> None:
    assert "`solovev_free_boundary_fixed_ip_paxis`" in MODEL_DOC
    assert "total toroidal plasma current" in MODEL_DOC
    assert "pressure at the magnetic axis" in MODEL_DOC
    assert "b=\\frac{-\\hat I_p-aM_R}{M_{1/R}}" in MODEL_DOC
    constraints = FIXTURE["constraints"]
    expected_paxis = 1.2 * 0.00010281793155175745
    current = constraints["signed_plasma_current"]
    assert current["target_kind"] == "converged_continuum_analytic_anchor"
    assert current["resolved_value_hat"] is None
    assert current["legacy_grid_value_hat"] == pytest.approx(
        -0.001393060238262845, rel=0.0, abs=0.0
    )
    assert len(current["required_methods"]) == 2
    assert current["maximum_method_relative_difference"] <= 1e-6
    assert current["maximum_final_refinement_relative_change"] <= 1e-6
    assert constraints["axis_pressure_hat"] == pytest.approx(
        expected_paxis, rel=0.0, abs=5e-20
    )
    assert constraints["boundary_pressure_hat"] == 0.0


def test_exact_architecture_is_discretized_free_boundary_not_finite_basis() -> None:
    assert "structured-grid" in ADR
    assert "free-space" in ADR
    assert "finite set of analytic homogeneous Solov'ev basis" in ADR
    assert "Rejected as exact" in ADR
    assert FIXTURE["boundary"]["type"] == "free_space_green_integral"
    assert FIXTURE["domain"]["NR"] != FIXTURE["domain"]["NZ"]


def test_frozen_conventions_and_array_order_are_explicit() -> None:
    frozen = FIXTURE["frozen_conventions"]
    assert frozen["cocos"] == 3
    assert "over_2pi" in frozen["flux"]
    assert frozen["two_pi"] == "no_additional_factor"
    assert "minus_psiZ_over_R" in frozen["field"]
    assert "minus_a_R_minus_b_over_R" in frozen["source"]
    assert FIXTURE["output"]["array_order"] == "NZ_NR"
    assert "No new `2*pi`" in MODEL_DOC
    assert "\\hat I=\\frac{\\mu_0 I}{B_{ref}R_{ref}}" in MODEL_DOC
    assert FIXTURE["topology"]["required_flux_span_sign"] == 1
    assert "unsupported_flux_orientation" in MODEL_DOC


def test_topology_and_no_stale_result_semantics_are_complete() -> None:
    required_states = {
        "no_magnetic_axis",
        "multiple_axis_candidates",
        "no_closed_core",
        "no_separatrix",
        "multiple_x_candidates",
        "ambiguous_topology",
        "topology_changed",
        "domain_contact",
        "source_support_mismatch",
        "profile_invalid",
        "continuation_step_underflow",
    }
    assert all(state in MODEL_DOC for state in required_states)
    assert "never copy its field arrays" in MODEL_DOC
    assert FIXTURE["output"]["atomic_success_only"] is True
    assert FIXTURE["output"]["failed_result_contains_equilibrium_arrays"] is False
    assert FIXTURE["topology"]["limiter"] is None
    assert FIXTURE["topology"]["ambiguous_candidate_policy"] == "reduce_step_then_fail"


def test_m4_m5_m6_separation_and_independent_benchmarks() -> None:
    for milestone in ("M4", "M5a", "M5b", "M5c", "M5d", "M6"):
        assert milestone in NUMERICAL_DOC
    assert "central finite differences" in NUMERICAL_DOC
    assert "FreeGS 0.8.2" in NUMERICAL_DOC
    assert "TokaMaker" in BENCHMARK
    assert "Plot similarity is never acceptance evidence" in BENCHMARK


def test_fixture_disallows_hidden_clipping_and_requires_complete_path() -> None:
    assert FIXTURE["model"] == "solovev_free_boundary_fixed_ip_paxis"
    assert FIXTURE["coils"]["clip_to_bounds"] is False
    assert FIXTURE["continuation"]["require_path_completion"] is True
    assert FIXTURE["continuation"]["step_failure"] == "rollback_and_halve"
    assert FIXTURE["status"] == "specification_fixture_not_yet_executable"


def test_preview_and_exact_errors_are_not_falsely_given_the_same_order() -> None:
    assert "preview linearization error" in NUMERICAL_DOC
    assert "model-form error" in NUMERICAL_DOC
    assert "generally `O(||delta I||)`" in NUMERICAL_DOC
    assert "does not require first-order equality" in NUMERICAL_DOC
    assert "preview and exact responses agree to first order" not in NUMERICAL_DOC


def test_exact_anchor_is_distinct_and_bridge_gated() -> None:
    anchor = FIXTURE["anchor"]
    assert anchor["initial_kind"] == "forward_matched_anchor"
    assert anchor["exact_kind"] == "free_boundary_anchor"
    assert anchor["exact_status"] == "not_constructed_pre_m5"
    assert anchor["bridge_failure_policy"] == "block_qualification"
    assert len(anchor["bridge_thresholds"]) == 6
    assert "only `free_boundary_anchor` is the exact model's zero-perturbation state" in MODEL_DOC


def test_supported_current_domain_is_explicitly_empty_until_m6() -> None:
    support = FIXTURE["support_policy"]
    assert support["public_exact_domain_before_m6"] == "empty"
    assert support["m5_nonzero_paths"] == "experimental_unqualified"
    assert support["post_m6_required_artifact"] == "supported_current_domain.json"
    assert len(support["required_post_m6_bounds"]) == 4
    assert support["outside_domain_policy"] == "fail_without_clipping"
    assert "outside_qualified_current_domain" in MODEL_DOC


def test_physical_residuals_do_not_substitute_cache_agreement() -> None:
    solver = FIXTURE["solver"]
    assert solver["green_boundary_residual"] == (
        "solved_plasma_boundary_minus_independent_green_current_integral"
    )
    assert "domain_length_squared" in solver["pde_residual_scale"]
    assert solver["boundary_cache_relative_failure"] <= 1e-10
    assert "r_{PDE}" in NUMERICAL_DOC
    assert "r_B" in NUMERICAL_DOC
    assert "cannot substitute" in NUMERICAL_DOC


def test_exact_geqdsk_requires_all_new_equilibrium_gates() -> None:
    assert FIXTURE["output"]["exact_geqdsk_qualified"] is False
    gate = FIXTURE["output"]["exact_geqdsk_required_gate"]
    for name in (
        "si",
        "current",
        "profiles",
        "q",
        "cocos",
        "psirz",
        "boundary",
        "third_party",
    ):
        assert name in gate
    for claim in (
        "integrated signed CURRENT",
        "PRES/PPRIME",
        "interior QPSI",
        "Cocos 3",
        "R-fastest",
        "FreeQDSK and eqdsk",
    ):
        assert claim.lower() in NUMERICAL_DOC.lower()


def test_foundation_docs_link_the_new_model_without_claiming_implementation() -> None:
    assert "M3 changed-PF-current extension (specification only)" in PHYSICS
    assert "specification_fixture_not_yet_executable" in IO_SCHEMA
    assert "Exact GEQDSK export stays disabled until M6 acceptance" in VALIDATION
    assert "D-024" in DISCREPANCIES
