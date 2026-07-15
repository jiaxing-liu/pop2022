"""Validated immutable anchors for frozen-source response calculations."""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from solver.reference.coil_response import (
    CurrentGroup,
    Filament,
    validate_coil_configuration,
)
from solver.reference.forward_solver import ForwardEquilibrium
from solver.reference.io import MODEL_ID as FORWARD_MODEL_ID, load_case


FloatArray = NDArray[np.float64]


def _readonly(values, *, dtype=np.float64) -> np.ndarray:
    result = np.array(values, dtype=dtype, copy=True)
    result.setflags(write=False)
    return result


def _hash_parts(*parts: bytes) -> str:
    digest = hashlib.sha256()
    for part in parts:
        digest.update(len(part).to_bytes(8, "big"))
        digest.update(part)
    return digest.hexdigest()


@dataclass(frozen=True)
class FrozenSourceAnchor:
    format_version: str
    anchor_kind: str
    anchor_id: str
    case_id: str
    input_sha256: str
    R_hat: FloatArray
    Z_hat: FloatArray
    psi_plasma_hat: FloatArray
    psi_coils_hat: FloatArray
    psi_total_hat: FloatArray
    filaments: tuple[Filament, ...]
    current_groups: tuple[CurrentGroup, ...]
    baseline_currents_hat: FloatArray
    axis_seed_hat: tuple[float, float]
    x_point_seeds_hat: tuple[tuple[float, float], ...]
    limiting_x_point_index: int
    source_lcfs_points_hat: FloatArray
    provenance_paths: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.anchor_kind != "forward_matched_anchor":
            raise ValueError("M4 accepts only a forward_matched_anchor")
        if not self.anchor_id or not self.case_id or not self.input_sha256:
            raise ValueError("anchor identity fields must be nonempty")
        if self.R_hat.ndim != 1 or self.Z_hat.ndim != 1:
            raise ValueError("anchor coordinates must be one-dimensional")
        if len(self.R_hat) < 4 or len(self.Z_hat) < 4:
            raise ValueError("anchor interpolation grid requires at least four nodes per axis")
        if not np.all(np.diff(self.R_hat) > 0.0) or not np.all(np.diff(self.Z_hat) > 0.0):
            raise ValueError("anchor coordinates must be strictly increasing")
        shape = (len(self.Z_hat), len(self.R_hat))
        fields = (self.psi_plasma_hat, self.psi_coils_hat, self.psi_total_hat)
        arrays = (
            self.R_hat,
            self.Z_hat,
            *fields,
            self.baseline_currents_hat,
            self.source_lcfs_points_hat,
        )
        if any(array.flags.writeable for array in arrays):
            raise ValueError("anchor arrays must be immutable/read-only")
        if any(field.shape != shape for field in fields):
            raise ValueError("anchor fields must have shape (NZ,NR)")
        if not all(np.all(np.isfinite(field)) for field in fields):
            raise ValueError("anchor fields must be finite")
        decomposition = float(
            np.max(np.abs(self.psi_total_hat - (self.psi_plasma_hat + self.psi_coils_hat)))
        )
        if decomposition > 5.0e-14:
            raise ValueError("anchor total flux is not plasma plus baseline coil flux")
        if self.baseline_currents_hat.shape != (len(self.current_groups),):
            raise ValueError("anchor current vector does not match current groups")
        if not np.all(np.isfinite(self.baseline_currents_hat)):
            raise ValueError("anchor currents must be finite")
        if not self.x_point_seeds_hat:
            raise ValueError("anchor requires at least one declared X-point seed")
        seeds = np.asarray((self.axis_seed_hat, *self.x_point_seeds_hat), dtype=np.float64)
        if seeds.ndim != 2 or seeds.shape[1] != 2 or not np.all(np.isfinite(seeds)):
            raise ValueError("anchor critical-point seeds must be finite coordinates")
        validate_coil_configuration(self.filaments, self.current_groups)
        if not 0 <= self.limiting_x_point_index < len(self.x_point_seeds_hat):
            raise ValueError("anchor limiting X-point index is invalid")
        if self.source_lcfs_points_hat.ndim != 2 or self.source_lcfs_points_hat.shape[1] != 2:
            raise ValueError("anchor source LCFS must have shape (N,2)")
        if not np.all(np.isfinite(self.source_lcfs_points_hat)):
            raise ValueError("anchor source LCFS must be finite")
        expected_id = _anchor_id(
            self.input_sha256,
            self.R_hat,
            self.Z_hat,
            self.psi_plasma_hat,
            self.psi_coils_hat,
            self.psi_total_hat,
            self.baseline_currents_hat,
            self.filaments,
            self.current_groups,
            self.axis_seed_hat,
            self.x_point_seeds_hat,
            self.limiting_x_point_index,
            self.source_lcfs_points_hat,
        )
        if self.anchor_id != expected_id:
            raise ValueError("anchor content SHA-256 does not match anchor_id")


def _anchor_id(
    input_sha256: str,
    R_hat: FloatArray,
    Z_hat: FloatArray,
    plasma: FloatArray,
    coils: FloatArray,
    total: FloatArray,
    currents: FloatArray,
    filaments: tuple[Filament, ...],
    current_groups: tuple[CurrentGroup, ...],
    axis_seed_hat: tuple[float, float],
    x_point_seeds_hat: tuple[tuple[float, float], ...],
    limiting_x_point_index: int,
    source_lcfs_points_hat: FloatArray,
) -> str:
    metadata = {
        "filaments": [
            {"id": item.id, "R_hat": item.R_hat, "Z_hat": item.Z_hat}
            for item in filaments
        ],
        "current_groups": [
            {
                "id": group.id,
                "members": [
                    {
                        "filament_id": member.filament_id,
                        "multiplier": member.multiplier,
                    }
                    for member in group.members
                ],
            }
            for group in current_groups
        ],
        "axis_seed_hat": list(axis_seed_hat),
        "x_point_seeds_hat": [list(point) for point in x_point_seeds_hat],
        "limiting_x_point_index": limiting_x_point_index,
    }
    return _hash_parts(
        input_sha256.encode("ascii"),
        json.dumps(metadata, sort_keys=True, separators=(",", ":")).encode("utf-8"),
        np.ascontiguousarray(R_hat, dtype="<f8").tobytes(),
        np.ascontiguousarray(Z_hat, dtype="<f8").tobytes(),
        np.ascontiguousarray(plasma, dtype="<f8").tobytes(),
        np.ascontiguousarray(coils, dtype="<f8").tobytes(),
        np.ascontiguousarray(total, dtype="<f8").tobytes(),
        np.ascontiguousarray(currents, dtype="<f8").tobytes(),
        np.ascontiguousarray(source_lcfs_points_hat, dtype="<f8").tobytes(),
    )


def anchor_from_forward(result: ForwardEquilibrium) -> FrozenSourceAnchor:
    if not result.success:
        raise ValueError("cannot create preview anchor from a failed forward result")
    components = result.flux_components
    currents = _readonly(result.pf_solution.currents_hat)
    R_hat = _readonly(components.R_hat)
    Z_hat = _readonly(components.Z_hat)
    plasma = _readonly(components.psi_plasma_hat)
    coils = _readonly(components.psi_coils_hat)
    total = _readonly(components.psi_total_hat)
    return FrozenSourceAnchor(
        format_version="1.0.0",
        anchor_kind="forward_matched_anchor",
        anchor_id=_anchor_id(
            result.case.input_sha256,
            R_hat,
            Z_hat,
            plasma,
            coils,
            total,
            currents,
            result.case.filaments,
            result.case.current_groups,
            tuple(map(float, result.case.problem.magnetic_axis)),
            tuple(tuple(map(float, point)) for point in result.case.problem.x_points),
            result.case.problem.limiting_x_point_index,
            _readonly(result.lcfs.exact_curve.points_hat),
        ),
        case_id=result.case.case_id,
        input_sha256=result.case.input_sha256,
        R_hat=R_hat,
        Z_hat=Z_hat,
        psi_plasma_hat=plasma,
        psi_coils_hat=coils,
        psi_total_hat=total,
        filaments=result.case.filaments,
        current_groups=result.case.current_groups,
        baseline_currents_hat=currents,
        axis_seed_hat=tuple(map(float, result.case.problem.magnetic_axis)),
        x_point_seeds_hat=tuple(
            tuple(map(float, point)) for point in result.case.problem.x_points
        ),
        limiting_x_point_index=result.case.problem.limiting_x_point_index,
        source_lcfs_points_hat=_readonly(result.lcfs.exact_curve.points_hat),
        provenance_paths=("in_memory_forward_equilibrium",),
    )


def _load_lcfs(path: Path) -> FloatArray:
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        points = [(float(row["R_hat"]), float(row["Z_hat"])) for row in reader]
    return _readonly(points)


def load_anchor(directory: str | Path) -> FrozenSourceAnchor:
    root = Path(directory).resolve()
    result_path = root / "result.json"
    input_path = root / "input.json"
    grid_path = root / "flux_grid.npz"
    lcfs_path = root / "lcfs.csv"
    for path in (result_path, input_path, grid_path, lcfs_path):
        if not path.is_file():
            raise ValueError(f"preview anchor artifact is missing: {path.name}")
    try:
        document = json.loads(result_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"invalid forward result.json: {error}") from error
    if not isinstance(document, dict) or not document.get("success"):
        raise ValueError("preview anchor forward result is absent or unsuccessful")
    if document.get("model") != FORWARD_MODEL_ID:
        raise ValueError("preview anchor must use the qualified forward model")
    case = load_case(input_path)
    if case.input_sha256 != document.get("input_sha256"):
        raise ValueError("preview anchor input SHA-256 does not match result.json")
    group_ids = tuple(group.id for group in case.current_groups)
    saved_ids = tuple(document.get("pf_matching", {}).get("group_ids", ()))
    if saved_ids != group_ids:
        raise ValueError("preview anchor current-group order does not match input")
    currents = _readonly(document.get("pf_matching", {}).get("currents_hat", ()))
    with np.load(grid_path, allow_pickle=False) as grid:
        required = {
            "R_hat",
            "Z_hat",
            "psi_plasma_hat",
            "psi_coils_hat",
            "psi_total_hat",
        }
        if not required.issubset(grid.files):
            raise ValueError("preview anchor flux_grid.npz lacks required arrays")
        R_hat = _readonly(grid["R_hat"])
        Z_hat = _readonly(grid["Z_hat"])
        plasma = _readonly(grid["psi_plasma_hat"])
        coils = _readonly(grid["psi_coils_hat"])
        total = _readonly(grid["psi_total_hat"])
    critical = document.get("critical_points", {})
    axis_data = critical.get("magnetic_axis", {})
    x_data = critical.get("x_points", ())
    axis_seed = (float(axis_data["R_hat"]), float(axis_data["Z_hat"]))
    x_seeds = tuple((float(item["R_hat"]), float(item["Z_hat"])) for item in x_data)
    limiting = [index for index, item in enumerate(x_data) if item.get("limiting")]
    if len(limiting) != 1:
        raise ValueError("preview anchor requires exactly one declared limiting X-point index")
    source_lcfs = _load_lcfs(lcfs_path)
    anchor_id = _anchor_id(
        case.input_sha256,
        R_hat,
        Z_hat,
        plasma,
        coils,
        total,
        currents,
        case.filaments,
        case.current_groups,
        axis_seed,
        x_seeds,
        limiting[0],
        source_lcfs,
    )
    return FrozenSourceAnchor(
        format_version="1.0.0",
        anchor_kind="forward_matched_anchor",
        anchor_id=anchor_id,
        case_id=case.case_id,
        input_sha256=case.input_sha256,
        R_hat=R_hat,
        Z_hat=Z_hat,
        psi_plasma_hat=plasma,
        psi_coils_hat=coils,
        psi_total_hat=total,
        filaments=case.filaments,
        current_groups=case.current_groups,
        baseline_currents_hat=currents,
        axis_seed_hat=axis_seed,
        x_point_seeds_hat=x_seeds,
        limiting_x_point_index=limiting[0],
        source_lcfs_points_hat=source_lcfs,
        provenance_paths=tuple(
            str(path.relative_to(root)) for path in (result_path, input_path, grid_path, lcfs_path)
        ),
    )
