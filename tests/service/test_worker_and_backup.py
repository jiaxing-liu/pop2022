from __future__ import annotations

import hashlib
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import threading
import time

import pytest

from service.artifacts import audit_artifact_store
from service.backup import (
    BackupError,
    _snapshot_bundles,
    create_backup,
    restore_backup,
    verify_backup,
)
from service.config import Settings
from service.database import Database
from service.worker import Worker
from solver.kernel import KernelRequest
from solver.kernel.artifacts import verify_artifact_bundle
from solver.kernel.contracts import canonical_json_bytes

from _service_helpers import ROOT, request_document


HELPER = ROOT / "tests/service/fixtures/fake_child.py"


def command(mode: str):
    def factory(request: Path, private: Path, repository: Path) -> list[str]:
        return [
            sys.executable,
            str(HELPER),
            "--request",
            str(request),
            "--private-root",
            str(private),
            "--repository",
            str(repository),
            "--mode",
            mode,
        ]

    return factory


def submit(
    settings: Settings,
    key: str = "worker-test-key-123",
    request_name: str = "exact-zero.request.json",
) -> tuple[Database, dict]:
    database = Database(settings)
    database.migrate()
    owner = database.upsert_owner("worker-owner", "d" * 64)
    request = request_document(request_name)
    parsed = KernelRequest.from_mapping(request)
    submission = database.submit_job(
        owner_id=owner,
        kind=parsed.operation,
        idempotency_key=key,
        request_sha256=hashlib.sha256(canonical_json_bytes(request)).hexdigest(),
        kernel_request_sha256=parsed.request_sha256,
        request=request,
    )
    return database, submission.job


def test_success_is_verified_content_addressed_and_committed_once(settings):
    database, job = submit(settings)
    worker = Worker(settings, worker_id="success-worker", child_command_factory=command("success"))
    worker.initialize()
    assert worker.run_once()
    result = database.get_job(job["id"])
    assert result["state"] == "succeeded", (result["error_code"], result["error_message"])
    assert result["result"]["success"] is True
    manifest = result["artifact_manifest_sha256"]
    bundle = settings.artifact_root / "sha256" / manifest[:2] / manifest
    descriptors = verify_artifact_bundle(
        bundle,
        expected_request_sha256=result["kernel_request_sha256"],
        expected_operation="exact",
        expected_manifest_sha256=manifest,
    )
    assert [item.relative_path for item in descriptors] == ["result.txt"]
    assert not worker.run_once()
    assert [event["to_state"] for event in database.job_events(job["id"])] == [
        "queued",
        "running",
        "succeeded",
    ]
    assert audit_artifact_store(database, settings=settings)["success"]
    other_owner = database.upsert_owner("other-owner", "e" * 64)
    assert database.artifact_for_job(
        job["id"], "result.txt", owner_id=other_owner
    ) is None


def test_exact_geqdsk_uses_same_verified_worker_boundary(settings):
    database, job = submit(
        settings,
        "worker-geqdsk-key-12",
        "exact-geqdsk-zero.request.json",
    )
    worker = Worker(settings, worker_id="geqdsk-worker", child_command_factory=command("success"))
    worker.initialize()
    worker.run_once()
    result = database.get_job(job["id"])
    assert result["state"] == "succeeded", (result["error_code"], result["error_message"])
    assert result["result"]["data"]["geqdsk"]["production_ready"] is True


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("tamper", "failed"),
        ("scientific-failure", "failed"),
        ("identity-mismatch", "failed"),
    ],
)
def test_invalid_or_scientific_failure_publishes_nothing(settings, mode, expected):
    database, job = submit(settings, f"{mode}-key-1234567")
    worker = Worker(settings, worker_id=mode, child_command_factory=command(mode))
    worker.initialize()
    worker.run_once()
    result = database.get_job(job["id"])
    assert result["state"] == expected
    assert result["artifact_manifest_sha256"] is None
    sha_root = settings.artifact_root / "sha256"
    assert not sha_root.exists() or not list(sha_root.rglob("manifest.json"))


def test_child_crash_retries_once_then_interrupted(settings):
    database, job = submit(settings, "crash-retry-key-123")
    worker = Worker(settings, worker_id="crash-worker", child_command_factory=command("crash"))
    worker.initialize()
    worker.run_once()
    first = database.get_job(job["id"])
    assert first["state"] == "queued" and first["attempt_count"] == 1
    worker.run_once()
    second = database.get_job(job["id"])
    assert second["state"] == "interrupted" and second["attempt_count"] == 2
    assert second["artifact_manifest_sha256"] is None


def test_hard_timeout_and_authenticated_cancel_reap_child(settings):
    timeout_settings = Settings(
        **{
            **settings.__dict__,
            "job_deadline_seconds": 1,
            "terminate_grace_seconds": 1,
        }
    )
    database, job = submit(timeout_settings, "timeout-key-123456")
    worker = Worker(
        timeout_settings,
        worker_id="timeout-worker",
        child_command_factory=command("sleep"),
        poll_seconds=0.05,
    )
    worker.initialize()
    worker.run_once()
    assert database.get_job(job["id"])["state"] == "timed_out"

    database2, job2 = submit(timeout_settings, "cancel-running-key12")
    worker2 = Worker(
        timeout_settings,
        worker_id="cancel-worker",
        child_command_factory=command("sleep"),
        poll_seconds=0.05,
    )
    worker2.initialize()
    thread = threading.Thread(target=worker2.run_once)
    thread.start()
    deadline = time.monotonic() + 5
    while database2.get_job(job2["id"])["state"] != "running":
        assert time.monotonic() < deadline
        time.sleep(0.02)
    database2.request_cancel(job2["id"], owner_id=job2["owner_id"])
    thread.join(timeout=5)
    assert not thread.is_alive()
    assert database2.get_job(job2["id"])["state"] == "cancelled"


def test_cancel_between_claim_and_child_registration_is_reaped(settings):
    database, job = submit(settings, "cancel-registration-key")
    database.heartbeat("race-worker", "1.0.0", "1.0.0", None)
    claimed = database.claim_job("race-worker")
    assert claimed is not None
    database.request_cancel(job["id"], owner_id=job["owner_id"])
    process = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        close_fds=True,
    )
    try:
        identity = Worker._process_identity(process.pid)
        assert identity is not None
        database.record_child_process(
            job["id"],
            "race-worker",
            pid=process.pid,
            start_ticks=identity[1],
        )
        recorded = database.get_job(job["id"])
        assert recorded["state"] == "cancel_requested"
        assert recorded["child_pid"] == process.pid
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()
    database.clear_child_process(
        job["id"], pid=process.pid, start_ticks=identity[1]
    )
    database.finish_failure(
        job["id"],
        "race-worker",
        target="cancelled",
        error_code="cancelled",
        error_message="cancelled during child registration",
    )
    assert database.get_job(job["id"])["state"] == "cancelled"


def test_cancel_wins_race_immediately_before_success_publication(settings):
    database, job = submit(settings, "cancel-publication-key")
    worker = Worker(
        settings,
        worker_id="publication-race-worker",
        child_command_factory=command("success"),
    )
    worker.initialize()
    finish_success = worker.database.finish_success

    def cancel_then_finish(*args, **kwargs):
        database.request_cancel(job["id"], owner_id=job["owner_id"])
        return finish_success(*args, **kwargs)

    worker.database.finish_success = cancel_then_finish  # type: ignore[method-assign]
    assert worker.run_once()
    result = database.get_job(job["id"])
    assert result["state"] == "cancelled"
    assert result["artifact_manifest_sha256"] is None
    assert database.artifact_for_job(
        job["id"], "result.txt", owner_id=job["owner_id"]
    ) is None


def test_graceful_worker_shutdown_requeues_without_publication(settings):
    database, job = submit(settings, "shutdown-key-123456")
    worker = Worker(
        settings,
        worker_id="shutdown-worker",
        child_command_factory=command("sleep"),
        poll_seconds=0.05,
    )
    worker.initialize()
    thread = threading.Thread(target=worker.run_once)
    thread.start()
    deadline = time.monotonic() + 5
    while database.get_job(job["id"])["state"] != "running":
        assert time.monotonic() < deadline
        time.sleep(0.02)
    worker.request_stop()
    thread.join(timeout=5)
    assert not thread.is_alive()
    result = database.get_job(job["id"])
    assert result["state"] == "queued"
    assert result["attempt_count"] == 1
    assert result["artifact_manifest_sha256"] is None


def test_startup_reaps_exact_recorded_orphan_before_lease_requeue(settings):
    recovery_settings = Settings(
        **{
            **settings.__dict__,
            "terminate_grace_seconds": 1,
        }
    )
    database, job = submit(recovery_settings, "orphan-recovery-key12")
    database.heartbeat("dead-worker", "test-service", "test-kernel", None)
    claimed = database.claim_job("dead-worker")
    assert claimed is not None and claimed["id"] == job["id"]
    process = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        close_fds=True,
    )
    try:
        identity = Worker._process_identity(process.pid)
        assert identity is not None and identity[0] != "Z"
        database.record_child_process(
            job["id"],
            "dead-worker",
            pid=process.pid,
            start_ticks=identity[1],
        )
        with database.immediate() as connection:
            connection.execute(
                "UPDATE jobs SET lease_expires_at=? WHERE id=?",
                (time.time() - 1, job["id"]),
            )

        recovering = Worker(recovery_settings, worker_id="recovery-worker")
        recovering.initialize()
        process.wait(timeout=3)
        recovered = database.get_job(job["id"])
        assert recovered["state"] == "queued"
        assert recovered["attempt_count"] == 1
        assert recovered["child_pid"] is None
        assert recovered["child_start_ticks"] is None
        assert [event["category"] for event in database.job_events(job["id"])] == [
            "admitted",
            "claimed",
            "lease_recovery",
        ]
    finally:
        if process.poll() is None:
            process.kill()
        process.wait()


def test_database_finalize_failure_exposes_no_download_and_is_reported(settings):
    database, job = submit(settings, "finalize-failure-key1")
    worker = Worker(
        settings,
        worker_id="finalize-worker",
        child_command_factory=command("success"),
    )
    worker.initialize()

    def fail_finalize(*_args, **_kwargs):
        raise RuntimeError("injected finalize failure")

    worker.database.finish_success = fail_finalize  # type: ignore[method-assign]
    worker.run_once()
    result = database.get_job(job["id"])
    assert result["state"] == "failed"
    assert result["artifact_manifest_sha256"] is None
    assert database.artifact_for_job(
        job["id"], "result.txt", owner_id=job["owner_id"]
    ) is None
    evidence = audit_artifact_store(database, settings=settings)
    assert not evidence["success"]
    assert len(evidence["unreferenced_manifest_sha256"]) == 1
    assert evidence["missing_manifest_sha256"] == []


def test_online_backup_restore_and_corruption_rejection(settings, tmp_path):
    database, job = submit(settings, "backup-job-key-1234")
    worker = Worker(settings, worker_id="backup-worker", child_command_factory=command("success"))
    worker.initialize()
    worker.run_once()
    assert database.get_job(job["id"])["state"] == "succeeded"

    backup = create_backup(settings, tmp_path / "backup-001")
    assert verify_backup(backup)["success"]
    restored_root = restore_backup(backup, tmp_path / "restored", settings)
    restored_settings = Settings(
        **{**settings.__dict__, "data_root": restored_root}
    )
    restored_job = Database(restored_settings).get_job(job["id"])
    assert restored_job["state"] == "succeeded"
    assert restored_job["artifact_manifest_sha256"] == database.get_job(job["id"])["artifact_manifest_sha256"]

    corrupt = tmp_path / "backup-corrupt"
    shutil.copytree(backup, corrupt)
    snapshot = corrupt / "db" / settings.database_name
    snapshot.write_bytes(snapshot.read_bytes() + b"x")
    with pytest.raises(BackupError, match="hash"):
        verify_backup(corrupt)

    unsafe = tmp_path / "backup-unsafe"
    shutil.copytree(backup, unsafe)
    manifest = unsafe / "MANIFEST.sha256"
    manifest.write_text(manifest.read_text() + "0" * 64 + "  ../escape\n")
    with pytest.raises(BackupError, match="unsafe"):
        verify_backup(unsafe)

    incomplete = tmp_path / "backup-incomplete"
    shutil.copytree(backup, incomplete)
    (incomplete / "COMPLETE").unlink()
    with pytest.raises(BackupError, match="incomplete"):
        verify_backup(incomplete)

    linked = tmp_path / "backup-linked"
    shutil.copytree(backup, linked)
    (linked / "unsafe-link").symlink_to(linked / "db")
    with pytest.raises(BackupError, match="symlink"):
        verify_backup(linked)


def test_backup_enumerates_a_shared_immutable_bundle_once(tmp_path) -> None:
    snapshot = tmp_path / "shared.sqlite3"
    connection = sqlite3.connect(snapshot)
    try:
        connection.executescript(
            "CREATE TABLE artifact_bundles (manifest_sha256 TEXT, request_sha256 TEXT, operation TEXT, storage_relpath TEXT);"
            "CREATE TABLE jobs (id TEXT, artifact_manifest_sha256 TEXT, state TEXT, result_json BLOB);"
        )
        connection.execute(
            "INSERT INTO artifact_bundles VALUES (?,?,?,?)",
            ("a" * 64, "b" * 64, "exact", f"sha256/{'a' * 2}/{'a' * 64}"),
        )
        connection.executemany(
            "INSERT INTO jobs VALUES (?,?,?,?)",
            [
                ("job-a", "a" * 64, "succeeded", b'{"kernel_version":"1.1.0","elapsed":1}'),
                ("job-b", "a" * 64, "succeeded", b'{"kernel_version":"1.1.0","elapsed":2}'),
            ],
        )
        connection.commit()
    finally:
        connection.close()

    assert _snapshot_bundles(snapshot) == [
        (
            "a" * 64,
            "b" * 64,
            "exact",
            f"sha256/{'a' * 2}/{'a' * 64}",
            "1.1.0",
        )
    ]


def test_backup_rejects_symlink_destination_parent(settings, tmp_path):
    database = Database(settings)
    database.migrate()
    real = tmp_path / "real-backups"
    real.mkdir()
    linked = tmp_path / "linked-backups"
    linked.symlink_to(real, target_is_directory=True)
    with pytest.raises(BackupError, match="parent must not contain symlinks"):
        create_backup(settings, linked / "snapshot")
    assert not (real / "snapshot").exists()


@pytest.mark.parametrize(
    ("request_cancel", "expected_state", "expected_code"),
    [
        (False, "interrupted", "restore_interrupted"),
        (True, "cancelled", "restore_cancelled"),
    ],
)
def test_restore_revokes_live_authority_and_recovers_active_jobs(
    settings, tmp_path, request_cancel, expected_state, expected_code
):
    database, job = submit(
        settings,
        f"restore-authority-{str(request_cancel).lower()}-key",
    )
    owner = job["owner_id"]
    now = time.time()
    database.create_login_challenge("binding", "csrf", now + 300)
    database.create_session(owner, "live-session", "session-csrf", now=now)
    database.heartbeat("restore-worker", "1.0.0", "1.0.0", None)
    claimed = database.claim_job("restore-worker")
    assert claimed is not None
    identity = Worker._process_identity(os.getpid())
    assert identity is not None
    database.record_child_process(
        job["id"],
        "restore-worker",
        pid=os.getpid(),
        start_ticks=identity[1],
    )
    if request_cancel:
        database.request_cancel(job["id"], owner_id=owner)

    backup = create_backup(settings, tmp_path / "authority-backup")
    restored_root = restore_backup(backup, tmp_path / "authority-restored", settings)
    restored_settings = Settings(**{**settings.__dict__, "data_root": restored_root})
    restored = Database(restored_settings)
    assert restored.authenticate_session("live-session", now=time.time()) is None
    recovered = restored.get_job(job["id"])
    assert recovered["state"] == expected_state
    assert recovered["error_code"] == expected_code
    assert recovered["child_pid"] is None
    assert recovered["child_start_ticks"] is None
    assert recovered["lease_owner"] is None
    assert restored.job_events(job["id"])[-1]["category"] == expected_code
    connection = restored.connect()
    try:
        assert connection.execute("SELECT COUNT(*) FROM login_challenges").fetchone()[0] == 0
        worker = connection.execute(
            "SELECT status,current_job_id FROM workers WHERE id='restore-worker'"
        ).fetchone()
    finally:
        connection.close()
    assert tuple(worker) == ("offline", None)
