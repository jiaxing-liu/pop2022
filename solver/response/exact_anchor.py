"""Content-bound frozen-source preview anchor from an accepted exact M6 state."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np

from solver.free_boundary.domain import load_supported_domain
from solver.free_boundary.model import FreeBoundaryState, readonly
from solver.free_boundary.nonlinear import FreeBoundarySolver
from solver.reference.coil_response import CurrentGroup, Filament, validate_coil_configuration


def _array_identity(value: np.ndarray) -> dict[str, object]:
    """Return a deterministic, architecture-independent array identity."""

    array = np.ascontiguousarray(value, dtype="<f8")
    return {
        "dtype": "<f8",
        "shape": list(array.shape),
        "sha256": hashlib.sha256(array.tobytes(order="C")).hexdigest(),
    }


def _identity(
    *,
    state_id: str,
    domain_certificate_id: str,
    case_id: str,
    input_sha256: str,
    R_hat: np.ndarray,
    Z_hat: np.ndarray,
    psi_plasma_hat: np.ndarray,
    psi_coils_hat: np.ndarray,
    psi_total_hat: np.ndarray,
    filaments: tuple[Filament, ...],
    groups: tuple[CurrentGroup, ...],
    baseline_currents_hat: np.ndarray,
    axis_seed_hat: tuple[float, float],
    x_point_seeds_hat: tuple[tuple[float, float], ...],
    limiting_x_point_index: int,
    source_lcfs_points_hat: np.ndarray,
) -> str:
    metadata = {
        "kind": "free_boundary_exact_anchor",
        "state_id": state_id,
        "domain_certificate_id": domain_certificate_id,
        "case_id": case_id,
        "input_sha256": input_sha256,
        "arrays": {
            "R_hat": _array_identity(R_hat),
            "Z_hat": _array_identity(Z_hat),
            "psi_plasma_hat": _array_identity(psi_plasma_hat),
            "psi_coils_hat": _array_identity(psi_coils_hat),
            "psi_total_hat": _array_identity(psi_total_hat),
            "baseline_currents_hat": _array_identity(baseline_currents_hat),
            "source_lcfs_points_hat": _array_identity(source_lcfs_points_hat),
        },
        "topology": {
            "axis_seed_hat": list(axis_seed_hat),
            "x_point_seeds_hat": [list(item) for item in x_point_seeds_hat],
            "limiting_x_point_index": limiting_x_point_index,
        },
        "filaments": [
            {"id": item.id, "R_hat": item.R_hat, "Z_hat": item.Z_hat}
            for item in filaments
        ],
        "groups": [
            {
                "id": group.id,
                "members": [
                    {"filament_id": member.filament_id, "multiplier": member.multiplier}
                    for member in group.members
                ],
            }
            for group in groups
        ],
    }
    return hashlib.sha256(
        json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


@dataclass(frozen=True)
class ExactFrozenSourceAnchor:
    """Structural preview anchor whose plasma source is the exact state, frozen."""

    format_version: str
    anchor_kind: str
    anchor_id: str
    exact_state_id: str
    domain_certificate_id: str
    case_id: str
    input_sha256: str
    R_hat: np.ndarray
    Z_hat: np.ndarray
    psi_plasma_hat: np.ndarray
    psi_coils_hat: np.ndarray
    psi_total_hat: np.ndarray
    filaments: tuple[Filament, ...]
    current_groups: tuple[CurrentGroup, ...]
    baseline_currents_hat: np.ndarray
    axis_seed_hat: tuple[float, float]
    x_point_seeds_hat: tuple[tuple[float, float], ...]
    limiting_x_point_index: int
    source_lcfs_points_hat: np.ndarray
    provenance_paths: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.format_version != "1.0.0" or self.anchor_kind != "free_boundary_exact_anchor":
            raise ValueError("exact preview anchor model/version mismatch")
        valid_sha = lambda value: len(value) == 64 and all(
            character in "0123456789abcdef" for character in value
        )
        if (
            not valid_sha(self.anchor_id)
            or not valid_sha(self.exact_state_id)
            or not valid_sha(self.domain_certificate_id)
            or not valid_sha(self.input_sha256)
            or not self.case_id
        ):
            raise ValueError("exact preview identity metadata is invalid")
        if self.exact_state_id == self.anchor_id:
            raise ValueError("preview-anchor ID must separately bind state and coil configuration")
        if (
            self.R_hat.ndim != 1
            or self.Z_hat.ndim != 1
            or len(self.R_hat) < 4
            or len(self.Z_hat) < 4
            or np.any(np.diff(self.R_hat) <= 0.0)
            or np.any(np.diff(self.Z_hat) <= 0.0)
        ):
            raise ValueError("exact preview coordinates must be vectors")
        shape = (len(self.Z_hat), len(self.R_hat))
        if any(field.shape != shape for field in (self.psi_plasma_hat, self.psi_coils_hat, self.psi_total_hat)):
            raise ValueError("exact preview field shape mismatch")
        if not np.array_equal(self.psi_plasma_hat + self.psi_coils_hat, self.psi_total_hat):
            raise ValueError("exact preview field decomposition mismatch")
        if self.baseline_currents_hat.shape != (len(self.current_groups),):
            raise ValueError("exact preview current/group mismatch")
        if (
            self.source_lcfs_points_hat.ndim != 2
            or self.source_lcfs_points_hat.shape[1:] != (2,)
            or len(self.source_lcfs_points_hat) < 4
        ):
            raise ValueError("exact preview LCFS shape mismatch")
        if (
            len(self.axis_seed_hat) != 2
            or not np.all(np.isfinite(self.axis_seed_hat))
            or not self.x_point_seeds_hat
            or any(len(item) != 2 or not np.all(np.isfinite(item)) for item in self.x_point_seeds_hat)
            or not 0 <= self.limiting_x_point_index < len(self.x_point_seeds_hat)
        ):
            raise ValueError("exact preview topology seeds are invalid")
        arrays = (
            self.R_hat,
            self.Z_hat,
            self.psi_plasma_hat,
            self.psi_coils_hat,
            self.psi_total_hat,
            self.baseline_currents_hat,
            self.source_lcfs_points_hat,
        )
        if any(value.flags.writeable for value in arrays) or not all(
            np.all(np.isfinite(value)) for value in arrays
        ):
            raise ValueError("exact preview arrays must be immutable and finite")
        validate_coil_configuration(self.filaments, self.current_groups)
        expected = _identity(
            state_id=self.exact_state_id,
            domain_certificate_id=self.domain_certificate_id,
            case_id=self.case_id,
            input_sha256=self.input_sha256,
            R_hat=self.R_hat,
            Z_hat=self.Z_hat,
            psi_plasma_hat=self.psi_plasma_hat,
            psi_coils_hat=self.psi_coils_hat,
            psi_total_hat=self.psi_total_hat,
            filaments=self.filaments,
            groups=self.current_groups,
            baseline_currents_hat=self.baseline_currents_hat,
            axis_seed_hat=self.axis_seed_hat,
            x_point_seeds_hat=self.x_point_seeds_hat,
            limiting_x_point_index=self.limiting_x_point_index,
            source_lcfs_points_hat=self.source_lcfs_points_hat,
        )
        if self.anchor_id != expected:
            raise ValueError("exact preview anchor content identifier mismatch")


def exact_preview_anchor(
    solver: FreeBoundarySolver,
    state: FreeBoundaryState,
    domain_certificate_path: str | Path,
) -> ExactFrozenSourceAnchor:
    domain = load_supported_domain(domain_certificate_path)
    if not domain.production_ready or not domain.exact_geqdsk_qualified:
        raise ValueError("anchor_invalid:domain_not_M6_export_qualified")
    solver._validate_compatible_state(state, require_anchor=True)
    domain.require_state(state)
    case = solver.forward.case
    filaments = case.filaments
    groups = case.current_groups
    if tuple(group.id for group in groups) != state.group_ids:
        raise ValueError("anchor_invalid:exact_preview_group_order")
    axis_seed = (state.topology.axis.R_hat, state.topology.axis.Z_hat)
    x_seeds = tuple((item.R_hat, item.Z_hat) for item in state.topology.x_points)
    lcfs = readonly(state.topology.boundary.curve.points_hat)
    identity = _identity(
        state_id=state.state_id,
        domain_certificate_id=domain.certificate_id,
        case_id=state.case_id,
        input_sha256=case.input_sha256,
        R_hat=state.R_hat,
        Z_hat=state.Z_hat,
        psi_plasma_hat=state.psi_plasma_hat,
        psi_coils_hat=state.psi_coils_hat,
        psi_total_hat=state.psi_total_hat,
        filaments=filaments,
        groups=groups,
        baseline_currents_hat=state.currents_hat,
        axis_seed_hat=axis_seed,
        x_point_seeds_hat=x_seeds,
        limiting_x_point_index=state.topology.limiting_x_point_index,
        source_lcfs_points_hat=lcfs,
    )
    return ExactFrozenSourceAnchor(
        format_version="1.0.0",
        anchor_kind="free_boundary_exact_anchor",
        anchor_id=identity,
        exact_state_id=state.state_id,
        domain_certificate_id=domain.certificate_id,
        case_id=state.case_id,
        input_sha256=case.input_sha256,
        R_hat=readonly(state.R_hat),
        Z_hat=readonly(state.Z_hat),
        psi_plasma_hat=readonly(state.psi_plasma_hat),
        psi_coils_hat=readonly(state.psi_coils_hat),
        psi_total_hat=readonly(state.psi_total_hat),
        filaments=filaments,
        current_groups=groups,
        baseline_currents_hat=readonly(state.currents_hat),
        axis_seed_hat=axis_seed,
        x_point_seeds_hat=x_seeds,
        limiting_x_point_index=state.topology.limiting_x_point_index,
        source_lcfs_points_hat=lcfs,
        provenance_paths=(str(Path(domain_certificate_path)), state.state_id),
    )
