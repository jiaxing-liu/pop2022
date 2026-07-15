from __future__ import annotations

import hashlib
import json

import pytest

from solver.kernel import ContractError, KernelFacade, KernelRequest, loads_strict
from solver.kernel.contracts import (
    CONTRACT_VERSION,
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
        conventions={},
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


def test_capabilities_freeze_single_kernel_and_conventions() -> None:
    response = KernelFacade().capabilities(request_id="caps")
    assert response.success
    assert response.data["scientific_kernel_count"] == 1
    assert response.data["browser_scientific_implementation"] is False
    assert response.conventions["cocos"] == 3
    assert response.conventions["array_order"]["internal"] == ["Z", "R"]
    assert response.conventions["two_pi"].startswith("no_extra_2pi")
