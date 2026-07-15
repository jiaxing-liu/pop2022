from __future__ import annotations

import copy
from pathlib import Path

import numpy as np

from solver.geqdsk.reader import read_geqdsk
from solver.kernel.artifacts import verify_artifact_bundle


def test_forward_facade_matches_direct_non_square_field_and_artifacts(
    tmp_path,
    prepared_kernel_facade,
    free_boundary_forward,
    product_case_mapping,
    kernel_request_factory,
) -> None:
    request = kernel_request_factory("forward", case=product_case_mapping)
    output = tmp_path / "forward"
    response = prepared_kernel_facade.execute(request, artifact_directory=output)
    assert response.success, response.errors
    assert response.model == "solovev_fixed_boundary_green_pf"
    assert response.truth == {
        "is_equilibrium": True,
        "geqdsk_export_allowed": True,
        "qualification_status": "stage_2_5_qualified",
    }
    grid = response.data["grid"]
    assert grid["shape"] == [103, 101]
    assert grid["axis_order"] == ["Z", "R"]
    actual = np.asarray(grid["psi_total_hat"])
    expected = free_boundary_forward.flux_components.psi_total_hat
    points = (
        (0, 0),
        (0, 100),
        (102, 0),
        (102, 100),
        (1, 7),
        (7, 1),
        (12, 94),
        (62, 37),
        (97, 82),
        (101, 53),
    )
    for z_index, r_index in points:
        assert actual[z_index, r_index] == expected[z_index, r_index]
    np.testing.assert_array_equal(
        actual,
        np.asarray(grid["psi_plasma_hat"]) + np.asarray(grid["psi_coils_hat"]),
    )
    assert (output / "forward/result.json").is_file()
    assert verify_artifact_bundle(
        output,
        expected_request_sha256=response.request_sha256,
        expected_operation="forward",
        expected_manifest_sha256=response.artifact_manifest_sha256,
    ) == response.artifacts


def test_preview_and_exact_zero_truth_identity_and_failure_isolation(
    prepared_kernel_facade,
    exact_free_boundary_anchor,
    kernel_request_factory,
    domain_mapping,
) -> None:
    preview_request = kernel_request_factory(
        "preview", include_response_jacobian=False
    )
    preview = prepared_kernel_facade.execute(preview_request)
    assert preview.success, preview.errors
    assert preview.model == "frozen_source_preview"
    assert preview.truth["is_equilibrium"] is False
    assert preview.truth["geqdsk_export_allowed"] is False
    assert preview.provenance["exact_anchor_id"] == exact_free_boundary_anchor.state_id
    assert preview.data["grid"]["shape"] == [131, 129]
    np.testing.assert_allclose(
        preview.data["grid"]["psi_preview_hat"],
        exact_free_boundary_anchor.psi_total_hat,
        rtol=0.0,
        atol=5e-14,
    )

    exact = prepared_kernel_facade.execute(kernel_request_factory("exact"))
    assert exact.success, exact.errors
    assert exact.truth["is_equilibrium"] is True
    assert exact.truth["geqdsk_export_allowed"] is True
    assert exact.data["state_id"] == exact_free_boundary_anchor.state_id
    np.testing.assert_array_equal(
        exact.data["grid"]["psi_total_hat"], exact_free_boundary_anchor.psi_total_hat
    )

    mismatched = copy.deepcopy(kernel_request_factory("exact"))
    mismatched["payload"]["domain_certificate_id"] = "0" * 64
    failed = prepared_kernel_facade.execute(mismatched)
    assert failed.status == "certificate_mismatch"
    assert failed.data == {}
    assert failed.artifacts == ()
    assert not failed.truth["is_equilibrium"]

    missing = copy.deepcopy(preview_request)
    missing["request_id"] = "missing-group"
    missing["payload"]["delta_currents_hat"].pop(domain_mapping["group_ids"][0])
    failed = prepared_kernel_facade.execute(missing)
    assert failed.status == "invalid_input"
    assert failed.data == {}

    outside = copy.deepcopy(kernel_request_factory("exact"))
    group = domain_mapping["group_ids"][0]
    outside["payload"]["delta_currents_hat"][group] = (
        1.01
        * domain_mapping["normalized_radius"]
        * domain_mapping["per_group_scale_hat"][0]
    )
    failed = prepared_kernel_facade.execute(outside)
    assert failed.status == "outside_qualified_current_domain"
    assert failed.data == {}
    assert failed.artifacts == ()


def test_evidence_bound_exact_geqdsk_has_rectangular_order_and_manifest(
    tmp_path,
    prepared_kernel_facade,
    kernel_request_factory,
    physical_config_mapping,
) -> None:
    request = kernel_request_factory(
        "exact_geqdsk", physical_config=physical_config_mapping
    )
    without_output = prepared_kernel_facade.execute(request)
    assert not without_output.success
    assert without_output.status == "artifact_output_required"

    output = tmp_path / "exact-geqdsk"
    response = prepared_kernel_facade.execute(request, artifact_directory=output)
    assert response.success, response.errors
    assert response.status == "qualified_exact"
    assert response.data["geqdsk"]["production_ready"] is True
    assert response.data["geqdsk"]["NW"] == 65
    assert response.data["geqdsk"]["NH"] == 67
    gfile = output / "geqdsk/gfile"
    parsed = read_geqdsk(gfile)
    assert (parsed.nw, parsed.nh) == (65, 67)
    assert parsed.psirz_wb_per_rad.shape == (67, 65)
    assert response.data["geqdsk"]["gfile_sha256"] == next(
        item.sha256 for item in response.artifacts if item.relative_path == "geqdsk/gfile"
    )
    verify_artifact_bundle(
        output,
        expected_request_sha256=response.request_sha256,
        expected_operation="exact_geqdsk",
        expected_manifest_sha256=response.artifact_manifest_sha256,
    )


def test_physical_config_convention_mismatch_fails_without_artifact(
    tmp_path,
    prepared_kernel_facade,
    kernel_request_factory,
    physical_config_mapping,
) -> None:
    config = copy.deepcopy(physical_config_mapping)
    config["two_pi_convention"] = "total_flux_wb"
    request = kernel_request_factory("exact_geqdsk", physical_config=config)
    output = tmp_path / "bad-geqdsk"
    response = prepared_kernel_facade.execute(request, artifact_directory=output)
    assert not response.success
    assert response.status == "invalid_request"
    assert response.data == {}
    assert response.artifacts == ()
    assert not output.exists()
