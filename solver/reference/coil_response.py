"""Explicit physical filaments and current-sharing response groups."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.reference.green_function import ring_green_hat


@dataclass(frozen=True)
class Filament:
    id: str
    R_hat: float
    Z_hat: float

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("filament id must be nonempty")
        if not np.isfinite(self.R_hat) or not np.isfinite(self.Z_hat) or self.R_hat <= 0.0:
            raise ValueError("filament coordinates must be finite with R_hat > 0")


@dataclass(frozen=True)
class GroupMember:
    filament_id: str
    multiplier: float = 1.0

    def __post_init__(self) -> None:
        if not self.filament_id or not np.isfinite(self.multiplier) or self.multiplier == 0.0:
            raise ValueError("group member requires an id and finite nonzero multiplier")


@dataclass(frozen=True)
class CurrentGroup:
    id: str
    members: tuple[GroupMember, ...]

    def __post_init__(self) -> None:
        if not self.id or not self.members:
            raise ValueError("current group requires an id and at least one member")
        if len({member.filament_id for member in self.members}) != len(self.members):
            raise ValueError("a filament may occur only once within a current group")


def validate_coil_configuration(
    filaments: tuple[Filament, ...], groups: tuple[CurrentGroup, ...]
) -> dict[str, Filament]:
    filament_map = {filament.id: filament for filament in filaments}
    if len(filament_map) != len(filaments):
        raise ValueError("filament ids must be unique")
    if len({group.id for group in groups}) != len(groups):
        raise ValueError("current-group ids must be unique")
    missing = {
        member.filament_id
        for group in groups
        for member in group.members
        if member.filament_id not in filament_map
    }
    if missing:
        raise ValueError(f"current groups reference missing filaments: {sorted(missing)}")
    return filament_map


def unit_response_matrix(
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    filaments: tuple[Filament, ...],
    groups: tuple[CurrentGroup, ...],
) -> NDArray[np.float64]:
    field_R, field_Z = np.broadcast_arrays(
        np.asarray(field_R_hat, dtype=np.float64),
        np.asarray(field_Z_hat, dtype=np.float64),
    )
    original_shape = field_R.shape
    flat_R = field_R.ravel()
    flat_Z = field_Z.ravel()
    filament_map = validate_coil_configuration(filaments, groups)
    matrix = np.empty((len(flat_R), len(groups)), dtype=np.float64)
    for column, group in enumerate(groups):
        response = np.zeros(len(flat_R), dtype=np.float64)
        for member in group.members:
            filament = filament_map[member.filament_id]
            response += member.multiplier * ring_green_hat(
                flat_R,
                flat_Z,
                filament.R_hat,
                filament.Z_hat,
                epsilon_hat2=0.0,
            )
        matrix[:, column] = response
    if not np.all(np.isfinite(matrix)):
        raise FloatingPointError("coil response matrix contains NaN or Inf")
    if original_shape == ():
        return matrix.reshape(1, len(groups))
    return matrix


def coil_flux_at_points(
    field_R_hat: ArrayLike,
    field_Z_hat: ArrayLike,
    filaments: tuple[Filament, ...],
    groups: tuple[CurrentGroup, ...],
    currents_hat: ArrayLike,
) -> NDArray[np.float64]:
    currents = np.asarray(currents_hat, dtype=np.float64)
    if currents.shape != (len(groups),) or not np.all(np.isfinite(currents)):
        raise ValueError("current vector must be finite with one value per group")
    field_R, field_Z = np.broadcast_arrays(
        np.asarray(field_R_hat, dtype=np.float64),
        np.asarray(field_Z_hat, dtype=np.float64),
    )
    response = unit_response_matrix(field_R, field_Z, filaments, groups)
    return (response @ currents).reshape(field_R.shape)


def mirrored_pair_configuration(
    upper_coordinates: NDArray[np.float64], *, prefix: str = "PF"
) -> tuple[tuple[Filament, ...], tuple[CurrentGroup, ...]]:
    coordinates = np.asarray(upper_coordinates, dtype=np.float64)
    if coordinates.ndim != 2 or coordinates.shape[1] != 2:
        raise ValueError("upper coil coordinates must have shape (N,2)")
    filaments: list[Filament] = []
    groups: list[CurrentGroup] = []
    for index, (R_hat, Z_hat) in enumerate(coordinates, start=1):
        upper_id = f"{prefix}{index}U"
        lower_id = f"{prefix}{index}L"
        filaments.extend(
            [
                Filament(upper_id, float(R_hat), float(abs(Z_hat))),
                Filament(lower_id, float(R_hat), -float(abs(Z_hat))),
            ]
        )
        groups.append(
            CurrentGroup(
                f"{prefix}{index}_pair",
                (GroupMember(upper_id), GroupMember(lower_id)),
            )
        )
    return tuple(filaments), tuple(groups)


def independent_configuration(
    coordinates: NDArray[np.float64], *, prefix: str = "PF"
) -> tuple[tuple[Filament, ...], tuple[CurrentGroup, ...]]:
    coordinates = np.asarray(coordinates, dtype=np.float64)
    if coordinates.ndim != 2 or coordinates.shape[1] != 2:
        raise ValueError("coil coordinates must have shape (N,2)")
    filaments = tuple(
        Filament(f"{prefix}{index}", float(R_hat), float(Z_hat))
        for index, (R_hat, Z_hat) in enumerate(coordinates, start=1)
    )
    groups = tuple(
        CurrentGroup(f"{prefix}{index}", (GroupMember(filament.id),))
        for index, filament in enumerate(filaments, start=1)
    )
    return filaments, groups
