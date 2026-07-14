from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from solver.reference.contour_geometry import midplane_intersections, signed_area
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import case_from_mapping


ROOT = Path(__file__).resolve().parents[2]


EXPECTED = {
    "symmetric_baseline": {
        "path": "symmetric_baseline.json",
        "coefficients": [
            0.019709223637670525,
            -0.27100211352876297,
            -0.5368326674931563,
            -0.14870711010890758,
        ],
        "psi_boundary": 0.00010281793155175745,
        "plasma_current": -0.001393060238262845,
        "currents": [
            -10.133096153790298,
            43.30068604711604,
            53.520906488657374,
            -150.24734453660434,
            77.75424996258845,
            -0.9071873127598877,
            -0.2660826551044764,
        ],
        "condition": 1048061072.5473027,
        "lcfs_area": 0.00790329920824508,
        "midplane": [0.9500000000000125, 1.0489817978555014],
    },
    "symmetric_high_elongation": {
        "path": "symmetric_high_elongation.json",
        "coefficients": [
            -0.018131522088763452,
            -0.28016850535069426,
            -0.36713690094355766,
            -0.10169997256054229,
        ],
        "psi_boundary": 0.00013260096980760583,
        "plasma_current": -0.0018212640922595324,
        "currents": [
            -6.239555958846815,
            36.05215625369763,
            0.589644425750631,
            -64.53999948907766,
            41.09186382038405,
            -0.3861635705176596,
            0.03899134858501441,
        ],
        "condition": 408350155.2326014,
        "lcfs_area": 0.010482367179457958,
        "midplane": [0.949999999999998, 1.0444624087271777],
    },
    "asymmetric_baseline": {
        "path": "asymmetric_baseline.json",
        "coefficients": [
            0.0035734684529545313,
            -0.2718549856755807,
            -0.47058390246065696,
            -0.13171848277737389,
            -0.02155879421671883,
            0.02155879421671883,
            0.017987855001825336,
        ],
        "psi_boundary": 0.00009154913521253194,
        "plasma_current": -0.001211321998821464,
        "currents": [
            -4.9931638648751795,
            68.53456257041903,
            -148.820440304306,
            92.96280929434243,
            -11.324233286639672,
            1.38830309144576,
            0.007354080883033021,
            -10.013800039775314,
            15.641204365001153,
            158.44658184817382,
            -254.9640079520427,
            111.67840586960938,
            -2.3402952798238204,
            0.014003848597649693,
        ],
        "condition": 11599937192.687183,
        "lcfs_area": 0.006726530613576507,
        "midplane": [0.9526048716919447, 1.044343260729982],
    },
    "nonunit_triangularity": {
        "path": "nonunit_triangularity.json",
        "coefficients": [
            -6.119524429500281,
            -48.347920090378715,
            67.41154979021074,
            49.38051022750828,
            -20.712085564429753,
            4.686934292370716,
        ],
        "psi_boundary": 0.00008772521209798878,
        "plasma_current": -0.0012025663528527635,
        "currents": [
            59.13341125141654,
            -401.14438629951195,
            271.08526847162517,
            290.3286184316838,
            -267.48456076086006,
            1.0727460923380931,
            -2.14855496653783,
        ],
        "condition": 2157002840.941065,
        "lcfs_area": 0.006421182990066731,
        "midplane": [0.9500000000003057, 1.0500000000023808],
    },
}


@pytest.mark.slow
@pytest.mark.parametrize("case_id", EXPECTED)
def test_paper_case_forward_regression(case_id: str) -> None:
    expected = EXPECTED[case_id]
    path = ROOT / "reference" / "inputs" / expected["path"]
    mapping = json.loads(path.read_text())
    # PF currents and surface validation do not depend on the presentation grid;
    # keep this regression fast while the CLI test covers the canonical grid.
    mapping["output_grid"].update(NR=17, NZ=19)
    result = solve_forward_equilibrium(case_from_mapping(mapping))
    assert result.success, result.errors
    np.testing.assert_allclose(
        result.coefficient_numpy.coefficients_hat,
        expected["coefficients"],
        rtol=0.0,
        atol=2e-8,
    )
    assert result.lcfs.psi_boundary_hat == pytest.approx(
        expected["psi_boundary"], rel=0.0, abs=3e-13
    )
    assert result.plasma_source.plasma_current_hat == pytest.approx(
        expected["plasma_current"], rel=8e-6
    )
    np.testing.assert_allclose(
        result.pf_solution.currents_hat,
        expected["currents"],
        rtol=1e-4,
        atol=5e-3,
    )
    assert result.pf_solution.matrix_rank == len(result.case.current_groups)
    assert result.pf_solution.condition_number == pytest.approx(
        expected["condition"], rel=2e-5
    )
    assert abs(signed_area(result.lcfs.exact_curve.points_hat)) == pytest.approx(
        expected["lcfs_area"], rel=2e-5
    )
    intersections = midplane_intersections(
        result.lcfs.exact_curve.points_hat, result.case.problem.magnetic_axis[1]
    )
    np.testing.assert_allclose(intersections, expected["midplane"], atol=3e-6, rtol=0.0)
    assert result.matching_validation.maximum_relative_to_span < (
        result.case.solver.surface_max_relative_failure
    )
    assert result.lcfs_validation.maximum_relative_to_span < (
        result.case.solver.surface_max_relative_failure
    )
    assert result.flux_components.maximum_decomposition_error_hat == 0.0
    if case_id == "asymmetric_baseline":
        assert result.x_point_diagnostics[1].psi_hat > result.lcfs.psi_boundary_hat
