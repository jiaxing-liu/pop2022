from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import case_from_mapping
from solver.reference.output import _git_commit, write_forward_outputs
from solver.reference.units import PhysicalScale
from tests.regression.test_forward_pipeline import minimal_case_mapping


def _small_successful_result():
    mapping = minimal_case_mapping()
    mapping["geometry"]["contour_grid"].update(NR=301, NZ=303)
    mapping["geometry"]["matching_point_count"] = 12
    mapping["integration"]["grid"].update(
        R_min_hat=0.95,
        R_max_hat=1.05,
        Z_min_hat=-0.065,
        Z_max_hat=0.065,
        NR=20,
        NZ=18,
    )
    mapping["solver"]["pf_relative_residual_failure"] = 0.1
    mapping["solver"]["surface_max_relative_failure"] = 1.0
    return solve_forward_equilibrium(case_from_mapping(mapping))


def test_packaged_forward_output_provenance_does_not_require_git(
    monkeypatch, tmp_path: Path
) -> None:
    expected = "b" * 40
    monkeypatch.setenv("OFL_BUILD_GIT_COMMIT", expected)
    monkeypatch.setattr(
        "solver.reference.output.subprocess.run",
        lambda *_args, **_kwargs: pytest.fail("packaged output must not invoke git"),
    )
    assert _git_commit(tmp_path) == expected


def test_source_forward_output_survives_a_minimal_image_without_git(
    monkeypatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("OFL_BUILD_GIT_COMMIT", raising=False)

    def missing(*_args, **_kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr("solver.reference.output.subprocess.run", missing)
    assert _git_commit(tmp_path) == "unknown"


def test_output_bundle_contains_consistent_non_square_machine_data(tmp_path: Path) -> None:
    result = _small_successful_result()
    assert result.success, result.errors
    output = write_forward_outputs(result, tmp_path / "case-output")
    required = {
        "result.json",
        "input.json",
        "diagnostics.json",
        "coefficients.csv",
        "coil_currents.csv",
        "magnetic_axis.csv",
        "x_points.csv",
        "lcfs_raw.csv",
        "lcfs.csv",
        "matching_surface_raw.csv",
        "matching_surface.csv",
        "matching_points.csv",
        "flux_grid.npz",
        "flux_grid.csv",
        "equilibrium.png",
        "convergence_summary.json",
    }
    assert required <= {path.name for path in output.iterdir()}
    metadata = json.loads((output / "result.json").read_text())
    diagnostics = json.loads((output / "diagnostics.json").read_text())
    assert metadata["success"] is True
    assert metadata["flux_grid"]["axis_order"] == ["Z", "R"]
    assert diagnostics["number_of_matching_points"] == 12
    with np.load(output / "flux_grid.npz") as fields:
        assert fields["psi_total_hat"].shape == (13, 17)
        np.testing.assert_array_equal(
            fields["psi_total_hat"],
            fields["psi_plasma_hat"] + fields["psi_coils_hat"],
        )
    with (output / "flux_grid.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 13 * 17
    assert rows[0]["z_index"] == "0" and rows[0]["r_index"] == "0"
    assert rows[1]["z_index"] == "0" and rows[1]["r_index"] == "1"
    with (output / "coil_currents.csv").open(newline="") as stream:
        coil_rows = list(csv.DictReader(stream))
    assert coil_rows and all(row["current_a_if_scaled"] == "" for row in coil_rows)
    assert (output / "equilibrium.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    rewritten = write_forward_outputs(result, output, overwrite=True)
    assert rewritten == output
    assert json.loads((output / "result.json").read_text())["success"] is True


def test_forward_output_populates_si_coil_currents_only_with_explicit_scale(
    tmp_path: Path,
) -> None:
    result = _small_successful_result()
    scale = PhysicalScale(1.7, 3.2)
    output = write_forward_outputs(
        result,
        tmp_path / "scaled-output",
        physical_scale=scale,
    )
    expected = {
        group.id: float(scale.current_to_si(current))
        for group, current in zip(
            result.case.current_groups,
            result.pf_solution.currents_hat,
            strict=True,
        )
    }
    with (output / "coil_currents.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows
    for row in rows:
        assert float(row["current_a_if_scaled"]) == pytest.approx(
            expected[row["group_id"]]
        )


def test_output_overwrite_requires_generated_marker(tmp_path: Path) -> None:
    result = _small_successful_result()
    destination = tmp_path / "not-ours"
    destination.mkdir()
    (destination / "important.txt").write_text("preserve me")
    with pytest.raises(FileExistsError):
        write_forward_outputs(result, destination)
    with pytest.raises(ValueError, match="marker"):
        write_forward_outputs(result, destination, overwrite=True)
    assert (destination / "important.txt").read_text() == "preserve me"
