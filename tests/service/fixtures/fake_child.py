"""Subprocess fixture for supervisor attacks; never imported by production code."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from solver.kernel import KernelFacade, loads_strict
from solver.kernel.contracts import OperationOutcome


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--private-root", type=Path, required=True)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--mode", required=True)
    args = parser.parse_args()
    if args.mode == "sleep":
        time.sleep(60)
        return 0
    if args.mode == "crash":
        return 70
    request = loads_strict(args.request.read_bytes())
    golden_name = "exact-geqdsk-zero.golden.json" if request["operation"] == "exact_geqdsk" else "exact-zero.golden.json"
    golden = json.loads(
        (args.repository / "reference/expected_outputs/kernel_v1" / golden_name).read_text()
    )
    exact_data = {
        "case_id": "worker-fixture",
        "state_id": golden["provenance"]["state_id"],
        "group_ids": ["PF1_pair"],
        "currents_hat": [0.0],
        "source_parameters_hat": {"a_hat": 1.0, "b_hat": -1.0},
        "observables": {"axis_R_hat": 1.0},
        "critical_points": {
            "magnetic_axis": {
                "id": "axis",
                "classification": "minimum",
                "R_hat": 1.0,
                "Z_hat": 0.0,
                "psi_hat": 0.0,
                "gradient_norm": 0.0,
            },
            "x_points": [
                {
                    "id": "x0",
                    "classification": "saddle",
                    "R_hat": 0.95,
                    "Z_hat": 0.06,
                    "psi_hat": 0.1,
                    "gradient_norm": 0.0,
                }
            ],
            "limiting_x_point_index": 0,
        },
        "lcfs": {
            "orientation": "counter_clockwise",
            "points_hat": [[0.9, 0.0], [1.1, 0.0], [0.9, 0.0]],
            "psi_boundary_hat": 0.1,
        },
        "grid": {
            "axis_order": ["Z", "R"],
            "shape": [2, 3],
            "R_hat": [0.9, 1.0, 1.1],
            "Z_hat": [-0.1, 0.1],
            "psi_plasma_hat": [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
            "psi_coils_hat": [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
            "psi_total_hat": [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]],
        },
        "diagnostics": {
            "nonlinear_relative_update": 0.0,
            "pde_relative_residual": 0.0,
            "green_boundary_relative_residual": 0.0,
            "boundary_cache_relative_error": 0.0,
            "current_relative_error": 0.0,
            "plasma_current_hat": -0.1,
            "plasma_current_target_hat": -0.1,
        },
    }
    if request["operation"] == "exact_geqdsk":
        exact_data["geqdsk"] = golden["data"]["geqdsk"]

    class Backend:
        def execute(self, operation, payload):
            if args.mode == "scientific-failure":
                return OperationOutcome(
                    model=golden["model"],
                    success=False,
                    status="failed_validation",
                    is_equilibrium=False,
                    geqdsk_export_allowed=False,
                    qualification_status="failed",
                    provenance={},
                    data={},
                    errors=("injected scientific failure",),
                )

            def writer(root: Path) -> None:
                (root / "result.txt").write_text("verified fixture artifact\n")

            return OperationOutcome(
                model=golden["model"],
                success=True,
                status=golden["status"],
                is_equilibrium=golden["truth"]["is_equilibrium"],
                geqdsk_export_allowed=golden["truth"]["geqdsk_export_allowed"],
                qualification_status=golden["truth"]["qualification_status"],
                provenance=golden["provenance"],
                data=exact_data,
                warnings=tuple(golden["warnings"]),
                artifact_writer=writer,
            )

    bundle = args.private_root / "bundle"
    response = KernelFacade(backend=Backend()).execute(request, artifact_directory=bundle)
    response_path = args.private_root / "response.json"
    mapping = response.to_mapping()
    if args.mode == "identity-mismatch" and mapping["success"]:
        mapping["data"]["state_id"] = "0" * 64
    response_path.write_text(
        json.dumps(mapping, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    )
    if args.mode == "tamper" and bundle.exists():
        (bundle / "result.txt").write_text("tampered\n")
    return 0 if response.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
