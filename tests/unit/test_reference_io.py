from __future__ import annotations

from copy import deepcopy

import pytest

from solver.reference.io import case_from_mapping


def minimal_case_mapping() -> dict:
    coordinates = [(0.68, 0.45), (0.74, 0.35), (0.81, 0.26), (1.18, 0.25)]
    filaments = []
    groups = []
    for index, (R_hat, Z_hat) in enumerate(coordinates, start=1):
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
    return {
        "format_version": "1.0.0",
        "model": "solovev_fixed_boundary_green_pf",
        "case_id": "unit_case",
        "source": {"a_hat": 1.2, "b_hat": -1.0},
        "shape": {
            "family": "up_down_symmetric_4term",
            "basis_indices": [1, 2, 3, 4],
            "magnetic_axis": {"R_hat": 1.0, "Z_hat": 0.0},
            "x_points": [{"R_hat": 0.95, "Z_hat": 0.06}],
            "limiting_x_point_index": 0,
            "flux_gauge": "axis_zero",
        },
        "coils": {"filaments": filaments, "current_groups": groups},
        "geometry": {
            "contour_grid": {
                "R_min_hat": 0.9,
                "R_max_hat": 1.1,
                "Z_min_hat": -0.1,
                "Z_max_hat": 0.1,
                "NR": 101,
                "NZ": 103,
            },
            "matching_eta": 1e-5,
            "matching_point_count": 20,
            "matching_point_mode": "arclength_full",
            "canonical_curve_points": 128,
            "ray_count": 90,
            "lcfs_guide_eta": 1e-6,
        },
        "integration": {
            "grid": {
                "R_min_hat": 0.94,
                "R_max_hat": 1.06,
                "Z_min_hat": -0.07,
                "Z_max_hat": 0.07,
                "NR": 24,
                "NZ": 22,
            },
            "quadrature": "nested_midpoint",
            "green_epsilon_hat2": 1e-12,
            "chunk_size": 16,
        },
        "output_grid": {
            "R_min_hat": 0.9,
            "R_max_hat": 1.1,
            "Z_min_hat": -0.1,
            "Z_max_hat": 0.1,
            "NR": 17,
            "NZ": 13,
        },
        "solver": {
            "sympy_digits": 50,
            "coefficient_condition_warning": 1e9,
            "coefficient_condition_failure": 1e13,
            "coefficient_relative_residual_failure": 1e-8,
            "coefficient_agreement_absolute_failure": 1e-9,
            "pf_condition_warning": 1e9,
            "pf_condition_failure": 1e13,
            "pf_relative_residual_failure": 1e-2,
            "critical_gradient_failure": 1e-9,
            "surface_max_relative_failure": 5e-2,
        },
    }


def test_case_mapping_builds_explicit_problem_and_coil_groups() -> None:
    case = case_from_mapping(minimal_case_mapping())
    assert case.case_id == "unit_case"
    assert case.problem.basis_indices == (1, 2, 3, 4)
    assert len(case.filaments) == 8
    assert len(case.current_groups) == 4
    assert case.output_grid.NR != case.output_grid.NZ
    assert len(case.input_sha256) == 64


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda value: value.update(format_version="2.0.0"), "major version"),
        (
            lambda value: value["shape"].update(basis_indices=[1, 2, 4, 3]),
            "basis ordering",
        ),
        (
            lambda value: value["geometry"].update(matching_point_count=3),
            "below coil unknown",
        ),
    ],
)
def test_case_mapping_rejects_unsafe_schema_changes(mutation, message: str) -> None:
    value = deepcopy(minimal_case_mapping())
    mutation(value)
    with pytest.raises(ValueError, match=message):
        case_from_mapping(value)
