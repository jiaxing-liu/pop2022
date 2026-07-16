"""Atomic GEQDSK file, metadata sidecar, and physical-component output."""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Any

import numpy as np

from solver.geqdsk.config import GEQDSKConfig
from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.reader import parse_geqdsk
from solver.geqdsk.validation import (
    GEQDSKBuildResult,
    independent_fixed_width_check,
    validate_geqdsk_data,
)
from solver.geqdsk.writer import serialize_geqdsk


GENERATED_BY = "openfusionlab-equilibrium-stage-2.5"
EXACT_GENERATED_BY = "openfusionlab-equilibrium-free-boundary-M6"
METADATA_VERSION = "1.0.0"
EXACT_METADATA_VERSION = "2.0.0"


@dataclass(frozen=True)
class GEQDSKOutputResult:
    gfile_path: Path
    metadata_path: Path
    components_path: Path
    gfile_sha256: str
    round_trip_maximum_absolute_difference: float
    independent_format_success: bool
    post_read_validation_success: bool
    production_ready: bool
    success: bool
    status: str


def _solver_version() -> str:
    try:
        return importlib.metadata.version("openfusionlab-equilibrium")
    except importlib.metadata.PackageNotFoundError:
        return "0.1.0+source"


def _git_commit(repository: Path) -> str:
    packaged = os.environ.get("OFL_BUILD_GIT_COMMIT", "").strip()
    if packaged:
        if packaged != "unknown" and re.fullmatch(r"[0-9a-f]{40}", packaged) is None:
            raise ValueError("OFL_BUILD_GIT_COMMIT must be unknown or a full lowercase Git SHA")
        return packaged
    try:
        process = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repository,
            check=False,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return "unknown"
    return process.stdout.strip() if process.returncode == 0 else "unknown"


def _json_default(value: Any):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f"cannot serialize metadata value {type(value).__name__}")


def _round_trip_comparison(expected: GEQDSKData, actual: GEQDSKData) -> tuple[float, bool]:
    differences: list[float] = []
    success = True
    array_names = {
        "fpol_m_t",
        "pres_pa",
        "ffprim_t",
        "pprime_pa_per_wb_per_rad",
        "psirz_wb_per_rad",
        "qpsi",
        "rbbbs_m",
        "zbbbs_m",
        "rlim_m",
        "zlim_m",
    }
    for field in fields(GEQDSKData):
        first = getattr(expected, field.name)
        second = getattr(actual, field.name)
        if field.name in array_names:
            if np.asarray(first).shape != np.asarray(second).shape:
                return float("inf"), False
            if np.asarray(first).size:
                differences.append(float(np.max(np.abs(np.asarray(first) - np.asarray(second)))))
                success = success and bool(
                    np.allclose(first, second, rtol=6e-10, atol=6e-10)
                )
        elif isinstance(first, float):
            differences.append(abs(first - second))
            success = success and bool(np.isclose(first, second, rtol=6e-10, atol=6e-10))
        elif first != second:
            return float("inf"), False
    return max(differences, default=0.0), success


def _metadata_mapping(
    build: GEQDSKBuildResult,
    config: GEQDSKConfig,
    *,
    result_path: Path | None,
    result_input_sha256: str | None,
    serialized: str,
    parsed: GEQDSKData,
    repository: Path,
    qualification_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    independent = independent_fixed_width_check(serialized, build.data)
    validation = validate_geqdsk_data(parsed)
    round_trip_difference, round_trip_success = _round_trip_comparison(
        build.data, parsed
    )
    success = bool(
        build.success and independent.success and validation.success and round_trip_success
    )
    warnings = list(build.warnings)
    if not round_trip_success:
        warnings.append("writer/reader round-trip exceeded e16.9 precision")
    generated_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    gfile_sha = hashlib.sha256(serialized.encode("ascii")).hexdigest()
    exact = qualification_context is not None
    mapping = {
        "metadata_format_version": (
            EXACT_METADATA_VERSION if exact else METADATA_VERSION
        ),
        "generated_by": EXACT_GENERATED_BY if exact else GENERATED_BY,
        "generated_at_utc": generated_at,
        "solver_version": _solver_version(),
        "git_commit": _git_commit(repository),
        "source_result_path": None if result_path is None else str(result_path),
        "source_result_input_sha256": result_input_sha256,
        "physical_config_sha256": config.config_sha256,
        "physical_config": config.raw_config,
        "normalization": config.scale.summary(),
        "flux_convention": config.flux_convention,
        "two_pi_convention": config.two_pi_convention,
        "array_order": {
            "internal": ["Z", "R"],
            "psirz_file": "((psirz(i,j),i=1,nw),j=1,nh); R fastest",
        },
        "gfile_sha256": gfile_sha,
        "gfile_fields": {
            "NW": build.data.nw,
            "NH": build.data.nh,
            "SIMAG_wb_per_rad": build.data.simag_wb_per_rad,
            "SIBRY_wb_per_rad": build.data.sibry_wb_per_rad,
            "CURRENT_a": build.data.current_a,
            "NBBBS": build.data.nbbbs,
            "LIMITR": build.data.limitr,
        },
        "unit_conversion_summary": config.scale.summary(),
        "build_diagnostics": asdict(build.diagnostics),
        "current": asdict(build.current),
        "profiles": {
            "pressure_reference_psi_wb_per_rad": (
                build.profiles.pressure_reference_psi_wb_per_rad
            ),
            "f_reference_psi_wb_per_rad": build.profiles.f_reference_psi_wb_per_rad,
            "consistency": asdict(build.profiles.consistency),
            "production_ready": build.profiles.production_ready,
            "warnings": build.profiles.warnings,
        },
        "q_profile": {
            "validation_status": build.q_profile.status,
            "q_axis": build.q_profile.q_axis,
            "q_boundary": build.q_profile.q_boundary,
            "boundary_method": build.q_profile.boundary_method,
            "last_direct_profile_index": build.q_profile.last_direct_profile_index,
            "maximum_formula_relative_difference": (
                build.q_profile.maximum_formula_relative_difference
            ),
            "maximum_ray_contour_relative_difference": (
                build.q_profile.maximum_ray_contour_relative_difference
            ),
            "axis_first_relative_difference": (
                build.q_profile.axis_first_relative_difference
            ),
            "maximum_adjacent_relative_jump": (
                build.q_profile.maximum_adjacent_relative_jump
            ),
            "qpsi": build.q_profile.qpsi,
            "surface_diagnostics": [asdict(item) for item in build.q_profile.surfaces],
            "warnings": build.q_profile.warnings,
            "errors": build.q_profile.errors,
        },
        "round_trip": {
            "success": round_trip_success,
            "maximum_absolute_difference": round_trip_difference,
        },
        "independent_fixed_width_compatibility": asdict(independent),
        "post_read_validation": asdict(validation),
        "external_compatibility_status": (
            qualification_context["external_compatibility_status"]
            if exact
            else {
                "independent_project_parser": "passed" if independent.success else "failed",
                "third_party_parser": "not_available_in_supplied_project",
                "external_known_sample": "not_available_in_supplied_project",
            }
        ),
        "elapsed_time_s": build.elapsed_time_s,
        "production_ready": bool(exact and build.production_ready),
        "success": success,
        "status": (
            "qualified_exact"
            if success and exact and build.production_ready
            else "experimental_unvalidated" if success else "failed_validation"
        ),
        "warnings": warnings,
        "errors": list(build.errors),
    }
    if exact:
        mapping["free_boundary_qualification"] = qualification_context
    return mapping


def _target_paths(destination: Path) -> tuple[Path, Path, Path]:
    return (
        destination,
        Path(str(destination) + ".metadata.json"),
        Path(str(destination) + ".components.npz"),
    )


def write_geqdsk_outputs(
    build: GEQDSKBuildResult,
    config: GEQDSKConfig,
    destination: str | Path,
    *,
    result_path: str | Path | None = None,
    result_input_sha256: str | None = None,
    overwrite: bool = False,
    repository: str | Path | None = None,
    qualification_context: dict[str, Any] | None = None,
) -> GEQDSKOutputResult:
    if not build.success:
        raise ValueError("refusing to write a GEQDSK whose build validation failed")
    output = Path(destination).resolve()
    gfile_path, metadata_path, components_path = _target_paths(output)
    targets = (gfile_path, metadata_path, components_path)
    existing = [path for path in targets if path.exists()]
    if existing and not overwrite:
        raise FileExistsError(f"GEQDSK output already exists: {existing[0]}")
    if existing and overwrite:
        if not metadata_path.is_file():
            raise ValueError("refusing overwrite without this exporter metadata sidecar")
        try:
            old_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise ValueError("refusing overwrite with unreadable metadata sidecar") from error
        expected_generator = (
            EXACT_GENERATED_BY if qualification_context is not None else GENERATED_BY
        )
        if old_metadata.get("generated_by") != expected_generator:
            raise ValueError("refusing overwrite of output not marked by this exporter")
    output.parent.mkdir(parents=True, exist_ok=True)
    serialized = serialize_geqdsk(build.data)
    parsed = parse_geqdsk(serialized)
    repository_path = (
        Path(repository).resolve()
        if repository is not None
        else Path(__file__).resolve().parents[2]
    )
    source_result_path = None if result_path is None else Path(result_path).resolve()
    metadata = _metadata_mapping(
        build,
        config,
        result_path=source_result_path,
        result_input_sha256=result_input_sha256,
        serialized=serialized,
        parsed=parsed,
        repository=repository_path,
        qualification_context=qualification_context,
    )
    if not metadata["success"]:
        failure_summary = {
            "round_trip": metadata["round_trip"],
            "independent_fixed_width_compatibility": (
                metadata["independent_fixed_width_compatibility"]
            ),
            "post_read_validation": metadata["post_read_validation"],
        }
        raise ValueError(
            "refusing to install GEQDSK after round-trip/compatibility failure: "
            + json.dumps(failure_summary, sort_keys=True, default=_json_default)
        )
    temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=output.parent))
    try:
        temporary_gfile = temporary / output.name
        temporary_metadata = temporary / metadata_path.name
        temporary_components = temporary / components_path.name
        temporary_gfile.write_text(serialized, encoding="ascii", newline="\n")
        temporary_metadata.write_text(
            json.dumps(metadata, indent=2, sort_keys=True, default=_json_default) + "\n",
            encoding="utf-8",
        )
        fields_data = build.flux_components
        np.savez_compressed(
            temporary_components,
            R_m=config.scale.length_to_si(fields_data.R_hat),
            Z_m=config.scale.length_to_si(fields_data.Z_hat),
            psi_plasma_wb_per_rad=config.scale.flux_to_si(fields_data.psi_plasma_hat),
            psi_coils_wb_per_rad=config.scale.flux_to_si(fields_data.psi_coils_hat),
            psi_total_wb_per_rad=config.scale.flux_to_si(fields_data.psi_total_hat),
            psi_analytic_wb_per_rad=config.scale.flux_to_si(fields_data.psi_analytic_hat),
            inside_lcfs=fields_data.inside_lcfs,
            qpsi=build.q_profile.qpsi,
        )
        for temporary_path, target in zip(
            (temporary_gfile, temporary_metadata, temporary_components),
            targets,
            strict=True,
        ):
            os.replace(temporary_path, target)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)
    return GEQDSKOutputResult(
        gfile_path=gfile_path,
        metadata_path=metadata_path,
        components_path=components_path,
        gfile_sha256=metadata["gfile_sha256"],
        round_trip_maximum_absolute_difference=(
            metadata["round_trip"]["maximum_absolute_difference"]
        ),
        independent_format_success=(
            metadata["independent_fixed_width_compatibility"]["success"]
        ),
        post_read_validation_success=metadata["post_read_validation"]["success"],
        production_ready=metadata["production_ready"],
        success=metadata["success"],
        status=metadata["status"],
    )
