"""CLI for the explicitly non-equilibrium frozen-source PF preview."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from solver.response.anchor import load_anchor
from solver.response.model import FORMAT_VERSION, MODEL_ID, PreviewSettings
from solver.response.output import write_preview_error, write_preview_outputs
from solver.response.preview import FrozenSourcePreviewEngine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Evaluate a frozen-source PF field preview (not an equilibrium)."
    )
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument(
        "--skip-jacobian",
        action="store_true",
        help="omit the independently checked local response table",
    )
    return parser


def _load_request(path: Path) -> dict:
    def reject_constant(value: str):
        raise ValueError(f"nonstandard JSON constant is forbidden: {value}")

    try:
        document = json.loads(
            path.read_text(encoding="utf-8"), parse_constant=reject_constant
        )
    except (OSError, json.JSONDecodeError, ValueError) as error:
        raise ValueError(f"cannot read preview request: {error}") from error
    if not isinstance(document, dict):
        raise ValueError("preview request must be a JSON object")
    if document.get("model") != MODEL_ID:
        raise ValueError(f"preview request model must be {MODEL_ID}")
    version = str(document.get("format_version", ""))
    if version.split(".", 1)[0] != FORMAT_VERSION.split(".", 1)[0]:
        raise ValueError("unsupported preview request format version")
    if not isinstance(document.get("anchor_directory"), str):
        raise ValueError("preview request requires anchor_directory")
    if not isinstance(document.get("delta_currents_hat"), dict):
        raise ValueError("preview request requires delta_currents_hat object")
    return document


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    document: dict | None = None
    failure_status = "invalid_input"
    try:
        document = _load_request(arguments.request)
        settings = PreviewSettings.from_mapping(document.get("settings"))
        anchor_path = Path(document["anchor_directory"])
        if not anchor_path.is_absolute():
            anchor_path = Path.cwd() / anchor_path
        failure_status = "anchor_invalid"
        anchor = load_anchor(anchor_path)
        engine = FrozenSourcePreviewEngine(anchor, settings)
        result = engine.evaluate(document["delta_currents_hat"])
        jacobian = None
        if result.success and not arguments.skip_jacobian:
            jacobian = engine.response_jacobian()
            if not jacobian.success:
                result = engine.validation_failure(
                    result.delta_currents_hat,
                    jacobian.errors,
                )
    except Exception as error:
        prefix = str(error).split(":", 1)[0]
        stable_prefixes = {
            "invalid_input",
            "anchor_invalid",
            "nonfinite_response",
            "critical_root_failed",
            "critical_class_changed",
            "ambiguous_critical_assignment",
            "limiting_branch_changed",
            "no_closed_core",
            "no_separatrix_proxy",
            "unsupported_flux_orientation",
            "domain_contact",
            "conditioning_failure",
            "failed_validation",
        }
        if prefix in stable_prefixes:
            failure_status = prefix
        output = write_preview_error(
            error,
            arguments.output,
            status=failure_status,
            request_document=document,
            overwrite=arguments.overwrite,
        )
        summary = {
            "model": MODEL_ID,
            "is_equilibrium": False,
            "geqdsk_export_allowed": False,
            "output": str(output),
            "success": False,
            "status": failure_status,
            "warnings": [],
            "errors": [str(error)],
        }
        print(json.dumps(summary, indent=2, allow_nan=False))
        return 2
    output = write_preview_outputs(
        result,
        jacobian if result.success else None,
        arguments.output,
        request_document=document,
        overwrite=arguments.overwrite,
    )
    summary = {
        "model": MODEL_ID,
        "is_equilibrium": False,
        "geqdsk_export_allowed": False,
        "output": str(output),
        "success": result.success,
        "status": result.status,
        "warnings": list(result.warnings),
        "errors": list(result.errors),
    }
    print(json.dumps(summary, indent=2, allow_nan=False))
    return 0 if result.success else 2


if __name__ == "__main__":
    raise SystemExit(main())
