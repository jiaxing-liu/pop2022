from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[2]


def test_docker_context_excludes_secrets_and_raw_sources():
    dockerignore = (ROOT / ".dockerignore").read_text()
    assert dockerignore.startswith("**\n")
    assert "!.env" not in dockerignore
    dockerfile = (ROOT / "deployment/Dockerfile").read_text()
    assert dockerfile.startswith(
        "FROM python:3.14.4-slim-bookworm@sha256:fc74d22ffd0d5ac395a4b7bdda75a4539758862c49ebf3005647084631e63789\n"
    )
    assert "USER 10001:10001" in dockerfile
    assert "COPY ." not in dockerfile


@pytest.mark.skipif(shutil.which("docker") is None, reason="Docker CLI unavailable")
def test_compose_production_has_no_host_port_and_is_least_privilege(tmp_path):
    for name in ("data", "backup", "secrets"):
        (tmp_path / name).mkdir()
    environment = {
        **os.environ,
        "OFL_DATA_ROOT_HOST": str(tmp_path / "data"),
        "OFL_BACKUP_ROOT_HOST": str(tmp_path / "backup"),
        "OFL_SECRETS_ROOT_HOST": str(tmp_path / "secrets"),
        "OFL_ALLOWED_ORIGINS": "https://openfusionlab.com",
        "OPENFUSIONLAB_PROTECTED_USERNAME": "test-owner",
        "OFL_SERVICE_IMAGE": "openfusionlab-equilibrium-service:test",
        "OFL_DISK_MIN_FREE_BYTES": "1073741824",
    }
    result = subprocess.run(
        [
            "docker",
            "compose",
            "--env-file",
            "/dev/null",
            "-f",
            str(ROOT / "deployment/compose.yaml"),
            "--profile",
            "maintenance",
            "config",
            "--format",
            "json",
        ],
        check=True,
        capture_output=True,
        text=True,
        env=environment,
    )
    config = json.loads(result.stdout)
    services = config["services"]
    assert "ports" not in services["api"]
    assert services["worker"]["network_mode"] == "none"
    assert services["backup"]["network_mode"] == "none"
    for name in ("api", "worker", "backup"):
        service = services[name]
        assert service["user"] == "10001:10001"
        assert service["read_only"] is True
        assert service["cap_drop"] == ["ALL"]
        assert "no-new-privileges:true" in service["security_opt"]
        assert service["pids_limit"] == 256
    assert set(services["api"]["networks"]) == {"origin_net"}
    assert config["networks"]["origin_net"]["internal"] is True
    for name in ("api", "worker"):
        assert services[name]["environment"]["OPENBLAS_NUM_THREADS"] == "12"
        assert services[name]["environment"]["OFL_DISK_MIN_FREE_BYTES"] == "1073741824"
    worker_mounts = services["worker"]["volumes"]
    assert len(worker_mounts) == 1
    assert worker_mounts[0]["target"] == "/var/lib/openfusionlab"
    assert worker_mounts[0].get("read_only", False) is False
    backup_mounts = {
        item["target"]: item for item in services["backup"]["volumes"]
    }
    assert backup_mounts["/var/lib/openfusionlab/db"].get("read_only", False) is False
    assert backup_mounts["/var/lib/openfusionlab/artifacts"]["read_only"] is True
