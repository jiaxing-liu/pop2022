"""Trusted target-design capability and request reconstruction.

This module performs product-boundary validation only.  It never evaluates a
field, a basis function, a Green function, or a matching system.  Editable
values are applied to a tracked preset and the resulting complete document is
then validated and executed by the single :mod:`solver.kernel` implementation.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from solver.geqdsk.config import config_from_mapping
from solver.kernel.contracts import CONTRACT_VERSION as KERNEL_CONTRACT_VERSION


TARGET_DESIGN_CONTRACT_VERSION = "1.3.0"
PRESET_IDS = (
    "symmetric_baseline",
    "symmetric_high_elongation",
    "asymmetric_baseline",
    "nonunit_triangularity",
)
CASE_FIELDS = (
    "format_version",
    "model",
    "case_id",
    "source",
    "shape",
    "coils",
    "geometry",
    "integration",
    "output_grid",
    "solver",
)
SOURCE_RANGE = (-5.0, 5.0)
AXIS_R_RANGE = (0.85, 1.15)
AXIS_Z_RANGE = (-0.12, 0.12)
X_R_RANGE = (0.82, 1.18)
X_Z_RANGE = (-0.15, 0.15)
MIDPLANE_R_RANGE = (0.82, 1.18)
COIL_R_RANGE = (0.55, 1.60)
COIL_Z_RANGE = (-0.90, 0.90)
MATCHING_POINT_COUNT_MAX = 200
MATCHING_ETA_OPTIONS = (1.0e-6, 1.0e-5, 1.0e-4, 1.0e-3, 1.0e-2)
PROTECTED_PLASMA_ENVELOPE = {
    "R_min_hat": 0.82,
    "R_max_hat": 1.18,
    "Z_min_hat": -0.18,
    "Z_max_hat": 0.18,
}
EXPERIMENTAL_GEQDSK_CONFIG = (
    "reference/inputs/target_design_geqdsk_physical_scale.json"
)
CURRENT_GROUP_COUNT_MIN = 2
CURRENT_GROUP_COUNT_MAX = 16
FILAMENT_COUNT_MAX = 32
FILAMENT_ID_RE = re.compile(r"^PF([1-9][0-9]{0,2})([UL])$")
PAIR_GROUP_ID_RE = re.compile(r"^PF([1-9][0-9]{0,2})_pair$")


class TargetDesignError(ValueError):
    """A compact design request violates the published product capability."""

    code = "invalid_design_request"


def _object(value: Any, label: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise TargetDesignError(f"{label} must be an object")
    return value


def _exact(
    value: Any,
    *,
    label: str,
    required: Sequence[str],
) -> Mapping[str, Any]:
    mapping = _object(value, label)
    missing = sorted(set(required) - set(mapping))
    unknown = sorted(set(mapping) - set(required))
    if missing:
        raise TargetDesignError(f"{label} missing fields: {missing}")
    if unknown:
        raise TargetDesignError(f"{label} unknown fields: {unknown}")
    return mapping


def _string(mapping: Mapping[str, Any], field: str, label: str) -> str:
    value = mapping[field]
    if not isinstance(value, str) or not value:
        raise TargetDesignError(f"{label}.{field} must be a nonempty string")
    return value


def _finite(
    mapping: Mapping[str, Any],
    field: str,
    label: str,
    bounds: tuple[float, float],
) -> float:
    value = mapping[field]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TargetDesignError(f"{label}.{field} must be a finite number")
    number = float(value)
    if not math.isfinite(number):
        raise TargetDesignError(f"{label}.{field} must be a finite number")
    if number < bounds[0] or number > bounds[1]:
        raise TargetDesignError(
            f"{label}.{field} is outside [{bounds[0]}, {bounds[1]}]"
        )
    return number


def _coordinate(
    value: Any,
    label: str,
    *,
    r_bounds: tuple[float, float],
    z_bounds: tuple[float, float],
) -> dict[str, float]:
    coordinate = _exact(
        value, label=label, required=("R_hat", "Z_hat")
    )
    return {
        "R_hat": _finite(coordinate, "R_hat", label, r_bounds),
        "Z_hat": _finite(coordinate, "Z_hat", label, z_bounds),
    }


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _group_for_filaments(case: Mapping[str, Any]) -> dict[str, str]:
    result: dict[str, str] = {}
    for group in case["coils"]["current_groups"]:
        for member in group["members"]:
            filament_id = str(member["filament_id"])
            if filament_id in result:
                raise TargetDesignError(
                    f"trusted preset repeats filament membership: {filament_id}"
                )
            result[filament_id] = str(group["id"])
    return result


@dataclass(frozen=True)
class TargetPreset:
    preset_id: str
    label: str
    preset_sha256: str
    path: Path
    case: Mapping[str, Any]

    @property
    def symmetric(self) -> bool:
        return self.case["shape"]["family"] != "up_down_asymmetric_7term"

    @property
    def matching_point_count_min(self) -> int:
        """Return the smallest numerically qualified matching count.

        Mirrored filaments share one current unknown per upper/lower pair, but
        an ``arclength_full`` surface sampled with only one point per unknown
        aliases those mirrored responses and is rank deficient.  Independent
        asymmetric groups retain the qualified square direct-solve path.
        """

        group_count = len(self.case["coils"]["current_groups"])
        return 2 * group_count if self.symmetric else group_count

    def to_mapping(self) -> dict[str, Any]:
        shape = self.case["shape"]
        groups = _group_for_filaments(self.case)
        return {
            "preset_id": self.preset_id,
            "label": self.label,
            "preset_sha256": self.preset_sha256,
            "family": shape["family"],
            "basis_indices": list(shape["basis_indices"]),
            "symmetry": "up_down_mirrored" if self.symmetric else "independent",
            "source": deepcopy(self.case["source"]),
            "magnetic_axis": deepcopy(shape["magnetic_axis"]),
            "x_points": deepcopy(shape["x_points"]),
            "limiting_x_point_index": shape["limiting_x_point_index"],
            "inner_midplane_R_hat": shape["inner_midplane_R_hat"],
            "outer_midplane_R_hat": shape["outer_midplane_R_hat"],
            "filaments": [
                {
                    **deepcopy(filament),
                    "group_id": groups[str(filament["id"])],
                }
                for filament in self.case["coils"]["filaments"]
            ],
            "current_group_ids": [
                str(group["id"])
                for group in self.case["coils"]["current_groups"]
            ],
            "numerics": {
                "matching_point_count": self.case["geometry"]["matching_point_count"],
                "matching_point_count_min": self.matching_point_count_min,
                "matching_eta": self.case["geometry"]["matching_eta"],
                "matching_point_mode": self.case["geometry"]["matching_point_mode"],
            },
        }


@dataclass(frozen=True)
class TargetDesignCapability:
    presets: tuple[TargetPreset, ...]
    experimental_geqdsk_config: Mapping[str, Any]
    experimental_geqdsk_config_sha256: str

    def to_mapping(self) -> dict[str, Any]:
        config = self.experimental_geqdsk_config
        radius = float(config["reference_major_radius_m"])
        field = float(config["reference_magnetic_field_t"])
        grid = config["grid"]
        return {
            "contract_version": TARGET_DESIGN_CONTRACT_VERSION,
            "operation": "forward",
            "execution": "asynchronous_server_python_kernel",
            "truth": {
                "is_equilibrium": True,
                "qualification_status": "numerically_validated_forward_only",
                "geqdsk_export_allowed": False,
                "free_boundary_qualified": False,
            },
            "experimental_geqdsk": {
                "available": True,
                "requested_by_default": False,
                "production_ready": False,
                "template_physical_config_sha256": self.experimental_geqdsk_config_sha256,
                "scale_modes": ["reference_field", "target_plasma_current"],
                "defaults": {
                    "format_version": "1.0.0",
                    "scale_mode": "reference_field",
                    "reference_major_radius_m": radius,
                    "reference_magnetic_field_t": field,
                    "target_plasma_current_a": None,
                    "rcentr_over_r0": float(config["rcentr_m"]) / radius,
                    "bcentr_over_bref": float(config["bcentr_t"]) / field,
                    "pressure": deepcopy(config["pressure"]),
                    "grid_hat": {
                        "R_min_hat": float(grid["R_min_m"]) / radius,
                        "R_max_hat": float(grid["R_max_m"]) / radius,
                        "Z_min_hat": float(grid["Z_min_m"]) / radius,
                        "Z_max_hat": float(grid["Z_max_m"]) / radius,
                        "NR": int(grid["NW"]),
                        "NZ": int(grid["NH"]),
                    },
                    "limiter_hat": {"mode": "none", "points_hat": []},
                },
                "target_current_default_a": -6030.5779049,
                "editable_ranges": {
                    "reference_major_radius_m": [0.1, 20.0],
                    "reference_magnetic_field_t": [0.05, 20.0],
                    "target_plasma_current_a": [-1.0e8, -1.0],
                    "rcentr_over_r0": [0.1, 3.0],
                    "bcentr_over_bref": [0.05, 3.0],
                    "reference_pressure_pa": [0.0, 1.0e9],
                    "R_hat": [0.1, 3.0],
                    "Z_hat": [-2.0, 2.0],
                    "grid_count": [33, 257],
                    "limiter_point_count": [3, 256],
                },
                "frozen": {
                    "cocos": 3,
                    "toroidal_field_sign": 1,
                    "plasma_current_sign": -1,
                    "f_branch_sign": 1,
                    "flux_convention": "poloidal_flux_wb_per_rad",
                    "two_pi_convention": "psi_equals_poloidal_flux_over_2pi",
                    "f_reference_policy": "boundary_equals_rcentr_times_bcentr",
                    "q_profile": deepcopy(config["q_profile"]),
                    "validation": deepcopy(config["validation"]),
                },
                "estimated_additional_runtime_s": [30, 90],
                "limitations": [
                    "explicit user-submitted or Kernel-derived SI scale; not recovered machine data",
                    "forward fixed-boundary result; not free-boundary qualified",
                    "exact-X QPSI boundary uses the documented last-interior hold",
                    "each generated file is internally validated but not dynamically third-party certified",
                ],
            },
            "editable_ranges": {
                "source_hat": list(SOURCE_RANGE),
                "magnetic_axis_R_hat": list(AXIS_R_RANGE),
                "magnetic_axis_Z_hat": list(AXIS_Z_RANGE),
                "x_point_R_hat": list(X_R_RANGE),
                "x_point_Z_hat": list(X_Z_RANGE),
                "midplane_R_hat": list(MIDPLANE_R_RANGE),
                "coil_R_hat": list(COIL_R_RANGE),
                "coil_Z_hat": list(COIL_Z_RANGE),
                "matching_point_count_max": MATCHING_POINT_COUNT_MAX,
                "matching_eta_options": list(MATCHING_ETA_OPTIONS),
                "current_group_count": [
                    CURRENT_GROUP_COUNT_MIN,
                    CURRENT_GROUP_COUNT_MAX,
                ],
                "filament_count_max": FILAMENT_COUNT_MAX,
            },
            "protected_plasma_envelope": dict(PROTECTED_PLASMA_ENVELOPE),
            "immutable_fields": [
                "model",
                "family",
                "basis_indices",
                "flux_gauge",
                "limiting_x_point_index",
                "current_group_multipliers",
                "topology_family",
                "geometry_except_matching_point_count_and_eta",
                "integration",
                "output_grid",
                "solver",
                "experimental_geqdsk_sign_cocos_q_and_validation_settings",
            ],
            "presets": [preset.to_mapping() for preset in self.presets],
        }

    def _preset(self, preset_id: str) -> TargetPreset:
        for preset in self.presets:
            if preset.preset_id == preset_id:
                return preset
        raise TargetDesignError(f"unsupported target-design preset: {preset_id}")

    def reconstruct_kernel_request(
        self, document: Mapping[str, Any]
    ) -> dict[str, Any]:
        request = _exact(
            document,
            label="request",
            required=("contract_version", "request_id", "operation", "payload"),
        )
        if request["contract_version"] != TARGET_DESIGN_CONTRACT_VERSION:
            raise TargetDesignError("target-design contract version mismatch")
        if request["operation"] != "forward":
            raise TargetDesignError("target-design operation must be forward")
        request_id = _string(request, "request_id", "request")
        payload = _exact(
            request["payload"],
            label="payload",
            required=("design", "numerics", "export"),
        )
        export = _exact(
            payload["export"],
            label="payload.export",
            required=("experimental_geqdsk", "physical_export"),
        )
        experimental_geqdsk = export["experimental_geqdsk"]
        if not isinstance(experimental_geqdsk, bool):
            raise TargetDesignError(
                "payload.export.experimental_geqdsk must be boolean"
            )
        physical_export = export["physical_export"]
        if experimental_geqdsk and not isinstance(physical_export, Mapping):
            raise TargetDesignError(
                "payload.export.physical_export must be an object when GEQDSK is enabled"
            )
        if not experimental_geqdsk and physical_export is not None:
            raise TargetDesignError(
                "payload.export.physical_export must be null when GEQDSK is disabled"
            )
        design = _exact(
            payload["design"],
            label="payload.design",
            required=(
                "preset_id",
                "preset_sha256",
                "source",
                "magnetic_axis",
                "x_points",
                "inner_midplane_R_hat",
                "outer_midplane_R_hat",
                "filaments",
            ),
        )
        preset = self._preset(_string(design, "preset_id", "payload.design"))
        if _string(design, "preset_sha256", "payload.design") != preset.preset_sha256:
            raise TargetDesignError("target-design preset SHA-256 mismatch")

        source = _exact(
            design["source"],
            label="payload.design.source",
            required=("a_hat", "b_hat"),
        )
        source_values = {
            "a_hat": _finite(source, "a_hat", "payload.design.source", SOURCE_RANGE),
            "b_hat": _finite(source, "b_hat", "payload.design.source", SOURCE_RANGE),
        }
        axis = _coordinate(
            design["magnetic_axis"],
            "payload.design.magnetic_axis",
            r_bounds=AXIS_R_RANGE,
            z_bounds=AXIS_Z_RANGE,
        )
        x_values = design["x_points"]
        expected_x = len(preset.case["shape"]["x_points"])
        if not isinstance(x_values, list) or len(x_values) != expected_x:
            raise TargetDesignError(
                f"payload.design.x_points must contain exactly {expected_x} points"
            )
        x_points = [
            _coordinate(
                value,
                f"payload.design.x_points[{index}]",
                r_bounds=X_R_RANGE,
                z_bounds=X_Z_RANGE,
            )
            for index, value in enumerate(x_values)
        ]
        inner = _finite(
            design,
            "inner_midplane_R_hat",
            "payload.design",
            MIDPLANE_R_RANGE,
        )
        outer = _finite(
            design,
            "outer_midplane_R_hat",
            "payload.design",
            MIDPLANE_R_RANGE,
        )
        if not inner < axis["R_hat"] < outer or min(
            axis["R_hat"] - inner, outer - axis["R_hat"]
        ) < 0.005:
            raise TargetDesignError(
                "midplane constraints must bracket the magnetic axis by at least 0.005"
            )
        if all(
            math.hypot(
                point["R_hat"] - axis["R_hat"],
                point["Z_hat"] - axis["Z_hat"],
            )
            < 0.01
            for point in x_points
        ):
            raise TargetDesignError("X points cannot all coincide with the magnetic axis")

        filament_values = design["filaments"]
        if not isinstance(filament_values, list) or not filament_values:
            raise TargetDesignError(
                "payload.design.filaments must be a nonempty array"
            )
        filaments: list[dict[str, Any]] = []
        filament_groups: list[str] = []
        seen_ids: set[str] = set()
        for index, value in enumerate(filament_values):
            item = _exact(
                value,
                label=f"payload.design.filaments[{index}]",
                required=("id", "group_id", "R_hat", "Z_hat"),
            )
            filament_id = _string(item, "id", f"payload.design.filaments[{index}]")
            group_id = _string(
                item, "group_id", f"payload.design.filaments[{index}]"
            )
            if FILAMENT_ID_RE.fullmatch(filament_id) is None:
                raise TargetDesignError(
                    "PF filament IDs must use the deterministic PF<number><U|L> form"
                )
            if filament_id in seen_ids:
                raise TargetDesignError("PF filament IDs must be unique")
            seen_ids.add(filament_id)
            coordinate = {
                "id": filament_id,
                "R_hat": _finite(
                    item,
                    "R_hat",
                    f"payload.design.filaments[{index}]",
                    COIL_R_RANGE,
                ),
                "Z_hat": _finite(
                    item,
                    "Z_hat",
                    f"payload.design.filaments[{index}]",
                    COIL_Z_RANGE,
                ),
            }
            envelope = PROTECTED_PLASMA_ENVELOPE
            if (
                envelope["R_min_hat"] <= coordinate["R_hat"] <= envelope["R_max_hat"]
                and envelope["Z_min_hat"] <= coordinate["Z_hat"] <= envelope["Z_max_hat"]
            ):
                raise TargetDesignError(
                    f"PF filament {coordinate['id']} enters the protected plasma envelope"
                )
            filaments.append(coordinate)
            filament_groups.append(group_id)
        if len(filaments) > FILAMENT_COUNT_MAX:
            raise TargetDesignError("PF filament count exceeds the published limit")
        trusted_filament_rank = {
            str(filament["id"]): index
            for index, filament in enumerate(preset.case["coils"]["filaments"])
        }

        def filament_order(item: tuple[dict[str, Any], str]) -> tuple[int, int, int]:
            filament_id = str(item[0]["id"])
            trusted_rank = trusted_filament_rank.get(filament_id)
            if trusted_rank is not None:
                return (0, trusted_rank, 0)
            match = FILAMENT_ID_RE.fullmatch(filament_id)
            assert match is not None
            return (1, int(match.group(1)), 0 if match.group(2) == "U" else 1)

        ordered_filaments = sorted(
            zip(filaments, filament_groups, strict=True),
            key=filament_order,
        )
        filaments = [item[0] for item in ordered_filaments]
        filament_groups = [item[1] for item in ordered_filaments]
        for index, first in enumerate(filaments):
            for second in filaments[index + 1 :]:
                if math.hypot(
                    first["R_hat"] - second["R_hat"],
                    first["Z_hat"] - second["Z_hat"],
                ) < 1.0e-4:
                    raise TargetDesignError("PF filament coordinates must remain distinct")

        if preset.symmetric:
            tolerance = 1.0e-12
            if abs(axis["Z_hat"]) > tolerance:
                raise TargetDesignError("symmetric-family magnetic-axis Z_hat must remain zero")
            if (
                len(x_points) != 2
                or x_points[0]["Z_hat"] <= 0.0
                or x_points[1]["Z_hat"] >= 0.0
                or abs(x_points[0]["R_hat"] - x_points[1]["R_hat"]) > tolerance
                or abs(x_points[0]["Z_hat"] + x_points[1]["Z_hat"]) > tolerance
            ):
                raise TargetDesignError("symmetric-family X points must remain mirrored")
            by_id = {item["id"]: item for item in filaments}
            if len(filaments) % 2 != 0:
                raise TargetDesignError(
                    "symmetric-family PF topology requires complete U/L pairs"
                )
            for upper in (item for item in filaments if item["id"].endswith("U")):
                lower = by_id.get(upper["id"][:-1] + "L")
                if (
                    lower is None
                    or upper["Z_hat"] <= 0.0
                    or lower["Z_hat"] >= 0.0
                    or abs(upper["R_hat"] - lower["R_hat"]) > tolerance
                    or abs(upper["Z_hat"] + lower["Z_hat"]) > tolerance
                ):
                    raise TargetDesignError(
                        "symmetric-family PF filaments must remain mirrored U/L pairs"
                    )

        grouped: dict[str, list[str]] = {}
        for filament, group_id in zip(filaments, filament_groups, strict=True):
            grouped.setdefault(group_id, []).append(filament["id"])
        if not CURRENT_GROUP_COUNT_MIN <= len(grouped) <= CURRENT_GROUP_COUNT_MAX:
            raise TargetDesignError(
                "PF current-group count is outside the published range"
            )
        current_groups: list[dict[str, Any]] = []
        if preset.symmetric:
            trusted_groups = {
                str(group["id"]): group
                for group in preset.case["coils"]["current_groups"]
            }
            for group_id, members in grouped.items():
                match = PAIR_GROUP_ID_RE.fullmatch(group_id)
                expected = [] if match is None else [f"PF{match.group(1)}U", f"PF{match.group(1)}L"]
                if sorted(members) != sorted(expected):
                    raise TargetDesignError(
                        "mirrored PF groups must contain exactly one deterministic U/L pair"
                    )
                trusted = trusted_groups.get(group_id)
                trusted_member_ids = [] if trusted is None else [
                    str(member["filament_id"]) for member in trusted["members"]
                ]
                current_groups.append(
                    deepcopy(trusted)
                    if trusted is not None and trusted_member_ids == expected
                    else {
                        "id": group_id,
                        "members": [
                            {"filament_id": expected[0], "multiplier": 1.0},
                            {"filament_id": expected[1], "multiplier": 1.0},
                        ],
                    }
                )
        else:
            for group_id, members in grouped.items():
                if len(members) != 1 or group_id != members[0]:
                    raise TargetDesignError(
                        "independent PF groups must contain exactly their same-named filament"
                    )
                current_groups.append(
                    {
                        "id": group_id,
                        "members": [{"filament_id": members[0]}],
                    }
                )

        trusted_group_rank = {
            str(group["id"]): index
            for index, group in enumerate(preset.case["coils"]["current_groups"])
        }

        def group_order_key(group_id: str) -> tuple[int, int, int]:
            trusted_rank = trusted_group_rank.get(group_id)
            if trusted_rank is not None:
                return (0, trusted_rank, 0)
            pair_match = PAIR_GROUP_ID_RE.fullmatch(group_id)
            if pair_match is not None:
                return (1, int(pair_match.group(1)), 0)
            filament_match = FILAMENT_ID_RE.fullmatch(group_id)
            assert filament_match is not None
            return (
                1,
                int(filament_match.group(1)),
                0 if filament_match.group(2) == "U" else 1,
            )

        group_order = sorted(grouped, key=group_order_key)
        groups_by_id = {group["id"]: group for group in current_groups}
        current_groups = [groups_by_id[group_id] for group_id in group_order]
        matching_point_count_min = (
            2 * len(current_groups) if preset.symmetric else len(current_groups)
        )

        numerics = _exact(
            payload.get("numerics"),
            label="payload.numerics",
            required=("matching_point_count", "matching_eta"),
        )
        matching_count_raw = numerics["matching_point_count"]
        if (
            isinstance(matching_count_raw, bool)
            or not isinstance(matching_count_raw, int)
            or matching_count_raw < matching_point_count_min
            or matching_count_raw > MATCHING_POINT_COUNT_MAX
        ):
            raise TargetDesignError(
                "payload.numerics.matching_point_count is outside the published range"
            )
        eta = _finite(
            numerics, "matching_eta", "payload.numerics", (MATCHING_ETA_OPTIONS[0], MATCHING_ETA_OPTIONS[-1])
        )
        if eta not in MATCHING_ETA_OPTIONS:
            raise TargetDesignError(
                "payload.numerics.matching_eta is not a published validated option"
            )

        case = {field: deepcopy(preset.case[field]) for field in CASE_FIELDS}
        case["source"] = source_values
        case["shape"]["magnetic_axis"] = axis
        case["shape"]["x_points"] = x_points
        case["shape"]["inner_midplane_R_hat"] = inner
        case["shape"]["outer_midplane_R_hat"] = outer
        case["coils"]["filaments"] = filaments
        case["coils"]["current_groups"] = current_groups
        case["geometry"]["matching_point_count"] = matching_count_raw
        case["geometry"]["matching_eta"] = eta
        kernel_payload: dict[str, Any] = {"case": case}
        if experimental_geqdsk:
            kernel_payload["physical_export"] = deepcopy(physical_export)
        return {
            "contract_version": KERNEL_CONTRACT_VERSION,
            "request_id": request_id,
            "operation": "forward",
            "payload": kernel_payload,
        }

    def reconstruct_experimental_kernel_request(
        self, document: Mapping[str, Any]
    ) -> dict[str, Any]:
        request = _exact(
            document,
            label="request",
            required=("contract_version", "request_id", "operation", "payload"),
        )
        if request["contract_version"] != TARGET_DESIGN_CONTRACT_VERSION:
            raise TargetDesignError("target-design contract version mismatch")
        if request["operation"] != "experimental_exact":
            raise TargetDesignError(
                "experimental target-design operation must be experimental_exact"
            )
        request_id = _string(request, "request_id", "request")
        payload = _exact(
            request["payload"],
            label="payload",
            required=("design", "numerics", "delta_currents_hat"),
        )
        forward_document = {
            "contract_version": TARGET_DESIGN_CONTRACT_VERSION,
            "request_id": request_id,
            "operation": "forward",
            "payload": {
                "design": deepcopy(payload["design"]),
                "numerics": deepcopy(payload["numerics"]),
                "export": {
                    "experimental_geqdsk": False,
                    "physical_export": None,
                },
            },
        }
        reconstructed = self.reconstruct_kernel_request(forward_document)
        case = reconstructed["payload"]["case"]
        expected = [str(group["id"]) for group in case["coils"]["current_groups"]]
        currents = _object(
            payload["delta_currents_hat"], "payload.delta_currents_hat"
        )
        if len(currents) != len(expected) or set(currents) != set(expected):
            raise TargetDesignError(
                "experimental current groups differ from the submitted PF topology"
            )
        admitted: dict[str, float] = {}
        for group_id in expected:
            value = currents[group_id]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TargetDesignError(
                    f"experimental current delta for {group_id} must be finite"
                )
            number = float(value)
            if not math.isfinite(number) or abs(number) > 1000.0:
                raise TargetDesignError(
                    f"experimental current delta for {group_id} exceeds the admission bound"
                )
            admitted[group_id] = number
        return {
            "contract_version": KERNEL_CONTRACT_VERSION,
            "request_id": request_id,
            "operation": "experimental_exact",
            "payload": {
                "case": case,
                "delta_currents_hat": admitted,
            },
        }


def load_target_design_capability(repository_root: Path) -> TargetDesignCapability:
    labels = {
        "symmetric_baseline": "Symmetric baseline",
        "symmetric_high_elongation": "Symmetric high elongation",
        "asymmetric_baseline": "Up-down asymmetric baseline",
        "nonunit_triangularity": "Non-unit triangularity",
    }
    presets: list[TargetPreset] = []
    root = repository_root.resolve()
    for preset_id in PRESET_IDS:
        path = root / "reference" / "inputs" / f"{preset_id}.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise TargetDesignError(f"cannot read trusted target preset: {preset_id}") from error
        if not isinstance(data, Mapping) or data.get("case_id") != preset_id:
            raise TargetDesignError(f"trusted target preset identity is invalid: {preset_id}")
        missing = sorted(set(CASE_FIELDS) - set(data))
        if missing:
            raise TargetDesignError(
                f"trusted target preset {preset_id} is incomplete: {missing}"
            )
        case = {field: deepcopy(data[field]) for field in CASE_FIELDS}
        if case["model"] != "solovev_fixed_boundary_green_pf":
            raise TargetDesignError(
                f"trusted target preset model is invalid: {preset_id}"
            )
        presets.append(
            TargetPreset(
                preset_id=preset_id,
                label=labels[preset_id],
                preset_sha256=_sha256(path),
                path=path,
                case=case,
            )
        )
    config_path = root / EXPERIMENTAL_GEQDSK_CONFIG
    try:
        config_mapping = json.loads(config_path.read_text(encoding="utf-8"))
        canonical = json.dumps(
            config_mapping,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        config = config_from_mapping(
            config_mapping,
            source_path=config_path,
            raw_bytes=canonical,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as error:
        raise TargetDesignError(
            "cannot read trusted target-design GEQDSK configuration"
        ) from error
    return TargetDesignCapability(
        tuple(presets),
        deepcopy(config_mapping),
        config.config_sha256,
    )
