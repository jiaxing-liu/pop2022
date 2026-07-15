from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

from service.cli import build_parser, operator_failure_message
from service.config import ConfigurationError, Settings
from service.security import SecretError, Secrets, provision_secret_files

from _service_helpers import ORIGIN, ROOT


PDEATH_FIXTURE = ROOT / "tests/service/fixtures/pdeath_supervisor.py"


def _settings(tmp_path: Path, verifier: Path, pepper: Path) -> Settings:
    return Settings(
        repository_root=ROOT,
        data_root=tmp_path / "service-data",
        allowed_origins=(ORIGIN,),
        protected_username="test-owner",
        password_verifier_path=verifier,
        token_pepper_path=pepper,
        disk_min_free_bytes=0,
        disk_min_free_fraction=0.0,
    )


def test_secret_paths_preserve_and_reject_final_or_parent_symlinks(tmp_path):
    real = tmp_path / "real"
    verifier = real / "password.verifier"
    pepper = real / "token.pepper"
    provision_secret_files(
        verifier, pepper, password="synthetic-password", confirm="synthetic-password"
    )

    verifier_link = tmp_path / "verifier-link"
    verifier_link.symlink_to(verifier)
    configured = _settings(tmp_path, verifier_link, pepper)
    assert configured.password_verifier_path.is_symlink()
    with pytest.raises(SecretError, match="unsafe"):
        Secrets.from_files(
            configured.password_verifier_path, configured.token_pepper_path
        )

    linked_parent = tmp_path / "linked-parent"
    linked_parent.symlink_to(real, target_is_directory=True)
    configured = _settings(
        tmp_path, linked_parent / verifier.name, linked_parent / pepper.name
    )
    with pytest.raises(SecretError, match="parent is unsafe"):
        Secrets.from_files(
            configured.password_verifier_path, configured.token_pepper_path
        )


def test_provisioning_requires_explicit_short_password_acknowledgement(tmp_path):
    verifier = tmp_path / "secrets" / "password.verifier"
    pepper = tmp_path / "secrets" / "token.pepper"
    with pytest.raises(SecretError, match="at least 12"):
        provision_secret_files(
            verifier, pepper, password="short-7", confirm="short-7"
        )
    provision_secret_files(
        verifier,
        pepper,
        password="short-7",
        confirm="short-7",
        allow_short_password=True,
    )
    assert Secrets.from_files(verifier, pepper).password_verifier.startswith("$argon2id$")
    with pytest.raises(SecretError, match="1024"):
        provision_secret_files(
            tmp_path / "other" / "verifier",
            tmp_path / "other" / "pepper",
            password="x" * 1025,
            confirm="x" * 1025,
            allow_short_password=True,
        )
    parsed = build_parser().parse_args(
        [
            "provision-secrets",
            "--verifier",
            "verifier",
            "--pepper",
            "pepper",
            "--acknowledge-short-owner-password",
        ]
    )
    assert parsed.acknowledge_short_owner_password is True


def test_provisioning_rejects_symlink_parent(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(real, target_is_directory=True)
    with pytest.raises(SecretError, match="parent is unsafe"):
        provision_secret_files(
            linked / "verifier",
            linked / "pepper",
            password="synthetic-password",
            confirm="synthetic-password",
        )


def test_service_data_root_preserves_and_rejects_symlinks(tmp_path):
    real = tmp_path / "real-data"
    real.mkdir()
    linked = tmp_path / "linked-data"
    linked.symlink_to(real, target_is_directory=True)
    configured = _settings(
        tmp_path,
        tmp_path / "secrets" / "verifier",
        tmp_path / "secrets" / "pepper",
    )
    configured = Settings(**{**configured.__dict__, "data_root": linked})
    assert configured.data_root.is_symlink()
    with pytest.raises(ConfigurationError, match="data path is unsafe"):
        configured.initialize_directories()
    assert list(real.iterdir()) == []


def test_operator_messages_are_actionable_only_for_allowlisted_errors():
    safe = operator_failure_message(ConfigurationError("allowed explanation"))
    assert "allowed explanation" in safe
    unknown = operator_failure_message(RuntimeError("sentinel-secret-value"))
    assert "RuntimeError" in unknown
    assert "sentinel-secret-value" not in unknown


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux prctl required")
def test_parent_death_guard_kills_child_after_abrupt_supervisor_exit(tmp_path):
    ready = tmp_path / "child.pid"
    supervisor = subprocess.Popen(
        [sys.executable, str(PDEATH_FIXTURE), "supervisor", str(ready)],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )
    assert supervisor.wait(timeout=12) == 0
    child_pid = int(ready.read_text(encoding="ascii"))
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        stat_path = Path(f"/proc/{child_pid}/stat")
        if not stat_path.exists():
            break
        state = stat_path.read_text(encoding="ascii").split()[2]
        if state == "Z":
            break
        time.sleep(0.02)
    else:
        os.kill(child_pid, 9)
        pytest.fail("parent-death child remained alive after supervisor exit")
