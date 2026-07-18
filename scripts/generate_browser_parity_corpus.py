#!/usr/bin/env python3
"""Generate a full live-Kernel corpus for browser/service parity qualification."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import sys
import time

import jsonschema


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.generate_kernel_goldens import _requests
from solver.kernel import KERNEL_VERSION
from solver.kernel.facade import KernelFacade
from solver.kernel.golden import semantic_projection


DEFAULT_OUTPUT = ROOT / "output/browser_qualification/live-kernel"
GOLDEN_ROOT = ROOT / (
    "reference/expected_outputs/kernel_v" + KERNEL_VERSION.replace(".", "_")
)
SCHEMA_PATH = ROOT / "reference/contracts/kernel/v1/kernel-response.schema.json"
MARKER = ".openfusionlab-browser-parity-v1"


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _pretty_bytes(value: object) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _equivalent(actual, expected) -> bool:
    if isinstance(actual, bool) or isinstance(expected, bool):
        return type(actual) is type(expected) and actual == expected
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return math.isclose(float(actual), float(expected), rel_tol=5e-12, abs_tol=5e-14)
    if isinstance(actual, dict) and isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            _equivalent(actual[key], expected[key]) for key in actual
        )
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _equivalent(left, right) for left, right in zip(actual, expected, strict=True)
        )
    return type(actual) is type(expected) and actual == expected


def _failure_requests(requests: dict[str, dict]) -> dict[str, dict]:
    domain = _read(ROOT / "reference/expected_outputs/supported_current_domain.json")
    outside = copy.deepcopy(requests["exact-zero.request.json"])
    outside["request_id"] = "golden-outside-domain"
    group = domain["group_ids"][0]
    outside["payload"]["delta_currents_hat"][group] = (
        1.01 * domain["normalized_radius"] * domain["per_group_scale_hat"][0]
    )
    mismatch = copy.deepcopy(requests["exact-zero.request.json"])
    mismatch["request_id"] = "golden-certificate-mismatch"
    mismatch["payload"]["domain_certificate_id"] = "0" * 64
    version = copy.deepcopy(requests["capabilities.request.json"])
    version["contract_version"] = "2.0.0"
    return {
        "outside-domain": outside,
        "certificate-mismatch": mismatch,
        "version-mismatch": version,
    }


def _prepare_target(output: Path) -> Path:
    output = output.resolve()
    if output == ROOT or ROOT not in output.parents:
        raise ValueError("parity output must remain under this repository")
    if output.exists():
        marker = output / MARKER
        if not marker.is_file() or marker.read_text(encoding="utf-8") != "generated-only\n":
            raise ValueError("refusing to replace an unmarked parity output")
        shutil.rmtree(output)
    temporary = output.with_name(f".{output.name}.tmp-{os.getpid()}")
    if temporary.exists():
        raise FileExistsError(temporary)
    temporary.mkdir(parents=True)
    (temporary / MARKER).write_text("generated-only\n", encoding="utf-8")
    return temporary


def generate(output: Path) -> dict:
    temporary = _prepare_target(output)
    responses = temporary / "responses"
    bundles = temporary / "bundles"
    responses.mkdir()
    bundles.mkdir()
    schema = _read(SCHEMA_PATH)
    facade = KernelFacade(repository=ROOT)
    requests = _requests()
    cases: list[tuple[str, dict, bool]] = [
        (name.removesuffix(".request.json"), request, True)
        for name, request in sorted(requests.items())
    ]
    cases.extend((name, request, False) for name, request in _failure_requests(requests).items())
    entries = []
    started = time.perf_counter()
    try:
        for name, request, expect_success in cases:
            artifact_directory = None
            if expect_success and request["operation"] != "capabilities":
                artifact_directory = bundles / name
            response = facade.execute(request, artifact_directory=artifact_directory)
            if response.success is not expect_success:
                raise RuntimeError(f"unexpected success state for {name}: {response.status}")
            mapping = response.to_mapping()
            jsonschema.validate(mapping, schema)
            projection = semantic_projection(mapping)
            golden_path = GOLDEN_ROOT / f"{name}.golden.json"
            if not _equivalent(projection, _read(golden_path)):
                raise RuntimeError(f"live Kernel differs from frozen semantic golden: {name}")
            live_elapsed = float(mapping["elapsed_time_s"])
            mapping["elapsed_time_s"] = 0.0
            response_path = responses / f"{name}.response.json"
            response_path.write_bytes(_pretty_bytes(mapping))
            entries.append(
                {
                    "name": name,
                    "operation": mapping["operation"],
                    "success": mapping["success"],
                    "status": mapping["status"],
                    "response_path": response_path.relative_to(temporary).as_posix(),
                    "response_sha256": _sha256(response_path),
                    "response_size_bytes": response_path.stat().st_size,
                    "golden_path": golden_path.relative_to(ROOT).as_posix(),
                    "golden_sha256": _sha256(golden_path),
                    "live_elapsed_time_s": live_elapsed,
                    "bundle_path": None if artifact_directory is None else artifact_directory.relative_to(temporary).as_posix(),
                }
            )
        manifest = {
            "format": "openfusionlab_browser_parity_corpus",
            "format_version": "1.0.0",
            "kernel_version": KERNEL_VERSION,
            "normalization": "elapsed_time_s is set to 0.0 only in copied transport documents; live timings remain in this manifest",
            "schema_path": SCHEMA_PATH.relative_to(ROOT).as_posix(),
            "schema_sha256": _sha256(SCHEMA_PATH),
            "entries": entries,
            "generation_elapsed_time_s": time.perf_counter() - started,
        }
        manifest_path = temporary / "manifest.json"
        manifest_path.write_bytes(_pretty_bytes(manifest))
        output.parent.mkdir(parents=True, exist_ok=True)
        os.replace(temporary, output)
        return manifest
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    arguments = parser.parse_args()
    manifest = generate(arguments.output)
    print(
        json.dumps(
            {
                "success": True,
                "output": str(arguments.output),
                "entry_count": len(manifest["entries"]),
                "generation_elapsed_time_s": manifest["generation_elapsed_time_s"],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
