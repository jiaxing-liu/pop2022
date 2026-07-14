from __future__ import annotations

from copy import deepcopy
import json

import numpy as np
import pytest

from solver.geqdsk.config import config_from_mapping
from solver.geqdsk.cli import main as geqdsk_cli_main
from solver.geqdsk.validation import (
    build_geqdsk,
    independent_fixed_width_check,
    validate_geqdsk_data,
)
from solver.geqdsk.output import write_geqdsk_outputs
from solver.geqdsk.reader import read_geqdsk
from solver.geqdsk.writer import serialize_geqdsk
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case


@pytest.fixture(scope="module")
def built_reference_geqdsk():
    case = load_case("reference/inputs/symmetric_baseline.json")
    equilibrium = solve_forward_equilibrium(case)
    with open("reference/inputs/geqdsk_physical_scale.json", encoding="utf-8") as source:
        mapping = json.load(source)
    mapping = deepcopy(mapping)
    mapping["case_label"] = "OFL GEQDSK INTEGRATION TEST"
    mapping["grid"].update(NW=17, NH=19)
    mapping["q_profile"].update(
        ray_count=128,
        ray_bracket_samples=128,
        contour_point_count=256,
        validation_fractions=[0.25, 0.5, 0.75, 0.875],
        axis_first_relative_tolerance=0.15,
    )
    config = config_from_mapping(mapping)
    return equilibrium, config, build_geqdsk(equilibrium, config)


def test_forward_equilibrium_builds_complete_physical_payload(
    built_reference_geqdsk,
) -> None:
    equilibrium, config, result = built_reference_geqdsk
    assert result.success, result.errors
    assert result.status == "experimental_unvalidated"
    assert not result.production_ready
    data = result.data
    assert data.psirz_wb_per_rad.shape == (19, 17)
    assert data.nw != data.nh
    assert data.current_a < 0.0
    assert result.current.computed_plasma_current_sign == config.plasma_current_sign
    assert result.current.ampere_relative_error < 5e-3
    assert np.all(data.qpsi > 0.0) and not np.all(data.qpsi == 0.0)
    assert data.qpsi[-1] == data.qpsi[-2]
    assert data.limitr == 0
    assert data.nbbbs == len(equilibrium.lcfs.exact_curve.points_hat)
    assert result.diagnostics.boundary_maximum_relative_flux_error < 0.01
    assert result.diagnostics.axis_total_relative_flux_error < 0.01
    assert result.diagnostics.maximum_interior_relative_flux_error < 0.01
    assert result.diagnostics.f_boundary_relative_error < 1e-12


def test_constructed_payload_passes_data_and_independent_text_validation(
    built_reference_geqdsk,
) -> None:
    _, _, result = built_reference_geqdsk
    validation = validate_geqdsk_data(result.data)
    assert validation.success, validation.errors
    text = serialize_geqdsk(result.data)
    independent = independent_fixed_width_check(text, result.data)
    assert independent.success, independent.message
    assert independent.nw != independent.nh


def test_atomic_export_writes_gfile_metadata_and_physical_components(
    built_reference_geqdsk, tmp_path, capsys
) -> None:
    _, config, result = built_reference_geqdsk
    destination = tmp_path / "g000001.00001"
    written = write_geqdsk_outputs(result, config, destination)
    assert written.success and written.status == "experimental_unvalidated"
    assert written.gfile_path.is_file()
    assert written.metadata_path.is_file()
    assert written.components_path.is_file()
    assert written.independent_format_success
    assert written.post_read_validation_success
    parsed = read_geqdsk(destination)
    assert parsed.psirz_wb_per_rad.shape == (19, 17)
    with np.load(written.components_path) as components:
        assert components["psi_total_wb_per_rad"].shape == (19, 17)
        np.testing.assert_allclose(
            components["psi_total_wb_per_rad"], result.data.psirz_wb_per_rad
        )
    with pytest.raises(FileExistsError):
        write_geqdsk_outputs(result, config, destination)
    replaced = write_geqdsk_outputs(result, config, destination, overwrite=True)
    assert replaced.gfile_sha256 == written.gfile_sha256
    assert geqdsk_cli_main(["validate", str(destination)]) == 0
    validate_output = json.loads(capsys.readouterr().out)
    assert validate_output["success"]
    assert validate_output["independent_fixed_width"]["success"]
    assert geqdsk_cli_main(["inspect", str(destination)]) == 0
    inspect_output = json.loads(capsys.readouterr().out)
    assert inspect_output["grid"]["NW"] == 17
    assert inspect_output["grid"]["NH"] == 19
    assert inspect_output["validation_success"]
