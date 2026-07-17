#!/usr/bin/env python3
"""Generate or check deterministic Kernel v1 requests and semantic goldens."""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.kernel.facade import KernelFacade
from solver.kernel.golden import semantic_projection


DEFAULT_INPUT = ROOT / "reference/inputs/kernel_v1"
DEFAULT_OUTPUT = ROOT / "reference/expected_outputs/kernel_v1_1_0"


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _json_bytes(value: object) -> bytes:
    return (
        json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n"
    ).encode("utf-8")


def _requests() -> dict[str, dict]:
    case = _read(ROOT / "reference/inputs/symmetric_baseline.json")
    case.pop("validation", None)
    config = _read(ROOT / "reference/inputs/geqdsk_physical_scale.json")
    domain = _read(ROOT / "reference/expected_outputs/supported_current_domain.json")
    identity = {
        "domain_certificate_id": domain["certificate_id"],
        "exact_anchor_id": domain["exact_anchor_id"],
        "delta_currents_hat": {group: 0.0 for group in domain["group_ids"]},
    }
    return {
        "capabilities.request.json": {
            "contract_version": "1.0.0",
            "request_id": "golden-capabilities",
            "operation": "capabilities",
            "payload": {},
        },
        "forward.request.json": {
            "contract_version": "1.0.0",
            "request_id": "golden-forward",
            "operation": "forward",
            "payload": {"case": case},
        },
        "preview-zero.request.json": {
            "contract_version": "1.0.0",
            "request_id": "golden-preview-zero",
            "operation": "preview",
            "payload": identity | {"include_response_jacobian": False},
        },
        "exact-zero.request.json": {
            "contract_version": "1.0.0",
            "request_id": "golden-exact-zero",
            "operation": "exact",
            "payload": identity,
        },
        "exact-geqdsk-zero.request.json": {
            "contract_version": "1.0.0",
            "request_id": "golden-exact-geqdsk-zero",
            "operation": "exact_geqdsk",
            "payload": identity | {"physical_config": config},
        },
    }


def generate() -> tuple[dict[str, bytes], dict[str, bytes]]:
    requests = _requests()
    facade = KernelFacade(repository=ROOT)
    projections: dict[str, object] = {}
    with tempfile.TemporaryDirectory(prefix="openfusionlab-kernel-golden-") as temporary:
        for name, request in requests.items():
            output = None
            if request["operation"] == "exact_geqdsk":
                output = Path(temporary) / "exact-geqdsk"
            response = facade.execute(request, artifact_directory=output)
            if not response.success:
                raise RuntimeError(f"golden operation {name} failed: {response.errors}")
            projections[name.replace(".request.json", ".golden.json")] = (
                semantic_projection(response)
            )

        domain = _read(ROOT / "reference/expected_outputs/supported_current_domain.json")
        exact = copy.deepcopy(requests["exact-zero.request.json"])
        exact["request_id"] = "golden-outside-domain"
        exact["payload"]["delta_currents_hat"][domain["group_ids"][0]] = (
            1.01
            * domain["normalized_radius"]
            * domain["per_group_scale_hat"][0]
        )
        outside = facade.execute(exact)
        if outside.success or outside.status != "outside_qualified_current_domain":
            raise RuntimeError("outside-domain golden did not fail as required")
        projections["outside-domain.golden.json"] = semantic_projection(outside)

        mismatch = copy.deepcopy(requests["exact-zero.request.json"])
        mismatch["request_id"] = "golden-certificate-mismatch"
        mismatch["payload"]["domain_certificate_id"] = "0" * 64
        failed = facade.execute(mismatch)
        if failed.success or failed.status != "certificate_mismatch":
            raise RuntimeError("certificate-mismatch golden did not fail")
        projections["certificate-mismatch.golden.json"] = semantic_projection(failed)

        version = copy.deepcopy(requests["capabilities.request.json"])
        version["contract_version"] = "2.0.0"
        failed = facade.execute(version)
        if failed.success or failed.status != "unsupported_contract_version":
            raise RuntimeError("version-mismatch golden did not fail")
        projections["version-mismatch.golden.json"] = semantic_projection(failed)

    return (
        {name: _json_bytes(value) for name, value in requests.items()},
        {name: _json_bytes(value) for name, value in projections.items()},
    )


def _write_or_check(root: Path, values: dict[str, bytes], *, check: bool) -> None:
    if check:
        for name, content in values.items():
            path = root / name
            if not path.is_file() or path.read_bytes() != content:
                raise RuntimeError(f"Kernel golden is stale: {path}")
        extras = {path.name for path in root.iterdir() if path.is_file()} - set(values)
        if extras:
            raise RuntimeError(f"unexpected Kernel golden files: {sorted(extras)}")
        return
    root.mkdir(parents=True, exist_ok=True)
    for name, content in values.items():
        (root / name).write_bytes(content)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    requests, outputs = generate()
    _write_or_check(arguments.input, requests, check=arguments.check)
    _write_or_check(arguments.output, outputs, check=arguments.check)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
