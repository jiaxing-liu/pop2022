from __future__ import annotations

import copy
import hashlib
import json
import math
from pathlib import Path
from typing import Any

import pytest
import jsonschema

from solver.kernel.golden import semantic_projection


ROOT = Path(__file__).resolve().parents[2]
REQUEST_ROOT = ROOT / "reference/inputs/kernel_v1"
GOLDEN_ROOT = ROOT / "reference/expected_outputs/kernel_v1_1_0"
RESPONSE_SCHEMA = json.loads(
    (ROOT / "reference/contracts/kernel/v1/kernel-response.schema.json").read_text(
        encoding="utf-8"
    )
)


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _equivalent(actual: Any, expected: Any) -> bool:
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


@pytest.fixture(scope="module")
def live_success_projections(prepared_kernel_facade, tmp_path_factory):
    output_root = tmp_path_factory.mktemp("kernel-golden-artifacts")
    projections: dict[str, dict[str, Any]] = {}
    for request_path in sorted(REQUEST_ROOT.glob("*.request.json")):
        request = _read(request_path)
        artifact_directory = None
        if request["operation"] == "exact_geqdsk":
            artifact_directory = output_root / "exact-geqdsk"
        response = prepared_kernel_facade.execute(
            request, artifact_directory=artifact_directory
        )
        assert response.success, response.errors
        jsonschema.validate(response.to_mapping(), RESPONSE_SCHEMA)
        projections[request_path.name.replace(".request.json", ".golden.json")] = (
            semantic_projection(response)
        )
    return projections


def test_success_goldens_match_live_kernel(live_success_projections) -> None:
    assert set(live_success_projections) == {
        "capabilities.golden.json",
        "forward.golden.json",
        "preview-zero.golden.json",
        "exact-zero.golden.json",
        "exact-geqdsk-zero.golden.json",
    }
    for name, actual in live_success_projections.items():
        expected = _read(GOLDEN_ROOT / name)
        assert _equivalent(actual, expected), name


def test_golden_request_hashes_are_independently_recomputed() -> None:
    for request_path in REQUEST_ROOT.glob("*.request.json"):
        request = _read(request_path)
        identity = {
            "contract_version": request["contract_version"],
            "operation": request["operation"],
            "payload": request["payload"],
        }
        expected_hash = hashlib.sha256(
            json.dumps(
                identity,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                allow_nan=False,
            ).encode("utf-8")
        ).hexdigest()
        golden = _read(
            GOLDEN_ROOT
            / request_path.name.replace(".request.json", ".golden.json")
        )
        assert golden["request_sha256"] == expected_hash


def test_named_failure_goldens_match_runtime(
    prepared_kernel_facade, domain_mapping
) -> None:
    exact = _read(REQUEST_ROOT / "exact-zero.request.json")

    outside = copy.deepcopy(exact)
    outside["request_id"] = "golden-outside-domain"
    group = domain_mapping["group_ids"][0]
    outside["payload"]["delta_currents_hat"][group] = (
        1.01
        * domain_mapping["normalized_radius"]
        * domain_mapping["per_group_scale_hat"][0]
    )
    mismatch = copy.deepcopy(exact)
    mismatch["request_id"] = "golden-certificate-mismatch"
    mismatch["payload"]["domain_certificate_id"] = "0" * 64
    version = _read(REQUEST_ROOT / "capabilities.request.json")
    version["contract_version"] = "2.0.0"

    cases = {
        "outside-domain.golden.json": outside,
        "certificate-mismatch.golden.json": mismatch,
        "version-mismatch.golden.json": version,
    }
    for name, request in cases.items():
        response = prepared_kernel_facade.execute(request)
        jsonschema.validate(response.to_mapping(), RESPONSE_SCHEMA)
        actual = semantic_projection(response)
        assert not actual["success"]
        assert _equivalent(actual, _read(GOLDEN_ROOT / name)), name
        assert actual["data"] == {}
        assert actual["artifacts"] == []


@pytest.mark.parametrize(
    "mutator",
    [
        lambda value: value["data"]["grid"]["shape"].reverse(),
        lambda value: value["data"]["grid"]["field_samples"]["psi_total_hat"].__setitem__(
            4,
            -value["data"]["grid"]["field_samples"]["psi_total_hat"][4],
        ),
        lambda value: value["conventions"].__setitem__("cocos", 11),
        lambda value: value["truth"].__setitem__("is_equilibrium", False),
        lambda value: value.__setitem__("contract_version", "1.0.1"),
    ],
    ids=("transpose", "flux-sign", "cocos", "truth", "version"),
)
def test_realistic_golden_mutations_are_detected(mutator) -> None:
    accepted = _read(GOLDEN_ROOT / "exact-zero.golden.json")
    mutated = copy.deepcopy(accepted)
    mutator(mutated)
    assert not _equivalent(mutated, accepted)
