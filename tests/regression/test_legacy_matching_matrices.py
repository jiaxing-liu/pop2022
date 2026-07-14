from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from solver.reference.coil_response import (
    independent_configuration,
    mirrored_pair_configuration,
    unit_response_matrix,
)
from solver.reference.pf_current_solver import matching_rhs, solve_pf_currents
from tests._legacy_fortran_green import legacy_ring_green_hat


ROOT = Path(__file__).resolve().parents[2]


CASES = [
    ("up-down-symm-Rx0.95-Zx0.06", 0.0001028179315517852, True),
    ("up-down-symm-Rx0.95-Zx0.08", 0.00013260096980750868, True),
    ("up-down-asymm-reply-ZhipengChen", 0.00009154913521292052, False),
    ("6terms-triangularity-not-1", 0.00008772521209721162, True),
]


@pytest.mark.parametrize(("case", "psi_x", "symmetric"), CASES)
def test_python_unit_response_agrees_with_fortran_A_with_documented_bias(
    case: str, psi_x: float, symmetric: bool
) -> None:
    build = ROOT / case / "build"
    coordinates = np.loadtxt(build / "coil.plt")
    match_points = np.loadtxt(build / "matchpoints.txt")
    expected = np.loadtxt(build / "A.dat")
    if symmetric:
        # Some coil files list both halves; Fortran reads only Nh upper rows.
        upper = coordinates[: expected.shape[1]]
        filaments, groups = mirrored_pair_configuration(upper)
    else:
        filaments, groups = independent_configuration(coordinates[: expected.shape[1]])
    actual = unit_response_matrix(
        match_points[: expected.shape[0], 0],
        match_points[: expected.shape[0], 1],
        filaments,
        groups,
    )
    # SciPy's ellipk/ellipe are more accurate than the historical Carlson
    # approximation (ERRTOL=0.08/0.05).  The resulting systematic difference
    # is below 8e-8 relative over all archived matching matrices.
    np.testing.assert_allclose(actual, expected, rtol=8e-8, atol=3e-14)


@pytest.mark.parametrize(("case", "psi_x", "symmetric"), CASES)
def test_literal_fortran_carlson_translation_reproduces_A(
    case: str, psi_x: float, symmetric: bool
) -> None:
    build = ROOT / case / "build"
    coordinates = np.loadtxt(build / "coil.plt")
    match_points = np.loadtxt(build / "matchpoints.txt")
    expected = np.loadtxt(build / "A.dat")
    number_of_unknowns = expected.shape[1]
    if symmetric:
        upper = coordinates[:number_of_unknowns]
        actual = np.column_stack(
            [
                legacy_ring_green_hat(
                    match_points[: expected.shape[0], 0],
                    match_points[: expected.shape[0], 1],
                    coil_r,
                    coil_z,
                )
                + legacy_ring_green_hat(
                    match_points[: expected.shape[0], 0],
                    match_points[: expected.shape[0], 1],
                    coil_r,
                    -coil_z,
                )
                for coil_r, coil_z in upper
            ]
        )
    else:
        actual = np.column_stack(
            [
                legacy_ring_green_hat(
                    match_points[: expected.shape[0], 0],
                    match_points[: expected.shape[0], 1],
                    coil_r,
                    coil_z,
                )
                for coil_r, coil_z in coordinates[:number_of_unknowns]
            ]
        )
    np.testing.assert_allclose(actual, expected, rtol=5e-13, atol=3e-14)


@pytest.mark.parametrize(("case", "psi_x", "symmetric"), CASES)
def test_saved_currents_solve_reconstructed_rhs(case: str, psi_x: float, symmetric: bool) -> None:
    build = ROOT / case / "build"
    matrix = np.loadtxt(build / "A.dat")
    plasma_flux = np.loadtxt(build / "B.dat")[:, -1]
    rhs = matching_rhs((1.0 - 1.0e-6) * psi_x, plasma_flux)
    saved = np.loadtxt(build / "current_coil.txt")[-1]
    residual = matrix @ saved - rhs
    assert np.max(np.abs(residual)) < 5e-14
    solution = solve_pf_currents(
        matrix,
        rhs,
        flux_span_hat=psi_x,
        condition_failure=1e13,
        relative_residual_failure=1e-8,
    )
    assert solution.success
    assert solution.status in {"success", "success_with_warnings"}
    # Ill conditioning makes raw current digits less stable than matched flux.
    tolerance = 3e-4 if len(saved) == 14 else 3e-5
    np.testing.assert_allclose(solution.currents_hat, saved, rtol=0.0, atol=tolerance)
