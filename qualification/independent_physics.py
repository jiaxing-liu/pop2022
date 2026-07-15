"""Standalone M2 physics reconstruction with no production-solver imports.

The formulas in this module are intentionally reconstructed from the rendered
paper and raw input files.  Tests may compare these functions with production
results, but this module must remain independent of ``solver.*``.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any, Callable, Mapping

import numpy as np
from numpy.typing import NDArray
from scipy.constants import mu_0
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import ellipe, ellipk
import sympy as sp


FloatArray = NDArray[np.float64]
ROOT = Path(__file__).resolve().parents[1]
TWO_PI = 2.0 * np.pi


R_SYMBOL = sp.symbols("R", positive=True, real=True)
Z_SYMBOL, A_SYMBOL, B_SYMBOL = sp.symbols("Z a b", real=True)
PARTICULAR = (
    A_SYMBOL * R_SYMBOL**4 / 8
    + B_SYMBOL
    * (R_SYMBOL**2 * sp.log(R_SYMBOL) - R_SYMBOL**2 / 2)
    / 2
)
BASIS = {
    1: sp.Integer(1),
    2: R_SYMBOL**2,
    3: Z_SYMBOL**2 - R_SYMBOL**2 * sp.log(R_SYMBOL),
    4: R_SYMBOL**4 - 4 * R_SYMBOL**2 * Z_SYMBOL**2,
    5: Z_SYMBOL,
    6: R_SYMBOL**2 * Z_SYMBOL,
    7: Z_SYMBOL**3 - 3 * R_SYMBOL**2 * Z_SYMBOL * sp.log(R_SYMBOL),
    8: (
        2 * Z_SYMBOL**4
        - 9 * Z_SYMBOL**2 * R_SYMBOL**2
        - 12 * Z_SYMBOL**2 * R_SYMBOL**2 * sp.log(R_SYMBOL)
        + 3 * R_SYMBOL**4 * sp.log(R_SYMBOL)
    ),
    9: R_SYMBOL**6 - 12 * R_SYMBOL**4 * Z_SYMBOL**2 + 8 * R_SYMBOL**2 * Z_SYMBOL**4,
}


def gs_operator(expression: sp.Expr) -> sp.Expr:
    """Paper Eq. (1) left-hand operator in normalized coordinates."""

    return sp.simplify(
        sp.diff(expression, R_SYMBOL, 2)
        - sp.diff(expression, R_SYMBOL) / R_SYMBOL
        + sp.diff(expression, Z_SYMBOL, 2)
    )


def load_json(path: str | Path) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("expected a JSON object")
    return value


@dataclass(frozen=True)
class IndependentCase:
    case_id: str
    family: str
    a_hat: float
    b_hat: float
    basis_indices: tuple[int, ...]
    magnetic_axis: tuple[float, float]
    x_points: tuple[tuple[float, float], ...]
    limiting_x_point_index: int
    inner_midplane_R_hat: float | None
    outer_midplane_R_hat: float | None
    coefficients_hat: FloatArray
    matrix: FloatArray
    rhs: FloatArray
    condition_number: float
    rank: int
    max_residual: float

    @property
    def expression(self) -> sp.Expr:
        return sp.expand(
            PARTICULAR.subs({A_SYMBOL: self.a_hat, B_SYMBOL: self.b_hat})
            + sum(
                sp.Float(str(value), 80) * BASIS[index]
                for value, index in zip(
                    self.coefficients_hat, self.basis_indices, strict=True
                )
            )
        )


def _float(value: Any) -> float:
    result = float(value)
    if not np.isfinite(result):
        raise ValueError("case values must be finite")
    return result


def _point(value: Mapping[str, Any]) -> tuple[float, float]:
    return (_float(value["R_hat"]), _float(value["Z_hat"]))


def _operator_expression(expression: sp.Expr, operator: str) -> sp.Expr:
    operations = {
        "value": expression,
        "dR": sp.diff(expression, R_SYMBOL),
        "dZ": sp.diff(expression, Z_SYMBOL),
    }
    return operations[operator]


def _constraint_terms(
    family: str,
    axis: tuple[float, float],
    x_points: tuple[tuple[float, float], ...],
    inner: float | None,
    outer: float | None,
) -> tuple[tuple[tuple[str, float, float, float], ...], ...]:
    ra, za = axis
    if family == "up_down_symmetric_4term":
        rx, zx = max(x_points, key=lambda point: point[1])
        return (
            (("dR", rx, zx, 1.0),),
            (("dZ", rx, zx, 1.0),),
            (("value", ra, za, 1.0),),
            (("dR", ra, za, 1.0),),
        )
    if family == "up_down_asymmetric_7term":
        lower = min(x_points, key=lambda point: point[1])
        upper = max(x_points, key=lambda point: point[1])
        return (
            (("dR", *lower, 1.0),),
            (("dZ", *lower, 1.0),),
            (("value", ra, za, 1.0),),
            (("dR", ra, za, 1.0),),
            (("dZ", ra, za, 1.0),),
            (("dR", *upper, 1.0),),
            (("dZ", *upper, 1.0),),
        )
    if family == "nonunit_triangularity_6term":
        if inner is None or outer is None:
            raise ValueError("triangularity case lacks midplane constraints")
        rx, zx = max(x_points, key=lambda point: point[1])
        return (
            (("dR", rx, zx, 1.0),),
            (("dZ", rx, zx, 1.0),),
            (("dR", ra, za, 1.0),),
            (("value", outer, 0.0, 1.0), ("value", rx, zx, -1.0)),
            (("value", inner, 0.0, 1.0), ("value", rx, zx, -1.0)),
            (("value", ra, za, 1.0),),
        )
    raise ValueError(f"unsupported family {family!r}")


def solve_case_from_mapping(mapping: Mapping[str, Any]) -> IndependentCase:
    """Build and solve the paper constraint matrix at 80 decimal digits."""

    source = mapping["source"]
    shape = mapping["shape"]
    family = str(shape["family"])
    a_hat = _float(source["a_hat"])
    b_hat = _float(source["b_hat"])
    indices = tuple(int(index) for index in shape["basis_indices"])
    axis = _point(shape["magnetic_axis"])
    x_points = tuple(_point(point) for point in shape["x_points"])
    limiting = int(shape.get("limiting_x_point_index", 0))
    inner = (
        None
        if "inner_midplane_R_hat" not in shape
        else _float(shape["inner_midplane_R_hat"])
    )
    outer = (
        None
        if "outer_midplane_R_hat" not in shape
        else _float(shape["outer_midplane_R_hat"])
    )
    constraints = _constraint_terms(family, axis, x_points, inner, outer)
    particular = PARTICULAR.subs({A_SYMBOL: a_hat, B_SYMBOL: b_hat})
    rows: list[list[sp.Expr]] = []
    rhs: list[sp.Expr] = []
    for terms in constraints:
        row: list[sp.Expr] = []
        for index in indices:
            row.append(
                sum(
                    sp.Float(str(multiplier), 80)
                    * _operator_expression(BASIS[index], operator).subs(
                        {
                            R_SYMBOL: sp.Float(str(r), 80),
                            Z_SYMBOL: sp.Float(str(z), 80),
                        }
                    )
                    for operator, r, z, multiplier in terms
                )
            )
        particular_value = sum(
            sp.Float(str(multiplier), 80)
            * _operator_expression(particular, operator).subs(
                {
                    R_SYMBOL: sp.Float(str(r), 80),
                    Z_SYMBOL: sp.Float(str(z), 80),
                }
            )
            for operator, r, z, multiplier in terms
        )
        rows.append(row)
        rhs.append(-particular_value)
    matrix_sp = sp.Matrix(rows).evalf(80)
    rhs_sp = sp.Matrix(rhs).evalf(80)
    solution_sp = matrix_sp.inv() * rhs_sp
    matrix = np.asarray(matrix_sp.tolist(), dtype=np.float64)
    rhs_array = np.asarray(rhs_sp, dtype=np.float64).reshape(-1)
    coefficients = np.asarray(solution_sp, dtype=np.float64).reshape(-1)
    singular = np.linalg.svd(matrix, compute_uv=False)
    tolerance = max(matrix.shape) * np.finfo(float).eps * singular[0]
    residual = matrix @ coefficients - rhs_array
    return IndependentCase(
        case_id=str(mapping["case_id"]),
        family=family,
        a_hat=a_hat,
        b_hat=b_hat,
        basis_indices=indices,
        magnetic_axis=axis,
        x_points=x_points,
        limiting_x_point_index=limiting,
        inner_midplane_R_hat=inner,
        outer_midplane_R_hat=outer,
        coefficients_hat=coefficients,
        matrix=matrix,
        rhs=rhs_array,
        condition_number=float(singular[0] / singular[-1]),
        rank=int(np.count_nonzero(singular > tolerance)),
        max_residual=float(np.max(np.abs(residual))),
    )


def solve_case(path: str | Path) -> IndependentCase:
    return solve_case_from_mapping(load_json(path))


def case_functions(
    case: IndependentCase,
) -> tuple[Callable[..., Any], Callable[..., Any], Callable[..., Any]]:
    expression = case.expression
    return (
        sp.lambdify((R_SYMBOL, Z_SYMBOL), expression, "numpy"),
        sp.lambdify((R_SYMBOL, Z_SYMBOL), sp.diff(expression, R_SYMBOL), "numpy"),
        sp.lambdify((R_SYMBOL, Z_SYMBOL), sp.diff(expression, Z_SYMBOL), "numpy"),
    )


def critical_point_diagnostics(case: IndependentCase) -> dict[str, Any]:
    expression = case.expression
    d_r = sp.lambdify((R_SYMBOL, Z_SYMBOL), sp.diff(expression, R_SYMBOL), "numpy")
    d_z = sp.lambdify((R_SYMBOL, Z_SYMBOL), sp.diff(expression, Z_SYMBOL), "numpy")
    hessian_expression = sp.hessian(expression, (R_SYMBOL, Z_SYMBOL))
    hessian = sp.lambdify((R_SYMBOL, Z_SYMBOL), hessian_expression, "numpy")
    flux = sp.lambdify((R_SYMBOL, Z_SYMBOL), expression, "numpy")
    points = (case.magnetic_axis, *case.x_points)
    values = []
    for index, point in enumerate(points):
        matrix = np.asarray(hessian(*point), dtype=np.float64)
        eigenvalues = np.linalg.eigvalsh(matrix)
        values.append(
            {
                "kind": "axis" if index == 0 else "x_point",
                "point": list(point),
                "psi_hat": float(flux(*point)),
                "gradient_norm": float(np.hypot(d_r(*point), d_z(*point))),
                "hessian_eigenvalues": eigenvalues.tolist(),
                "classification": (
                    "saddle"
                    if eigenvalues[0] < 0.0 < eigenvalues[1]
                    else "minimum"
                    if eigenvalues[0] > 0.0
                    else "maximum"
                    if eigenvalues[1] < 0.0
                    else "degenerate"
                ),
            }
        )
    return {"points": values}


def midplane_roots(
    flux: Callable[..., Any], level: float, *, lower: float = 0.84, upper: float = 1.16
) -> tuple[float, ...]:
    samples = np.linspace(lower, upper, 4001)
    values = np.asarray(flux(samples, np.zeros_like(samples)), dtype=float) - level
    roots: list[float] = []
    for left, right, f_left, f_right in zip(
        samples[:-1], samples[1:], values[:-1], values[1:], strict=True
    ):
        if f_left == 0.0:
            roots.append(float(left))
        elif f_left * f_right < 0.0:
            roots.append(float(brentq(lambda r: float(flux(r, 0.0) - level), left, right)))
    if values[-1] == 0.0:
        roots.append(float(samples[-1]))
    unique: list[float] = []
    for value in roots:
        if not unique or abs(value - unique[-1]) > 1.0e-9:
            unique.append(value)
    return tuple(unique)


def ring_green_elliptic(
    field_r: float,
    field_z: float,
    source_r: float,
    source_z: float,
    *,
    epsilon_hat2: float = 0.0,
) -> float:
    denominator = (
        (field_r + source_r) ** 2
        + (field_z - source_z) ** 2
        + epsilon_hat2
    )
    m = 4.0 * field_r * source_r / denominator
    k = np.sqrt(m)
    return float(
        np.sqrt(field_r * source_r)
        / (TWO_PI * k)
        * ((2.0 - m) * ellipk(m) - 2.0 * ellipe(m))
    )


def ring_green_angular(
    field_r: float,
    field_z: float,
    source_r: float,
    source_z: float,
    *,
    epsilon_hat2: float = 0.0,
) -> float:
    """Direct Biot-Savart/vector-potential angular quadrature."""

    def integrand(phi: float) -> float:
        distance = np.sqrt(
            field_r**2
            + source_r**2
            - 2.0 * field_r * source_r * np.cos(phi)
            + (field_z - source_z) ** 2
            + epsilon_hat2
        )
        return float(np.cos(phi) / distance)

    integral = quad(
        integrand,
        0.0,
        TWO_PI,
        epsabs=2.0e-13,
        epsrel=2.0e-13,
        limit=300,
    )[0]
    return float(field_r * source_r * integral / (4.0 * np.pi))


def ring_green_small_m_series(
    field_r: float,
    field_z: float,
    source_r: float,
    source_z: float,
    *,
    epsilon_hat2: float = 0.0,
) -> float:
    """Small-m expansion independently derived from the paper elliptic form."""

    denominator = (
        (field_r + source_r) ** 2
        + (field_z - source_z) ** 2
        + epsilon_hat2
    )
    m = 4.0 * field_r * source_r / denominator
    return float(
        np.sqrt(field_r * source_r)
        * m**1.5
        / 32.0
        * (1.0 + 0.75 * m + 75.0 * m**2 / 128.0)
    )


def line_integral(
    points: FloatArray, q_function: Callable[[FloatArray], FloatArray], *, order: int = 12
) -> float:
    vertices = np.asarray(points, dtype=np.float64)
    if np.linalg.norm(vertices[0] - vertices[-1]) < 1.0e-13:
        vertices = vertices[:-1]
    closed = np.vstack((vertices, vertices[0]))
    nodes, weights = np.polynomial.legendre.leggauss(order)
    fractions = 0.5 * (nodes + 1.0)
    weights = 0.5 * weights
    total = 0.0
    for first, second in zip(closed[:-1], closed[1:], strict=True):
        r = first[0] + fractions * (second[0] - first[0])
        total += (second[1] - first[1]) * float(np.sum(weights * q_function(r)))
    return total


def point_in_polygon(point: tuple[float, float], points: FloatArray) -> bool:
    """Independent odd-even crossing test for a non-self-intersecting polygon."""

    vertices = np.asarray(points, dtype=np.float64)
    if len(vertices) < 3:
        return False
    if np.linalg.norm(vertices[0] - vertices[-1]) < 1.0e-13:
        vertices = vertices[:-1]
    x_value, y_value = point
    inside = False
    previous = vertices[-1]
    for current in vertices:
        y_crosses = (current[1] > y_value) != (previous[1] > y_value)
        if y_crosses:
            x_crossing = previous[0] + (
                (y_value - previous[1])
                * (current[0] - previous[0])
                / (current[1] - previous[1])
            )
            if x_value < x_crossing:
                inside = not inside
        previous = current
    return inside


def curve_flux_audit(
    points: FloatArray,
    *,
    flux: Callable[..., Any],
    target_level: float,
    flux_span: float,
    axis: tuple[float, float],
) -> dict[str, Any]:
    """Scalar topology/level evidence for an ordered raw or traced curve."""

    vertices = np.asarray(points, dtype=np.float64)
    if vertices.ndim != 2 or vertices.shape[1] != 2 or len(vertices) < 3:
        raise ValueError("curve must contain at least three R-Z points")
    if not np.all(np.isfinite(vertices)):
        raise ValueError("curve contains NaN or Inf")
    segments = np.linalg.norm(np.diff(vertices, axis=0), axis=1)
    positive_segments = segments[segments > 0.0]
    if not len(positive_segments):
        raise ValueError("curve has no finite-length segments")
    gap = float(np.linalg.norm(vertices[0] - vertices[-1]))
    signed_area = float(line_integral(vertices, lambda r: r))
    values = np.asarray(flux(vertices[:, 0], vertices[:, 1]), dtype=float)
    scale = max(abs(flux_span), np.finfo(float).tiny)
    return {
        "point_count": int(len(vertices)),
        "finite": True,
        "closure_gap_hat": gap,
        "closure_gap_in_median_segment_lengths": gap
        / float(np.median(positive_segments)),
        "signed_area_hat2": signed_area,
        "orientation": "counter_clockwise" if signed_area > 0.0 else "clockwise",
        "contains_axis": point_in_polygon(axis, vertices),
        "target_level_hat": float(target_level),
        "maximum_flux_error_hat": float(np.max(np.abs(values - target_level))),
        "maximum_flux_error_relative_to_span": float(
            np.max(np.abs(values - target_level)) / scale
        ),
        "mean_flux_error_relative_to_span": float(
            np.mean(np.abs(values - target_level)) / scale
        ),
    }


def polygon_geometry_and_current(
    points: FloatArray, *, a_hat: float, b_hat: float
) -> dict[str, float]:
    """Use Green's theorem, independent of a volume mask or quadrature grid."""

    area = line_integral(points, lambda r: r)
    first_r_moment = line_integral(points, lambda r: 0.5 * r**2)
    inverse_r_integral = line_integral(points, np.log)
    current = -a_hat * first_r_moment - b_hat * inverse_r_integral
    return {
        "signed_area_hat2": float(area),
        "integral_R_dA_hat3": float(first_r_moment),
        "integral_inverse_R_dA_hat": float(inverse_r_integral),
        "plasma_current_hat": float(current),
    }


def _maximum_radius_to_box(
    axis: tuple[float, float], theta: float, domain: tuple[float, float, float, float]
) -> float:
    ra, za = axis
    r_min, r_max, z_min, z_max = domain
    c, s = np.cos(theta), np.sin(theta)
    candidates: list[float] = []
    if c > 1.0e-15:
        candidates.append((r_max - ra) / c)
    elif c < -1.0e-15:
        candidates.append((r_min - ra) / c)
    if s > 1.0e-15:
        candidates.append((z_max - za) / s)
    elif s < -1.0e-15:
        candidates.append((z_min - za) / s)
    positive = [value for value in candidates if value > 0.0]
    if not positive:
        raise ValueError("ray has no positive intersection with domain")
    return min(positive)


def trace_surface_by_rays(
    flux: Callable[..., Any],
    *,
    axis: tuple[float, float],
    level: float,
    domain: tuple[float, float, float, float],
    ray_count: int = 720,
    bracket_samples: int = 320,
) -> FloatArray:
    """First radial root from the axis on every polar angle."""

    axis_value = float(flux(*axis) - level)
    if axis_value == 0.0:
        raise ValueError("surface level equals axis level")
    points: list[tuple[float, float]] = []
    for theta in np.linspace(0.0, TWO_PI, ray_count, endpoint=False):
        maximum = _maximum_radius_to_box(axis, float(theta), domain)
        radii = np.linspace(0.0, maximum, bracket_samples)
        r_values = axis[0] + radii * np.cos(theta)
        z_values = axis[1] + radii * np.sin(theta)
        values = np.asarray(flux(r_values, z_values), dtype=float) - level
        bracket: tuple[float, float] | None = None
        for index in range(len(radii) - 1):
            if values[index] == 0.0 and index > 0:
                bracket = (radii[index], radii[index])
                break
            if values[index] * values[index + 1] < 0.0:
                bracket = (radii[index], radii[index + 1])
                break
        if bracket is None:
            raise ValueError(f"no first flux root at theta={theta:.12g}")
        if bracket[0] == bracket[1]:
            radius = bracket[0]
        else:
            radius = brentq(
                lambda rho: float(
                    flux(
                        axis[0] + rho * np.cos(theta),
                        axis[1] + rho * np.sin(theta),
                    )
                    - level
                ),
                *bracket,
                xtol=2.0e-14,
                rtol=2.0e-14,
            )
        points.append(
            (
                axis[0] + radius * np.cos(theta),
                axis[1] + radius * np.sin(theta),
            )
        )
    return np.asarray(points, dtype=np.float64)


def q_arclength_on_polygon(
    points: FloatArray,
    *,
    f_hat: float,
    dpsi_dr: Callable[..., Any],
    dpsi_dz: Callable[..., Any],
    flux_orientation: int,
    order: int = 12,
) -> float:
    vertices = np.asarray(points, dtype=np.float64)
    closed = np.vstack((vertices, vertices[0]))
    nodes, weights = np.polynomial.legendre.leggauss(order)
    fractions = 0.5 * (nodes + 1.0)
    weights = 0.5 * weights
    integral = 0.0
    for first, second in zip(closed[:-1], closed[1:], strict=True):
        delta = second - first
        r = first[0] + fractions * delta[0]
        z = first[1] + fractions * delta[1]
        gradient = np.hypot(dpsi_dr(r, z), dpsi_dz(r, z))
        integral += np.linalg.norm(delta) * float(
            np.sum(weights * f_hat / (r * gradient))
        )
    return float(flux_orientation * integral / TWO_PI)


def q_from_weighted_area_derivative(
    flux: Callable[..., Any],
    *,
    axis: tuple[float, float],
    psi_axis: float,
    psi_boundary: float,
    fraction: float,
    f_hat: float,
    domain: tuple[float, float, float, float],
    delta_fraction: float = 2.0e-4,
    ray_count: int = 960,
) -> float:
    """Independent coarea identity: q=F/(2pi)d/dpsi int(dR dZ/R)."""

    if not delta_fraction < fraction < 1.0 - delta_fraction:
        raise ValueError("fraction must support a centered derivative")
    span = psi_boundary - psi_axis
    measures = []
    for shifted in (fraction - delta_fraction, fraction + delta_fraction):
        level = psi_axis + shifted * span
        points = trace_surface_by_rays(
            flux,
            axis=axis,
            level=level,
            domain=domain,
            ray_count=ray_count,
        )
        measures.append(line_integral(points, np.log))
    derivative = (measures[1] - measures[0]) / (2.0 * delta_fraction * span)
    return float(f_hat * derivative / TWO_PI)


@dataclass(frozen=True)
class LegacyMatchingDiagnostics:
    directory: str
    row_count: int
    current_count: int
    matrix_rank: int
    condition_number: float
    target_hat: float
    expected_target_hat: float | None
    target_absolute_error_hat: float | None
    target_relative_error: float | None
    independently_solved_target_relative_error: float | None
    stored_matrix_target_relative_error: float | None
    maximum_constant_flux_error_hat: float
    relative_constant_flux_error: float
    stored_matrix_maximum_relative_difference: float | None


def _legacy_current_data(directory: Path) -> tuple[FloatArray, FloatArray, FloatArray]:
    data = np.loadtxt(directory / "current_coil.txt")
    if data.ndim != 2 or data.shape[0] != 3:
        raise ValueError(f"invalid current_coil.txt in {directory}")
    return data[0], data[1], data[2]


def angular_response_matrix(directory: str | Path) -> FloatArray:
    path = Path(directory)
    match = np.loadtxt(path / "B.dat")
    coil_r, coil_z, _ = _legacy_current_data(path)
    symmetric_pairs = bool(len(coil_r) == 7 and np.all(coil_z > 0.0))
    matrix = np.empty((len(match), len(coil_r)), dtype=float)
    for row, (field_r, field_z) in enumerate(match[:, :2]):
        for column, (source_r, source_z) in enumerate(
            zip(coil_r, coil_z, strict=True)
        ):
            value = ring_green_angular(field_r, field_z, source_r, source_z)
            if symmetric_pairs:
                value += ring_green_angular(field_r, field_z, source_r, -source_z)
            matrix[row, column] = value
    return matrix


def _lexical_repository_path(path: Path, *, root: Path = ROOT) -> str:
    """Keep report paths relative even when a worktree uses source symlinks."""

    try:
        return str(path.absolute().relative_to(root.absolute()))
    except ValueError:
        return str(path.absolute())


def audit_legacy_matching(
    directory: str | Path,
    *,
    expected_target_hat: float | None = None,
    flux_span_hat: float | None = None,
) -> LegacyMatchingDiagnostics:
    path = Path(directory)
    match = np.loadtxt(path / "B.dat")
    _, _, currents = _legacy_current_data(path)
    matrix = angular_response_matrix(path)
    total = match[:, 2] + matrix @ currents
    target = float(np.mean(total))
    maximum = float(np.max(np.abs(total - target)))
    scale = max(abs(target), float(np.ptp(match[:, 2])), np.finfo(float).tiny)
    target_absolute_error: float | None = None
    target_relative_error: float | None = None
    independently_solved_error: float | None = None
    if expected_target_hat is not None:
        if flux_span_hat is None or not np.isfinite(flux_span_hat) or flux_span_hat == 0.0:
            raise ValueError("a finite nonzero flux_span_hat is required with a target")
        target_absolute_error = abs(target - expected_target_hat)
        target_relative_error = target_absolute_error / abs(flux_span_hat)
        solved_currents = np.linalg.lstsq(
            matrix,
            expected_target_hat - match[:, 2],
            rcond=None,
        )[0]
        solved_total = match[:, 2] + matrix @ solved_currents
        independently_solved_error = float(
            np.max(np.abs(solved_total - expected_target_hat)) / abs(flux_span_hat)
        )
    singular = np.linalg.svd(matrix, compute_uv=False)
    tolerance = max(matrix.shape) * np.finfo(float).eps * singular[0]
    stored_difference: float | None = None
    stored_target_relative_error: float | None = None
    if (path / "A.dat").is_file():
        stored = np.loadtxt(path / "A.dat")
        stored_difference = float(
            np.max(np.abs(matrix - stored))
            / max(float(np.max(np.abs(matrix))), np.finfo(float).tiny)
        )
        if expected_target_hat is not None and flux_span_hat is not None:
            stored_total = match[:, 2] + stored @ currents
            stored_target_relative_error = float(
                np.max(np.abs(stored_total - expected_target_hat))
                / abs(flux_span_hat)
            )
    return LegacyMatchingDiagnostics(
        directory=_lexical_repository_path(path),
        row_count=int(matrix.shape[0]),
        current_count=int(matrix.shape[1]),
        matrix_rank=int(np.count_nonzero(singular > tolerance)),
        condition_number=float(singular[0] / singular[-1]),
        target_hat=target,
        expected_target_hat=expected_target_hat,
        target_absolute_error_hat=target_absolute_error,
        target_relative_error=target_relative_error,
        independently_solved_target_relative_error=independently_solved_error,
        stored_matrix_target_relative_error=stored_target_relative_error,
        maximum_constant_flux_error_hat=maximum,
        relative_constant_flux_error=maximum / scale,
        stored_matrix_maximum_relative_difference=stored_difference,
    )


@dataclass(frozen=True)
class MinimalGFile:
    nw: int
    nh: int
    scalars: FloatArray
    fpol: FloatArray
    pres: FloatArray
    ffprim: FloatArray
    pprime: FloatArray
    psirz: FloatArray
    qpsi: FloatArray
    nbbbs: int
    limitr: int
    boundary: FloatArray
    limiter: FloatArray


def parse_gfile_minimal(path: str | Path) -> MinimalGFile:
    """Independent fixed-width/order parser for the supplied format."""

    lines = Path(path).read_text(encoding="ascii").splitlines()
    nw, nh = int(lines[0][52:56]), int(lines[0][56:60])
    needed = 20 + 5 * nw + nw * nh
    values: list[float] = []
    line_index = 1
    while len(values) < needed:
        line = lines[line_index]
        line_index += 1
        if len(line) % 16:
            raise ValueError("noncanonical float record width")
        values.extend(
            float(line[start : start + 16].replace("D", "E"))
            for start in range(0, len(line), 16)
        )
    counts = lines[line_index]
    line_index += 1
    nbbbs, limitr = int(counts[:5]), int(counts[5:10])
    coordinates: list[float] = []
    count = 2 * (nbbbs + limitr)
    while len(coordinates) < count:
        line = lines[line_index]
        line_index += 1
        coordinates.extend(
            float(line[start : start + 16].replace("D", "E"))
            for start in range(0, len(line), 16)
        )
    offset = 0
    scalars = np.asarray(values[offset : offset + 20]); offset += 20
    fpol = np.asarray(values[offset : offset + nw]); offset += nw
    pres = np.asarray(values[offset : offset + nw]); offset += nw
    ffprim = np.asarray(values[offset : offset + nw]); offset += nw
    pprime = np.asarray(values[offset : offset + nw]); offset += nw
    psirz = np.asarray(values[offset : offset + nw * nh]).reshape(nh, nw); offset += nw * nh
    qpsi = np.asarray(values[offset : offset + nw])
    pairs = np.asarray(coordinates).reshape(-1, 2)
    return MinimalGFile(
        nw=nw,
        nh=nh,
        scalars=scalars,
        fpol=fpol,
        pres=pres,
        ffprim=ffprim,
        pprime=pprime,
        psirz=psirz,
        qpsi=qpsi,
        nbbbs=nbbbs,
        limitr=limitr,
        boundary=pairs[:nbbbs],
        limiter=pairs[nbbbs:],
    )


def si_scales(reference_radius_m: float, reference_field_t: float) -> dict[str, float]:
    return {
        "length_m": reference_radius_m,
        "flux_wb_per_rad": reference_radius_m**2 * reference_field_t,
        "pressure_pa": reference_field_t**2 / mu_0,
        "f_m_t": reference_radius_m * reference_field_t,
        "j_a_per_m2": reference_field_t / (mu_0 * reference_radius_m),
        "current_a": reference_field_t * reference_radius_m / mu_0,
        "pprime_pa_per_wb_per_rad": reference_field_t
        / (mu_0 * reference_radius_m**2),
        "ffprim_t": reference_field_t,
    }


def polar_error_audit(path: str | Path) -> dict[str, Any]:
    data = np.loadtxt(path)
    reconstructed = (data[:, 5] - data[:, 6]) / data[:, 6]
    peak_indices = np.argsort(np.abs(data[:, 7]))[-8:][::-1]
    return {
        "point_count": int(len(data)),
        "stored_formula_maximum_difference": float(
            np.max(np.abs(reconstructed - data[:, 7]))
        ),
        "maximum_absolute_relative_error": float(np.max(np.abs(data[:, 7]))),
        "peak_samples": [
            {
                "theta_normalized": float(data[index, 0]),
                "R_hat": float(data[index, 1]),
                "Z_hat": float(data[index, 2]),
                "relative_error": float(data[index, 7]),
            }
            for index in peak_indices
        ],
    }


def eta_evidence(path: str | Path) -> dict[str, Any]:
    data = np.loadtxt(path)
    grid_800 = data[data[:, 0] == 800]
    order = np.argsort(grid_800[:, 1])
    grid_800 = grid_800[order]
    return {
        "rows": int(len(data)),
        "grid_800": [
            {
                "eta": float(row[1]),
                "mean_relative_error": float(row[2]),
            }
            for row in grid_800
        ],
        "small_eta_plateau_relative_change": float(
            abs(grid_800[1, 2] - grid_800[0, 2])
            / max(abs(grid_800[0, 2]), np.finfo(float).tiny)
        ),
        "large_to_small_error_ratio": float(grid_800[-1, 2] / grid_800[0, 2]),
    }


def audit_convergence_report(path: str | Path) -> dict[str, Any]:
    """Recompute declared convergence metrics without production helpers."""

    source = load_json(path)
    metric_functions: dict[str, Callable[[Mapping[str, Any], Mapping[str, Any]], float]] = {
        "pf_current_l2_relative": lambda row, reference: float(
            np.linalg.norm(
                np.asarray(row["pf_currents_hat"], dtype=float)
                - np.asarray(reference["pf_currents_hat"], dtype=float)
            )
            / np.linalg.norm(np.asarray(reference["pf_currents_hat"], dtype=float))
        ),
        "plasma_current_relative": lambda row, reference: float(
            abs(float(row["plasma_current_hat"]) - float(reference["plasma_current_hat"]))
            / abs(float(reference["plasma_current_hat"]))
        ),
        "matching_area_absolute": lambda row, reference: float(
            abs(float(row["matching_area_hat2"]) - float(reference["matching_area_hat2"]))
        ),
    }
    series_output: dict[str, Any] = {}
    all_pass = bool(source.get("success"))
    maximum_stored_difference = 0.0
    for name in source["scan_order"]:
        series = source[name]
        rows = series["rows"]
        reference = next(
            row for row in rows if row["value"] == series["reference_value"]
        )
        comparison_rows = [
            next(row for row in rows if row["value"] == value)
            for value in series["comparison_values"]
        ]
        recomputed: dict[str, float] = {}
        stored_differences: dict[str, float] = {}
        criteria_pass: dict[str, bool] = {}
        for metric, threshold in series["convergence_criteria"].items():
            function = metric_functions[metric]
            value = max(function(row, reference) for row in comparison_rows)
            recomputed[metric] = value
            stored = float(series["observed_change"][metric])
            stored_differences[metric] = abs(value - stored)
            criteria_pass[metric] = value <= float(threshold)
            maximum_stored_difference = max(
                maximum_stored_difference, stored_differences[metric]
            )
        rows_finite_and_successful = all(
            bool(row["success"])
            and int(row["matrix_rank"]) == len(row["pf_currents_hat"])
            and np.all(np.isfinite(np.asarray(row["pf_currents_hat"], dtype=float)))
            and np.isfinite(float(row["plasma_current_hat"]))
            for row in rows
        )
        series_pass = (
            rows_finite_and_successful
            and all(criteria_pass.values())
            and max(stored_differences.values(), default=0.0) < 1.0e-14
        )
        all_pass = all_pass and series_pass
        series_output[name] = {
            "reference_value": series["reference_value"],
            "comparison_values": series["comparison_values"],
            "criteria": series["convergence_criteria"],
            "stored_observed_change": series["observed_change"],
            "independently_recomputed_change": recomputed,
            "stored_metric_absolute_difference": stored_differences,
            "criteria_pass": criteria_pass,
            "rows_finite_full_rank_and_successful": rows_finite_and_successful,
            "pass": series_pass,
        }
    return {
        "source_path": _lexical_repository_path(Path(path)),
        "series": series_output,
        "maximum_stored_metric_absolute_difference": maximum_stored_difference,
        "all_pass": all_pass,
    }
