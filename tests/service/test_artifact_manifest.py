from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import pytest

from service.database import Database
from service.worker import Worker
from solver.kernel.contracts import loads_strict

from _service_helpers import ORIGIN, ROOT, login, request_document


pytestmark = pytest.mark.anyio


async def _published_job(client, settings, key: str = "manifest-job-key-123"):
    csrf = await login(client)
    request = request_document("exact-zero.request.json")
    created = await client.post(
        "/v1/jobs",
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": csrf,
            "Idempotency-Key": key,
        },
        json=request,
    )
    assert created.status_code == 201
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

    worker = Worker(settings, worker_id=f"worker-{key}", child_command_factory=child_command)
    worker.initialize()
    assert worker.run_once()
    job_id = created.json()["job"]["id"]
    status = await client.get(f"/v1/jobs/{job_id}", headers={"Origin": ORIGIN})
    assert status.status_code == 200
    return job_id, status.json()["job"]


async def test_real_kernel_manifest_is_owner_scoped_and_fully_verified(client, settings):
    job_id, job = await _published_job(client, settings)
    response = await client.get(
        f"/v1/jobs/{job_id}/artifact-manifest", headers={"Origin": ORIGIN}
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-sha256"] == job["artifact_manifest_sha256"]
    assert hashlib.sha256(response.content).hexdigest() == job["artifact_manifest_sha256"]
    manifest = loads_strict(response.content)
    assert set(manifest) == {
        "format_version",
        "kernel_version",
        "request_sha256",
        "operation",
        "artifacts",
    }
    assert manifest["operation"] == "exact"
    assert manifest["request_sha256"] == job["result"]["request_sha256"]
    assert manifest["artifacts"] == job["result"]["artifacts"]

    database = Database(settings)
    assert database.bundle_for_job(job_id, owner_id=client.app.state.owner_id)
    assert database.bundle_for_job(job_id, owner_id=client.app.state.owner_id + 1000) is None


async def test_manifest_is_hidden_until_success_and_for_unknown_owner(client):
    csrf = await login(client)
    created = await client.post(
        "/v1/jobs",
        headers={
            "Origin": ORIGIN,
            "X-CSRF-Token": csrf,
            "Idempotency-Key": "queued-manifest-key-1",
        },
        json=request_document("exact-zero.request.json"),
    )
    job_id = created.json()["job"]["id"]
    queued = await client.get(
        f"/v1/jobs/{job_id}/artifact-manifest", headers={"Origin": ORIGIN}
    )
    missing = await client.get(
        "/v1/jobs/not-the-owner-job/artifact-manifest", headers={"Origin": ORIGIN}
    )
    assert queued.status_code == 404
    assert missing.status_code == 404
    assert queued.json()["error"]["code"] == "artifact_manifest_not_found"


@pytest.mark.parametrize(
    "mutation",
    [
        "manifest",
        "manifest_symlink",
        "file",
        "database",
        "storage_path",
        "bundle_operation",
        "job_request",
        "result",
    ],
)
async def test_manifest_endpoint_fails_closed_for_bundle_mutations(
    client, settings, mutation: str
):
    job_id, job = await _published_job(client, settings, f"mutation-{mutation}-key")
    manifest_sha = job["artifact_manifest_sha256"]
    bundle = settings.artifact_root / "sha256" / manifest_sha[:2] / manifest_sha
    database = Database(settings)
    connection = database.connect()
    try:
        if mutation == "manifest":
            (bundle / "manifest.json").write_text("{}\n", encoding="utf-8")
        elif mutation == "manifest_symlink":
            target = settings.artifact_root / "outside-manifest.json"
            target.write_text((bundle / "manifest.json").read_text(encoding="utf-8"), encoding="utf-8")
            (bundle / "manifest.json").unlink()
            (bundle / "manifest.json").symlink_to(target)
        elif mutation == "file":
            (bundle / "result.txt").write_text("mutated\n", encoding="utf-8")
        elif mutation == "database":
            connection.execute(
                "UPDATE artifacts SET size_bytes=size_bytes+1 WHERE manifest_sha256=?",
                (manifest_sha,),
            )
        elif mutation == "storage_path":
            connection.execute(
                "UPDATE artifact_bundles SET storage_relpath=? WHERE manifest_sha256=?",
                (f"sha256/{manifest_sha[:2]}/../{manifest_sha}", manifest_sha),
            )
        elif mutation == "bundle_operation":
            connection.execute(
                "UPDATE artifact_bundles SET operation='exact_geqdsk' WHERE manifest_sha256=?",
                (manifest_sha,),
            )
        elif mutation == "job_request":
            connection.execute(
                "UPDATE jobs SET kernel_request_sha256=? WHERE id=?",
                ("0" * 64, job_id),
            )
        else:
            result = json.loads(
                connection.execute("SELECT result_json FROM jobs WHERE id=?", (job_id,)).fetchone()[0]
            )
            result["request_sha256"] = "0" * 64
            connection.execute(
                "UPDATE jobs SET result_json=? WHERE id=?",
                (
                    json.dumps(result, sort_keys=True, separators=(",", ":")).encode("utf-8"),
                    job_id,
                ),
            )
    finally:
        connection.close()
    rejected = await client.get(
        f"/v1/jobs/{job_id}/artifact-manifest", headers={"Origin": ORIGIN}
    )
    assert rejected.status_code == 409
    assert rejected.json()["error"]["code"] == "artifact_integrity_failed"
