from __future__ import annotations

import copy
import json

import pytest

from solver.kernel.backend import KernelResources, ScientificBackend
from solver.kernel.facade import KernelFacade


@pytest.fixture(scope="session")
def product_case_mapping():
    value = json.loads(
        open("reference/inputs/symmetric_baseline.json", encoding="utf-8").read()
    )
    value.pop("validation", None)
    return value


@pytest.fixture(scope="session")
def physical_config_mapping():
    return json.loads(
        open("reference/inputs/geqdsk_physical_scale.json", encoding="utf-8").read()
    )


@pytest.fixture(scope="session")
def domain_mapping():
    return json.loads(
        open(
            "reference/expected_outputs/supported_current_domain.json",
            encoding="utf-8",
        ).read()
    )


@pytest.fixture(scope="session")
def prepared_kernel_backend(
    free_boundary_forward,
    free_boundary_invariant,
    free_boundary_solver,
    exact_free_boundary_anchor,
    exact_anchor_bridge,
):
    return ScientificBackend(
        KernelResources.defaults(),
        forward=free_boundary_forward,
        invariant=free_boundary_invariant,
        solver=free_boundary_solver,
        anchor=exact_free_boundary_anchor,
        bridge=exact_anchor_bridge,
    )


@pytest.fixture(scope="session")
def prepared_kernel_facade(prepared_kernel_backend):
    return KernelFacade(prepared_kernel_backend)


@pytest.fixture
def kernel_request_factory(domain_mapping):
    def make(operation: str, *, request_id: str = "test-request", **payload):
        if operation in {"preview", "exact", "exact_geqdsk"}:
            base = {
                "domain_certificate_id": domain_mapping["certificate_id"],
                "exact_anchor_id": domain_mapping["exact_anchor_id"],
                "delta_currents_hat": {
                    group: 0.0 for group in domain_mapping["group_ids"]
                },
            }
            base.update(payload)
            payload = base
        return {
            "contract_version": "1.0.0",
            "request_id": request_id,
            "operation": operation,
            "payload": copy.deepcopy(payload),
        }

    return make
