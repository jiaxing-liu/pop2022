"""Resolve explicit target-design physical scales after the normalized solve.

This module is intentionally part of the Python Kernel.  The HTTP service and
browser may validate bounds for user feedback, but neither derives a magnetic
field, plasma current, profile, or GEQDSK field.
"""

from __future__ import annotations

from copy import deepcopy
import json
import math
from pathlib import Path
from typing import Any, Mapping

import numpy as np

from solver.geqdsk.config import GEQDSKConfig, config_from_mapping
from solver.kernel.contracts import canonical_sha256
from solver.reference.forward_solver import ForwardEquilibrium
from solver.reference.units import MU0_SI, PhysicalScale


SCALE_REQUEST_VERSION = "1.0.0"
SCALE_MODES = ("reference_field", "target_plasma_current")


def _mapping(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"invalid_input:{label} must be an object")
    return value


def _finite(value: Any, label: str, lower: float, upper: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"invalid_input:{label} must be a finite number")
    number = float(value)
    if not math.isfinite(number) or number < lower or number > upper:
        raise ValueError(
            f"invalid_input:{label} must be within [{lower}, {upper}]"
        )
    return number


def _integer(value: Any, label: str, lower: int, upper: int) -> int:
    number = _finite(value, label, float(lower), float(upper))
    if not number.is_integer():
        raise ValueError(f"invalid_input:{label} must be an integer")
    return int(number)


def _exact(value: Any, label: str, fields: set[str]) -> Mapping[str, Any]:
    mapping = _mapping(value, label)
    missing = sorted(fields - set(mapping))
    unknown = sorted(set(mapping) - fields)
    if missing or unknown:
        raise ValueError(
            f"invalid_input:{label} fields are invalid; missing={missing}, unknown={unknown}"
        )
    return mapping


def resolve_physical_export(
    equilibrium: ForwardEquilibrium,
    request: Mapping[str, Any],
    *,
    template_path: Path,
) -> tuple[dict[str, Any], GEQDSKConfig, dict[str, Any]]:
    """Resolve a bounded scale request to one complete existing GEQDSK config."""

    fields = {
        "format_version",
        "scale_mode",
        "reference_major_radius_m",
        "reference_magnetic_field_t",
        "target_plasma_current_a",
        "rcentr_over_r0",
        "bcentr_over_bref",
        "pressure",
        "grid_hat",
        "limiter_hat",
    }
    value = _exact(request, "physical_export", fields)
    if value["format_version"] != SCALE_REQUEST_VERSION:
        raise ValueError("invalid_input:unsupported physical-export format version")
    mode = str(value["scale_mode"])
    if mode not in SCALE_MODES:
        raise ValueError("invalid_input:unsupported physical-export scale mode")
    radius = _finite(
        value["reference_major_radius_m"],
        "physical_export.reference_major_radius_m",
        0.1,
        20.0,
    )
    field_value = value["reference_magnetic_field_t"]
    current_value = value["target_plasma_current_a"]
    plasma_current_hat = float(equilibrium.plasma_source.plasma_current_hat)
    if not math.isfinite(plasma_current_hat) or plasma_current_hat == 0.0:
        raise ValueError("failed_validation:normalized plasma current is zero or nonfinite")
    target_current: float | None = None
    if mode == "reference_field":
        if current_value is not None:
            raise ValueError(
                "invalid_input:target_plasma_current_a must be null in reference-field mode"
            )
        field = _finite(
            field_value,
            "physical_export.reference_magnetic_field_t",
            0.05,
            20.0,
        )
    else:
        if field_value is not None:
            raise ValueError(
                "invalid_input:reference_magnetic_field_t must be null in target-current mode"
            )
        target_current = _finite(
            current_value,
            "physical_export.target_plasma_current_a",
            -1.0e8,
            1.0e8,
        )
        if target_current == 0.0 or int(np.sign(target_current)) != int(
            np.sign(plasma_current_hat)
        ):
            raise ValueError(
                "invalid_input:target plasma-current sign must match the solved normalized current"
            )
        field = target_current * MU0_SI / (radius * plasma_current_hat)
        if not math.isfinite(field) or not 0.05 <= field <= 20.0:
            raise ValueError(
                "invalid_input:target current derives a reference magnetic field outside [0.05, 20] T"
            )

    rcentr_ratio = _finite(
        value["rcentr_over_r0"], "physical_export.rcentr_over_r0", 0.1, 3.0
    )
    bcentr_ratio = _finite(
        value["bcentr_over_bref"], "physical_export.bcentr_over_bref", 0.05, 3.0
    )
    pressure = _exact(
        value["pressure"],
        "physical_export.pressure",
        {"reference_surface", "reference_pressure_pa", "negative_policy"},
    )
    if pressure["reference_surface"] not in {"axis", "boundary"}:
        raise ValueError("invalid_input:pressure reference_surface must be axis or boundary")
    if pressure["negative_policy"] not in {"error", "warn_experimental"}:
        raise ValueError(
            "invalid_input:pressure negative_policy must be error or warn_experimental"
        )
    pressure_pa = _finite(
        pressure["reference_pressure_pa"],
        "physical_export.pressure.reference_pressure_pa",
        0.0,
        1.0e9,
    )
    grid = _exact(
        value["grid_hat"],
        "physical_export.grid_hat",
        {"R_min_hat", "R_max_hat", "Z_min_hat", "Z_max_hat", "NR", "NZ"},
    )
    R_min = _finite(grid["R_min_hat"], "physical_export.grid_hat.R_min_hat", 0.1, 3.0)
    R_max = _finite(grid["R_max_hat"], "physical_export.grid_hat.R_max_hat", 0.1, 3.0)
    Z_min = _finite(grid["Z_min_hat"], "physical_export.grid_hat.Z_min_hat", -2.0, 2.0)
    Z_max = _finite(grid["Z_max_hat"], "physical_export.grid_hat.Z_max_hat", -2.0, 2.0)
    if not R_min < R_max or not Z_min < Z_max:
        raise ValueError("invalid_input:physical-export grid bounds are not ordered")
    NW = _integer(grid["NR"], "physical_export.grid_hat.NR", 33, 257)
    NH = _integer(grid["NZ"], "physical_export.grid_hat.NZ", 33, 257)
    limiter = _exact(
        value["limiter_hat"],
        "physical_export.limiter_hat",
        {"mode", "points_hat"},
    )
    if limiter["mode"] not in {"none", "user"}:
        raise ValueError("invalid_input:limiter mode must be none or user")
    points = limiter["points_hat"]
    if not isinstance(points, list):
        raise ValueError("invalid_input:limiter points_hat must be an array")
    if limiter["mode"] == "none" and points:
        raise ValueError("invalid_input:none limiter cannot include points")
    if limiter["mode"] == "user" and not 3 <= len(points) <= 256:
        raise ValueError("invalid_input:user limiter requires 3 to 256 points")
    points_m: list[dict[str, float]] = []
    for index, point in enumerate(points):
        coordinate = _exact(
            point,
            f"physical_export.limiter_hat.points_hat[{index}]",
            {"R_hat", "Z_hat"},
        )
        R_hat = _finite(
            coordinate["R_hat"],
            f"physical_export.limiter_hat.points_hat[{index}].R_hat",
            0.1,
            3.0,
        )
        Z_hat = _finite(
            coordinate["Z_hat"],
            f"physical_export.limiter_hat.points_hat[{index}].Z_hat",
            -2.0,
            2.0,
        )
        points_m.append({"R_m": R_hat * radius, "Z_m": Z_hat * radius})

    try:
        template = json.loads(template_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("kernel_unavailable:physical-export template is unavailable") from error
    mapping = deepcopy(template)
    rcentr = rcentr_ratio * radius
    bcentr = bcentr_ratio * field
    mapping.update(
        {
            "case_label": f"OFL TARGET {equilibrium.case.case_id}",
            "reference_major_radius_m": radius,
            "reference_magnetic_field_t": field,
            "rcentr_m": rcentr,
            "bcentr_t": bcentr,
            "toroidal_field_sign": 1,
            "plasma_current_sign": -1,
        }
    )
    mapping["pressure"] = {
        "reference_surface": pressure["reference_surface"],
        "reference_pressure_pa": pressure_pa,
        "negative_policy": pressure["negative_policy"],
    }
    mapping["f_profile"] = {
        "reference_surface": "boundary",
        "reference_f_m_t": rcentr * bcentr,
        "branch_sign": 1,
    }
    mapping["grid"] = {
        "R_min_m": R_min * radius,
        "R_max_m": R_max * radius,
        "Z_min_m": Z_min * radius,
        "Z_max_m": Z_max * radius,
        "NW": NW,
        "NH": NH,
    }
    mapping["limiter"] = {"mode": limiter["mode"], "points_m": points_m}
    raw = json.dumps(
        mapping, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    config = config_from_mapping(mapping, raw_bytes=raw)
    scale = PhysicalScale(radius, field)
    calculated_current = plasma_current_hat * scale.current_scale_a
    summary = {
        "scale_mode": mode,
        "physical_export_request_sha256": canonical_sha256(request),
        "resolved_physical_config_sha256": config.config_sha256,
        "target_plasma_current_a": target_current,
        "calculated_plasma_current_a": calculated_current,
        "plasma_current_hat": plasma_current_hat,
        "current_target_relative_error": (
            None
            if target_current is None
            else abs(calculated_current - target_current) / max(abs(target_current), 1.0)
        ),
        "rcentr_over_r0": rcentr_ratio,
        "bcentr_over_bref": bcentr_ratio,
        "resolved_physical_config": mapping,
        "unit_conversion": scale.summary(),
    }
    return mapping, config, summary
