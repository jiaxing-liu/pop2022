"""Frozen-plasma PF-field superposition, geometry, and local response."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Sequence

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.interpolate import RectBivariateSpline
from scipy.optimize import root

from solver.reference.coil_response import unit_response_matrix
from solver.reference.contour_geometry import (
    ContourSelectionError,
    midplane_intersections,
    perimeter,
    point_in_polygon,
    signed_area,
    trace_flux_surface_by_rays,
)
from solver.response.anchor import FrozenSourceAnchor
from solver.response.model import (
    FORMAT_VERSION,
    MODEL_ID,
    FrozenSourcePreview,
    PreviewBoundaryGeometry,
    PreviewCriticalPoint,
    PreviewDiagnostics,
    PreviewSettings,
    ResponseJacobian,
)


FloatArray = NDArray[np.float64]


def _readonly(values: ArrayLike) -> FloatArray:
    result = np.array(values, dtype=np.float64, copy=True)
    result.setflags(write=False)
    return result


def _readonly_bool(values: ArrayLike) -> NDArray[np.bool_]:
    result = np.array(values, dtype=bool, copy=True)
    result.setflags(write=False)
    return result


class _SplineField:
    def __init__(self, R_hat: FloatArray, Z_hat: FloatArray, values: FloatArray):
        self.R_hat = R_hat
        self.Z_hat = Z_hat
        self.values = np.asarray(values, dtype=np.float64)
        self.spline = RectBivariateSpline(
            Z_hat,
            R_hat,
            self.values,
            kx=min(3, len(Z_hat) - 1),
            ky=min(3, len(R_hat) - 1),
            s=0.0,
        )

    def _evaluate(self, R_hat: ArrayLike, Z_hat: ArrayLike, *, dx: int, dy: int):
        R, Z = np.broadcast_arrays(
            np.asarray(R_hat, dtype=np.float64), np.asarray(Z_hat, dtype=np.float64)
        )
        values = np.asarray(
            self.spline.ev(Z.ravel(), R.ravel(), dx=dx, dy=dy), dtype=np.float64
        ).reshape(R.shape)
        return values

    def value(self, R_hat: ArrayLike, Z_hat: ArrayLike):
        return self._evaluate(R_hat, Z_hat, dx=0, dy=0)

    def gradient(self, R_hat: float, Z_hat: float) -> FloatArray:
        return np.array(
            [
                self._evaluate(R_hat, Z_hat, dx=0, dy=1).item(),
                self._evaluate(R_hat, Z_hat, dx=1, dy=0).item(),
            ],
            dtype=np.float64,
        )

    def hessian(self, R_hat: float, Z_hat: float) -> FloatArray:
        RR = self._evaluate(R_hat, Z_hat, dx=0, dy=2).item()
        RZ = self._evaluate(R_hat, Z_hat, dx=1, dy=1).item()
        ZZ = self._evaluate(R_hat, Z_hat, dx=2, dy=0).item()
        return np.array([[RR, RZ], [RZ, ZZ]], dtype=np.float64)

    def gradient_grid(self) -> tuple[FloatArray, FloatArray]:
        dR = np.asarray(self.spline(self.Z_hat, self.R_hat, dx=0, dy=1), dtype=np.float64)
        dZ = np.asarray(self.spline(self.Z_hat, self.R_hat, dx=1, dy=0), dtype=np.float64)
        return dR, dZ


@dataclass(frozen=True)
class _GeometryState:
    field: _SplineField
    field_grid_hat: FloatArray
    delta_grid_hat: FloatArray
    axis: PreviewCriticalPoint
    x_points: tuple[PreviewCriticalPoint, ...]
    all_candidates: tuple[PreviewCriticalPoint, ...]
    boundary: PreviewBoundaryGeometry
    observables: Mapping[str, float]
    warnings: tuple[str, ...]


def _classify(hessian: FloatArray, tolerance: float = 1.0e-12) -> str:
    eigenvalues = np.linalg.eigvalsh(hessian)
    determinant = float(np.linalg.det(hessian))
    if determinant < -tolerance:
        return "saddle"
    if determinant > tolerance and np.all(eigenvalues > 0.0):
        return "minimum"
    if determinant > tolerance and np.all(eigenvalues < 0.0):
        return "maximum"
    return "degenerate"


def _critical(
    field: _SplineField,
    coordinate: FloatArray,
    *,
    identifier: str,
    seed: tuple[float, float],
    assignment_margin_ratio: float,
) -> PreviewCriticalPoint:
    R_hat, Z_hat = map(float, coordinate)
    gradient = field.gradient(R_hat, Z_hat)
    hessian = field.hessian(R_hat, Z_hat)
    eigenvalues = np.linalg.eigvalsh(hessian)
    smallest = float(np.min(np.abs(eigenvalues)))
    condition = (
        float(np.max(np.abs(eigenvalues)) / smallest)
        if smallest > np.finfo(float).tiny
        else float("inf")
    )
    return PreviewCriticalPoint(
        id=identifier,
        R_hat=R_hat,
        Z_hat=Z_hat,
        psi_hat=float(field.value(R_hat, Z_hat).item()),
        gradient_hat=_readonly(gradient),
        gradient_norm=float(np.linalg.norm(gradient)),
        hessian_hat=_readonly(hessian),
        hessian_eigenvalues=_readonly(eigenvalues),
        hessian_determinant=float(np.linalg.det(hessian)),
        hessian_condition_number=condition,
        classification=_classify(hessian),
        seed_distance_hat=float(np.linalg.norm(coordinate - np.asarray(seed))),
        assignment_margin_ratio=float(assignment_margin_ratio),
    )


def _root_coordinate(field: _SplineField, seed: tuple[float, float]) -> FloatArray | None:
    solution = root(
        lambda point: field.gradient(float(point[0]), float(point[1])),
        np.asarray(seed, dtype=np.float64),
        jac=lambda point: field.hessian(float(point[0]), float(point[1])),
        method="hybr",
        options={"xtol": 1.0e-11, "maxfev": 100},
    )
    if not solution.success or not np.all(np.isfinite(solution.x)):
        return None
    return np.asarray(solution.x, dtype=np.float64)


def _inside_domain(field: _SplineField, point: FloatArray) -> bool:
    return bool(
        field.R_hat[0] <= point[0] <= field.R_hat[-1]
        and field.Z_hat[0] <= point[1] <= field.Z_hat[-1]
    )


def _candidate_coordinates(
    field: _SplineField, tracked_seeds: Sequence[tuple[float, float]]
) -> tuple[FloatArray, ...]:
    dR, dZ = field.gradient_grid()
    seeds: list[tuple[float, float]] = list(tracked_seeds)
    for iz in range(len(field.Z_hat) - 1):
        for ir in range(len(field.R_hat) - 1):
            block_R = dR[iz : iz + 2, ir : ir + 2]
            block_Z = dZ[iz : iz + 2, ir : ir + 2]
            if (
                float(np.min(block_R)) <= 0.0 <= float(np.max(block_R))
                and float(np.min(block_Z)) <= 0.0 <= float(np.max(block_Z))
            ):
                seeds.append(
                    (
                        0.5 * (field.R_hat[ir] + field.R_hat[ir + 1]),
                        0.5 * (field.Z_hat[iz] + field.Z_hat[iz + 1]),
                    )
                )
    roots: list[FloatArray] = []
    tolerance = 0.2 * min(
        float(np.min(np.diff(field.R_hat))), float(np.min(np.diff(field.Z_hat)))
    )
    for seed in seeds:
        coordinate = _root_coordinate(field, seed)
        if coordinate is None or not _inside_domain(field, coordinate):
            continue
        if not np.all(np.isfinite(field.gradient(*coordinate))):
            continue
        if any(np.linalg.norm(coordinate - existing) <= tolerance for existing in roots):
            continue
        roots.append(coordinate)
    roots.sort(key=lambda point: (float(point[0]), float(point[1])))
    return tuple(roots)


def _associate(
    field: _SplineField,
    coordinates: tuple[FloatArray, ...],
    *,
    seed: tuple[float, float],
    identifier: str,
    expected: str,
    settings: PreviewSettings,
) -> PreviewCriticalPoint:
    eligible: list[tuple[float, FloatArray]] = []
    for coordinate in coordinates:
        classification = _classify(field.hessian(float(coordinate[0]), float(coordinate[1])))
        if expected == "extremum":
            accepted = classification in {"minimum", "maximum"}
        else:
            accepted = classification == expected
        if accepted:
            eligible.append((float(np.linalg.norm(coordinate - np.asarray(seed))), coordinate))
    eligible.sort(key=lambda item: item[0])
    if not eligible:
        raise ValueError(f"critical_root_failed:{identifier}")
    nearest_distance, nearest = eligible[0]
    if nearest_distance > settings.critical_maximum_seed_displacement_hat:
        raise ValueError(f"critical_root_failed:{identifier}:seed_displacement")
    margin = float("inf")
    if len(eligible) > 1:
        margin = eligible[1][0] / max(nearest_distance, np.finfo(float).eps)
        if margin < settings.critical_assignment_ambiguity_ratio:
            raise ValueError(f"ambiguous_critical_assignment:{identifier}")
    critical = _critical(
        field,
        nearest,
        identifier=identifier,
        seed=seed,
        assignment_margin_ratio=margin,
    )
    if critical.gradient_norm > settings.critical_gradient_tolerance_hat:
        raise ValueError(f"critical_root_failed:{identifier}:gradient")
    if critical.hessian_condition_number >= settings.hessian_condition_failure:
        raise ValueError(f"conditioning_failure:{identifier}")
    return critical


def _refine_boundary_extremum(
    field: _SplineField,
    level_hat: float,
    seed: tuple[float, float],
) -> tuple[float, float]:
    def equations(point):
        R_hat, Z_hat = map(float, point)
        gradient = field.gradient(R_hat, Z_hat)
        return np.array(
            [gradient[0], field.value(R_hat, Z_hat).item() - level_hat], dtype=np.float64
        )

    def jacobian(point):
        R_hat, Z_hat = map(float, point)
        hessian = field.hessian(R_hat, Z_hat)
        gradient = field.gradient(R_hat, Z_hat)
        return np.array(
            [[hessian[0, 0], hessian[0, 1]], [gradient[0], gradient[1]]],
            dtype=np.float64,
        )

    solution = root(equations, np.asarray(seed), jac=jacobian, method="hybr")
    if not solution.success or not np.all(np.isfinite(solution.x)):
        raise ValueError("no_separatrix_proxy:boundary_extremum")
    return float(solution.x[0]), float(solution.x[1])


def _boundary_geometry(
    field: _SplineField,
    axis: PreviewCriticalPoint,
    x_points: tuple[PreviewCriticalPoint, ...],
    all_candidates: tuple[PreviewCriticalPoint, ...],
    limiting_index: int,
    settings: PreviewSettings,
) -> PreviewBoundaryGeometry:
    limiting = x_points[limiting_index]
    span = limiting.psi_hat - axis.psi_hat
    if not np.isfinite(span) or span <= 0.0:
        raise ValueError("unsupported_flux_orientation")
    equality_tolerance = max(1.0e-12, 1.0e-7 * abs(span))
    for candidate in all_candidates:
        if candidate.classification != "saddle":
            continue
        candidate_span = candidate.psi_hat - axis.psi_hat
        if equality_tolerance < candidate_span < span - equality_tolerance:
            raise ValueError(
                "limiting_branch_changed:lower_competing_saddle:"
                f"{candidate.id}"
            )
    required = tuple(
        (point.R_hat, point.Z_hat)
        for point in x_points
        if abs(point.psi_hat - limiting.psi_hat) <= equality_tolerance
    )
    root_tolerance = min(
        settings.root_flux_tolerance_hat, max(1.0e-13, 1.0e-7 * abs(span))
    )
    try:
        curve = trace_flux_surface_by_rays(
            field.value,
            axis=(axis.R_hat, axis.Z_hat),
            level_hat=limiting.psi_hat,
            domain=(
                float(field.R_hat[0]),
                float(field.R_hat[-1]),
                float(field.Z_hat[0]),
                float(field.Z_hat[-1]),
            ),
            ray_count=settings.ray_count,
            bracket_samples=settings.ray_bracket_samples,
            root_flux_tolerance_hat=root_tolerance,
            required_points=required,
        )
    except (ContourSelectionError, ValueError) as error:
        raise ValueError(f"no_separatrix_proxy:{error}") from error
    curve = type(curve)(
        _readonly(curve.points_hat),
        curve.level_hat,
        curve.method,
        curve.is_closed,
        curve.orientation,
    )
    points = curve.points_hat
    if not point_in_polygon((axis.R_hat, axis.Z_hat), points):
        raise ValueError("no_closed_core")
    intersections = midplane_intersections(points, axis.Z_hat, tolerance=1.0e-10)
    if len(intersections) < 2:
        raise ValueError("no_separatrix_proxy:midplane")
    inner = float(intersections[0])
    outer = float(intersections[-1])
    top_seed_array = points[int(np.argmax(points[:, 1]))]
    bottom_seed_array = points[int(np.argmin(points[:, 1]))]
    top = _refine_boundary_extremum(field, limiting.psi_hat, tuple(top_seed_array))
    bottom = _refine_boundary_extremum(field, limiting.psi_hat, tuple(bottom_seed_array))
    if not (top[1] > axis.Z_hat > bottom[1]):
        raise ValueError("no_separatrix_proxy:vertical_extrema")
    minor = 0.5 * (outer - inner)
    if minor <= 0.0:
        raise ValueError("no_closed_core")
    major = 0.5 * (outer + inner)
    elongation = (top[1] - bottom[1]) / (2.0 * minor)
    upper_triangularity = (major - top[0]) / minor
    lower_triangularity = (major - bottom[0]) / minor
    values = np.asarray(field.value(points[:, 0], points[:, 1]), dtype=np.float64)
    maximum_flux_error = float(np.max(np.abs(values - limiting.psi_hat)))
    dR = float(np.min(np.diff(field.R_hat)))
    dZ = float(np.min(np.diff(field.Z_hat)))
    margin_hat = min(
        float(np.min(points[:, 0]) - field.R_hat[0]),
        float(field.R_hat[-1] - np.max(points[:, 0])),
        float(np.min(points[:, 1]) - field.Z_hat[0]),
        float(field.Z_hat[-1] - np.max(points[:, 1])),
    )
    margin_cells = margin_hat / min(dR, dZ)
    if margin_cells < settings.minimum_domain_margin_cells:
        raise ValueError("domain_contact")
    return PreviewBoundaryGeometry(
        curve=curve,
        psi_axis_hat=axis.psi_hat,
        psi_boundary_hat=limiting.psi_hat,
        flux_span_hat=span,
        inner_midplane_R_hat=inner,
        outer_midplane_R_hat=outer,
        top_point_hat=top,
        bottom_point_hat=bottom,
        major_radius_hat=major,
        minor_radius_hat=minor,
        elongation=float(elongation),
        upper_triangularity=float(upper_triangularity),
        lower_triangularity=float(lower_triangularity),
        area_hat2=abs(signed_area(points)),
        perimeter_hat=perimeter(points),
        maximum_flux_error_hat=maximum_flux_error,
        domain_margin_cells=float(margin_cells),
    )


def _observable_mapping(
    axis: PreviewCriticalPoint,
    x_points: tuple[PreviewCriticalPoint, ...],
    boundary: PreviewBoundaryGeometry,
) -> dict[str, float]:
    values: dict[str, float] = {
        "axis_R_hat": axis.R_hat,
        "axis_Z_hat": axis.Z_hat,
        "psi_axis_hat": axis.psi_hat,
    }
    for index, point in enumerate(x_points):
        values[f"x{index}_R_hat"] = point.R_hat
        values[f"x{index}_Z_hat"] = point.Z_hat
        values[f"psi_x{index}_hat"] = point.psi_hat
    values.update(
        {
            "inner_midplane_R_hat": boundary.inner_midplane_R_hat,
            "outer_midplane_R_hat": boundary.outer_midplane_R_hat,
            "top_R_hat": boundary.top_point_hat[0],
            "top_Z_hat": boundary.top_point_hat[1],
            "bottom_R_hat": boundary.bottom_point_hat[0],
            "bottom_Z_hat": boundary.bottom_point_hat[1],
            "major_radius_hat": boundary.major_radius_hat,
            "minor_radius_hat": boundary.minor_radius_hat,
            "elongation": boundary.elongation,
            "upper_triangularity": boundary.upper_triangularity,
            "lower_triangularity": boundary.lower_triangularity,
            "area_hat2": boundary.area_hat2,
            "perimeter_hat": boundary.perimeter_hat,
            "flux_span_hat": boundary.flux_span_hat,
        }
    )
    return values


class FrozenSourcePreviewEngine:
    """Prepared non-equilibrium response engine around one immutable anchor."""

    def __init__(
        self, anchor: FrozenSourceAnchor, settings: PreviewSettings | None = None
    ) -> None:
        self.anchor = anchor
        self.settings = settings or PreviewSettings()
        RR, ZZ = np.meshgrid(anchor.R_hat, anchor.Z_hat, indexing="xy")
        response = unit_response_matrix(
            RR, ZZ, anchor.filaments, anchor.current_groups
        ).reshape(len(anchor.Z_hat), len(anchor.R_hat), len(anchor.current_groups))
        if not np.all(np.isfinite(response)):
            raise ValueError("anchor_invalid:nonfinite_group_response")
        self.group_response_grid_hat = _readonly(response)
        self._response_fields = tuple(
            _SplineField(anchor.R_hat, anchor.Z_hat, response[:, :, index])
            for index in range(response.shape[2])
        )
        self.interpolation_heldout_maximum_error_hat = self._validate_heldout_response()
        if (
            self.interpolation_heldout_maximum_error_hat
            > self.settings.heldout_response_absolute_tolerance
        ):
            raise ValueError("anchor_invalid:response_interpolation")
        self._anchor_state = self._solve_geometry(np.zeros(len(anchor.current_groups)))
        (
            self.observable_names,
            self._analytic_mask,
            self._implicit_matrix,
        ) = self._implicit_response(self._anchor_state)
        (
            self.per_group_trust_radii_hat,
            self._minimum_critical_margin_hat,
        ) = self._trust_radii(self._anchor_state, self._implicit_matrix)
        self._jacobian_cache: ResponseJacobian | None = None

    @property
    def group_ids(self) -> tuple[str, ...]:
        return tuple(group.id for group in self.anchor.current_groups)

    @property
    def anchor_preview(self) -> FrozenSourcePreview:
        return self.evaluate(np.zeros(len(self.group_ids)))

    def group_response_at(
        self, R_hat: ArrayLike, Z_hat: ArrayLike
    ) -> FloatArray:
        """Return spline-interpolated unit group responses at broadcast points."""

        R, Z = np.broadcast_arrays(
            np.asarray(R_hat, dtype=np.float64), np.asarray(Z_hat, dtype=np.float64)
        )
        if not np.all(np.isfinite(R)) or not np.all(np.isfinite(Z)):
            raise ValueError("response coordinates must be finite")
        if (
            np.any(R < self.anchor.R_hat[0])
            or np.any(R > self.anchor.R_hat[-1])
            or np.any(Z < self.anchor.Z_hat[0])
            or np.any(Z > self.anchor.Z_hat[-1])
        ):
            raise ValueError("response coordinates lie outside the anchor grid")
        values = np.stack(
            [field.value(R, Z) for field in self._response_fields], axis=-1
        )
        return _readonly(values)

    def _validate_heldout_response(self) -> float:
        fractions = np.array(
            [0.071, 0.139, 0.227, 0.318, 0.409, 0.503, 0.607, 0.698, 0.789, 0.861, 0.923, 0.967]
        )
        R = self.anchor.R_hat[0] + fractions * (
            self.anchor.R_hat[-1] - self.anchor.R_hat[0]
        )
        shifted = np.roll(fractions, 3)
        Z = self.anchor.Z_hat[0] + shifted * (
            self.anchor.Z_hat[-1] - self.anchor.Z_hat[0]
        )
        direct = unit_response_matrix(
            R, Z, self.anchor.filaments, self.anchor.current_groups
        )
        interpolated = np.column_stack(
            [field.value(R, Z).ravel() for field in self._response_fields]
        )
        return float(np.max(np.abs(direct - interpolated)))

    def _solve_geometry(self, delta_currents_hat: FloatArray) -> _GeometryState:
        delta_grid = np.tensordot(
            self.group_response_grid_hat, delta_currents_hat, axes=(2, 0)
        )
        preview_grid = self.anchor.psi_total_hat + delta_grid
        if not np.all(np.isfinite(preview_grid)):
            raise ValueError("nonfinite_response")
        field = _SplineField(self.anchor.R_hat, self.anchor.Z_hat, preview_grid)
        if hasattr(self, "_anchor_state"):
            axis_seed = (self._anchor_state.axis.R_hat, self._anchor_state.axis.Z_hat)
            x_seeds = tuple((point.R_hat, point.Z_hat) for point in self._anchor_state.x_points)
            axis_expected = self._anchor_state.axis.classification
        else:
            axis_seed = self.anchor.axis_seed_hat
            x_seeds = self.anchor.x_point_seeds_hat
            axis_expected = "extremum"
        tracked_seeds = (axis_seed, *x_seeds)
        coordinates = _candidate_coordinates(field, tracked_seeds)
        axis = _associate(
            field,
            coordinates,
            seed=axis_seed,
            identifier="axis",
            expected=axis_expected,
            settings=self.settings,
        )
        x_points = tuple(
            _associate(
                field,
                coordinates,
                seed=seed,
                identifier=f"x{index}",
                expected="saddle",
                settings=self.settings,
            )
            for index, seed in enumerate(x_seeds)
        )
        assigned = [(axis.R_hat, axis.Z_hat), *((point.R_hat, point.Z_hat) for point in x_points)]
        if len({(round(R, 12), round(Z, 12)) for R, Z in assigned}) != len(assigned):
            raise ValueError("ambiguous_critical_assignment:duplicate")
        all_candidates = tuple(
            _critical(
                field,
                coordinate,
                identifier=f"candidate_{index}",
                seed=(float(coordinate[0]), float(coordinate[1])),
                assignment_margin_ratio=float("inf"),
            )
            for index, coordinate in enumerate(coordinates)
        )
        boundary = _boundary_geometry(
            field,
            axis,
            x_points,
            all_candidates,
            self.anchor.limiting_x_point_index,
            self.settings,
        )
        warnings: list[str] = []
        if any(
            point.hessian_condition_number >= self.settings.hessian_condition_warning
            for point in (axis, *x_points)
        ):
            warnings.append("critical Hessian condition exceeds warning threshold")
        return _GeometryState(
            field=field,
            field_grid_hat=_readonly(preview_grid),
            delta_grid_hat=_readonly(delta_grid),
            axis=axis,
            x_points=x_points,
            all_candidates=all_candidates,
            boundary=boundary,
            observables=MappingProxyType(_observable_mapping(axis, x_points, boundary)),
            warnings=tuple(warnings),
        )

    def _coerce_delta(self, value: ArrayLike | Mapping[str, float]) -> FloatArray:
        if isinstance(value, Mapping):
            if set(value) != set(self.group_ids):
                missing = sorted(set(self.group_ids) - set(value))
                extra = sorted(set(value) - set(self.group_ids))
                raise ValueError(f"invalid_input:current_groups:missing={missing},extra={extra}")
            result = np.array([value[group] for group in self.group_ids], dtype=np.float64)
        else:
            result = np.asarray(value, dtype=np.float64)
        if result.shape != (len(self.group_ids),) or not np.all(np.isfinite(result)):
            raise ValueError("invalid_input:current_delta")
        return result

    def _failed(self, delta: FloatArray, status: str, error: str) -> FrozenSourcePreview:
        if delta.shape != (len(self.group_ids),):
            delta = np.full(len(self.group_ids), np.nan)
        return FrozenSourcePreview(
            format_version=FORMAT_VERSION,
            model=MODEL_ID,
            is_equilibrium=False,
            geqdsk_export_allowed=False,
            anchor_id=self.anchor.anchor_id,
            anchor_kind=self.anchor.anchor_kind,
            case_id=self.anchor.case_id,
            group_ids=self.group_ids,
            baseline_currents_hat=_readonly(self.anchor.baseline_currents_hat),
            delta_currents_hat=_readonly(delta),
            currents_hat=_readonly(self.anchor.baseline_currents_hat + delta),
            R_hat=None,
            Z_hat=None,
            psi_anchor_hat=None,
            psi_delta_coils_hat=None,
            psi_preview_hat=None,
            axis=None,
            x_points=(),
            limiting_x_point_index=self.anchor.limiting_x_point_index,
            boundary=None,
            observables={},
            diagnostics=None,
            success=False,
            status=status,
            warnings=(),
            errors=(error,),
        )

    def evaluate(self, delta_currents_hat: ArrayLike | Mapping[str, float]) -> FrozenSourcePreview:
        try:
            delta = self._coerce_delta(delta_currents_hat)
        except (TypeError, ValueError) as error:
            return self._failed(np.full(len(self.group_ids), np.nan), "invalid_input", str(error))
        try:
            state = self._solve_geometry(delta)
        except ValueError as error:
            message = str(error)
            status = message.split(":", 1)[0]
            return self._failed(delta, status, message)
        span = abs(self._anchor_state.boundary.flux_span_hat)
        forcing = float(np.max(np.abs(state.delta_grid_hat)) / span)
        ellipsoidal_norm, forcing_norm, displacement_norm = self._trust_components(
            delta, state.delta_grid_hat
        )
        trust_norm = max(ellipsoidal_norm, forcing_norm, displacement_norm)
        within = trust_norm <= 1.0
        warnings = list(state.warnings)
        if not within:
            warnings.append(
                "outside internal linear preview trust region; nonlinear frozen-source field only"
            )
        criticals = (state.axis, *state.x_points)
        minimum_eigenvalue = min(
            float(np.min(np.abs(point.hessian_eigenvalues))) for point in criticals
        )
        maximum_condition = max(point.hessian_condition_number for point in criticals)
        assignment_margin = min(point.assignment_margin_ratio for point in criticals)
        diagnostics = PreviewDiagnostics(
            field_superposition_maximum_error_hat=float(
                np.max(
                    np.abs(
                        state.field_grid_hat
                        - (self.anchor.psi_total_hat + state.delta_grid_hat)
                    )
                )
            ),
            plasma_unchanged=True,
            candidate_count=len(state.all_candidates),
            extremum_candidate_count=sum(
                point.classification in {"minimum", "maximum"}
                for point in state.all_candidates
            ),
            saddle_candidate_count=sum(
                point.classification == "saddle" for point in state.all_candidates
            ),
            minimum_absolute_hessian_eigenvalue=minimum_eigenvalue,
            maximum_hessian_condition_number=maximum_condition,
            minimum_assignment_margin_ratio=assignment_margin,
            coil_flux_forcing_ratio=forcing,
            per_group_trust_radii_hat=_readonly(self.per_group_trust_radii_hat),
            ellipsoidal_trust_norm=ellipsoidal_norm,
            forcing_trust_norm=forcing_norm,
            displacement_trust_norm=displacement_norm,
            normalized_trust_norm=trust_norm,
            within_linear_trust_region=within,
            interpolation_heldout_maximum_error_hat=(
                self.interpolation_heldout_maximum_error_hat
            ),
        )
        return FrozenSourcePreview(
            format_version=FORMAT_VERSION,
            model=MODEL_ID,
            is_equilibrium=False,
            geqdsk_export_allowed=False,
            anchor_id=self.anchor.anchor_id,
            anchor_kind=self.anchor.anchor_kind,
            case_id=self.anchor.case_id,
            group_ids=self.group_ids,
            baseline_currents_hat=_readonly(self.anchor.baseline_currents_hat),
            delta_currents_hat=_readonly(delta),
            currents_hat=_readonly(self.anchor.baseline_currents_hat + delta),
            R_hat=_readonly(self.anchor.R_hat),
            Z_hat=_readonly(self.anchor.Z_hat),
            psi_anchor_hat=_readonly(self.anchor.psi_total_hat),
            psi_delta_coils_hat=_readonly(state.delta_grid_hat),
            psi_preview_hat=_readonly(state.field_grid_hat),
            axis=state.axis,
            x_points=state.x_points,
            limiting_x_point_index=self.anchor.limiting_x_point_index,
            boundary=state.boundary,
            observables=dict(state.observables),
            diagnostics=diagnostics,
            success=True,
            status="success_with_warnings" if warnings else "success",
            warnings=tuple(warnings),
            errors=(),
        )

    def validation_failure(
        self,
        delta_currents_hat: ArrayLike | Mapping[str, float],
        errors: Sequence[str],
    ) -> FrozenSourcePreview:
        """Create a diagnostics-only result after an independent validation gate fails."""

        delta = self._coerce_delta(delta_currents_hat)
        message = "; ".join(str(error) for error in errors if str(error))
        return self._failed(
            delta,
            "failed_validation",
            message or "independent response validation failed",
        )

    def _implicit_response(
        self, state: _GeometryState
    ) -> tuple[tuple[str, ...], NDArray[np.bool_], FloatArray]:
        names = tuple(state.observables)
        index = {name: row for row, name in enumerate(names)}
        matrix = np.full((len(names), len(self.group_ids)), np.nan, dtype=np.float64)
        analytic = np.ones(len(names), dtype=bool)
        analytic[index["area_hat2"]] = False
        analytic[index["perimeter_hat"]] = False
        criticals = (state.axis, *state.x_points)
        limiting = state.x_points[self.anchor.limiting_x_point_index]
        boundary = state.boundary
        for column, response in enumerate(self._response_fields):
            derivatives: dict[str, FloatArray] = {}
            for point in criticals:
                response_gradient = response.gradient(point.R_hat, point.Z_hat)
                derivatives[point.id] = -np.linalg.solve(
                    point.hessian_hat, response_gradient
                )
                prefix = "axis" if point.id == "axis" else point.id
                matrix[index[f"{prefix}_R_hat"], column] = derivatives[point.id][0]
                matrix[index[f"{prefix}_Z_hat"], column] = derivatives[point.id][1]
                psi_name = "psi_axis_hat" if point.id == "axis" else f"psi_{point.id}_hat"
                matrix[index[psi_name], column] = response.value(
                    point.R_hat, point.Z_hat
                ).item()
            d_axis_Z = derivatives["axis"][1]
            G_x = response.value(limiting.R_hat, limiting.Z_hat).item()
            mid_derivatives: list[float] = []
            for name, R_hat in (
                ("inner_midplane_R_hat", boundary.inner_midplane_R_hat),
                ("outer_midplane_R_hat", boundary.outer_midplane_R_hat),
            ):
                gradient = state.field.gradient(R_hat, state.axis.Z_hat)
                if abs(gradient[0]) <= 1.0e-12:
                    raise ValueError("conditioning_failure:midplane_crossing")
                value = -(
                    response.value(R_hat, state.axis.Z_hat).item()
                    + gradient[1] * d_axis_Z
                    - G_x
                ) / gradient[0]
                matrix[index[name], column] = value
                mid_derivatives.append(float(value))
            extrema_derivatives: list[FloatArray] = []
            for prefix, coordinate in (
                ("top", boundary.top_point_hat),
                ("bottom", boundary.bottom_point_hat),
            ):
                R_hat, Z_hat = coordinate
                coincident_x = next(
                    (
                        point
                        for point in state.x_points
                        if np.hypot(point.R_hat - R_hat, point.Z_hat - Z_hat)
                        <= 5.0e-9
                    ),
                    None,
                )
                if coincident_x is not None:
                    # At an X-point the generic pair (psi_R, psi-psi_X) is
                    # singular because both rows contain the zero flux
                    # gradient.  The extremum follows the already tracked
                    # saddle branch, whose nonsingular Hessian equation gives
                    # the correct implicit derivative.
                    derivative_value = derivatives[coincident_x.id]
                else:
                    hessian = state.field.hessian(R_hat, Z_hat)
                    gradient = state.field.gradient(R_hat, Z_hat)
                    jacobian = np.array(
                        [[hessian[0, 0], hessian[0, 1]], [gradient[0], gradient[1]]]
                    )
                    if np.linalg.cond(jacobian) >= self.settings.hessian_condition_failure:
                        raise ValueError(f"conditioning_failure:{prefix}_extremum")
                    rhs = -np.array(
                        [
                            response.gradient(R_hat, Z_hat)[0],
                            response.value(R_hat, Z_hat).item() - G_x,
                        ]
                    )
                    derivative_value = np.linalg.solve(jacobian, rhs)
                matrix[index[f"{prefix}_R_hat"], column] = derivative_value[0]
                matrix[index[f"{prefix}_Z_hat"], column] = derivative_value[1]
                extrema_derivatives.append(derivative_value)
            d_inner, d_outer = mid_derivatives
            d_top, d_bottom = extrema_derivatives
            d_major = 0.5 * (d_outer + d_inner)
            d_minor = 0.5 * (d_outer - d_inner)
            minor = boundary.minor_radius_hat
            height = boundary.top_point_hat[1] - boundary.bottom_point_hat[1]
            d_height = d_top[1] - d_bottom[1]
            d_elongation = d_height / (2.0 * minor) - height * d_minor / (
                2.0 * minor**2
            )
            d_upper = (d_major - d_top[0]) / minor - (
                boundary.upper_triangularity * d_minor / minor
            )
            d_lower = (d_major - d_bottom[0]) / minor - (
                boundary.lower_triangularity * d_minor / minor
            )
            matrix[index["major_radius_hat"], column] = d_major
            matrix[index["minor_radius_hat"], column] = d_minor
            matrix[index["elongation"], column] = d_elongation
            matrix[index["upper_triangularity"], column] = d_upper
            matrix[index["lower_triangularity"], column] = d_lower
            G_axis = response.value(state.axis.R_hat, state.axis.Z_hat).item()
            matrix[index["flux_span_hat"], column] = G_x - G_axis
        return names, analytic, _readonly(matrix)

    def _critical_position_row_pairs(self) -> tuple[tuple[int, int], ...]:
        index = {name: row for row, name in enumerate(self.observable_names)}
        prefixes = ("axis", *(f"x{value}" for value in range(len(self.anchor.x_point_seeds_hat))))
        return tuple(
            (index[f"{prefix}_R_hat"], index[f"{prefix}_Z_hat"])
            for prefix in prefixes
        )

    def _trust_radii(
        self, state: _GeometryState, implicit: FloatArray
    ) -> tuple[FloatArray, float]:
        span = abs(state.boundary.flux_span_hat)
        points = np.array(
            [
                (state.axis.R_hat, state.axis.Z_hat),
                *((point.R_hat, point.Z_hat) for point in state.x_points),
            ],
            dtype=np.float64,
        )
        distances: list[float] = []
        for index, point in enumerate(points):
            distances.extend(
                float(np.linalg.norm(point - other))
                for other in points[index + 1 :]
            )
            distances.extend(
                [
                    float(point[0] - self.anchor.R_hat[0]),
                    float(self.anchor.R_hat[-1] - point[0]),
                    float(point[1] - self.anchor.Z_hat[0]),
                    float(self.anchor.Z_hat[-1] - point[1]),
                ]
            )
        minimum_distance = min(value for value in distances if value > 0.0)
        position_pairs = self._critical_position_row_pairs()
        radii = np.empty(len(self.group_ids), dtype=np.float64)
        for column in range(len(self.group_ids)):
            maximum_response = float(
                np.max(np.abs(self.group_response_grid_hat[:, :, column]))
            )
            flux_radius = self.settings.trust_flux_fraction * span / maximum_response
            maximum_displacement = max(
                float(np.hypot(implicit[row_R, column], implicit[row_Z, column]))
                for row_R, row_Z in position_pairs
            )
            displacement_radius = (
                self.settings.trust_displacement_fraction
                * minimum_distance
                / maximum_displacement
                if maximum_displacement > np.finfo(float).tiny
                else float("inf")
            )
            radii[column] = min(flux_radius, displacement_radius)
        if not np.all(np.isfinite(radii)) or np.any(radii <= 0.0):
            raise ValueError("conditioning_failure:trust_radius")
        return _readonly(radii), float(minimum_distance)

    def _trust_components(
        self, delta: FloatArray, delta_grid_hat: FloatArray | None = None
    ) -> tuple[float, float, float]:
        ellipsoidal = float(
            np.sqrt(np.sum((delta / self.per_group_trust_radii_hat) ** 2))
        )
        if delta_grid_hat is None:
            delta_grid_hat = np.tensordot(
                self.group_response_grid_hat, delta, axes=(2, 0)
            )
        span = abs(self._anchor_state.boundary.flux_span_hat)
        forcing = float(
            np.max(np.abs(delta_grid_hat))
            / (self.settings.trust_flux_fraction * span)
        )
        displacement = 0.0
        for row_R, row_Z in self._critical_position_row_pairs():
            change_R = float(self._implicit_matrix[row_R] @ delta)
            change_Z = float(self._implicit_matrix[row_Z] @ delta)
            displacement = max(displacement, float(np.hypot(change_R, change_Z)))
        displacement /= (
            self.settings.trust_displacement_fraction
            * self._minimum_critical_margin_hat
        )
        return ellipsoidal, forcing, displacement

    def response_jacobian(self) -> ResponseJacobian:
        if self._jacobian_cache is not None:
            return self._jacobian_cache
        span = abs(self._anchor_state.boundary.flux_span_hat)
        initial_steps = np.array(
            [
                self.settings.finite_difference_flux_fraction
                * span
                / float(np.max(np.abs(self.group_response_grid_hat[:, :, column])))
                for column in range(len(self.group_ids))
            ],
            dtype=np.float64,
        )
        steps = np.array(initial_steps, copy=True)
        finite = np.full_like(self._implicit_matrix, np.nan)
        errors = np.full_like(self._implicit_matrix, np.nan)
        fatal: list[str] = []
        for column, initial_step in enumerate(initial_steps):
            step = float(initial_step)
            accepted = False
            for _ in range(self.settings.finite_difference_max_refinements):
                direction = np.zeros(len(self.group_ids), dtype=np.float64)
                direction[column] = step
                plus = self.evaluate(direction)
                minus = self.evaluate(-direction)
                direction[column] = 0.5 * step
                plus_half = self.evaluate(direction)
                minus_half = self.evaluate(-direction)
                states = (plus, minus, plus_half, minus_half)
                if not all(state.success for state in states):
                    step *= 0.5
                    continue
                full = (
                    np.array(
                        [plus.observables[name] for name in self.observable_names]
                    )
                    - np.array(
                        [minus.observables[name] for name in self.observable_names]
                    )
                ) / (2.0 * step)
                half = (
                    np.array(
                        [plus_half.observables[name] for name in self.observable_names]
                    )
                    - np.array(
                        [minus_half.observables[name] for name in self.observable_names]
                    )
                ) / step
                richardson = np.abs(half - full) / 3.0
                finite_allowed = self.settings.implicit_fd_absolute_tolerance + (
                    self.settings.implicit_fd_relative_tolerance * np.abs(half)
                )
                if np.all(np.isfinite(half)) and float(
                    np.max(richardson / finite_allowed)
                ) <= 1.0:
                    finite[:, column] = half
                    errors[:, column] = richardson
                    steps[column] = step
                    accepted = True
                    break
                step *= 0.5
            if not accepted:
                fatal.append(
                    "finite-difference convergence/topology failed for "
                    f"{self.group_ids[column]}"
                )
        mask = np.broadcast_to(self._analytic_mask[:, None], finite.shape)
        difference = np.abs(self._implicit_matrix - finite)
        allowed = self.settings.implicit_fd_absolute_tolerance + (
            self.settings.implicit_fd_relative_tolerance
            * np.maximum(np.abs(self._implicit_matrix), np.abs(finite))
        )
        analytic_difference = difference[mask]
        analytic_scaled = (difference / allowed)[mask]
        maximum_absolute = (
            float(np.nanmax(analytic_difference))
            if np.any(np.isfinite(analytic_difference))
            else float("inf")
        )
        maximum_scaled = (
            float(np.nanmax(analytic_scaled))
            if np.any(np.isfinite(analytic_scaled))
            else float("inf")
        )
        finite_allowed = self.settings.implicit_fd_absolute_tolerance + (
            self.settings.implicit_fd_relative_tolerance * np.abs(finite)
        )
        finite_scaled = errors / finite_allowed
        maximum_finite_scaled = (
            float(np.nanmax(finite_scaled))
            if np.any(np.isfinite(finite_scaled))
            else float("inf")
        )
        if maximum_scaled > 1.0:
            fatal.append(
                f"implicit/finite-difference response disagreement scaled={maximum_scaled:.6g}"
            )
        success = bool(not fatal and np.all(np.isfinite(finite)))
        jacobian = ResponseJacobian(
            model=MODEL_ID,
            is_equilibrium=False,
            geqdsk_export_allowed=False,
            anchor_id=self.anchor.anchor_id,
            group_ids=self.group_ids,
            observable_names=self.observable_names,
            implicit_hat_per_current=_readonly(self._implicit_matrix),
            finite_difference_hat_per_current=_readonly(finite),
            richardson_error_hat_per_current=_readonly(errors),
            analytic_mask=_readonly_bool(self._analytic_mask),
            finite_difference_steps_hat=_readonly(steps),
            per_group_trust_radii_hat=_readonly(self.per_group_trust_radii_hat),
            maximum_analytic_absolute_difference=maximum_absolute,
            maximum_analytic_scaled_difference=maximum_scaled,
            maximum_finite_difference_scaled_error=maximum_finite_scaled,
            success=success,
            status="success" if success else "failed_validation",
            warnings=(),
            errors=tuple(fatal),
        )
        self._jacobian_cache = jacobian
        return jacobian

    def linear_observable_prediction(
        self, delta_currents_hat: ArrayLike | Mapping[str, float]
    ) -> Mapping[str, float] | None:
        delta = self._coerce_delta(delta_currents_hat)
        trust_norm = max(self._trust_components(delta))
        if trust_norm > 1.0:
            return None
        jacobian = self.response_jacobian()
        if not jacobian.success:
            return None
        hybrid = np.where(
            jacobian.analytic_mask[:, None],
            jacobian.implicit_hat_per_current,
            jacobian.finite_difference_hat_per_current,
        )
        base = np.array(
            [self._anchor_state.observables[name] for name in self.observable_names]
        )
        values = base + hybrid @ delta
        return {name: float(value) for name, value in zip(self.observable_names, values)}
