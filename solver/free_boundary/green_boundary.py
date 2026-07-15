"""Boundary-node-only free-space Green response cache and direct oracle."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.special import elliprd, elliprf

from solver.free_boundary.model import readonly
from solver.reference.green_function import ring_green_hat


FloatArray = NDArray[np.float64]


def independent_ring_green_carlson(
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    source_R_hat: ArrayLike,
    source_Z_hat: ArrayLike,
    *,
    epsilon_hat2: float = 0.0,
    small_m_threshold: float = 1.0e-4,
) -> FloatArray:
    """Independent ring Green kernel using Carlson symmetric integrals.

    This route neither calls the production ``ellipk/ellipe`` combination nor
    its parameter helper. For ordinary ``m`` it uses
    ``K=RF`` and ``E=RF-m*RD/3``; a directly derived small-``m`` series avoids
    cancellation in ``2*RD/3-RF``.
    """

    arrays = tuple(
        np.asarray(value, dtype=np.float64)
        for value in (field_R_hat, field_Z_hat, source_R_hat, source_Z_hat)
    )
    field_R, field_Z, source_R, source_Z = np.broadcast_arrays(*arrays)
    if not all(np.all(np.isfinite(value)) for value in arrays):
        raise ValueError("independent Green coordinates must be finite")
    if np.any(field_R <= 0.0) or np.any(source_R <= 0.0):
        raise ValueError("independent Green radii must be positive")
    if not np.isfinite(epsilon_hat2) or epsilon_hat2 < 0.0:
        raise ValueError("independent Green epsilon must be finite and nonnegative")
    if not 0.0 < small_m_threshold < 0.1:
        raise ValueError("independent Green small-m threshold is invalid")
    separation = (
        (field_R - source_R) ** 2
        + (field_Z - source_Z) ** 2
        + float(epsilon_hat2)
    )
    if np.any(separation == 0.0):
        raise ValueError("independent Green point coincides with source")
    denominator = (
        (field_R + source_R) ** 2
        + (field_Z - source_Z) ** 2
        + float(epsilon_hat2)
    )
    m = 4.0 * field_R * source_R / denominator
    if np.any(m < 0.0) or np.any(m > 1.0 + 64.0 * np.finfo(float).eps):
        raise ValueError("independent Green parameter lies outside [0,1]")
    m = np.minimum(m, np.nextafter(1.0, 0.0))
    sqrt_radius = np.sqrt(field_R * source_R)
    result = np.empty_like(m)
    small = m < small_m_threshold
    if np.any(small):
        selected = m[small]
        result[small] = (
            sqrt_radius[small]
            * selected**1.5
            / 32.0
            * (1.0 + 0.75 * selected + 75.0 * selected**2 / 128.0)
        )
    if np.any(~small):
        selected = m[~small]
        rf = elliprf(0.0, 1.0 - selected, 1.0)
        rd = elliprd(0.0, 1.0 - selected, 1.0)
        result[~small] = (
            sqrt_radius[~small]
            * np.sqrt(selected)
            / (2.0 * np.pi)
            * (2.0 * rd / 3.0 - rf)
        )
    if not np.all(np.isfinite(result)):
        raise FloatingPointError("independent Green evaluation produced NaN or Inf")
    return readonly(result)


def rectangular_boundary_indices(NR: int, NZ: int) -> NDArray[np.int64]:
    if NR < 2 or NZ < 2:
        raise ValueError("boundary index grid is too small")
    values: list[int] = []
    values.extend(range(NR))
    values.extend(iz * NR + (NR - 1) for iz in range(1, NZ - 1))
    values.extend(range((NZ - 1) * NR + (NR - 1), (NZ - 1) * NR - 1, -1))
    values.extend(iz * NR for iz in range(NZ - 2, 0, -1))
    return readonly(values, dtype=np.int64)


class BoundaryGreenCache:
    """Cache only outer-boundary field nodes by all fixed cell centers."""

    def __init__(
        self,
        R_hat: ArrayLike,
        Z_hat: ArrayLike,
        *,
        epsilon_hat2: float,
        chunk_size: int = 32,
    ) -> None:
        self.R_hat = readonly(R_hat)
        self.Z_hat = readonly(Z_hat)
        self.NR = len(self.R_hat)
        self.NZ = len(self.Z_hat)
        if self.R_hat.ndim != 1 or self.Z_hat.ndim != 1:
            raise ValueError("Green cache coordinates must be vectors")
        if epsilon_hat2 < 0.0 or not np.isfinite(epsilon_hat2) or chunk_size < 1:
            raise ValueError("Green cache epsilon/chunk is invalid")
        self.epsilon_hat2 = float(epsilon_hat2)
        self.chunk_size = int(chunk_size)
        RR, ZZ = np.meshgrid(self.R_hat, self.Z_hat, indexing="xy")
        cell_R = 0.5 * (self.R_hat[:-1] + self.R_hat[1:])
        cell_Z = 0.5 * (self.Z_hat[:-1] + self.Z_hat[1:])
        source_R, source_Z = np.meshgrid(cell_R, cell_Z, indexing="xy")
        self.source_R_hat = readonly(source_R.ravel())
        self.source_Z_hat = readonly(source_Z.ravel())
        self.boundary_flat_indices = rectangular_boundary_indices(self.NR, self.NZ)
        self.boundary_R_hat = readonly(RR.ravel()[self.boundary_flat_indices])
        self.boundary_Z_hat = readonly(ZZ.ravel()[self.boundary_flat_indices])
        response = np.empty(
            (len(self.boundary_flat_indices), len(self.source_R_hat)),
            dtype=np.float64,
        )
        for start in range(0, len(self.boundary_flat_indices), self.chunk_size):
            stop = min(len(self.boundary_flat_indices), start + self.chunk_size)
            response[start:stop] = ring_green_hat(
                self.boundary_R_hat[start:stop, None],
                self.boundary_Z_hat[start:stop, None],
                self.source_R_hat[None, :],
                self.source_Z_hat[None, :],
                epsilon_hat2=self.epsilon_hat2,
            )
        if not np.all(np.isfinite(response)):
            raise ValueError("nonfinite_state:boundary_green_cache")
        self.response_hat_per_current = readonly(response)

    @property
    def cache_bytes(self) -> int:
        return int(self.response_hat_per_current.nbytes)

    @property
    def is_boundary_only(self) -> bool:
        return self.response_hat_per_current.shape[0] == 2 * self.NR + 2 * self.NZ - 4

    def evaluate(self, weighted_current_hat: ArrayLike) -> FloatArray:
        weighted = np.asarray(weighted_current_hat, dtype=np.float64)
        if weighted.shape == (self.NZ - 1, self.NR - 1):
            weighted = weighted.ravel()
        if weighted.shape != self.source_R_hat.shape or not np.all(np.isfinite(weighted)):
            raise ValueError("weighted cell current shape/finiteness failure")
        return readonly(self.response_hat_per_current @ weighted)

    def evaluate_direct(
        self,
        weighted_current_hat: ArrayLike,
        *,
        selected_boundary_indices: ArrayLike | None = None,
    ) -> FloatArray:
        weighted = np.asarray(weighted_current_hat, dtype=np.float64).reshape(-1)
        if weighted.shape != self.source_R_hat.shape or not np.all(np.isfinite(weighted)):
            raise ValueError("direct weighted current shape/finiteness failure")
        if selected_boundary_indices is None:
            selected = np.arange(len(self.boundary_R_hat), dtype=np.int64)
        else:
            selected = np.asarray(selected_boundary_indices, dtype=np.int64)
        if selected.ndim != 1 or np.any(selected < 0) or np.any(
            selected >= len(self.boundary_R_hat)
        ):
            raise ValueError("selected boundary indices are invalid")
        values = np.empty(len(selected), dtype=np.float64)
        for start in range(0, len(selected), self.chunk_size):
            stop = min(len(selected), start + self.chunk_size)
            index = selected[start:stop]
            response = ring_green_hat(
                self.boundary_R_hat[index, None],
                self.boundary_Z_hat[index, None],
                self.source_R_hat[None, :],
                self.source_Z_hat[None, :],
                epsilon_hat2=self.epsilon_hat2,
            )
            values[start:stop] = response @ weighted
        if not np.all(np.isfinite(values)):
            raise ValueError("nonfinite_state:direct_boundary_green")
        return readonly(values)

    def evaluate_independent(
        self,
        weighted_current_hat: ArrayLike,
        *,
        selected_boundary_indices: ArrayLike | None = None,
    ) -> FloatArray:
        """Evaluate the physical-boundary oracle with the Carlson kernel."""

        weighted = np.asarray(weighted_current_hat, dtype=np.float64).reshape(-1)
        if weighted.shape != self.source_R_hat.shape or not np.all(np.isfinite(weighted)):
            raise ValueError("independent weighted current shape/finiteness failure")
        if selected_boundary_indices is None:
            selected = np.arange(len(self.boundary_R_hat), dtype=np.int64)
        else:
            selected = np.asarray(selected_boundary_indices, dtype=np.int64)
        if selected.ndim != 1 or np.any(selected < 0) or np.any(
            selected >= len(self.boundary_R_hat)
        ):
            raise ValueError("selected independent boundary indices are invalid")
        values = np.empty(len(selected), dtype=np.float64)
        for start in range(0, len(selected), self.chunk_size):
            stop = min(len(selected), start + self.chunk_size)
            index = selected[start:stop]
            response = independent_ring_green_carlson(
                self.boundary_R_hat[index, None],
                self.boundary_Z_hat[index, None],
                self.source_R_hat[None, :],
                self.source_Z_hat[None, :],
                epsilon_hat2=self.epsilon_hat2,
            )
            values[start:stop] = response @ weighted
        if not np.all(np.isfinite(values)):
            raise ValueError("nonfinite_state:independent_boundary_green")
        return readonly(values)
