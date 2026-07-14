"""Versioned normalized-case input model and strict JSON loading."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from solver.reference.coefficient_solver import (
    CoefficientProblem,
    asymmetric_problem,
    symmetric_problem,
    triangularity_problem,
)
from solver.reference.coil_response import CurrentGroup, Filament, GroupMember, validate_coil_configuration
from solver.reference.flux_grid import GridSpec


FORMAT_VERSION = "1.0.0"
MODEL_ID = "solovev_fixed_boundary_green_pf"


@dataclass(frozen=True)
class GeometrySettings:
    contour_grid: GridSpec
    matching_eta: float
    matching_point_count: int
    matching_point_mode: str
    canonical_curve_points: int
    ray_count: int
    lcfs_guide_eta: float

    def __post_init__(self) -> None:
        if not 0.0 < self.matching_eta < 1.0:
            raise ValueError("geometry.matching_eta must satisfy 0 < eta < 1")
        if self.matching_point_count < 3:
            raise ValueError("geometry.matching_point_count must be at least three")
        if self.matching_point_mode != "arclength_full":
            raise ValueError("this reference pipeline currently requires arclength_full matching")
        if self.canonical_curve_points < 16 or self.ray_count < 16:
            raise ValueError("canonical_curve_points and ray_count must be at least 16")
        if not 0.0 < self.lcfs_guide_eta < 1.0:
            raise ValueError("geometry.lcfs_guide_eta must satisfy 0 < eta < 1")


@dataclass(frozen=True)
class IntegrationSettings:
    grid: GridSpec
    quadrature: str
    green_epsilon_hat2: float
    chunk_size: int

    def __post_init__(self) -> None:
        if self.quadrature not in {"nested_midpoint", "tensor_trapezoid"}:
            raise ValueError("unsupported integration.quadrature")
        if not np.isfinite(self.green_epsilon_hat2) or self.green_epsilon_hat2 < 0.0:
            raise ValueError("green_epsilon_hat2 must be finite and nonnegative")
        if self.chunk_size < 1:
            raise ValueError("integration.chunk_size must be positive")


@dataclass(frozen=True)
class SolverSettings:
    sympy_digits: int
    coefficient_condition_warning: float
    coefficient_condition_failure: float
    coefficient_relative_residual_failure: float
    coefficient_agreement_absolute_failure: float
    pf_condition_warning: float
    pf_condition_failure: float
    pf_relative_residual_failure: float
    critical_gradient_failure: float
    surface_max_relative_failure: float

    def __post_init__(self) -> None:
        if self.sympy_digits < 30:
            raise ValueError("solver.sympy_digits must be at least 30")
        positive = (
            self.coefficient_condition_warning,
            self.coefficient_condition_failure,
            self.coefficient_relative_residual_failure,
            self.coefficient_agreement_absolute_failure,
            self.pf_condition_warning,
            self.pf_condition_failure,
            self.pf_relative_residual_failure,
            self.critical_gradient_failure,
            self.surface_max_relative_failure,
        )
        if not all(np.isfinite(value) and value > 0.0 for value in positive):
            raise ValueError("all solver thresholds must be finite and positive")
        if self.coefficient_condition_warning >= self.coefficient_condition_failure:
            raise ValueError("coefficient warning threshold must be below failure threshold")
        if self.pf_condition_warning >= self.pf_condition_failure:
            raise ValueError("PF warning threshold must be below failure threshold")


@dataclass(frozen=True)
class ReferenceCase:
    format_version: str
    model: str
    case_id: str
    problem: CoefficientProblem
    filaments: tuple[Filament, ...]
    current_groups: tuple[CurrentGroup, ...]
    geometry: GeometrySettings
    integration: IntegrationSettings
    output_grid: GridSpec
    solver: SolverSettings
    raw_input: Mapping[str, Any]
    input_sha256: str
    source_path: Path | None = None

    def __post_init__(self) -> None:
        if self.format_version.split(".", 1)[0] != FORMAT_VERSION.split(".", 1)[0]:
            raise ValueError(f"unsupported input major version {self.format_version!r}")
        if self.model != MODEL_ID:
            raise ValueError(f"unsupported model {self.model!r}")
        if not self.case_id:
            raise ValueError("case_id must be nonempty")
        validate_coil_configuration(self.filaments, self.current_groups)
        if self.geometry.matching_point_count < len(self.current_groups):
            raise ValueError("matching point count cannot be below coil unknown count")


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{label} must be a JSON object")
    return value


def _coordinate(value: Any, label: str) -> tuple[float, float]:
    mapping = _mapping(value, label)
    try:
        coordinate = (float(mapping["R_hat"]), float(mapping["Z_hat"]))
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"{label} requires finite R_hat and Z_hat") from error
    if not np.all(np.isfinite(coordinate)) or coordinate[0] <= 0.0:
        raise ValueError(f"{label} requires finite coordinates and R_hat > 0")
    return coordinate


def _grid(value: Any, label: str) -> GridSpec:
    mapping = _mapping(value, label)
    try:
        return GridSpec(
            R_min_hat=float(mapping["R_min_hat"]),
            R_max_hat=float(mapping["R_max_hat"]),
            Z_min_hat=float(mapping["Z_min_hat"]),
            Z_max_hat=float(mapping["Z_max_hat"]),
            NR=int(mapping["NR"]),
            NZ=int(mapping["NZ"]),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"invalid {label}") from error


def _problem(source_value: Any, shape_value: Any) -> CoefficientProblem:
    source = _mapping(source_value, "source")
    shape = _mapping(shape_value, "shape")
    try:
        a_hat = float(source["a_hat"])
        b_hat = float(source["b_hat"])
        family = str(shape["family"])
        magnetic_axis = _coordinate(shape["magnetic_axis"], "shape.magnetic_axis")
        x_points = tuple(
            _coordinate(point, f"shape.x_points[{index}]")
            for index, point in enumerate(shape["x_points"])
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("invalid source/shape definition") from error
    if not np.isfinite(a_hat) or not np.isfinite(b_hat) or not x_points:
        raise ValueError("source coefficients must be finite and x_points nonempty")
    if family == "up_down_symmetric_4term":
        upper = max(x_points, key=lambda point: point[1])
        problem = symmetric_problem(
            a_hat=a_hat,
            b_hat=b_hat,
            magnetic_axis=magnetic_axis,
            x_point=upper,
        )
    elif family == "up_down_asymmetric_7term":
        if len(x_points) != 2:
            raise ValueError("asymmetric family requires exactly two X points")
        lower = min(x_points, key=lambda point: point[1])
        upper = max(x_points, key=lambda point: point[1])
        problem = asymmetric_problem(
            a_hat=a_hat,
            b_hat=b_hat,
            magnetic_axis=magnetic_axis,
            lower_x_point=lower,
            upper_x_point=upper,
        )
    elif family == "nonunit_triangularity_6term":
        try:
            inner = float(shape["inner_midplane_R_hat"])
            outer = float(shape["outer_midplane_R_hat"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("triangularity family requires inner/outer midplane radii") from error
        upper = max(x_points, key=lambda point: point[1])
        problem = triangularity_problem(
            a_hat=a_hat,
            b_hat=b_hat,
            magnetic_axis=magnetic_axis,
            x_point=upper,
            inner_midplane_R_hat=inner,
            outer_midplane_R_hat=outer,
        )
    else:
        raise ValueError(f"unsupported shape.family {family!r}")
    declared_basis = tuple(int(value) for value in shape.get("basis_indices", problem.basis_indices))
    if declared_basis != problem.basis_indices:
        raise ValueError(
            f"declared basis ordering {declared_basis} does not match frozen family {problem.basis_indices}"
        )
    declared_limiting = int(shape.get("limiting_x_point_index", problem.limiting_x_point_index))
    if declared_limiting != problem.limiting_x_point_index:
        raise ValueError("limiting X-point ordering conflicts with the frozen family convention")
    if str(shape.get("flux_gauge", "axis_zero")) != "axis_zero":
        raise ValueError("the Stage 2 pipeline requires the explicit axis_zero gauge")
    return problem


def _coils(value: Any) -> tuple[tuple[Filament, ...], tuple[CurrentGroup, ...]]:
    mapping = _mapping(value, "coils")
    try:
        filaments = tuple(
            Filament(str(item["id"]), float(item["R_hat"]), float(item["Z_hat"]))
            for item in mapping["filaments"]
        )
        groups = tuple(
            CurrentGroup(
                str(item["id"]),
                tuple(
                    GroupMember(
                        str(member["filament_id"]), float(member.get("multiplier", 1.0))
                    )
                    for member in item["members"]
                ),
            )
            for item in mapping["current_groups"]
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("invalid explicit coil filament/current-group definition") from error
    validate_coil_configuration(filaments, groups)
    return filaments, groups


def case_from_mapping(
    value: Mapping[str, Any], *, source_path: Path | None = None, raw_bytes: bytes | None = None
) -> ReferenceCase:
    mapping = _mapping(value, "case")
    geometry_value = _mapping(mapping.get("geometry"), "geometry")
    integration_value = _mapping(mapping.get("integration"), "integration")
    solver_value = _mapping(mapping.get("solver"), "solver")
    problem = _problem(mapping.get("source"), mapping.get("shape"))
    filaments, groups = _coils(mapping.get("coils"))
    geometry = GeometrySettings(
        contour_grid=_grid(geometry_value.get("contour_grid"), "geometry.contour_grid"),
        matching_eta=float(geometry_value["matching_eta"]),
        matching_point_count=int(geometry_value["matching_point_count"]),
        matching_point_mode=str(geometry_value["matching_point_mode"]),
        canonical_curve_points=int(geometry_value["canonical_curve_points"]),
        ray_count=int(geometry_value["ray_count"]),
        lcfs_guide_eta=float(geometry_value["lcfs_guide_eta"]),
    )
    integration = IntegrationSettings(
        grid=_grid(integration_value.get("grid"), "integration.grid"),
        quadrature=str(integration_value["quadrature"]),
        green_epsilon_hat2=float(integration_value["green_epsilon_hat2"]),
        chunk_size=int(integration_value["chunk_size"]),
    )
    solver = SolverSettings(
        sympy_digits=int(solver_value["sympy_digits"]),
        coefficient_condition_warning=float(solver_value["coefficient_condition_warning"]),
        coefficient_condition_failure=float(solver_value["coefficient_condition_failure"]),
        coefficient_relative_residual_failure=float(
            solver_value["coefficient_relative_residual_failure"]
        ),
        coefficient_agreement_absolute_failure=float(
            solver_value["coefficient_agreement_absolute_failure"]
        ),
        pf_condition_warning=float(solver_value["pf_condition_warning"]),
        pf_condition_failure=float(solver_value["pf_condition_failure"]),
        pf_relative_residual_failure=float(solver_value["pf_relative_residual_failure"]),
        critical_gradient_failure=float(solver_value["critical_gradient_failure"]),
        surface_max_relative_failure=float(solver_value["surface_max_relative_failure"]),
    )
    if raw_bytes is None:
        raw_bytes = json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return ReferenceCase(
        format_version=str(mapping["format_version"]),
        model=str(mapping["model"]),
        case_id=str(mapping["case_id"]),
        problem=problem,
        filaments=filaments,
        current_groups=groups,
        geometry=geometry,
        integration=integration,
        output_grid=_grid(mapping.get("output_grid"), "output_grid"),
        solver=solver,
        raw_input=dict(mapping),
        input_sha256=hashlib.sha256(raw_bytes).hexdigest(),
        source_path=source_path,
    )


def load_case(path: str | Path) -> ReferenceCase:
    source_path = Path(path).resolve()
    raw = source_path.read_bytes()
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"invalid case JSON {source_path}") from error
    return case_from_mapping(value, source_path=source_path, raw_bytes=raw)
