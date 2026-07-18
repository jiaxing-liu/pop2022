from __future__ import annotations

import hashlib
import json
from pathlib import Path
from dataclasses import replace

import pytest

from solver.kernel import ContractError, KernelFacade, KernelRequest, loads_strict
from solver.kernel.contracts import (
    CONTRACT_VERSION,
    CONVENTIONS,
    KERNEL_VERSION,
    KernelResponse,
)
from solver.kernel.migrations import migrate_request


def test_canonical_request_hash_excludes_request_id_and_matches_independent_json() -> None:
    first = {
        "contract_version": CONTRACT_VERSION,
        "request_id": "one",
        "operation": "capabilities",
        "payload": {},
    }
    second = dict(first, request_id="two")
    parsed = KernelRequest.from_mapping(first)
    assert parsed.request_sha256 == KernelRequest.from_mapping(second).request_sha256
    identity = {
        "contract_version": CONTRACT_VERSION,
        "operation": "capabilities",
        "payload": {},
    }
    expected = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    assert parsed.request_sha256 == expected


def test_strict_json_version_unknown_and_nonfinite_fail_without_data() -> None:
    with pytest.raises(ContractError, match="duplicate JSON key"):
        loads_strict('{"request_id":"a","request_id":"b"}')
    with pytest.raises(ContractError, match="nonstandard JSON constant"):
        loads_strict('{"value":NaN}')

    facade = KernelFacade()
    version = facade.execute(
        {
            "contract_version": "2.0.0",
            "request_id": "wrong-version",
            "operation": "capabilities",
            "payload": {},
        }
    )
    assert not version.success
    assert version.status == "unsupported_contract_version"
    assert version.request_id is None
    assert version.data == {}
    assert version.artifacts == ()
    assert not version.truth["is_equilibrium"]

    unknown = facade.execute(
        {
            "contract_version": CONTRACT_VERSION,
            "request_id": "unknown",
            "operation": "capabilities",
            "payload": {"typo": True},
        }
    )
    assert unknown.status == "invalid_request"
    assert not unknown.success

    nonfinite = facade.execute(
        {
            "contract_version": CONTRACT_VERSION,
            "request_id": "nan",
            "operation": "capabilities",
            "payload": {"value": float("nan")},
        }
    )
    assert nonfinite.status == "invalid_request"
    assert nonfinite.data == {}


def test_migration_registry_never_guesses() -> None:
    request = {
        "contract_version": CONTRACT_VERSION,
        "request_id": "migration",
        "operation": "capabilities",
        "payload": {},
    }
    assert migrate_request(request) == request
    with pytest.raises(ContractError, match="no reviewed migration"):
        migrate_request(dict(request, contract_version="0.9.0"))


def test_failed_response_class_rejects_stale_truth_data_or_artifacts() -> None:
    base = dict(
        contract_version=CONTRACT_VERSION,
        kernel_version=KERNEL_VERSION,
        request_id="failure",
        request_sha256="0" * 64,
        operation="exact",
        model="openfusionlab_kernel",
        success=False,
        status="failed_validation",
        truth={
            "is_equilibrium": False,
            "geqdsk_export_allowed": False,
            "qualification_status": "failed",
        },
        conventions=CONVENTIONS,
        provenance={},
        data={},
        artifacts=(),
        artifact_manifest_sha256=None,
        elapsed_time_s=0.0,
        warnings=(),
        errors=("failed",),
    )
    KernelResponse(**base)
    with pytest.raises(ValueError, match="stale/false-success"):
        KernelResponse(**(base | {"data": {"old": 1}}))
    with pytest.raises(ValueError, match="stale/false-success"):
        KernelResponse(
            **(
                base
                | {
                    "truth": {
                        "is_equilibrium": True,
                        "geqdsk_export_allowed": False,
                        "qualification_status": "failed",
                    }
                }
            )
        )


def test_request_response_and_conventions_are_recursively_immutable() -> None:
    request_document = json.loads(
        Path("reference/inputs/kernel_v1/exact-zero.request.json").read_text()
    )
    request = KernelRequest.from_mapping(request_document)
    group = next(iter(request.payload["delta_currents_hat"]))
    with pytest.raises(TypeError):
        request.payload["delta_currents_hat"][group] = 1.0

    failure = KernelFacade().execute(
        {
            "contract_version": CONTRACT_VERSION,
            "request_id": "immutable-failure",
            "operation": "capabilities",
            "payload": {"unexpected": True},
        }
    )
    with pytest.raises(TypeError):
        failure.data["stale"] = {"equilibrium": True}
    with pytest.raises(TypeError):
        failure.truth["is_equilibrium"] = True

    first = KernelFacade().capabilities(request_id="immutable-convention")
    with pytest.raises(TypeError):
        first.conventions["poloidal_field"]["B_R"] = "mutated"
    second = KernelFacade().capabilities(request_id="still-frozen")
    assert second.conventions["poloidal_field"]["B_R"] == "-(1/R)*dpsi/dZ"

    with pytest.raises(ValueError, match="must correlate"):
        replace(second, artifact_manifest_sha256="0" * 64)


@pytest.mark.parametrize(
    "request_name, mutate",
    [
        (
            "forward.request.json",
            lambda value: value["payload"]["case"]["geometry"].__setitem__(
                "matching_eta", "0.1"
            ),
        ),
        (
            "exact-zero.request.json",
            lambda value: value["payload"]["delta_currents_hat"].__setitem__(
                next(iter(value["payload"]["delta_currents_hat"])), "0.0"
            ),
        ),
        (
            "exact-zero.request.json",
            lambda value: value["payload"]["delta_currents_hat"].__setitem__(
                next(iter(value["payload"]["delta_currents_hat"])), False
            ),
        ),
        (
            "exact-geqdsk-zero.request.json",
            lambda value: value["payload"]["physical_config"].__setitem__(
                "reference_major_radius_m", "0.25"
            ),
        ),
    ],
    ids=("forward-string", "current-string", "current-bool", "config-string"),
)
def test_runtime_rejects_schema_invalid_numeric_types(request_name, mutate) -> None:
    request = json.loads(
        Path("reference/inputs/kernel_v1", request_name).read_text(encoding="utf-8")
    )
    mutate(request)
    with pytest.raises(ContractError, match="finite number"):
        KernelRequest.from_mapping(request)


def test_forward_optional_physical_config_uses_the_same_strict_schema() -> None:
    request = json.loads(
        Path("reference/inputs/kernel_v1/forward.request.json").read_text(
            encoding="utf-8"
        )
    )
    config = json.loads(
        Path("reference/inputs/target_design_geqdsk_physical_scale.json").read_text(
            encoding="utf-8"
        )
    )
    request["payload"]["physical_config"] = config
    parsed = KernelRequest.from_mapping(request)
    assert parsed.payload["physical_config"]["grid"]["NW"] == 65

    request["payload"]["physical_config"]["grid"]["NW"] = "65"
    with pytest.raises(ContractError, match="finite number"):
        KernelRequest.from_mapping(request)


def test_forward_optional_physical_config_requires_artifact_destination() -> None:
    class BackendMustNotRun:
        def execute(self, *_args, **_kwargs):
            raise AssertionError("backend must not run without an artifact destination")

    request = json.loads(
        Path("reference/inputs/kernel_v1/forward.request.json").read_text(
            encoding="utf-8"
        )
    )
    request["payload"]["physical_config"] = json.loads(
        Path("reference/inputs/target_design_geqdsk_physical_scale.json").read_text(
            encoding="utf-8"
        )
    )

    response = KernelFacade(BackendMustNotRun()).execute(request)

    assert response.success is False
    assert response.status == "artifact_output_required"
    assert response.data == {}
    assert response.artifacts == ()
    assert response.artifact_manifest_sha256 is None


def test_capabilities_freeze_single_kernel_and_conventions() -> None:
    response = KernelFacade().capabilities(request_id="caps")
    assert response.success
    assert response.data["scientific_kernel_count"] == 1
    assert response.data["browser_scientific_implementation"] is False
    assert response.conventions["cocos"] == 3
    assert response.conventions["array_order"]["internal"] == ("Z", "R")
    assert response.conventions["two_pi"].startswith("no_extra_2pi")
    assert "experimental_exact" in response.data["operations"]
    assert response.data["operations"]["experimental_exact"]["production_qualified"] is False
    assert response.data["operations"]["experimental_exact"]["artifact_output_required"] is True


def test_experimental_exact_contract_is_closed_topology_bound_and_bounded() -> None:
    forward = json.loads(
        Path("reference/inputs/kernel_v1/forward.request.json").read_text(
            encoding="utf-8"
        )
    )
    case = forward["payload"]["case"]
    groups = [group["id"] for group in case["coils"]["current_groups"]]
    request = {
        "contract_version": CONTRACT_VERSION,
        "request_id": "experimental-contract",
        "operation": "experimental_exact",
        "payload": {
            "case": case,
            "delta_currents_hat": {group: 0.0 for group in groups},
        },
    }
    parsed = KernelRequest.from_mapping(request)
    assert parsed.operation == "experimental_exact"
    assert tuple(parsed.payload["delta_currents_hat"]) == tuple(groups)

    request["payload"]["delta_currents_hat"][groups[0]] = 1000.01
    with pytest.raises(ContractError, match="absolute admission bound"):
        KernelRequest.from_mapping(request)

    request["payload"]["delta_currents_hat"][groups[0]] = 0.0
    request["payload"]["unexpected"] = True
    with pytest.raises(ContractError, match="unknown fields"):
        KernelRequest.from_mapping(request)
