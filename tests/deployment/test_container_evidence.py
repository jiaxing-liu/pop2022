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
    inspect_secret_mount_metadata,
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
    if service == "api":
        mounts = [
            {"Type": "bind", "Destination": "/var/lib/openfusionlab/db", "RW": True, "Source": "/private/db"},
            {"Type": "bind", "Destination": "/var/lib/openfusionlab/artifacts", "RW": False, "Source": "/private/artifacts"},
            {"Type": "bind", "Destination": "/run/openfusionlab/password.verifier", "RW": False, "Source": "/private/password.verifier"},
            {"Type": "bind", "Destination": "/run/openfusionlab/token.pepper", "RW": False, "Source": "/private/token.pepper"},
        ]
    elif worker:
        mounts = [
            {"Type": "bind", "Destination": "/var/lib/openfusionlab", "RW": True, "Source": "/private/data"}
        ]
    else:
        mounts = [
            {
                "Type": "bind",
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
            "Healthcheck": (
                {
                    "Test": [
                        "CMD",
                        "python",
                        "-c",
                        "open('http://127.0.0.1:8000/health/ready')",
                    ]
                }
                if service == "api"
                else None
            ),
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
        secret_mount_checks={
            "api_secret_files_secure": True,
            "connector_token_file_secure": True,
        },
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


def test_evidence_rejects_liveness_only_healthcheck() -> None:
    api = _container("api")
    api["Config"]["Healthcheck"]["Test"][-1] = (
        "open('http://127.0.0.1:8000/health/live')"
    )
    with pytest.raises(ContainerEvidenceError, match="api_readiness_healthcheck"):
        _evaluate([api, _container("worker"), _container("cloudflared")])


def test_evidence_rejects_worker_network_access() -> None:
    worker = _container("worker")
    worker["HostConfig"]["NetworkMode"] = f"{DEFAULT_PROJECT}_origin_net"
    worker["NetworkSettings"]["Networks"] = {
        f"{DEFAULT_PROJECT}_origin_net": {}
    }
    with pytest.raises(ContainerEvidenceError, match="worker_network_none"):
        _evaluate([_container("api"), worker, _container("cloudflared")])


def test_evidence_accepts_docker_29_none_network_projection() -> None:
    worker = _container("worker")
    worker["NetworkSettings"]["Networks"] = {"none": {}}
    evidence = _evaluate(
        [_container("api"), worker, _container("cloudflared")]
    )
    assert evidence["checks"]["worker_network_none"] is True


def test_evidence_rejects_none_projection_with_an_extra_network() -> None:
    worker = _container("worker")
    worker["NetworkSettings"]["Networks"] = {
        "none": {},
        f"{DEFAULT_PROJECT}_origin_net": {},
    }
    with pytest.raises(ContainerEvidenceError, match="worker_network_none"):
        _evaluate([_container("api"), worker, _container("cloudflared")])


def test_evidence_rejects_connector_with_extra_mount() -> None:
    connector = _container("cloudflared")
    connector["Mounts"].append(
        {"Type": "bind", "Destination": "/var/lib/openfusionlab", "RW": False}
    )
    with pytest.raises(ContainerEvidenceError, match="connector_mounts_exact"):
        _evaluate([_container("api"), _container("worker"), connector])


@pytest.mark.parametrize("service", ["api", "worker"])
def test_evidence_rejects_writable_docker_socket_mount(service: str) -> None:
    changed = _container(service)
    changed["Mounts"].append(
        {
            "Type": "bind",
            "Destination": "/var/run/docker.sock",
            "RW": True,
            "Source": "/var/run/docker.sock",
        }
    )
    containers = [_container("api"), _container("worker"), _container("cloudflared")]
    containers[0 if service == "api" else 1] = changed
    with pytest.raises(ContainerEvidenceError, match=f"{service}_mounts_exact"):
        _evaluate(containers)


def test_evidence_rejects_unverified_secret_metadata() -> None:
    containers = [_container("api"), _container("worker"), _container("cloudflared")]
    with pytest.raises(ContainerEvidenceError, match="api_secret_files_secure"):
        evaluate_containers(
            containers,
            project=DEFAULT_PROJECT,
            app_image=DEFAULT_APP_IMAGE,
            app_image_id=DEFAULT_APP_IMAGE_ID,
            build_commit=DEFAULT_BUILD_COMMIT,
            connector_image=DEFAULT_CONNECTOR_IMAGE,
            connector_image_id=DEFAULT_CONNECTOR_IMAGE_ID,
            secret_mount_checks={
                "api_secret_files_secure": False,
                "connector_token_file_secure": True,
            },
        )


def test_secret_mount_inspection_does_not_project_paths_or_values(
    tmp_path: Path, monkeypatch
) -> None:
    token = tmp_path / "tunnel.token"
    token.write_bytes(b"opaque-test-token")
    token.chmod(0o400)
    connector = _container("cloudflared")
    connector["Mounts"][0]["Source"] = str(token)

    class Metadata:
        st_mode = 0o100400
        st_uid = 65532
        st_gid = 65532

    monkeypatch.setattr("deployment.container_evidence.os.lstat", lambda _path: Metadata())

    def fake_run(command, **_kwargs):
        assert "/private" not in " ".join(command)
        return type("Result", (), {"stdout": json.dumps([[True, False, 384, 10001, 10001]] * 2)})()

    monkeypatch.setattr("deployment.container_evidence.subprocess.run", fake_run)
    checks = inspect_secret_mount_metadata(
        [_container("api"), _container("worker"), connector]
    )
    assert checks == {
        "api_secret_files_secure": True,
        "connector_token_file_secure": True,
    }
    assert "opaque-test-token" not in json.dumps(checks)


def test_evidence_rejects_unexpected_project_container() -> None:
    extra = _container("api")
    extra["Config"]["Labels"]["com.docker.compose.service"] = "debug-shell"
    with pytest.raises(ContainerEvidenceError, match="exactly api, worker"):
        _evaluate(
            [_container("api"), _container("worker"), _container("cloudflared"), extra]
        )
