from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from solver.geqdsk.cli import _load_result_document
from solver.response import cli as preview_cli
from solver.response.output import OUTPUT_MARKER, write_preview_outputs


def test_output_bundle_is_reloadable_atomic_and_removes_old_success_payload(
    tmp_path, symmetric_engine
):
    output = tmp_path / "preview"
    success = symmetric_engine.anchor_preview
    jacobian = symmetric_engine.response_jacobian()
    write_preview_outputs(success, jacobian, output)
    document = json.loads((output / "result.json").read_text())
    assert document["model"] == "frozen_source_preview"
    assert document["is_equilibrium"] is False
    assert document["geqdsk_export_allowed"] is False
    assert document["axis_order"] == ["Z", "R"]
    assert document["conventions"] == {
        "B_R_relation": "B_R=-(1/R)*dpsi/dZ",
        "B_Z_relation": "B_Z=+(1/R)*dpsi/dR",
        "cocos": 3,
        "coordinate_system": "right-handed cylindrical (R,phi,Z)",
        "current_normalization": "I_hat=mu0*I/(B_ref*R_ref)",
        "extra_2pi_factor": False,
        "flux_normalization": "psi_hat=psi/(R_ref^2*B_ref)",
        "length_normalization": "R_hat=R/R_ref; Z_hat=Z/R_ref",
        "psi_definition": "psi=R*A_phi=Phi_p/(2*pi)",
        "psi_units": "dimensionless poloidal flux per radian",
        "si_scale_present": False,
    }
    assert (output / "preview_grid.npz").is_file()
    with np.load(output / "preview_grid.npz", allow_pickle=False) as grid:
        assert grid["psi_preview_hat"].shape == (
            len(success.Z_hat),
            len(success.R_hat),
        )
    with pytest.raises(FileExistsError):
        write_preview_outputs(success, jacobian, output)
    failed = symmetric_engine.evaluate([np.nan] * len(symmetric_engine.group_ids))
    write_preview_outputs(failed, None, output, overwrite=True)
    failed_document = json.loads((output / "result.json").read_text())
    assert failed_document["success"] is False
    assert failed_document["artifacts"] == {}
    assert (output / OUTPUT_MARKER).is_file()
    assert not (output / "preview_grid.npz").exists()
    assert not (output / "boundary.csv").exists()
    assert not (output / "preview.png").exists()


def test_marker_protects_unrelated_directory(tmp_path, symmetric_engine):
    output = tmp_path / "unrelated"
    output.mkdir()
    (output / "keep.txt").write_text("user data")
    with pytest.raises(ValueError, match="refusing"):
        write_preview_outputs(
            symmetric_engine.anchor_preview, None, output, overwrite=True
        )
    assert (output / "keep.txt").read_text() == "user data"


def test_writer_rejects_failed_or_mismatched_jacobian(tmp_path, symmetric_engine):
    result = symmetric_engine.anchor_preview
    jacobian = symmetric_engine.response_jacobian()
    failed = replace(
        jacobian,
        success=False,
        status="failed_validation",
        errors=("adversarial derivative failure",),
    )
    with pytest.raises(ValueError, match="failed Jacobian"):
        write_preview_outputs(result, failed, tmp_path / "failed-jacobian")
    mismatched = replace(jacobian, anchor_id="different-anchor")
    with pytest.raises(ValueError, match="identity"):
        write_preview_outputs(result, mismatched, tmp_path / "mismatched-jacobian")


def test_cli_and_explicit_geqdsk_rejection(tmp_path, symmetric_anchor, monkeypatch):
    request = {
        "format_version": "1.0.0",
        "model": "frozen_source_preview",
        "anchor_directory": "ignored-by-test-fixture",
        "delta_currents_hat": {
            group.id: 0.0 for group in symmetric_anchor.current_groups
        },
        "settings": {"ray_count": 64, "ray_bracket_samples": 128},
    }
    request_path = tmp_path / "request.json"
    request_path.write_text(json.dumps(request))
    monkeypatch.setattr(preview_cli, "load_anchor", lambda _: symmetric_anchor)
    output = tmp_path / "cli-output"
    return_code = preview_cli.main(
        [
            "--request",
            str(request_path),
            "--output",
            str(output),
            "--skip-jacobian",
        ]
    )
    assert return_code == 0
    with pytest.raises(ValueError, match="GEQDSK export forbidden"):
        _load_result_document(output / "result.json")


def test_cli_rejects_incomplete_group_vector(tmp_path, symmetric_anchor, monkeypatch):
    groups = [group.id for group in symmetric_anchor.current_groups]
    request = {
        "format_version": "1.0.0",
        "model": "frozen_source_preview",
        "anchor_directory": "ignored",
        "delta_currents_hat": {group: 0.0 for group in groups[:-1]},
    }
    request_path = tmp_path / "bad-request.json"
    request_path.write_text(json.dumps(request))
    monkeypatch.setattr(preview_cli, "load_anchor", lambda _: symmetric_anchor)
    output = tmp_path / "bad-output"
    assert preview_cli.main(
        ["--request", str(request_path), "--output", str(output), "--skip-jacobian"]
    ) == 2
    document = json.loads((output / "result.json").read_text())
    assert document["success"] is False
    assert document["artifacts"] == {}
    assert not (output / "preview_grid.npz").exists()


def test_cli_publishes_machine_readable_anchor_failure(
    tmp_path, symmetric_anchor, monkeypatch
):
    request = {
        "format_version": "1.0.0",
        "model": "frozen_source_preview",
        "anchor_directory": "missing",
        "delta_currents_hat": {
            group.id: 0.0 for group in symmetric_anchor.current_groups
        },
    }
    request_path = tmp_path / "request.json"
    request_path.write_text(json.dumps(request))
    monkeypatch.setattr(
        preview_cli,
        "load_anchor",
        lambda _: (_ for _ in ()).throw(ValueError("anchor checksum mismatch")),
    )
    output = tmp_path / "failed-anchor"
    assert preview_cli.main(
        ["--request", str(request_path), "--output", str(output)]
    ) == 2
    document = json.loads((output / "result.json").read_text())
    assert document["status"] == "anchor_invalid"
    assert document["anchor"] is None
    assert document["artifacts"] == {}
    assert set(output.iterdir()) == {
        output / "result.json",
        output / "request.json",
        output / OUTPUT_MARKER,
    }


def test_cli_strictly_rejects_nan_json_and_preserves_named_domain_failure(
    tmp_path, symmetric_anchor, monkeypatch
):
    nan_request = tmp_path / "nan.json"
    nan_request.write_text(
        '{"format_version":"1.0.0","model":"frozen_source_preview",'
        '"anchor_directory":"ignored","delta_currents_hat":{"PF1_pair":NaN}}'
    )
    nan_output = tmp_path / "nan-output"
    assert preview_cli.main(
        ["--request", str(nan_request), "--output", str(nan_output)]
    ) == 2
    nan_document = json.loads((nan_output / "result.json").read_text())
    assert nan_document["status"] == "invalid_input"
    assert "nonstandard JSON constant" in nan_document["errors"][0]
    assert not (nan_output / "request.json").exists()

    request = {
        "format_version": "1.0.0",
        "model": "frozen_source_preview",
        "anchor_directory": "ignored",
        "delta_currents_hat": {
            group.id: 0.0 for group in symmetric_anchor.current_groups
        },
        "settings": {"minimum_domain_margin_cells": 100.0},
    }
    request_path = tmp_path / "domain.json"
    request_path.write_text(json.dumps(request))
    monkeypatch.setattr(preview_cli, "load_anchor", lambda _: symmetric_anchor)
    domain_output = tmp_path / "domain-output"
    assert preview_cli.main(
        ["--request", str(request_path), "--output", str(domain_output)]
    ) == 2
    domain_document = json.loads((domain_output / "result.json").read_text())
    assert domain_document["status"] == "domain_contact"
