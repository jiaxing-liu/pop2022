from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.run_remote_browser_qualification import (
    RemoteBrowserError,
    exact_remote_origin,
    loopback_proxy,
    run_qualification,
)


REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def test_remote_browser_enforces_deployed_csp() -> None:
    config = (REPOSITORY_ROOT / "web" / "playwright.remote.config.ts").read_text(
        encoding="utf-8"
    )
    spec = (
        REPOSITORY_ROOT / "web" / "tests" / "deployment" / "remote.spec.ts"
    ).read_text(encoding="utf-8")
    assert "bypassCSP" not in config
    assert "addInitScript({ path: axePath })" in spec
    assert "Converged; review the published warning" in spec
    assert "Kernel says export-eligible" in spec
    assert "Download complete verified ZIP" in spec
    assert "Target shape solved by the Python Kernel" in spec
    assert "Experimental GEQDSK not requested" in spec


def test_remote_browser_origins_are_mode_scoped() -> None:
    assert exact_remote_origin(
        "https://build.openfusionlab.pages.dev", mode="preview"
    ) == "https://build.openfusionlab.pages.dev"
    assert exact_remote_origin(
        "https://equilibrium.openfusionlab.com", mode="production"
    ) == "https://equilibrium.openfusionlab.com"
    assert exact_remote_origin(
        "https://equilibrium.openfusionlab.com", mode="outage"
    ) == "https://equilibrium.openfusionlab.com"
    with pytest.raises(RemoteBrowserError):
        exact_remote_origin("https://attacker.pages.dev", mode="preview")
    with pytest.raises(RemoteBrowserError):
        exact_remote_origin("https://openfusionlab.pages.dev", mode="production")
    with pytest.raises(RemoteBrowserError):
        exact_remote_origin("https://openfusionlab.com", mode="production")


def test_remote_browser_proxy_is_strictly_loopback() -> None:
    assert loopback_proxy("http://127.0.0.1:7890") == "http://127.0.0.1:7890"
    assert loopback_proxy("http://localhost:7890/") == "http://localhost:7890"
    for value in (
        "https://127.0.0.1:7890",
        "http://proxy.example:7890",
        "http://owner:secret@127.0.0.1:7890",
        "http://127.0.0.1:7890/path",
        "http://127.0.0.1",
    ):
        with pytest.raises(RemoteBrowserError, match="loopback"):
            loopback_proxy(value)


def test_production_credentials_never_enter_command_or_evidence(tmp_path: Path) -> None:
    dotenv = tmp_path / ".env"
    password = "dummy-browser-password"
    dotenv.write_text(
        "OPENFUSIONLAB_PROTECTED_USERNAME=test-owner\n"
        f"OPENFUSIONLAB_PROTECTED_PASSWORD={password}\n",
        encoding="utf-8",
    )
    output = tmp_path / "evidence" / "result.json"

    def runner(command, *, cwd, env, check):
        assert check is False and cwd.name == "web"
        assert password not in " ".join(command)
        assert env["OFL_REMOTE_PASSWORD"] == password
        report = Path(env["OFL_REMOTE_REPORT"])
        report.write_text(
            json.dumps({"stats": {"expected": 2, "unexpected": 0, "skipped": 2}}),
            encoding="utf-8",
        )
        return SimpleNamespace(returncode=0)

    evidence = run_qualification(
        origin="https://equilibrium.openfusionlab.com",
        mode="production",
        dotenv=dotenv,
        output=output,
        runner=runner,
    )
    encoded = output.read_text(encoding="utf-8")
    assert evidence["success"] is True
    assert password not in encoded
    assert "test-owner" not in encoded


def test_production_requires_credentials_before_browser_start(tmp_path: Path) -> None:
    with pytest.raises(RemoteBrowserError, match="credentials"):
        run_qualification(
            origin="https://equilibrium.openfusionlab.com",
            mode="production",
            dotenv=tmp_path / "missing.env",
            output=tmp_path / "result.json",
            runner=lambda *_args, **_kwargs: pytest.fail("runner must not start"),
        )


def test_production_accepts_memory_only_credentials(tmp_path: Path) -> None:
    output = tmp_path / "result.json"
    password = "memory-only-password"

    def runner(command, *, cwd, env, check):
        assert password not in " ".join(command)
        assert env["OFL_REMOTE_PASSWORD"] == password
        Path(env["OFL_REMOTE_REPORT"]).write_text(
            json.dumps({"stats": {"expected": 2, "unexpected": 0}}),
            encoding="utf-8",
        )
        return SimpleNamespace(returncode=0)

    evidence = run_qualification(
        origin="https://equilibrium.openfusionlab.com",
        mode="production",
        dotenv=tmp_path / "missing.env",
        output=output,
        credentials_override={
            "OPENFUSIONLAB_PROTECTED_USERNAME": "test-owner",
            "OPENFUSIONLAB_PROTECTED_PASSWORD": password,
        },
        runner=runner,
    )
    assert evidence["success"] is True
    assert password not in output.read_text(encoding="utf-8")
