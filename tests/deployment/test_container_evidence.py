from __future__ import annotations

import json
from pathlib import Path

import pytest

from deployment.container_evidence import (
    DEFAULT_APP_IMAGE,
    DEFAULT_APP_IMAGE_ID,
    DEFAULT_BUILD_COMMIT,
    DEFAULT_CONNECTOR_IMAGE,
    DEFAULT_CONNECTOR_IMAGE_ID,
    DEFAULT_PROJECT,
    ContainerEvidenceError,
    evaluate_containers,
    write_evidence,
)


def _container(service: str) -> dict:
    connector = service == "cloudflared"
    worker = service == "worker"
    image = DEFAULT_CONNECTOR_IMAGE if connector else DEFAULT_APP_IMAGE
    image_id = DEFAULT_CONNECTOR_IMAGE_ID if connector else DEFAULT_APP_IMAGE_ID
    networks = {}
    if not worker:
        networks[f"{DEFAULT_PROJECT}_origin_net"] = {}
    if connector:
        networks[f"{DEFAULT_PROJECT}_edge_net"] = {}
    state = {"Running": True, "Restarting": False}
    if service == "api":
        state["Health"] = {"Status": "healthy"}
    mounts = []
    if connector:
        mounts = [
            {
                "Destination": "/run/secrets/tunnel.token",
                "RW": False,
                "Source": "/must-not-be-projected/tunnel.token",
            }
        ]
    return {
        "Id": f"{service}-container-id",
        "Image": image_id,
        "Config": {
            "Image": image,
            "User": "65532:65532" if connector else "10001:10001",
            "Env": [
                f"OFL_BUILD_GIT_COMMIT={DEFAULT_BUILD_COMMIT}",
                "OFL_ALLOWED_ORIGINS=https://build.openfusionlab.pages.dev",
                "OPENFUSIONLAB_PROTECTED_PASSWORD=must-never-be-projected",
            ],
            "Labels": {
                "com.docker.compose.project": DEFAULT_PROJECT,
                "com.docker.compose.service": service,
            },
        },
        "State": state,
        "HostConfig": {
            "PortBindings": {},
            "NetworkMode": "none" if worker else "bridge",
            "ReadonlyRootfs": True,
            "CapDrop": ["ALL"],
            "SecurityOpt": ["no-new-privileges"],
        },
        "NetworkSettings": {"Ports": {}, "Networks": networks},
        "Mounts": mounts,
    }


def _evaluate(containers: list[dict]) -> dict:
    return evaluate_containers(
        containers,
        project=DEFAULT_PROJECT,
        app_image=DEFAULT_APP_IMAGE,
        app_image_id=DEFAULT_APP_IMAGE_ID,
        build_commit=DEFAULT_BUILD_COMMIT,
        connector_image=DEFAULT_CONNECTOR_IMAGE,
        connector_image_id=DEFAULT_CONNECTOR_IMAGE_ID,
    )


def test_evidence_accepts_only_exact_isolated_production_topology(tmp_path: Path) -> None:
    evidence = _evaluate(
        [_container("api"), _container("worker"), _container("cloudflared")]
    )
    assert evidence["success"] is True
    assert all(evidence["checks"].values())
    assert evidence["allowed_origins"] == [
        "https://build.openfusionlab.pages.dev"
    ]
    encoded = json.dumps(evidence)
    assert "must-never-be-projected" not in encoded
    assert "/must-not-be-projected" not in encoded

    target = tmp_path / "private" / "container-evidence.json"
    write_evidence(target, evidence)
    assert target.stat().st_mode & 0o777 == 0o600
    assert target.parent.stat().st_mode & 0o777 == 0o700


def test_evidence_rejects_api_host_port() -> None:
    api = _container("api")
    api["HostConfig"]["PortBindings"] = {
        "8000/tcp": [{"HostIp": "0.0.0.0", "HostPort": "8000"}]
    }
    with pytest.raises(ContainerEvidenceError, match="api_no_public_ports"):
        _evaluate([api, _container("worker"), _container("cloudflared")])


def test_evidence_rejects_worker_network_access() -> None:
    worker = _container("worker")
    worker["HostConfig"]["NetworkMode"] = f"{DEFAULT_PROJECT}_origin_net"
    worker["NetworkSettings"]["Networks"] = {
        f"{DEFAULT_PROJECT}_origin_net": {}
    }
    with pytest.raises(ContainerEvidenceError, match="worker_network_none"):
        _evaluate([_container("api"), worker, _container("cloudflared")])


def test_evidence_rejects_connector_with_extra_mount() -> None:
    connector = _container("cloudflared")
    connector["Mounts"].append(
        {"Destination": "/var/lib/openfusionlab", "RW": False}
    )
    with pytest.raises(ContainerEvidenceError, match="connector_token_only_mount"):
        _evaluate([_container("api"), _container("worker"), connector])


def test_evidence_rejects_unexpected_project_container() -> None:
    extra = _container("api")
    extra["Config"]["Labels"]["com.docker.compose.service"] = "debug-shell"
    with pytest.raises(ContainerEvidenceError, match="exactly api, worker"):
        _evaluate(
            [_container("api"), _container("worker"), _container("cloudflared"), extra]
        )
