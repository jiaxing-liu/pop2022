from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from solver.free_boundary import cli as free_boundary_cli
from solver.free_boundary.output import (
    OUTPUT_MARKER,
    load_free_boundary_bundle,
    write_free_boundary_outputs,
)
from solver.geqdsk.cli import _load_result_document


def test_success_bundle_round_trip_is_atomic_and_truth_labelled(
    tmp_path,
    free_boundary_invariant,
    exact_free_boundary_anchor,
    exact_anchor_bridge,
):
    output = tmp_path / "exact-anchor"
    write_free_boundary_outputs(
        exact_free_boundary_anchor,
        output,
        invariant=free_boundary_invariant,
        bridge=exact_anchor_bridge,
    )
    document, arrays = load_free_boundary_bundle(output)
    assert document["success"] is True
    assert document["is_equilibrium"] is True
    assert document["qualification_status"] == "experimental_unqualified"
    assert document["exact_geqdsk_qualified"] is False
    assert document["geqdsk_export_allowed"] is False
    assert document["solver_version"]
    assert len(document["git_commit"]) == 40
    assert document["state"]["state_id"] == exact_free_boundary_anchor.state_id
    assert document["state"]["exact_anchor_id"] == exact_free_boundary_anchor.state_id
    assert document["provenance"]["exact_anchor_id"] == exact_free_boundary_anchor.state_id
    assert document["conventions"]["cocos"] == 3
    assert document["conventions"]["extra_2pi_factor"] is False
    assert arrays["psi_total_hat"].shape == (
        len(exact_free_boundary_anchor.Z_hat),
        len(exact_free_boundary_anchor.R_hat),
    )
    assert np.array_equal(
        arrays["psi_total_hat"], exact_free_boundary_anchor.psi_total_hat
    )
    assert np.array_equal(
        arrays["psi_plasma_hat"] + arrays["psi_coils_hat"],
        arrays["psi_total_hat"],
    )
    assert (output / "anchor_invariant.json").is_file()
    assert (output / "anchor_bridge.json").is_file()
    assert (output / "equilibrium.png").is_file()
    for csv_path in output.glob("*.csv"):
        assert b"\r\n" not in csv_path.read_bytes()
    with pytest.raises(FileExistsError):
        write_free_boundary_outputs(exact_free_boundary_anchor, output)
    with pytest.raises(ValueError, match="GEQDSK qualification"):
        _load_result_document(output / "result.json")


def test_failure_overwrite_removes_all_success_arrays(
    tmp_path,
    free_boundary_solver,
    free_boundary_invariant,
    exact_free_boundary_anchor,
    exact_anchor_bridge,
):
    output = tmp_path / "replace"
    write_free_boundary_outputs(
        exact_free_boundary_anchor,
        output,
        invariant=free_boundary_invariant,
        bridge=exact_anchor_bridge,
    )
    failure = free_boundary_solver._failure(
        exact_free_boundary_anchor.currents_hat,
        "no_separatrix:adversarial",
        last_state=exact_free_boundary_anchor,
        path_progress=0.5,
        attempted_iterations=3,
    )
    write_free_boundary_outputs(failure, output, overwrite=True)
    document, arrays = load_free_boundary_bundle(output)
    assert document["success"] is False
    assert document["state"] is None
    assert document["artifacts"] == {}
    assert arrays == {}
    assert set(output.iterdir()) == {output / "result.json", output / OUTPUT_MARKER}


def test_output_marker_protects_unowned_directory(
    tmp_path, exact_free_boundary_anchor
):
    output = tmp_path / "unowned"
    output.mkdir()
    (output / "keep.txt").write_text("owned by user", encoding="utf-8")
    with pytest.raises(ValueError, match="refusing"):
        write_free_boundary_outputs(
            exact_free_boundary_anchor, output, overwrite=True
        )
    assert (output / "keep.txt").read_text(encoding="utf-8") == "owned by user"


def test_cli_anchor_request_and_strict_nan_failure_are_machine_readable(
    tmp_path,
    monkeypatch,
    free_boundary_forward,
    free_boundary_invariant,
    free_boundary_solver,
    exact_free_boundary_anchor,
    exact_anchor_bridge,
):
    request = {
        "format_version": "1.0.0",
        "model": "solovev_free_boundary_fixed_ip_paxis",
        "case": "ignored-by-test",
        "profile": {
            "axis_pressure_target_hat": 0.00012338151786210893,
            "boundary_pressure_hat": 0.0,
            "boundary_f_hat": 1.0,
        },
    }
    request_path = tmp_path / "request.json"
    request_path.write_text(json.dumps(request), encoding="utf-8")
    monkeypatch.setattr(free_boundary_cli, "load_case", lambda _: object())
    monkeypatch.setattr(
        free_boundary_cli,
        "solve_forward_equilibrium",
        lambda _: free_boundary_forward,
    )
    monkeypatch.setattr(
        free_boundary_cli,
        "compute_anchor_current",
        lambda _: free_boundary_invariant,
    )
    monkeypatch.setattr(
        free_boundary_cli,
        "FreeBoundarySolver",
        lambda *args, **kwargs: free_boundary_solver,
    )
    monkeypatch.setattr(
        free_boundary_solver,
        "solve_anchor",
        lambda: exact_free_boundary_anchor,
    )
    monkeypatch.setattr(
        free_boundary_cli,
        "compare_anchor_bridge",
        lambda *_: exact_anchor_bridge,
    )
    output = tmp_path / "cli"
    assert free_boundary_cli.main(
        ["--request", str(request_path), "--output", str(output)]
    ) == 0
    document, _ = load_free_boundary_bundle(output)
    assert document["state"]["anchor_kind"] == "free_boundary_anchor"

    nan_request = tmp_path / "nan.json"
    nan_request.write_text('{"model":NaN}', encoding="utf-8")
    nan_output = tmp_path / "nan-output"
    assert free_boundary_cli.main(
        ["--request", str(nan_request), "--output", str(nan_output)]
    ) == 2
    failed, arrays = load_free_boundary_bundle(nan_output)
    assert failed["status"] == "invalid_input"
    assert "nonstandard JSON constant" in failed["errors"][0]
    assert arrays == {}
