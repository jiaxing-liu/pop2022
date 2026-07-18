from __future__ import annotations

from copy import deepcopy
import csv
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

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


def _request(
    capability,
    preset_id: str = "symmetric_baseline",
    *,
    experimental_geqdsk: bool = False,
) -> dict:
    mapping = capability.to_mapping()
    preset = next(
        item
        for item in mapping["presets"]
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
                        "group_id": item["group_id"],
                        "R_hat": item["R_hat"],
                        "Z_hat": item["Z_hat"],
                    }
                    for item in preset["filaments"]
                ],
            },
            "numerics": {
                "matching_point_count": preset["numerics"]["matching_point_count"],
                "matching_eta": preset["numerics"]["matching_eta"],
            },
            "export": {
                "experimental_geqdsk": experimental_geqdsk,
                "physical_export": (
                    deepcopy(mapping["experimental_geqdsk"]["defaults"])
                    if experimental_geqdsk
                    else None
                ),
            },
        },
    }


def _experimental_request(capability, preset_id: str = "symmetric_baseline") -> dict:
    request = _request(capability, preset_id)
    request["operation"] = "experimental_exact"
    request["request_id"] = f"experimental-{preset_id}"
    payload = request["payload"]
    payload.pop("export")
    group_ids = list(dict.fromkeys(
        item["group_id"] for item in payload["design"]["filaments"]
    ))
    payload["delta_currents_hat"] = {group_id: 0.0 for group_id in group_ids}
    return request


def test_target_design_capability_publishes_four_tracked_presets() -> None:
    capability = load_target_design_capability(ROOT)
    mapping = capability.to_mapping()

    assert tuple(item["preset_id"] for item in mapping["presets"]) == PRESET_IDS
    assert mapping["operation"] == "forward"
    assert mapping["execution"] == "asynchronous_server_python_kernel"
    assert mapping["contract_version"] == "1.3.0"
    assert mapping["truth"] == {
        "is_equilibrium": True,
        "qualification_status": "numerically_validated_forward_only",
        "geqdsk_export_allowed": False,
        "free_boundary_qualified": False,
    }
    assert mapping["experimental_geqdsk"]["available"] is True
    assert mapping["experimental_geqdsk"]["requested_by_default"] is False
    assert mapping["experimental_geqdsk"]["production_ready"] is False
    assert len(mapping["experimental_geqdsk"]["template_physical_config_sha256"]) == 64
    assert mapping["experimental_geqdsk"]["frozen"]["two_pi_convention"] == (
        "psi_equals_poloidal_flux_over_2pi"
    )
    assert mapping["experimental_geqdsk"]["scale_modes"] == [
        "reference_field", "target_plasma_current"
    ]
    assert mapping["editable_ranges"]["matching_point_count_max"] == 200
    assert all(
        "demonstration" not in limitation.lower()
        for limitation in mapping["experimental_geqdsk"]["limitations"]
    )
    for preset in capability.presets:
        assert len(preset.preset_sha256) == 64
        assert preset.preset_sha256 == __import__("hashlib").sha256(
            preset.path.read_bytes()
        ).hexdigest()
        published = next(
            item for item in mapping["presets"]
            if item["preset_id"] == preset.preset_id
        )
        expected_minimum = (
            2 * len(preset.case["coils"]["current_groups"])
            if preset.symmetric
            else len(preset.case["coils"]["current_groups"])
        )
        assert published["numerics"]["matching_point_count_min"] == expected_minimum


def test_matching_minimum_rejects_mirrored_aliasing_but_keeps_asymmetric_square(
    tmp_path: Path,
) -> None:
    capability = load_target_design_capability(ROOT)
    symmetric = _request(capability, "symmetric_baseline")
    symmetric["payload"]["numerics"]["matching_point_count"] = 7
    with pytest.raises(TargetDesignError, match="published range"):
        capability.reconstruct_kernel_request(symmetric)

    asymmetric = _request(capability, "asymmetric_baseline")
    asymmetric["payload"]["numerics"]["matching_point_count"] = 14
    response = KernelFacade(repository=ROOT).execute(
        capability.reconstruct_kernel_request(asymmetric),
        artifact_directory=tmp_path / "asymmetric-square",
    )
    assert response.success, response.errors
    assert tuple(response.data["numerics"]["response_matrix_shape"]) == (14, 14)
    assert response.data["numerics"]["pf_method"] == (
        "numpy_solve_with_svd_diagnostics"
    )
    assert response.data["numerics"]["coefficient_matrix_rank"] == 7


def test_target_design_geqdsk_python_identity_certificate_matches_config() -> None:
    identity = json.loads(
        (
            ROOT
            / "reference/expected_outputs/target_design_geqdsk_physical_config.identity.json"
        ).read_text(encoding="utf-8")
    )
    capability = load_target_design_capability(ROOT).to_mapping()
    published = capability["experimental_geqdsk"]

    assert identity == {
        "format": "openfusionlab_python_canonical_config_identity",
        "format_version": "1.0.0",
        "canonicalization": "python_json_sort_keys_compact",
        "source": "reference/inputs/target_design_geqdsk_physical_scale.json",
        "physical_config_sha256": published["template_physical_config_sha256"],
    }
    assert identity["physical_config_sha256"] == hashlib.sha256(
        canonical_json_bytes(json.loads(
            (ROOT / "reference/inputs/target_design_geqdsk_physical_scale.json").read_text()
        ))
    ).hexdigest()


@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_compact_design_reconstructs_a_kernel_validated_case(preset_id: str) -> None:
    capability = load_target_design_capability(ROOT)
    compact = _request(capability, preset_id)

    reconstructed = capability.reconstruct_kernel_request(compact)
    parsed = KernelRequest.from_mapping(reconstructed)

    assert parsed.operation == "forward"
    assert reconstructed["contract_version"] == "1.0.0"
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
    assert "physical_config" not in reconstructed["payload"]
    assert "physical_export" not in reconstructed["payload"]


def test_dynamic_mirrored_and_independent_topologies_reconstruct_deterministically() -> None:
    capability = load_target_design_capability(ROOT)

    mirrored = _request(capability)
    design = mirrored["payload"]["design"]
    design["filaments"].extend([
        {"id": "PF8U", "group_id": "PF8_pair", "R_hat": 0.58, "Z_hat": 0.72},
        {"id": "PF8L", "group_id": "PF8_pair", "R_hat": 0.58, "Z_hat": -0.72},
    ])
    mirrored["payload"]["numerics"]["matching_point_count"] = 100
    case = capability.reconstruct_kernel_request(mirrored)["payload"]["case"]
    assert case["coils"]["current_groups"][-1] == {
        "id": "PF8_pair",
        "members": [
            {"filament_id": "PF8U", "multiplier": 1.0},
            {"filament_id": "PF8L", "multiplier": 1.0},
        ],
    }
    assert case["geometry"]["matching_point_count"] == 100
    reordered = deepcopy(mirrored)
    reordered["payload"]["design"]["filaments"].reverse()
    assert capability.reconstruct_kernel_request(reordered)["payload"]["case"] == case

    independent = _request(capability, "asymmetric_baseline")
    independent["payload"]["design"]["filaments"].append(
        {"id": "PF15U", "group_id": "PF15U", "R_hat": 0.57, "Z_hat": 0.82}
    )
    independent["payload"]["numerics"]["matching_point_count"] = 100
    case = capability.reconstruct_kernel_request(independent)["payload"]["case"]
    assert case["coils"]["current_groups"][-1] == {
        "id": "PF15U", "members": [{"filament_id": "PF15U"}]
    }


def test_real_dynamic_mirrored_pair_reaches_the_python_forward_kernel(
    tmp_path: Path,
) -> None:
    capability = load_target_design_capability(ROOT)
    request = _request(capability)
    request["payload"]["design"]["filaments"].extend(
        [
            {
                "id": "PF8U",
                "group_id": "PF8_pair",
                "R_hat": 0.58,
                "Z_hat": 0.72,
            },
            {
                "id": "PF8L",
                "group_id": "PF8_pair",
                "R_hat": 0.58,
                "Z_hat": -0.72,
            },
        ]
    )
    kernel_request = capability.reconstruct_kernel_request(request)
    response = KernelFacade(repository=ROOT).execute(
        kernel_request,
        artifact_directory=tmp_path / "dynamic-forward",
    )

    assert response.success, response.errors
    assert response.data["numerics"]["coil_unknown_count"] == 8
    assert response.data["diagnostics"]["matrix_rank"] == 8
    assert tuple(response.data["numerics"]["response_matrix_shape"]) == (100, 8)
    assert response.data["response_baseline"]["available"] is True
    assert response.data["response_baseline"]["group_ids"][-1] == "PF8_pair"
    assert set(response.data["pf_currents_hat"]) == set(
        response.data["response_baseline"]["group_ids"]
    )


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (
            lambda request: request["payload"]["design"]["filaments"].pop(),
            "complete U/L pairs",
        ),
        (
            lambda request: request["payload"]["design"]["filaments"][0].update(
                group_id="forged"
            ),
            "exactly one deterministic U/L pair",
        ),
        (
            lambda request: request["payload"]["design"]["filaments"].extend(
                item
                for index in range(20, 31)
                for item in (
                    {"id": f"PF{index}U", "group_id": f"PF{index}_pair", "R_hat": 0.56 + index * 0.001, "Z_hat": 0.4 + index * 0.005},
                    {"id": f"PF{index}L", "group_id": f"PF{index}_pair", "R_hat": 0.56 + index * 0.001, "Z_hat": -(0.4 + index * 0.005)},
                )
            ),
            "filament count|current-group count",
        ),
    ],
)
def test_dynamic_topology_rejects_orphans_forged_groups_and_limits(mutation, message) -> None:
    capability = load_target_design_capability(ROOT)
    request = _request(capability)
    mutation(request)
    with pytest.raises(TargetDesignError, match=message):
        capability.reconstruct_kernel_request(request)


def test_experimental_exact_reconstruction_binds_topology_and_current_order() -> None:
    capability = load_target_design_capability(ROOT)
    compact = _experimental_request(capability)
    reconstructed = capability.reconstruct_experimental_kernel_request(compact)
    parsed = KernelRequest.from_mapping(reconstructed)
    expected = [
        group["id"]
        for group in reconstructed["payload"]["case"]["coils"]["current_groups"]
    ]
    assert parsed.operation == "experimental_exact"
    assert list(reconstructed["payload"]["delta_currents_hat"]) == expected

    compact["payload"]["delta_currents_hat"].pop(expected[-1])
    with pytest.raises(TargetDesignError, match="differ"):
        capability.reconstruct_experimental_kernel_request(compact)

    compact = _experimental_request(capability)
    compact["payload"]["delta_currents_hat"][expected[0]] = 1000.01
    with pytest.raises(TargetDesignError, match="admission bound"):
        capability.reconstruct_experimental_kernel_request(compact)


def test_experimental_geqdsk_request_is_explicit_and_hash_bound() -> None:
    capability = load_target_design_capability(ROOT)
    compact = _request(capability, experimental_geqdsk=True)

    reconstructed = capability.reconstruct_kernel_request(compact)
    parsed = KernelRequest.from_mapping(reconstructed)

    assert parsed.operation == "forward"
    assert reconstructed["payload"]["physical_export"] == capability.to_mapping()[
        "experimental_geqdsk"
    ]["defaults"]
    assert reconstructed["payload"]["physical_export"]["scale_mode"] == "reference_field"

    compact["payload"]["export"]["physical_export"] = None
    with pytest.raises(TargetDesignError, match="must be an object"):
        capability.reconstruct_kernel_request(compact)


def test_failed_requested_geqdsk_is_atomic_and_has_no_stale_result(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    capability = load_target_design_capability(ROOT)
    request = capability.reconstruct_kernel_request(
        _request(capability, experimental_geqdsk=True)
    )
    monkeypatch.setattr(
        "solver.kernel.backend.build_geqdsk",
        lambda *_args, **_kwargs: SimpleNamespace(
            success=False,
            status="failed_validation",
            errors=("injected experimental GEQDSK validation failure",),
            warnings=(),
        ),
    )
    destination = tmp_path / "must-not-exist"

    response = KernelFacade(repository=ROOT).execute(
        request,
        artifact_directory=destination,
    )

    assert response.success is False
    assert response.status == "failed_validation"
    assert response.data == {}
    assert response.artifacts == ()
    assert response.artifact_manifest_sha256 is None
    assert response.truth == {
        "is_equilibrium": False,
        "geqdsk_export_allowed": False,
        "qualification_status": "failed",
    }
    assert not destination.exists()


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
            "unique|deterministic",
        ),
        (
            lambda request: request["payload"]["export"].update(
                physical_export={}
            ),
            "must be null",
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
async def test_experimental_exact_is_admitted_only_after_server_reconstruction(
    client,
) -> None:
    csrf = await login(client)
    compact = _experimental_request(client.app.state.target_design_capability)
    response = await client.post(
        "/v1/jobs",
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": csrf,
            "Idempotency-Key": "experimental-exact-admission-key",
        },
        json=compact,
    )
    assert response.status_code == 201, response.text
    job = response.json()["job"]
    assert job["kind"] == "experimental_exact"
    connection = client.app.state.database.connect()
    try:
        stored = json.loads(connection.execute(
            "SELECT request_json FROM jobs WHERE id=?", (job["id"],)
        ).fetchone()[0])
    finally:
        connection.close()
    assert stored["contract_version"] == "1.0.0"
    assert stored["operation"] == "experimental_exact"
    assert "case" in stored["payload"]
    assert "preset_sha256" not in stored["payload"]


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

    reordered = response.to_mapping()
    explicit_groups = list(reversed(reordered["data"]["response_baseline"]["group_ids"]))
    current_by_group = reordered["data"]["pf_currents_hat"]
    scale_by_group = dict(
        zip(
            reordered["data"]["response_baseline"]["group_ids"],
            reordered["data"]["response_baseline"]["per_group_scale_hat"],
            strict=True,
        )
    )
    reordered["data"]["response_baseline"]["group_ids"] = explicit_groups
    reordered["data"]["response_baseline"]["baseline_currents_hat"] = [
        current_by_group[group] for group in explicit_groups
    ]
    reordered["data"]["response_baseline"]["per_group_scale_hat"] = [
        scale_by_group[group] for group in explicit_groups
    ]
    response_path.write_bytes(canonical_json_bytes(reordered))
    reordered_validated, _ = load_and_validate_response(
        response_path,
        settings=settings,
        expected_operation="forward",
        expected_request_sha256=response.request_sha256,
    )
    assert reordered_validated["data"]["response_baseline"]["group_ids"] == explicit_groups

    tampered = response.to_mapping()
    tampered["data"]["response_baseline"]["baseline_currents_hat"][0] += 1.0
    response_path.write_bytes(canonical_json_bytes(tampered))
    with pytest.raises(ArtifactIntegrityError, match="response baseline identity"):
        load_and_validate_response(
            response_path,
            settings=settings,
            expected_operation="forward",
            expected_request_sha256=response.request_sha256,
        )

    tampered = response.to_mapping()
    tampered["provenance"]["physical_config_sha256"] = "0" * 64
    response_path.write_bytes(canonical_json_bytes(tampered))
    with pytest.raises(ArtifactIntegrityError, match="unrequested experimental"):
        load_and_validate_response(
            response_path,
            settings=settings,
            expected_operation="forward",
            expected_request_sha256=response.request_sha256,
        )

    tampered = response.to_mapping()
    tampered["artifacts"] = [
        item
        for item in tampered["artifacts"]
        if item["relative_path"] != "forward/coil_currents.csv"
    ]
    response_path.write_bytes(canonical_json_bytes(tampered))
    with pytest.raises(ArtifactIntegrityError, match="coil-current"):
        load_and_validate_response(
            response_path,
            settings=settings,
            expected_operation="forward",
            expected_request_sha256=response.request_sha256,
        )

    tampered = response.to_mapping()
    tampered["artifacts"].append(deepcopy(tampered["artifacts"][0]))
    response_path.write_bytes(canonical_json_bytes(tampered))
    with pytest.raises(ArtifactIntegrityError, match="duplicate artifact"):
        load_and_validate_response(
            response_path,
            settings=settings,
            expected_operation="forward",
            expected_request_sha256=response.request_sha256,
        )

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


@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_every_real_target_preset_preserves_current_group_membership(
    preset_id: str, tmp_path: Path
) -> None:
    capability = load_target_design_capability(ROOT)
    kernel_request = capability.reconstruct_kernel_request(
        _request(capability, preset_id)
    )
    response = KernelFacade(repository=ROOT).execute(
        kernel_request,
        artifact_directory=tmp_path / preset_id,
    )

    assert response.success, response.errors
    assert "physical_config_sha256" not in response.provenance
    preset = next(item for item in capability.presets if item.preset_id == preset_id)
    actual = set(response.data["pf_currents_hat"])
    expected = {str(group["id"]) for group in preset.case["coils"]["current_groups"]}
    assert actual == expected
    assert len(actual) == len(expected)

    canonical = json.loads(canonical_json_bytes(response.to_mapping()))
    assert set(canonical["data"]["pf_currents_hat"]) == expected
    if preset_id == "asymmetric_baseline":
        assert list(canonical["data"]["pf_currents_hat"]) != [
            str(group["id"]) for group in preset.case["coils"]["current_groups"]
        ]


@pytest.mark.parametrize("preset_id", PRESET_IDS)
def test_every_real_target_can_publish_experimental_geqdsk(
    preset_id: str,
    tmp_path: Path,
    settings,
) -> None:
    capability = load_target_design_capability(ROOT)
    kernel_request = capability.reconstruct_kernel_request(
        _request(
            capability,
            preset_id,
            experimental_geqdsk=True,
        )
    )
    bundle = tmp_path / f"{preset_id}-experimental"
    response = KernelFacade(repository=ROOT).execute(
        kernel_request,
        artifact_directory=bundle,
    )

    assert response.success, response.errors
    assert response.truth["geqdsk_export_allowed"] is False
    config_sha256 = response.provenance["physical_config_sha256"]
    assert len(config_sha256) == 64
    assert response.data["physical_export"]["physical_config_sha256"] == config_sha256
    physical_export = kernel_request["payload"]["physical_export"]
    physical_export_sha256 = hashlib.sha256(
        canonical_json_bytes(physical_export)
    ).hexdigest()
    assert response.provenance["physical_export_request_sha256"] == physical_export_sha256
    assert response.status == "success_with_warnings"
    paths = {item.relative_path for item in response.artifacts}
    assert {
        "forward/coil_currents.csv",
        "experimental_geqdsk/gfile",
        "experimental_geqdsk/gfile.metadata.json",
        "experimental_geqdsk/gfile.components.npz",
    } <= paths
    metadata = json.loads(
        (bundle / "experimental_geqdsk/gfile.metadata.json").read_text(
            encoding="utf-8"
        )
    )
    assert metadata["success"] is True
    assert metadata["production_ready"] is False
    assert metadata["status"] == "experimental_unvalidated"
    assert metadata["source_result_path"] is None
    assert metadata["flux_convention"] == "poloidal_flux_wb_per_rad"
    assert metadata["two_pi_convention"] == "psi_equals_poloidal_flux_over_2pi"
    assert metadata["gfile_fields"]["NW"] == 65
    assert metadata["gfile_fields"]["NH"] == 67

    response_path = tmp_path / f"{preset_id}-response.json"
    response_path.write_bytes(canonical_json_bytes(response.to_mapping()))
    validated, _ = load_and_validate_response(
        response_path,
        settings=settings,
        expected_operation="forward",
        expected_request_sha256=response.request_sha256,
        expected_forward_physical_export_request_sha256=physical_export_sha256,
    )
    assert validated["provenance"]["physical_config_sha256"] == config_sha256

    if preset_id == "asymmetric_baseline":
        tampered = response.to_mapping()
        tampered["provenance"]["physical_export_request_sha256"] = "0" * 64
        response_path.write_bytes(canonical_json_bytes(tampered))
        with pytest.raises(ArtifactIntegrityError, match="provenance"):
            load_and_validate_response(
                response_path,
                settings=settings,
                expected_operation="forward",
                expected_request_sha256=response.request_sha256,
                expected_forward_physical_export_request_sha256=physical_export_sha256,
            )
        tampered = response.to_mapping()
        tampered["artifacts"] = [
            item
            for item in tampered["artifacts"]
            if item["relative_path"] != "experimental_geqdsk/gfile.components.npz"
        ]
        response_path.write_bytes(canonical_json_bytes(tampered))
        with pytest.raises(ArtifactIntegrityError, match="artifact set"):
            load_and_validate_response(
                response_path,
                settings=settings,
                expected_operation="forward",
                expected_request_sha256=response.request_sha256,
                expected_forward_physical_export_request_sha256=physical_export_sha256,
            )

    if preset_id != "asymmetric_baseline":
        return

    pytest.importorskip("freeqdsk")
    pytest.importorskip("eqdsk")
    from scripts.validate_external_geqdsk import (
        compare_payloads,
        eqdsk_fields,
        freeqdsk_fields,
        internal_fields,
    )
    from solver.geqdsk.reader import read_geqdsk

    gfile = bundle / "experimental_geqdsk/gfile"
    internal = internal_fields(read_geqdsk(gfile))
    freeqdsk_comparison = compare_payloads(
        internal,
        freeqdsk_fields(gfile, cocos=3),
    )
    eqdsk_comparison = compare_payloads(internal, eqdsk_fields(gfile))
    assert freeqdsk_comparison["passed"], freeqdsk_comparison
    assert eqdsk_comparison["passed"], eqdsk_comparison


def test_target_current_scale_derives_field_and_never_overrides_current(
    tmp_path: Path,
) -> None:
    capability = load_target_design_capability(ROOT)
    compact = _request(capability, experimental_geqdsk=True)
    target_current = capability.to_mapping()["experimental_geqdsk"][
        "target_current_default_a"
    ]
    requested = compact["payload"]["export"]["physical_export"]
    requested["scale_mode"] = "target_plasma_current"
    requested["reference_magnetic_field_t"] = None
    requested["target_plasma_current_a"] = target_current
    kernel_request = capability.reconstruct_kernel_request(compact)

    assert "physical_config" not in kernel_request["payload"]
    response = KernelFacade(repository=ROOT).execute(
        kernel_request,
        artifact_directory=tmp_path / "target-current-experimental",
    )

    assert response.success, response.errors
    export = response.data["physical_export"]
    summary = export["request"]
    assert summary["scale_mode"] == "target_plasma_current"
    assert summary["target_plasma_current_a"] == pytest.approx(target_current)
    assert summary["calculated_plasma_current_a"] == pytest.approx(
        target_current, rel=1.0e-12, abs=1.0e-8
    )
    assert summary["current_target_relative_error"] <= 1.0e-12
    assert export["unit_conversion"]["reference_magnetic_field_t"] == pytest.approx(
        3.2, rel=1.0e-11
    )
    assert export["geqdsk"]["CURRENT_a"] == pytest.approx(
        summary["calculated_plasma_current_a"], rel=1.0e-8, abs=1.0e-4
    )
    assert all("demonstration" not in warning.lower() for warning in response.warnings)

    with (
        tmp_path
        / "target-current-experimental"
        / "forward"
        / "coil_currents.csv"
    ).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert {row["group_id"] for row in rows} == set(export["pf_currents_a"])
    for row in rows:
        assert float(row["current_a_if_scaled"]) == pytest.approx(
            export["pf_currents_a"][row["group_id"]],
            rel=1.0e-12,
            abs=1.0e-8,
        )
    frozen = response.data["numerics"]["frozen_configuration"]
    assert frozen["integration"]["quadrature"] == "nested_midpoint"
    assert frozen["solver"]["sympy_digits"] == 80
    assert frozen["geometry"]["lcfs_guide_eta"] == pytest.approx(1.0e-7)
