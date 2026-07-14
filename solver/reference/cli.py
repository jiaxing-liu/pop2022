"""Command line entry point for the normalized Stage-2 reference solver."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case
from solver.reference.output import write_forward_outputs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Solve a fixed-boundary Solov'ev equilibrium and match PF currents."
    )
    parser.add_argument("--case", required=True, type=Path, help="versioned normalized case JSON")
    parser.add_argument("--output", required=True, type=Path, help="new generated-output directory")
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="replace only a directory carrying this solver's generated-output marker",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    case = load_case(arguments.case)
    result = solve_forward_equilibrium(case)
    output = write_forward_outputs(
        result,
        arguments.output,
        overwrite=arguments.overwrite,
    )
    summary = {
        "case_id": case.case_id,
        "output": str(output),
        "success": result.success,
        "status": result.status,
        "condition_number": result.pf_solution.condition_number,
        "maximum_matching_error": result.matching_validation.maximum_error_hat,
        "lcfs_flux_error": result.lcfs_validation.maximum_error_hat,
        "elapsed_time_s": result.elapsed_time_s,
        "warnings": result.warnings,
        "errors": result.errors,
    }
    print(json.dumps(summary, indent=2))
    return 0 if result.success else 2


if __name__ == "__main__":
    raise SystemExit(main())
