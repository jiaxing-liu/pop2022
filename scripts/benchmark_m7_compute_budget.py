#!/usr/bin/env python3
"""Measure the accepted M6 workload before any browser-core implementation.

This benchmark deliberately measures the existing scientific truth paths rather
than a mocked frontend.  It records one cold canonical forward/preview/exact
anchor run and one certified nonzero exact continuation on the reference grid.
"""

from __future__ import annotations

import argparse
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import resource
import sys
import tempfile
import time

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.domain import load_supported_domain
from solver.free_boundary.invariants import compute_anchor_current
from solver.free_boundary.nonlinear import FreeBoundarySolver
from solver.geqdsk.config import load_geqdsk_config
from solver.geqdsk.free_boundary import (
    build_free_boundary_geqdsk,
    write_free_boundary_geqdsk_outputs,
)
from solver.reference.forward_solver import solve_forward_equilibrium
from solver.reference.io import load_case
from solver.response.exact_anchor import exact_preview_anchor
from solver.response.preview import FrozenSourcePreviewEngine


DEFAULT_CASE = ROOT / "reference/inputs/symmetric_baseline.json"
DEFAULT_DOMAIN = ROOT / "reference/expected_outputs/supported_current_domain.json"
DEFAULT_OUTPUT = ROOT / "reference/expected_outputs/m7_compute_budget.json"
DEFAULT_CONFIG = ROOT / "reference/inputs/geqdsk_physical_scale.json"
DEFAULT_REPORT = ROOT / "reference/expected_outputs/free_boundary_m6_qualification.json"
DEFAULT_VALIDATION = (
    ROOT
    / "reference/expected_outputs/free_boundary_m6_geqdsk_validation/validation.json"
)


def _dependency_versions() -> dict[str, str | None]:
    result: dict[str, str | None] = {}
    for package in (
        "numpy",
        "scipy",
        "sympy",
        "matplotlib",
        "freeqdsk",
        "eqdsk",
    ):
        try:
            result[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            result[package] = None
    return result


def _peak_rss_bytes() -> int | None:
    value = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    # Linux returns KiB; macOS returns bytes.  CI benchmark records platform.
    return value * 1024 if sys.platform.startswith("linux") else value


def _measure(name: str, function):
    before = _peak_rss_bytes()
    started = time.perf_counter()
    result = function()
    elapsed = time.perf_counter() - started
    after = _peak_rss_bytes()
    return result, {
        "name": name,
        "wall_time_s": elapsed,
        "peak_rss_before_bytes": before,
        "peak_rss_after_bytes": after,
        "peak_rss_increment_bytes": None if before is None or after is None else max(0, after - before),
    }


def benchmark(
    case_path: Path,
    domain_path: Path,
    *,
    config_path: Path,
    qualification_report_path: Path,
    external_validation_path: Path,
    group_index: int,
    direction: float,
) -> dict:
    domain = load_supported_domain(domain_path)
    forward, forward_row = _measure(
        "analytic_forward_symmetric_baseline",
        lambda: solve_forward_equilibrium(load_case(case_path)),
    )
    if not forward.success:
        raise RuntimeError(f"forward failed: {forward.errors}")
    invariant, invariant_row = _measure("exact_current_invariant", lambda: compute_anchor_current(forward))
    if not invariant.success:
        raise RuntimeError(f"current invariant failed: {invariant.errors}")
    solver = FreeBoundarySolver(
        forward,
        invariant,
        axis_pressure_target_hat=0.00012338151786210893,
        boundary_pressure_hat=0.0,
        boundary_f_hat=1.0,
    )
    anchor, anchor_row = _measure("exact_free_boundary_anchor", solver.solve_anchor)
    if not anchor.success:
        raise RuntimeError(f"exact anchor failed: {anchor.errors}")
    domain.require_state(anchor)
    preview_anchor, preview_anchor_row = _measure(
        "exact_state_preview_anchor_build",
        lambda: exact_preview_anchor(solver, anchor, domain_path),
    )
    preview_engine, preview_prepare_row = _measure(
        "exact_state_frozen_source_preview_prepare",
        lambda: FrozenSourcePreviewEngine(preview_anchor),
    )
    preview, preview_row = _measure(
        "exact_state_frozen_source_preview_zero_delta",
        lambda: preview_engine.evaluate(np.zeros(len(preview_anchor.current_groups))),
    )
    if not preview.success:
        raise RuntimeError(f"preview failed: {preview.errors}")
    if not 0 <= group_index < len(anchor.group_ids) or not np.isfinite(direction) or direction == 0.0:
        raise ValueError("invalid endpoint group or direction")
    requested = np.array(anchor.currents_hat, copy=True)
    requested[group_index] += np.copysign(
        domain.normalized_radius * domain.per_group_scale_hat[group_index], direction
    )
    continuation, continuation_row = _measure(
        "exact_free_boundary_endpoint_continuation",
        lambda: continue_currents(solver, anchor, requested, supported_domain=domain),
    )
    if not continuation.success or continuation.final_state is None:
        raise RuntimeError(f"exact endpoint failed: {continuation.errors}")
    endpoint = continuation.final_state
    config = load_geqdsk_config(config_path)
    build, geqdsk_build_row = _measure(
        "exact_endpoint_geqdsk_build",
        lambda: build_free_boundary_geqdsk(endpoint, domain, config),
    )
    if not build.success or not build.production_ready:
        raise RuntimeError(f"exact GEQDSK build failed: {build.errors}")
    with tempfile.TemporaryDirectory(prefix="openfusionlab-m7-geqdsk-") as directory:
        export, geqdsk_write_row = _measure(
            "exact_endpoint_geqdsk_write",
            lambda: write_free_boundary_geqdsk_outputs(
                endpoint,
                domain,
                build,
                config,
                Path(directory) / "gfile",
                domain_certificate_path=domain_path,
                qualification_report_path=qualification_report_path,
                external_validation_path=external_validation_path,
            ),
        )
        if not export.success or not export.production_ready:
            raise RuntimeError(f"exact GEQDSK write failed: {export.status}")
        geqdsk_evidence = {
            "state_id": endpoint.state_id,
            "gfile_sha256": export.gfile_sha256,
            "production_ready": export.production_ready,
            "build_status": build.status,
            "write_status": export.status,
            "q_validation_status": build.q_profile.status,
            "external_compatibility_status": build.external_compatibility_status,
        }
    rows = (
        forward_row,
        invariant_row,
        anchor_row,
        preview_anchor_row,
        preview_prepare_row,
        preview_row,
        continuation_row,
        geqdsk_build_row,
        geqdsk_write_row,
    )
    return {
        "format_version": "1.0.0",
        "purpose": "pre_browser_deployment_decision",
        "model": domain.model,
        "success": True,
        "platform": {
            "python": sys.version,
            "platform": platform.platform(),
            "processor": platform.processor(),
            "pid": os.getpid(),
            "dependencies": _dependency_versions(),
        },
        "inputs": {
            "case": str(case_path),
            "domain_certificate": str(domain_path),
            "domain_certificate_id": domain.certificate_id,
            "exact_anchor_id": domain.exact_anchor_id,
            "grid": {"NR": len(anchor.R_hat), "NZ": len(anchor.Z_hat)},
            "endpoint": {
                "group_index": group_index,
                "group_id": anchor.group_ids[group_index],
                "direction": int(np.sign(direction)),
                "normalized_current_norm": domain.norm(continuation.final_state.currents_hat),
            },
        },
        "measurements": list(rows),
        "exact_preview": {
            "anchor_kind": preview_anchor.anchor_kind,
            "anchor_id": preview_anchor.anchor_id,
            "exact_state_id": preview_anchor.exact_state_id,
            "domain_certificate_id": preview_anchor.domain_certificate_id,
            "is_equilibrium": preview.is_equilibrium,
            "geqdsk_export_allowed": preview.geqdsk_export_allowed,
        },
        "exact_endpoint": {
            "state_id": endpoint.state_id,
            "continuation_attempts": len(continuation.attempts),
            "nonlinear_iterations": continuation.final_state.diagnostics.nonlinear_iterations,
        },
        "exact_geqdsk": geqdsk_evidence,
        "interpretation": {
            "preview_interaction": "preparation can be amortized; evaluate is the relevant per-change cost",
            "exact_interaction": "anchor and nonlinear endpoint continuation are scientific truth work, not suitable for unmeasured synchronous UI dragging",
            "deployment_decision_required_before_m8": False,
            "owner_decision": "single_python_kernel_on_local_containerized_server",
            "delivery_topology": "cloudflare_static_site_and_tunnel_to_campus_host",
            "browser_scientific_kernel_rewrite": False,
        },
    }


def _write(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=Path, default=DEFAULT_CASE)
    parser.add_argument("--domain", type=Path, default=DEFAULT_DOMAIN)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--qualification-report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--external-validation", type=Path, default=DEFAULT_VALIDATION)
    parser.add_argument("--group-index", type=int, default=3)
    parser.add_argument("--direction", type=float, default=-1.0)
    args = parser.parse_args()
    document = benchmark(
        args.case,
        args.domain,
        config_path=args.config,
        qualification_report_path=args.qualification_report,
        external_validation_path=args.external_validation,
        group_index=args.group_index,
        direction=args.direction,
    )
    _write(args.output, document)
    print(json.dumps(document, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
