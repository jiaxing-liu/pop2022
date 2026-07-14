from __future__ import annotations

import numpy as np

from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import case_from_mapping
from tests.unit.test_reference_io import minimal_case_mapping


def test_small_forward_pipeline_has_independent_surfaces_and_non_square_flux() -> None:
    mapping = minimal_case_mapping()
    # Use the seven archived upper-coil locations, represented explicitly as
    # physical mirrored filament pairs in the test case.
    upper = np.array(
        [
            [0.668729, 0.4780712],
            [0.813997, 0.742514],
            [0.977938, 0.746766],
            [1.03905, 0.685809],
            [1.09054, 0.653204],
            [1.31997, 0.3766535],
            [1.43581, 0.2227845],
        ]
    )
    filaments = []
    groups = []
    for index, (R_hat, Z_hat) in enumerate(upper, start=1):
        filaments.extend(
            [
                {"id": f"PF{index}U", "R_hat": R_hat, "Z_hat": Z_hat},
                {"id": f"PF{index}L", "R_hat": R_hat, "Z_hat": -Z_hat},
            ]
        )
        groups.append(
            {
                "id": f"PF{index}_pair",
                "members": [
                    {"filament_id": f"PF{index}U", "multiplier": 1.0},
                    {"filament_id": f"PF{index}L", "multiplier": 1.0},
                ],
            }
        )
    mapping["coils"] = {"filaments": filaments, "current_groups": groups}
    mapping["geometry"]["matching_point_count"] = 24
    mapping["geometry"]["contour_grid"].update(NR=301, NZ=303)
    mapping["integration"]["grid"].update(
        R_min_hat=0.95,
        R_max_hat=1.05,
        Z_min_hat=-0.065,
        Z_max_hat=0.065,
        NR=30,
        NZ=28,
    )
    mapping["solver"]["surface_max_relative_failure"] = 0.15
    result = solve_forward_equilibrium(case_from_mapping(mapping))
    assert result.success, result.errors
    assert result.coefficient_numpy.success and result.coefficient_sympy.success
    assert result.axis_diagnostics.classification == "minimum"
    assert all(point.classification == "saddle" for point in result.x_point_diagnostics)
    assert result.pf_solution.matrix_rank == len(result.case.current_groups)
    assert result.pf_solution.response_matrix.shape == (24, 7)
    assert len(result.matching_validation.R_hat) > 24
    assert result.lcfs.maximum_exact_flux_error_hat < 2e-10
    assert result.flux_components.psi_total_hat.shape == (13, 17)
    assert result.flux_components.maximum_decomposition_error_hat == 0.0
    assert np.isfinite(result.plasma_source.plasma_current_hat)
