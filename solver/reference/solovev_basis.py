"""Independent hand-coded NumPy implementation of the Solov'ev basis.

This module intentionally does not import SymPy or generated symbolic functions.
The formulae follow the paper numbering frozen in
``docs/MATHEMATICA_ANALYSIS.md``.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np
from numpy.typing import ArrayLike, NDArray


FloatArray = NDArray[np.float64]
SUPPORTED_BASIS_INDICES = tuple(range(1, 10))


def _coordinates(R_hat: ArrayLike, Z_hat: ArrayLike) -> tuple[FloatArray, FloatArray]:
    R = np.asarray(R_hat, dtype=np.float64)
    Z = np.asarray(Z_hat, dtype=np.float64)
    R, Z = np.broadcast_arrays(R, Z)
    if not np.all(np.isfinite(R)) or not np.all(np.isfinite(Z)):
        raise ValueError("R_hat and Z_hat must be finite")
    if np.any(R <= 0.0):
        raise ValueError("Solov'ev cylindrical radius R_hat must be positive")
    return R, Z


def _check_index(index: int) -> None:
    if index not in SUPPORTED_BASIS_INDICES:
        raise ValueError(f"unsupported paper basis index {index!r}; expected 1..9")


def particular_value(
    R_hat: ArrayLike, Z_hat: ArrayLike, a_hat: float, b_hat: float
) -> FloatArray:
    R, _ = _coordinates(R_hat, Z_hat)
    return a_hat * R**4 / 8.0 + 0.5 * b_hat * (R**2 * np.log(R) - 0.5 * R**2)


def particular_dR(
    R_hat: ArrayLike, Z_hat: ArrayLike, a_hat: float, b_hat: float
) -> FloatArray:
    R, _ = _coordinates(R_hat, Z_hat)
    return 0.5 * a_hat * R**3 + b_hat * R * np.log(R)


def particular_dZ(
    R_hat: ArrayLike, Z_hat: ArrayLike, a_hat: float, b_hat: float
) -> FloatArray:
    R, _ = _coordinates(R_hat, Z_hat)
    return np.zeros_like(R)


def particular_dRR(
    R_hat: ArrayLike, Z_hat: ArrayLike, a_hat: float, b_hat: float
) -> FloatArray:
    R, _ = _coordinates(R_hat, Z_hat)
    return 1.5 * a_hat * R**2 + b_hat * (np.log(R) + 1.0)


def particular_dRZ(
    R_hat: ArrayLike, Z_hat: ArrayLike, a_hat: float, b_hat: float
) -> FloatArray:
    return particular_dZ(R_hat, Z_hat, a_hat, b_hat)


def particular_dZZ(
    R_hat: ArrayLike, Z_hat: ArrayLike, a_hat: float, b_hat: float
) -> FloatArray:
    return particular_dZ(R_hat, Z_hat, a_hat, b_hat)


def basis_value(index: int, R_hat: ArrayLike, Z_hat: ArrayLike) -> FloatArray:
    _check_index(index)
    R, Z = _coordinates(R_hat, Z_hat)
    L = np.log(R)
    if index == 1:
        return np.ones_like(R)
    if index == 2:
        return R**2
    if index == 3:
        return Z**2 - R**2 * L
    if index == 4:
        return R**4 - 4.0 * R**2 * Z**2
    if index == 5:
        return Z
    if index == 6:
        return R**2 * Z
    if index == 7:
        return Z**3 - 3.0 * R**2 * Z * L
    if index == 8:
        return (
            2.0 * Z**4
            - 9.0 * R**2 * Z**2
            - 12.0 * R**2 * Z**2 * L
            + 3.0 * R**4 * L
        )
    return R**6 - 12.0 * R**4 * Z**2 + 8.0 * R**2 * Z**4


def basis_dR(index: int, R_hat: ArrayLike, Z_hat: ArrayLike) -> FloatArray:
    _check_index(index)
    R, Z = _coordinates(R_hat, Z_hat)
    L = np.log(R)
    if index in (1, 5):
        return np.zeros_like(R)
    if index == 2:
        return 2.0 * R
    if index == 3:
        return -R * (2.0 * L + 1.0)
    if index == 4:
        return 4.0 * R**3 - 8.0 * R * Z**2
    if index == 6:
        return 2.0 * R * Z
    if index == 7:
        return -3.0 * R * Z * (2.0 * L + 1.0)
    if index == 8:
        return (
            -30.0 * R * Z**2
            - 24.0 * R * Z**2 * L
            + 12.0 * R**3 * L
            + 3.0 * R**3
        )
    return 6.0 * R**5 - 48.0 * R**3 * Z**2 + 16.0 * R * Z**4


def basis_dZ(index: int, R_hat: ArrayLike, Z_hat: ArrayLike) -> FloatArray:
    _check_index(index)
    R, Z = _coordinates(R_hat, Z_hat)
    L = np.log(R)
    if index in (1, 2):
        return np.zeros_like(R)
    if index == 3:
        return 2.0 * Z
    if index == 4:
        return -8.0 * R**2 * Z
    if index == 5:
        return np.ones_like(R)
    if index == 6:
        return R**2
    if index == 7:
        return 3.0 * Z**2 - 3.0 * R**2 * L
    if index == 8:
        return 8.0 * Z**3 - 18.0 * R**2 * Z - 24.0 * R**2 * Z * L
    return -24.0 * R**4 * Z + 32.0 * R**2 * Z**3


def basis_dRR(index: int, R_hat: ArrayLike, Z_hat: ArrayLike) -> FloatArray:
    _check_index(index)
    R, Z = _coordinates(R_hat, Z_hat)
    L = np.log(R)
    if index in (1, 5):
        return np.zeros_like(R)
    if index == 2:
        return np.full_like(R, 2.0)
    if index == 3:
        return -(2.0 * L + 3.0)
    if index == 4:
        return 12.0 * R**2 - 8.0 * Z**2
    if index == 6:
        return 2.0 * Z
    if index == 7:
        return -3.0 * Z * (2.0 * L + 3.0)
    if index == 8:
        return (
            21.0 * R**2
            + 36.0 * R**2 * L
            - 54.0 * Z**2
            - 24.0 * Z**2 * L
        )
    return 30.0 * R**4 - 144.0 * R**2 * Z**2 + 16.0 * Z**4


def basis_dRZ(index: int, R_hat: ArrayLike, Z_hat: ArrayLike) -> FloatArray:
    _check_index(index)
    R, Z = _coordinates(R_hat, Z_hat)
    L = np.log(R)
    if index in (1, 2, 3, 5):
        return np.zeros_like(R)
    if index == 4:
        return -16.0 * R * Z
    if index == 6:
        return 2.0 * R
    if index == 7:
        return -3.0 * R * (2.0 * L + 1.0)
    if index == 8:
        return -60.0 * R * Z - 48.0 * R * Z * L
    return -96.0 * R**3 * Z + 64.0 * R * Z**3


def basis_dZZ(index: int, R_hat: ArrayLike, Z_hat: ArrayLike) -> FloatArray:
    _check_index(index)
    R, Z = _coordinates(R_hat, Z_hat)
    L = np.log(R)
    if index in (1, 2, 5, 6):
        return np.zeros_like(R)
    if index == 3:
        return np.full_like(R, 2.0)
    if index == 4:
        return -8.0 * R**2
    if index == 7:
        return 6.0 * Z
    if index == 8:
        return 24.0 * Z**2 - 18.0 * R**2 - 24.0 * R**2 * L
    return -24.0 * R**4 + 96.0 * R**2 * Z**2


def _linear_combination(
    evaluator,
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    coefficients_hat: Sequence[float],
    basis_indices: Sequence[int],
) -> FloatArray:
    if len(coefficients_hat) != len(basis_indices):
        raise ValueError("coefficient and basis-index lengths differ")
    R, Z = _coordinates(R_hat, Z_hat)
    result = np.zeros_like(R)
    for coefficient, index in zip(coefficients_hat, basis_indices, strict=True):
        if not np.isfinite(coefficient):
            raise ValueError("coefficients must be finite")
        result = result + float(coefficient) * evaluator(index, R, Z)
    return result


def flux(
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    a_hat: float,
    b_hat: float,
    coefficients_hat: Sequence[float],
    basis_indices: Sequence[int],
) -> FloatArray:
    return particular_value(R_hat, Z_hat, a_hat, b_hat) + _linear_combination(
        basis_value, R_hat, Z_hat, coefficients_hat, basis_indices
    )


def derivative(
    operator: str,
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    a_hat: float,
    b_hat: float,
    coefficients_hat: Sequence[float],
    basis_indices: Sequence[int],
) -> FloatArray:
    evaluators = {
        "value": (particular_value, basis_value),
        "dR": (particular_dR, basis_dR),
        "dZ": (particular_dZ, basis_dZ),
        "dRR": (particular_dRR, basis_dRR),
        "dRZ": (particular_dRZ, basis_dRZ),
        "dZZ": (particular_dZZ, basis_dZZ),
    }
    try:
        particular, basis = evaluators[operator]
    except KeyError as exc:
        raise ValueError(f"unsupported derivative operator {operator!r}") from exc
    return particular(R_hat, Z_hat, a_hat, b_hat) + _linear_combination(
        basis, R_hat, Z_hat, coefficients_hat, basis_indices
    )


def grad_shafranov_operator(
    R_hat: ArrayLike,
    Z_hat: ArrayLike,
    a_hat: float,
    b_hat: float,
    coefficients_hat: Sequence[float],
    basis_indices: Sequence[int],
) -> FloatArray:
    R, Z = _coordinates(R_hat, Z_hat)
    return (
        derivative("dRR", R, Z, a_hat, b_hat, coefficients_hat, basis_indices)
        - derivative("dR", R, Z, a_hat, b_hat, coefficients_hat, basis_indices) / R
        + derivative("dZZ", R, Z, a_hat, b_hat, coefficients_hat, basis_indices)
    )


def current_density_hat(
    R_hat: ArrayLike, Z_hat: ArrayLike, a_hat: float, b_hat: float
) -> FloatArray:
    R, _ = _coordinates(R_hat, Z_hat)
    return -a_hat * R - b_hat / R

