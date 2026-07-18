"""Deterministic semantic projections for Kernel golden comparisons."""

from __future__ import annotations

from typing import Any, Mapping


_FRACTIONS = (
    (0.0, 0.0),
    (0.0, 1.0),
    (1.0, 0.0),
    (1.0, 1.0),
    (0.07, 0.31),
    (0.19, 0.83),
    (0.41, 0.17),
    (0.63, 0.71),
    (0.82, 0.44),
    (0.96, 0.12),
)


def _grid_projection(grid: Mapping[str, Any]) -> dict[str, Any]:
    shape = list(grid["shape"])
    nz, nr = shape
    indices = [
        [int(round(z_fraction * (nz - 1))), int(round(r_fraction * (nr - 1)))]
        for z_fraction, r_fraction in _FRACTIONS
    ]
    field_names = sorted(
        key
        for key, value in grid.items()
        if key.startswith("psi_") and isinstance(value, list)
    )
    samples = {
        name: [grid[name][z_index][r_index] for z_index, r_index in indices]
        for name in field_names
    }
    return {
        "axis_order": list(grid["axis_order"]),
        "shape": shape,
        "R_hat_endpoints": [grid["R_hat"][0], grid["R_hat"][-1]],
        "Z_hat_endpoints": [grid["Z_hat"][0], grid["Z_hat"][-1]],
        "sample_indices_ZR": indices,
        "field_samples": samples,
    }


def _curve_projection(points: list[list[float]]) -> dict[str, Any]:
    count = len(points)
    indices = sorted({0, count // 4, count // 2, (3 * count) // 4, count - 1})
    return {
        "point_count": count,
        "sample_indices": indices,
        "samples_hat": [points[index] for index in indices],
    }


def semantic_projection(response: Any) -> dict[str, Any]:
    mapping = response.to_mapping() if hasattr(response, "to_mapping") else dict(response)
    projection = {
        "contract_version": mapping["contract_version"],
        "kernel_version": mapping["kernel_version"],
        "request_id": mapping["request_id"],
        "request_sha256": mapping["request_sha256"],
        "operation": mapping["operation"],
        "model": mapping["model"],
        "success": mapping["success"],
        "status": mapping["status"],
        "truth": mapping["truth"],
        "conventions": mapping["conventions"],
        "provenance": mapping["provenance"],
        "warnings": mapping["warnings"],
        "errors": mapping["errors"],
    }
    if not mapping["success"]:
        projection["data"] = {}
        projection["artifacts"] = []
        return projection
    data = mapping["data"]
    operation = mapping["operation"]
    if operation == "capabilities":
        projection["data"] = data
        return projection
    if operation == "forward":
        projection["data"] = {
            "case_id": data["case_id"],
            "coefficients_hat": data["coefficients_hat"],
            "pf_currents_hat": data["pf_currents_hat"],
            "response_baseline": data["response_baseline"],
            "critical_points": data["critical_points"],
            "flux_levels_hat": {
                key: data["geometry"][key]
                for key in ("psi_axis_hat", "psi_boundary_hat", "psi_match_hat")
            },
            "lcfs": _curve_projection(data["geometry"]["lcfs_points_hat"]),
            "matching_surface": _curve_projection(
                data["geometry"]["matching_surface_points_hat"]
            ),
            "diagnostics": data["diagnostics"],
            "grid": _grid_projection(data["grid"]),
        }
        return projection
    if operation == "preview":
        projection["data"] = {
            "case_id": data["case_id"],
            "group_ids": data["group_ids"],
            "baseline_currents_hat": data["baseline_currents_hat"],
            "delta_currents_hat": data["delta_currents_hat"],
            "currents_hat": data["currents_hat"],
            "observables": data["observables"],
            "critical_points": data["critical_points"],
            "boundary": {
                "psi_boundary_hat": data["boundary"]["psi_boundary_hat"],
                **_curve_projection(data["boundary"]["points_hat"]),
            },
            "diagnostics": data["diagnostics"],
            "response_jacobian": data["response_jacobian"],
            "grid": _grid_projection(data["grid"]),
        }
        return projection
    if operation in {"exact", "exact_geqdsk"}:
        exact = {
            "case_id": data["case_id"],
            "state_id": data["state_id"],
            "group_ids": data["group_ids"],
            "currents_hat": data["currents_hat"],
            "source_parameters_hat": data["source_parameters_hat"],
            "observables": data["observables"],
            "critical_points": data["critical_points"],
            "lcfs": {
                "orientation": data["lcfs"]["orientation"],
                "psi_boundary_hat": data["lcfs"]["psi_boundary_hat"],
                **_curve_projection(data["lcfs"]["points_hat"]),
            },
            "diagnostics": data["diagnostics"],
            "grid": _grid_projection(data["grid"]),
        }
        if operation == "exact_geqdsk":
            exact["geqdsk"] = data["geqdsk"]
        projection["data"] = exact
        return projection
    raise ValueError(f"unsupported golden operation {operation!r}")
