from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

import pytest

from _service_helpers import ORIGIN, ROOT, login
from service.artifacts import ArtifactIntegrityError, load_and_validate_response
from service.design import (
    PRESET_IDS,
    TARGET_DESIGN_CONTRACT_VERSION,
    TargetDesignError,
    load_target_design_capability,
)
from solver.kernel import KernelRequest
from solver.kernel import KernelFacade
from solver.kernel.contracts import canonical_json_bytes


def _request(capability, preset_id: str = "symmetric_baseline") -> dict:
    preset = next(
        item
        for item in capability.to_mapping()["presets"]
        if item["preset_id"] == preset_id
    )
    return {
        "contract_version": TARGET_DESIGN_CONTRACT_VERSION,
        "request_id": f"target-{preset_id}",
        "operation": "forward",
        "payload": {
            "design": {
                "preset_id": preset_id,
                "preset_sha256": preset["preset_sha256"],
                "source": deepcopy(preset["source"]),
                "magnetic_axis": deepcopy(preset["magnetic_axis"]),
                "x_points": deepcopy(preset["x_points"]),
                "inner_midplane_R_hat": preset["inner_midplane_R_hat"],
                "outer_midplane_R_hat": preset["outer_midplane_R_hat"],
                "filaments": [
                    {
                        "id": item["id"],
                        "R_hat": item["R_hat"],
                        "Z_hat": item["Z_hat"],
                    }
                    for item in preset["filaments"]
                ],
            }
        },
    }


def test_target_design_capability_publishes_four_tracked_presets() -> None:
    capability = load_target_design_capability(ROOT)
    mapping = capability.to_mapping()

    assert tuple(item["preset_id"] for item in mapping["presets"]) == PRESET_IDS
    assert mapping["operation"] == "forward"
    assert mapping["execution"] == "asynchronous_server_python_kernel"
    assert mapping["truth"] == {
        "is_equilibrium": True,
        "qualification_status": "numerically_validated_forward_only",
        "geqdsk_export_allowed": False,
        "free_boundary_qualified": False,
    }
    for preset in capability.presets:
        assert len(preset.preset_sha256) == 64
        assert preset.preset_sha256 == __import__("hashlib").sha256(
            preset.path.read_bytes()
        ).hexdigest()


@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_compact_design_reconstructs_a_kernel_validated_case(preset_id: str) -> None:
    capability = load_target_design_capability(ROOT)
    compact = _request(capability, preset_id)

    reconstructed = capability.reconstruct_kernel_request(compact)
    parsed = KernelRequest.from_mapping(reconstructed)

    assert parsed.operation == "forward"
    assert reconstructed["request_id"] == compact["request_id"]
    case = reconstructed["payload"]["case"]
    trusted = json.loads(
        (ROOT / "reference/inputs" / f"{preset_id}.json").read_text()
    )
    assert case["geometry"] == trusted["geometry"]
    assert case["integration"] == trusted["integration"]
    assert case["output_grid"] == trusted["output_grid"]
    assert case["solver"] == trusted["solver"]
    assert case["shape"]["family"] == trusted["shape"]["family"]
    assert case["coils"]["current_groups"] == trusted["coils"]["current_groups"]


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (
            lambda request: request.update(unexpected=True),
            "unknown fields",
        ),
        (
            lambda request: request["payload"]["design"].update(
                preset_sha256="0" * 64
            ),
            "SHA-256",
        ),
        (
            lambda request: request["payload"]["design"]["source"].update(
                a_hat=True
            ),
            "finite number",
        ),
        (
            lambda request: request["payload"]["design"].update(
                geometry={"R_min_hat": 0.0}
            ),
            "unknown fields",
        ),
        (
            lambda request: request["payload"]["design"]["magnetic_axis"].update(
                Z_hat=0.01
            ),
            "must remain zero",
        ),
        (
            lambda request: request["payload"]["design"]["x_points"][1].update(
                R_hat=0.96
            ),
            "must remain mirrored",
        ),
        (
            lambda request: request["payload"]["design"]["filaments"][1].update(
                Z_hat=-0.47
            ),
            "must remain mirrored",
        ),
        (
            lambda request: request["payload"]["design"]["filaments"][0].update(
                R_hat=1.0, Z_hat=0.1
            ),
            "protected plasma envelope",
        ),
        (
            lambda request: request["payload"]["design"]["filaments"][0].update(
                id="PF2U"
            ),
            "IDs or order",
        ),
    ],
)
def test_target_design_rejects_boundary_bypass(mutation, message: str) -> None:
    capability = load_target_design_capability(ROOT)
    request = _request(capability)
    mutation(request)

    with pytest.raises(TargetDesignError, match=message):
        capability.reconstruct_kernel_request(request)


def test_asymmetric_preset_keeps_independent_geometry() -> None:
    capability = load_target_design_capability(ROOT)
    request = _request(capability, "asymmetric_baseline")
    design = request["payload"]["design"]
    design["magnetic_axis"]["Z_hat"] = 0.01
    design["x_points"][0] = {"R_hat": 0.96, "Z_hat": -0.07}
    design["filaments"][0]["R_hat"] += 0.01

    reconstructed = capability.reconstruct_kernel_request(request)

    assert reconstructed["payload"]["case"]["shape"]["magnetic_axis"]["Z_hat"] == 0.01


@pytest.mark.anyio
async def test_target_design_is_published_and_admitted_as_full_kernel_job(
    client, settings
) -> None:
    csrf = await login(client)
    capabilities = await client.get("/v1/capabilities", headers={"Origin": ORIGIN})
    assert capabilities.status_code == 200
    target = capabilities.json()["target_design"]
    assert [item["preset_id"] for item in target["presets"]] == list(PRESET_IDS)

    compact = _request(client.app.state.target_design_capability)
    response = await client.post(
        "/v1/jobs",
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": csrf,
            "Idempotency-Key": "target-design-baseline-key",
        },
        json=compact,
    )

    assert response.status_code == 201, response.text
    job = response.json()["job"]
    assert job["kind"] == "forward"
    connection = client.app.state.database.connect()
    try:
        stored = connection.execute(
            "SELECT request_json FROM jobs WHERE id=?", (job["id"],)
        ).fetchone()[0]
    finally:
        connection.close()
    kernel_request = json.loads(stored)
    assert kernel_request["operation"] == "forward"
    case = kernel_request["payload"]["case"]
    assert case["case_id"] == "symmetric_baseline"
    assert case["output_grid"]["NR"] > 0
    assert "output_grid" not in compact["payload"]["design"]


@pytest.mark.anyio
@pytest.mark.parametrize("body", [[], "forward", 1, None])
async def test_job_admission_rejects_non_object_json_without_server_error(
    client, body
) -> None:
    csrf = await login(client)
    response = await client.post(
        "/v1/jobs",
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": csrf,
            "Idempotency-Key": f"non-object-{type(body).__name__}-123456",
            "Content-Type": "application/json",
        },
        content=json.dumps(body),
    )

    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "invalid_request"


def test_real_forward_kernel_artifact_passes_service_truth_gate(
    settings, tmp_path: Path
) -> None:
    capability = load_target_design_capability(ROOT)
    kernel_request = capability.reconstruct_kernel_request(_request(capability))
    bundle = tmp_path / "bundle"
    response = KernelFacade(repository=ROOT).execute(
        kernel_request,
        artifact_directory=bundle,
    )
    assert response.success, response.errors
    response_path = tmp_path / "response.json"
    response_path.write_bytes(canonical_json_bytes(response.to_mapping()))

    validated, response_sha256 = load_and_validate_response(
        response_path,
        settings=settings,
        expected_operation="forward",
        expected_request_sha256=response.request_sha256,
    )

    assert validated["truth"]["geqdsk_export_allowed"] is False
    assert validated["data"]["case_id"] == "symmetric_baseline"
    assert len(response_sha256) == 64

    for status, warnings in (
        ("failed_numerics", []),
        ("success", ["hidden numerical warning"]),
        ("success_with_warnings", []),
    ):
        tampered = response.to_mapping()
        tampered["status"] = status
        tampered["warnings"] = warnings
        response_path.write_bytes(canonical_json_bytes(tampered))
        with pytest.raises(ArtifactIntegrityError, match="status and warnings"):
            load_and_validate_response(
                response_path,
                settings=settings,
                expected_operation="forward",
                expected_request_sha256=response.request_sha256,
            )

    tampered = response.to_mapping()
    tampered["provenance"]["input_sha256"] = "g" * 64
    response_path.write_bytes(canonical_json_bytes(tampered))
    with pytest.raises(ArtifactIntegrityError, match="schema mismatch|identity"):
        load_and_validate_response(
            response_path,
            settings=settings,
            expected_operation="forward",
            expected_request_sha256=response.request_sha256,
        )
