"""CLI for GEQDSK export, validation, and inspection."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np

from solver.geqdsk.config import load_geqdsk_config
from solver.geqdsk.output import write_geqdsk_outputs
from solver.geqdsk.reader import read_geqdsk
from solver.geqdsk.validation import (
    build_geqdsk,
    independent_fixed_width_check,
    validate_geqdsk_data,
)
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import MODEL_ID as FORWARD_MODEL_ID, load_case


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Export and validate physical GEQDSK files from a solved Solov'ev case."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    export = subparsers.add_parser("export", help="reproduce a result and export GEQDSK")
    export.add_argument("--result", required=True, type=Path, help="Stage-2 result.json")
    export.add_argument("--config", required=True, type=Path, help="explicit physical config JSON")
    export.add_argument("--output", required=True, type=Path, help="GEQDSK output file")
    export.add_argument(
        "--overwrite",
        action="store_true",
        help="replace only output carrying this exporter's metadata sidecar",
    )
    validate = subparsers.add_parser("validate", help="read and validate a GEQDSK file")
    validate.add_argument("path", type=Path)
    inspect = subparsers.add_parser("inspect", help="print a GEQDSK summary")
    inspect.add_argument("path", type=Path)
    return parser


def _load_result_document(path: Path) -> dict:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read Stage-2 result JSON {path}: {error}") from error
    if not isinstance(document, dict) or not document.get("success"):
        raise ValueError("Stage-2 result is absent or not successful")
    if document.get("model") != FORWARD_MODEL_ID:
        model = document.get("model", "missing")
        if document.get("geqdsk_export_allowed") is False:
            raise ValueError(
                f"GEQDSK export forbidden for model {model}: its exact "
                "GEQDSK qualification flag is false"
            )
        raise ValueError(f"GEQDSK export requires qualified model {FORWARD_MODEL_ID}")
    return document


def _reproduce_result(result_path: Path, document: dict):
    input_path = result_path.parent / "input.json"
    if not input_path.is_file():
        raise ValueError(f"Stage-2 input.json is missing beside {result_path}")
    case = load_case(input_path)
    if case.input_sha256 != document.get("input_sha256"):
        raise ValueError("Stage-2 input.json SHA-256 does not match result.json")
    if case.case_id != document.get("case_id") or case.model != document.get("model"):
        raise ValueError("Stage-2 input case/model does not match result.json")
    equilibrium = solve_forward_equilibrium(case)
    if not equilibrium.success:
        raise ValueError("reproduced Stage-2 equilibrium failed validation")
    expected_coefficients = np.asarray(
        document.get("coefficient_solution", {}).get("coefficients_hat", []),
        dtype=np.float64,
    )
    expected_currents = np.asarray(
        document.get("pf_matching", {}).get("currents_hat", []),
        dtype=np.float64,
    )
    if expected_coefficients.shape != equilibrium.coefficient_numpy.coefficients_hat.shape or not np.allclose(
        expected_coefficients,
        equilibrium.coefficient_numpy.coefficients_hat,
        rtol=2e-12,
        atol=2e-13,
    ):
        raise ValueError("reproduced coefficients disagree with Stage-2 result.json")
    if expected_currents.shape != equilibrium.pf_solution.currents_hat.shape or not np.allclose(
        expected_currents,
        equilibrium.pf_solution.currents_hat,
        rtol=2e-10,
        atol=2e-10,
    ):
        raise ValueError("reproduced PF currents disagree with Stage-2 result.json")
    return equilibrium


def _export(arguments: argparse.Namespace) -> int:
    started = time.perf_counter()
    result_path = arguments.result.resolve()
    document = _load_result_document(result_path)
    equilibrium = _reproduce_result(result_path, document)
    config = load_geqdsk_config(arguments.config)
    build = build_geqdsk(equilibrium, config)
    output = write_geqdsk_outputs(
        build,
        config,
        arguments.output,
        result_path=result_path,
        result_input_sha256=document["input_sha256"],
        overwrite=arguments.overwrite,
    )
    summary = {
        "command": "export",
        "case_id": equilibrium.case.case_id,
        "gfile": str(output.gfile_path),
        "metadata": str(output.metadata_path),
        "components": str(output.components_path),
        "gfile_sha256": output.gfile_sha256,
        "current_a": build.data.current_a,
        "current_ampere_relative_error": build.current.ampere_relative_error,
        "boundary_relative_flux_error": (
            build.diagnostics.boundary_maximum_relative_flux_error
        ),
        "q_axis": build.q_profile.q_axis,
        "q_boundary": build.q_profile.q_boundary,
        "q_validation_status": build.q_profile.status,
        "round_trip_maximum_absolute_difference": (
            output.round_trip_maximum_absolute_difference
        ),
        "independent_format_success": output.independent_format_success,
        "external_third_party_status": "not_available_in_supplied_project",
        "production_ready": output.production_ready,
        "success": output.success,
        "status": output.status,
        "elapsed_time_s": time.perf_counter() - started,
        "warnings": list(build.warnings),
        "errors": list(build.errors),
    }
    print(json.dumps(summary, indent=2))
    return 0 if output.success else 2


def _validate(path: Path) -> int:
    source = path.resolve()
    text = source.read_text(encoding="ascii")
    data = read_geqdsk(source)
    physical = validate_geqdsk_data(data)
    independent = independent_fixed_width_check(text, data)
    success = physical.success and independent.success
    summary = {
        "command": "validate",
        "path": str(source),
        "NW": data.nw,
        "NH": data.nh,
        "NBBBS": data.nbbbs,
        "LIMITR": data.limitr,
        "physical_validation": physical.__dict__,
        "independent_fixed_width": independent.__dict__,
        "success": success,
        "status": "success_with_warnings" if success else "failed_validation",
    }
    print(json.dumps(summary, indent=2))
    return 0 if success else 2


def _inspect(path: Path) -> int:
    source = path.resolve()
    data = read_geqdsk(source)
    validation = validate_geqdsk_data(data)
    summary = {
        "command": "inspect",
        "path": str(source),
        "case_label": data.case_label,
        "grid": {
            "NW": data.nw,
            "NH": data.nh,
            "R_min_m": data.rleft_m,
            "R_max_m": data.rleft_m + data.rdim_m,
            "Z_min_m": data.zmid_m - 0.5 * data.zdim_m,
            "Z_max_m": data.zmid_m + 0.5 * data.zdim_m,
        },
        "axis_m": [data.rmaxis_m, data.zmaxis_m],
        "flux_wb_per_rad": {
            "SIMAG": data.simag_wb_per_rad,
            "SIBRY": data.sibry_wb_per_rad,
            "PSIRZ_min": float(np.min(data.psirz_wb_per_rad)),
            "PSIRZ_max": float(np.max(data.psirz_wb_per_rad)),
        },
        "BCENTR_t": data.bcentr_t,
        "CURRENT_a": data.current_a,
        "FPOL_range_m_t": [float(np.min(data.fpol_m_t)), float(np.max(data.fpol_m_t))],
        "PRES_range_pa": [float(np.min(data.pres_pa)), float(np.max(data.pres_pa))],
        "QPSI_range": [float(np.min(data.qpsi)), float(np.max(data.qpsi))],
        "NBBBS": data.nbbbs,
        "LIMITR": data.limitr,
        "validation_success": validation.success,
        "validation_status": validation.status,
        "validation_warnings": validation.warnings,
        "validation_errors": validation.errors,
    }
    print(json.dumps(summary, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        if arguments.command == "export":
            return _export(arguments)
        if arguments.command == "validate":
            return _validate(arguments.path)
        if arguments.command == "inspect":
            return _inspect(arguments.path)
        raise AssertionError(f"unhandled command {arguments.command!r}")
    except Exception as error:
        print(
            json.dumps(
                {
                    "command": arguments.command,
                    "success": False,
                    "status": "failed_validation",
                    "error": str(error),
                },
                indent=2,
            ),
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
