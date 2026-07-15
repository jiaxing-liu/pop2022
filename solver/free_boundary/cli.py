"""CLI for the experimental exact M5 free-boundary model."""

from __future__ import annotations

import argparse
import json
from dataclasses import fields
from pathlib import Path

import numpy as np

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.model import FORMAT_VERSION, MODEL_ID, FreeBoundarySettings
from solver.free_boundary.nonlinear import FreeBoundarySolver, compare_anchor_bridge
from solver.free_boundary.output import (
    write_free_boundary_error,
    write_free_boundary_outputs,
)
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case


def _load_request(path: Path) -> dict:
    def reject_constant(value: str):
        raise ValueError(f"nonstandard JSON constant is forbidden: {value}")

    try:
        document = json.loads(
            path.read_text(encoding="utf-8"), parse_constant=reject_constant
        )
    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise ValueError(f"invalid_input:cannot_read_request:{error}") from error
    if not isinstance(document, dict) or document.get("model") != MODEL_ID:
        raise ValueError(f"invalid_input:request_model_must_be:{MODEL_ID}")
    version = str(document.get("format_version", ""))
    if version.split(".", 1)[0] != FORMAT_VERSION.split(".", 1)[0]:
        raise ValueError("invalid_input:unsupported_format_version")
    if not isinstance(document.get("case"), str):
        raise ValueError("invalid_input:request_requires_case")
    return document


def _settings(value) -> FreeBoundarySettings:
    if value is None:
        return FreeBoundarySettings()
    if not isinstance(value, dict):
        raise ValueError("invalid_input:settings_must_be_object")
    allowed = {field.name for field in fields(FreeBoundarySettings)}
    unknown = set(value) - allowed
    if unknown:
        raise ValueError(f"invalid_input:unknown_settings:{sorted(unknown)}")
    return FreeBoundarySettings(**value)


def _profile(value) -> dict[str, float]:
    required = {
        "axis_pressure_target_hat",
        "boundary_pressure_hat",
        "boundary_f_hat",
    }
    if not isinstance(value, dict) or set(value) != required:
        raise ValueError(
            "invalid_input:profile_requires_exact_keys:" + ",".join(sorted(required))
        )
    try:
        result = {name: float(value[name]) for name in required}
    except (TypeError, ValueError) as error:
        raise ValueError("invalid_input:profile_values_must_be_numeric") from error
    if not all(np.isfinite(item) for item in result.values()):
        raise ValueError("invalid_input:profile_values_must_be_finite")
    if result["axis_pressure_target_hat"] <= result["boundary_pressure_hat"]:
        raise ValueError("profile_invalid:axis_pressure_must_exceed_boundary")
    if result["boundary_f_hat"] <= 0.0:
        raise ValueError("profile_invalid:boundary_f_branch")
    return result


def _current_request(document: dict, solver: FreeBoundarySolver) -> np.ndarray | None:
    absolute = document.get("currents_hat")
    delta = document.get("delta_currents_hat")
    if absolute is not None and delta is not None:
        raise ValueError("invalid_input:choose_absolute_or_delta_currents")
    mapping = absolute if absolute is not None else delta
    if mapping is None:
        return None
    if not isinstance(mapping, dict) or set(mapping) != set(solver.group_ids):
        raise ValueError("invalid_input:current_group_keys")
    values = np.array([mapping[name] for name in solver.group_ids], dtype=np.float64)
    if not np.all(np.isfinite(values)):
        raise ValueError("invalid_input:nonfinite_currents")
    return values if absolute is not None else solver.baseline_currents_hat + values


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--overwrite", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    document: dict | None = None
    try:
        document = _load_request(arguments.request)
        case_path = Path(document["case"])
        if not case_path.is_absolute():
            case_path = Path.cwd() / case_path
        forward = solve_forward_equilibrium(load_case(case_path))
        if not forward.success:
            raise ValueError("anchor_invalid:forward_failed:" + ";".join(forward.errors))
        invariant = compute_anchor_current(forward)
        solver = FreeBoundarySolver(
            forward,
            invariant,
            **_profile(document.get("profile")),
            settings=_settings(document.get("settings")),
        )
        anchor = solver.solve_anchor()
        if not anchor.success:
            result = anchor
            bridge = None
        else:
            bridge = compare_anchor_bridge(solver, anchor)
            if not bridge.success:
                result = solver._failure(
                    anchor.currents_hat,
                    "conditioning_failure:anchor_bridge:" + ",".join(bridge.errors),
                    last_state=None,
                    path_progress=0.0,
                    attempted_iterations=anchor.diagnostics.nonlinear_iterations,
                )
            else:
                requested = _current_request(document, solver)
                result = (
                    anchor
                    if requested is None
                    else continue_currents(solver, anchor, requested)
                )
    except Exception as error:
        prefix = str(error).split(":", 1)[0]
        stable = {
            "invalid_input",
            "anchor_invalid",
            "conditioning_failure",
            "nonfinite_state",
            "linear_solve_failed",
            "nonlinear_not_converged",
            "no_magnetic_axis",
            "no_closed_core",
            "no_separatrix",
            "ambiguous_topology",
            "topology_changed",
            "domain_contact",
            "source_support_mismatch",
            "profile_invalid",
        }
        status = prefix if prefix in stable else "invalid_input"
        output = write_free_boundary_error(
            error,
            arguments.output,
            status=status,
            request_document=document,
            overwrite=arguments.overwrite,
        )
        print(
            json.dumps(
                {
                    "model": MODEL_ID,
                    "is_equilibrium": False,
                    "qualification_status": "experimental_unqualified",
                    "exact_geqdsk_qualified": False,
                    "geqdsk_export_allowed": False,
                    "output": str(output),
                    "success": False,
                    "status": status,
                    "warnings": [],
                    "errors": [str(error)],
                },
                indent=2,
                allow_nan=False,
            )
        )
        return 2
    output = write_free_boundary_outputs(
        result,
        arguments.output,
        invariant=invariant,
        bridge=bridge,
        request_document=document,
        overwrite=arguments.overwrite,
    )
    summary = {
        "model": MODEL_ID,
        "is_equilibrium": bool(result.success),
        "qualification_status": "experimental_unqualified",
        "exact_geqdsk_qualified": False,
        "geqdsk_export_allowed": False,
        "output": str(output),
        "success": bool(result.success),
        "status": result.status,
        "warnings": list(result.warnings),
        "errors": list(result.errors),
    }
    print(json.dumps(summary, indent=2, allow_nan=False))
    return 0 if result.success else 2


if __name__ == "__main__":
    raise SystemExit(main())
