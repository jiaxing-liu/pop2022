"""Command-line adapter for the transport-neutral OpenFusionLab Kernel."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

from solver.kernel.contracts import ContractError, failure_response, loads_strict
from solver.kernel.facade import KernelFacade
from solver.kernel.schema import write_contract_artifacts


REQUEST_ERROR_STATUSES = frozenset(
    {
        "invalid_request",
        "invalid_input",
        "unsupported_contract_version",
        "unsupported_operation",
        "artifact_output_required",
        "artifact_not_supported",
        "certificate_mismatch",
        "anchor_mismatch",
    }
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repository",
        type=Path,
        help="trusted repository root configured out of band (not request data)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    execute = subparsers.add_parser("execute", help="execute one strict request")
    execute.add_argument("--request", required=True, type=Path)
    execute.add_argument(
        "--artifacts",
        "--output",
        dest="artifacts",
        type=Path,
        help="fresh out-of-band artifact directory (--output is a compatibility alias)",
    )
    capability = subparsers.add_parser("capabilities", help="print Kernel capabilities")
    capability.add_argument("--request-id", default="capabilities")
    contracts = subparsers.add_parser("contracts", help="generate/check contract files")
    contracts.add_argument("--output", required=True, type=Path)
    contracts.add_argument("--check", action="store_true")
    return parser


def _print(response, *, error: bool = False) -> None:
    print(
        json.dumps(
            response.to_mapping(),
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False,
        ),
        file=sys.stderr if error else sys.stdout,
    )


def response_exit_code(response) -> int:
    if response.success:
        return 0
    return 2 if response.status in REQUEST_ERROR_STATUSES else 1


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    if arguments.command == "contracts":
        try:
            write_contract_artifacts(arguments.output, check=arguments.check)
        except Exception as error:
            print(str(error), file=sys.stderr)
            return 2
        return 0

    facade = KernelFacade(repository=arguments.repository)
    if arguments.command == "capabilities":
        response = facade.capabilities(request_id=arguments.request_id)
        _print(response, error=not response.success)
        return 0 if response.success else 2

    started = time.perf_counter()
    try:
        document = loads_strict(arguments.request.read_bytes())
    except (OSError, ContractError) as error:
        message = error.message if isinstance(error, ContractError) else str(error)
        response = failure_response(
            code=error.code if isinstance(error, ContractError) else "invalid_request",
            message=message,
            elapsed_time_s=time.perf_counter() - started,
        )
        _print(response, error=True)
        return 2
    response = facade.execute(document, artifact_directory=arguments.artifacts)
    _print(response, error=not response.success)
    return response_exit_code(response)


if __name__ == "__main__":
    raise SystemExit(main())
