"""Boundary-node-only free-space Green response cache and direct oracle."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.free_boundary.model import readonly
from solver.reference.green_function import ring_green_hat


FloatArray = NDArray[np.float64]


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
