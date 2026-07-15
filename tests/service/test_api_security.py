from __future__ import annotations

import json
from pathlib import Path
import pytest
import shutil
import sys
from httpx import ASGITransport, AsyncClient

from service import SERVICE_VERSION
from service.api import create_app
import service.api as api_module
from service.config import Settings
from service.database import Database
from service.worker import Worker
from solver.kernel import KERNEL_VERSION
from solver.kernel.contracts import canonical_sha256

from _service_helpers import ORIGIN, ROOT, TEST_PASSWORD, TEST_USERNAME, login, request_document


pytestmark = pytest.mark.anyio


async def test_liveness_readiness_and_worker_truth(client, settings):
    assert (await client.get("/health/live")).json()["status"] == "live"
    not_ready = await client.get("/health/ready")
    assert not_ready.status_code == 503
    assert not not_ready.json()["components"]["worker"]
    Database(settings).heartbeat("test-worker", SERVICE_VERSION, KERNEL_VERSION, None)
    ready = await client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


async def test_readiness_rejects_incompatible_worker_identity(client, settings):
    database = Database(settings)
    database.heartbeat("wrong-worker", "0.0.0", "99.0.0", None)
    response = await client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["components"]["worker"] is False


async def test_storage_admission_measures_artifact_mount(
    client, settings, monkeypatch
):
    constrained = Settings(
        **{
            **settings.__dict__,
            "disk_min_free_bytes": 100,
            "disk_min_free_fraction": 0.0,
        }
    )
    app = create_app(constrained, facade=client.app.state.facade)
    observed: list[Path] = []
    usage = shutil._ntuple_diskusage(total=10_000, used=9_950, free=50)

    def mounted_usage(path):
        observed.append(Path(path))
        assert Path(path) == constrained.artifact_root
        return usage

    monkeypatch.setattr(api_module.shutil, "disk_usage", mounted_usage)
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="https://api.openfusionlab.test",
    ) as bounded:
        csrf = await login(bounded)
        response = await bounded.post(
            "/v1/jobs",
            headers={
                "Origin": ORIGIN,
                "X-CSRF-Token": csrf,
                "Idempotency-Key": "artifact-mount-key-12",
            },
            json=request_document("exact-zero.request.json"),
        )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "disk_low"
    assert observed == [constrained.artifact_root]


async def test_exact_origin_cors_login_cookie_csrf_rotation_and_logout(client):
    assert (await client.get("/v1/auth/login-csrf")).status_code == 403
    assert (await client.get(
        "/v1/auth/login-csrf", headers={"Origin": "https://openfusionlab.com.attacker.test"}
    )).status_code == 403
    csrf = await login(client)
    cookies = client.cookies
    assert cookies.get("__Host-ofl_session")

    capabilities = await client.get("/v1/capabilities", headers={"Origin": ORIGIN})
    assert capabilities.status_code == 200
    assert capabilities.headers["access-control-allow-origin"] == ORIGIN
    assert capabilities.headers["access-control-allow-credentials"] == "true"
    assert "Origin" in capabilities.headers["vary"]
    assert capabilities.headers["cache-control"] == "no-store"

    preview_request = request_document("preview-zero.request.json")
    missing = await client.post(
        "/v1/preview", headers={"Origin": ORIGIN}, json=preview_request
    )
    assert missing.status_code == 403
    preview = await client.post(
        "/v1/preview",
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
        json=preview_request,
    )
    assert preview.status_code == 200
    assert preview.json()["truth"] == {
        "is_equilibrium": False,
        "geqdsk_export_allowed": False,
        "qualification_status": "non_equilibrium_preview",
    }

    rotated = await client.get("/v1/session", headers={"Origin": ORIGIN})
    assert rotated.status_code == 200
    new_csrf = rotated.json()["csrf_token"]
    stale_logout = await client.post(
        "/v1/auth/logout", headers={"Origin": ORIGIN, "X-CSRF-Token": csrf}
    )
    assert stale_logout.status_code == 403
    logout = await client.post(
        "/v1/auth/logout", headers={"Origin": ORIGIN, "X-CSRF-Token": new_csrf}
    )
    assert logout.status_code == 200
    assert (await client.get("/v1/session", headers={"Origin": ORIGIN})).status_code == 401


async def test_login_challenge_is_one_use_and_credentials_are_not_reflected(client):
    challenge = await client.get("/v1/auth/login-csrf", headers={"Origin": ORIGIN})
    csrf = challenge.json()["csrf_token"]
    wrong = await client.post(
        "/v1/auth/login",
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
        json={"username": TEST_USERNAME, "password": "wrong-test-password"},
    )
    assert wrong.status_code == 401
    assert TEST_PASSWORD not in wrong.text
    replay = await client.post(
        "/v1/auth/login",
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
        json={"username": TEST_USERNAME, "password": TEST_PASSWORD},
    )
    assert replay.status_code == 401
    challenge = await client.get("/v1/auth/login-csrf", headers={"Origin": ORIGIN})
    unicode_login = await client.post(
        "/v1/auth/login",
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": challenge.json()["csrf_token"],
        },
        json={"username": "非ASCII用户", "password": TEST_PASSWORD},
    )
    assert unicode_login.status_code == 401


async def test_preflight_and_oversized_or_duplicate_json_are_rejected(client, settings):
    preflight = await client.options(
        "/v1/jobs",
        headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type, idempotency-key, x-csrf-token",
        },
    )
    assert preflight.status_code == 204
    rejected = await client.options(
        "/v1/jobs",
        headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": "DELETE",
            "Access-Control-Request-Headers": "authorization",
        },
    )
    assert rejected.status_code == 403
    csrf = await login(client)
    duplicate = b'{"contract_version":"1.0.0","contract_version":"1.0.0","operation":"exact","payload":{}}'
    response = await client.post(
        "/v1/jobs",
        content=duplicate,
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": csrf,
            "Idempotency-Key": "duplicate-json-key",
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 422
    oversized = await client.post(
        "/v1/jobs",
        content=b"{" + b" " * settings.max_request_bytes + b"}",
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": csrf,
            "Idempotency-Key": "oversized-body-key",
            "Content-Type": "application/json",
        },
    )
    assert oversized.status_code == 413


async def test_authentication_and_admission_rate_limits_return_retry_after(client, settings):
    limited = Settings(
        **{
            **settings.__dict__,
            "login_rate_limit": 1,
            "admission_rate_limit": 1,
        }
    )
    app = create_app(limited, facade=client.app.state.facade)
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="https://api.openfusionlab.test",
    ) as bounded:
        challenge = await bounded.get(
            "/v1/auth/login-csrf", headers={"Origin": ORIGIN}
        )
        assert challenge.status_code == 200
        rejected = await bounded.get(
            "/v1/auth/login-csrf", headers={"Origin": ORIGIN}
        )
        assert rejected.status_code == 429
        assert rejected.headers["retry-after"] == "60"
        csrf = challenge.json()["csrf_token"]
        login_response = await bounded.post(
            "/v1/auth/login",
            headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
            json={"username": TEST_USERNAME, "password": TEST_PASSWORD},
        )
        session_csrf = login_response.json()["csrf_token"]
        headers = {
            "Origin": ORIGIN,
            "X-CSRF-Token": session_csrf,
            "Idempotency-Key": "rate-limit-job-key1",
        }
        request = request_document("exact-zero.request.json")
        assert (await bounded.post("/v1/jobs", headers=headers, json=request)).status_code == 201
        headers["Idempotency-Key"] = "rate-limit-job-key2"
        admission = await bounded.post("/v1/jobs", headers=headers, json=request)
        assert admission.status_code == 429
        assert admission.headers["retry-after"] == "60"


async def test_job_idempotency_conflict_bounds_and_owner_scoping(client):
    csrf = await login(client)
    request = request_document("exact-zero.request.json")
    headers = {
        "Origin": ORIGIN,
        "X-CSRF-Token": csrf,
        "Idempotency-Key": "api-job-key-123456",
    }
    created = await client.post("/v1/jobs", headers=headers, json=request)
    assert created.status_code == 201
    job_id = created.json()["job"]["id"]
    repeated = await client.post("/v1/jobs", headers=headers, json=request)
    assert repeated.status_code == 200
    assert repeated.json()["job"]["id"] == job_id
    changed = dict(request)
    changed["request_id"] = "changed-request-id"
    assert (await client.post("/v1/jobs", headers=headers, json=changed)).status_code == 409

    second_headers = dict(headers, **{"Idempotency-Key": "api-job-key-654321"})
    assert (await client.post("/v1/jobs", headers=second_headers, json=request)).status_code == 201
    third_headers = dict(headers, **{"Idempotency-Key": "api-job-key-third12"})
    limited = await client.post("/v1/jobs", headers=third_headers, json=request)
    assert limited.status_code == 429
    assert "retry-after" in limited.headers
    assert (await client.get(f"/v1/jobs/{job_id}", headers={"Origin": ORIGIN})).status_code == 200
    cancelled = await client.post(
        f"/v1/jobs/{job_id}/cancel",
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
    )
    assert cancelled.json()["job"]["state"] == "cancelled"


async def test_preview_adapter_preserves_kernel_semantics(client):
    csrf = await login(client)
    request = request_document("preview-zero.request.json")
    direct = client.app.state.facade.execute(request).to_mapping()
    adapted = (await client.post(
        "/v1/preview",
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
        json=request,
    )).json()
    for field in ("contract_version", "kernel_version", "request_sha256", "operation", "model", "success", "status", "truth", "conventions", "provenance", "data", "warnings", "errors"):
        assert adapted[field] == direct[field]


async def test_authorized_download_rechecks_content_hash(client, settings):
    csrf = await login(client)
    request = request_document("exact-zero.request.json")
    created = await client.post(
        "/v1/jobs",
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": csrf,
            "Idempotency-Key": "download-job-key-123",
        },
        json=request,
    )
    job_id = created.json()["job"]["id"]
    helper = ROOT / "tests/service/fixtures/fake_child.py"

    def child_command(request_path: Path, private: Path, repository: Path) -> list[str]:
        return [
            sys.executable,
            str(helper),
            "--request",
            str(request_path),
            "--private-root",
            str(private),
            "--repository",
            str(repository),
            "--mode",
            "success",
        ]

    worker = Worker(
        settings,
        worker_id="download-worker",
        child_command_factory=child_command,
    )
    worker.initialize()
    assert worker.run_once()
    status = await client.get(f"/v1/jobs/{job_id}", headers={"Origin": ORIGIN})
    manifest = status.json()["job"]["artifact_manifest_sha256"]
    download = await client.get(
        f"/v1/jobs/{job_id}/artifacts/result.txt", headers={"Origin": ORIGIN}
    )
    assert download.status_code == 200
    assert download.content == b"verified fixture artifact\n"
    artifact = settings.artifact_root / "sha256" / manifest[:2] / manifest / "result.txt"
    artifact.write_text("tampered\n")
    rejected = await client.get(
        f"/v1/jobs/{job_id}/artifacts/result.txt", headers={"Origin": ORIGIN}
    )
    assert rejected.status_code == 409
    assert rejected.json()["error"]["code"] == "artifact_integrity_failed"
