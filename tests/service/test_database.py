from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hashlib
import threading
import time

import pytest
import sqlite3

import service.database as database_module

from service.database import (
    AdmissionLimited,
    Database,
    IdempotencyConflict,
    SCHEMA_VERSION,
)
from solver.kernel import KernelRequest
from solver.kernel.contracts import canonical_json_bytes

from _service_helpers import request_document


def _submit(database: Database, owner: int, key: str, request: dict):
    parsed = KernelRequest.from_mapping(request)
    return database.submit_job(
        owner_id=owner,
        kind=parsed.operation,
        idempotency_key=key,
        request_sha256=hashlib.sha256(canonical_json_bytes(request)).hexdigest(),
        kernel_request_sha256=parsed.request_sha256,
        request=request,
    )


def test_fresh_schema_enforces_wal_foreign_keys_and_integrity(settings):
    database = Database(settings)
    database.migrate()
    evidence = database.integrity()
    assert evidence == {
        "success": True,
        "integrity": ["ok"],
        "foreign_key_errors": [],
        "job_state_errors": 0,
        "journal_mode": "wal",
        "schema_version": SCHEMA_VERSION,
    }


def test_concurrent_migrations_are_serialized_across_database_instances(
    settings, monkeypatch
):
    active = 0
    maximum = 0
    guard = threading.Lock()
    original = Database._migrate_locked

    def observed(self):
        nonlocal active, maximum
        with guard:
            active += 1
            maximum = max(maximum, active)
        try:
            time.sleep(0.02)
            return original(self)
        finally:
            with guard:
                active -= 1

    monkeypatch.setattr(Database, "_migrate_locked", observed)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda _: Database(settings).migrate(), range(8)))
    assert maximum == 1
    assert Database(settings).schema_version() == SCHEMA_VERSION


def test_job_events_are_append_only_at_database_boundary(settings):
    database = Database(settings)
    database.migrate()
    owner = database.upsert_owner("owner", "9" * 64)
    job = _submit(
        database,
        owner,
        "append-only-key-123",
        request_document("exact-zero.request.json"),
    ).job
    connection = database.connect()
    try:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute(
                "UPDATE job_events SET category='tampered' WHERE job_id=?",
                (job["id"],),
            )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM job_events WHERE job_id=?", (job["id"],))
    finally:
        connection.close()
    assert database.job_events(job["id"])[0]["category"] == "admitted"


def test_worker_readiness_requires_exact_service_and_kernel_versions(settings):
    database = Database(settings)
    database.migrate()
    now = time.time()
    database.heartbeat("wrong", "0.0.0", "99.0.0", None)
    assert not database.worker_ready(
        service_version="1.0.0", kernel_version="1.0.0", now=now
    )
    database.heartbeat("accepted", "1.0.0", "1.0.0", None)
    assert database.worker_ready(
        service_version="1.0.0", kernel_version="1.0.0", now=now
    )


def test_idempotent_admission_and_atomic_claim_under_concurrency(settings):
    database = Database(settings)
    database.migrate()
    owner = database.upsert_owner("owner", "a" * 64)
    request = request_document("exact-zero.request.json")
    key = "same-key-1234567890"

    with ThreadPoolExecutor(max_workers=8) as pool:
        submissions = list(
            pool.map(lambda _: _submit(Database(settings), owner, key, request), range(8))
        )
    assert sum(item.created for item in submissions) == 1
    assert len({item.job["id"] for item in submissions}) == 1

    with ThreadPoolExecutor(max_workers=8) as pool:
        claimed = list(pool.map(lambda index: Database(settings).claim_job(f"w{index}"), range(8)))
    winners = [item for item in claimed if item is not None]
    assert len(winners) == 1
    assert winners[0]["attempt_count"] == 1
    assert database.job_events(winners[0]["id"])[-1]["to_state"] == "running"


def test_idempotency_conflict_and_owner_bound_insert_nothing(settings):
    database = Database(settings)
    database.migrate()
    owner = database.upsert_owner("owner", "b" * 64)
    request = request_document("exact-zero.request.json")
    _submit(database, owner, "conflict-key-1234", request)
    changed = dict(request)
    changed["request_id"] = "different-id"
    with pytest.raises(IdempotencyConflict):
        _submit(database, owner, "conflict-key-1234", changed)
    _submit(database, owner, "second-key-123456", request)
    with pytest.raises(AdmissionLimited, match="owner"):
        _submit(database, owner, "third-key-1234567", request)


def test_cancel_and_expired_lease_recovery_are_explicit(settings):
    database = Database(settings)
    database.migrate()
    owner = database.upsert_owner("owner", "c" * 64)
    request = request_document("exact-zero.request.json")
    queued = _submit(database, owner, "cancel-key-123456", request).job
    cancelled = database.request_cancel(queued["id"], owner_id=owner)
    assert cancelled["state"] == "cancelled"

    active = _submit(database, owner, "recover-key-12345", request).job
    claimed = database.claim_job("worker-a")
    assert claimed["id"] == active["id"]
    evidence = database.recover_expired_leases(now=time.time() + 10)
    assert evidence["requeued"] == 1
    assert database.get_job(active["id"])["state"] == "queued"


def test_global_single_worker_claim_holds_with_multiple_queued_jobs(settings):
    database = Database(settings)
    database.migrate()
    owner = database.upsert_owner("owner", "e" * 64)
    request = request_document("exact-zero.request.json")
    first = _submit(database, owner, "global-first-key-12", request).job
    second = _submit(database, owner, "global-second-key-1", request).job
    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(lambda index: Database(settings).claim_job(f"global-w{index}"), range(2)))
    winners = [item for item in claims if item is not None]
    assert len(winners) == 1
    assert winners[0]["id"] in {first["id"], second["id"]}
    remaining = {database.get_job(first["id"])["state"], database.get_job(second["id"])["state"]}
    assert remaining == {"queued", "running"}


def test_password_verifier_rotation_revokes_existing_sessions(settings):
    database = Database(settings)
    database.migrate()
    owner = database.upsert_owner("owner", "f" * 64)
    session_id = database.create_session(owner, "token-digest", "csrf-digest", now=time.time())
    assert database.authenticate_session("token-digest", now=time.time()) is not None
    assert database.upsert_owner("owner", "0" * 64) == owner
    assert database.authenticate_session("token-digest", now=time.time()) is None


def test_session_idle_and_absolute_expiry_are_fail_closed(settings):
    database = Database(settings)
    database.migrate()
    owner = database.upsert_owner("owner", "1" * 64)
    now = time.time()
    database.create_session(owner, "expired-token", "csrf-digest", now=now)
    assert (
        database.authenticate_session(
            "expired-token", now=now + settings.session_idle_seconds + 1
        )
        is None
    )
    connection = database.connect()
    try:
        revoked = connection.execute(
            "SELECT revoked_at FROM sessions WHERE token_digest='expired-token'"
        ).fetchone()[0]
    finally:
        connection.close()
    assert revoked is not None


def test_failed_fresh_migration_rolls_back_all_schema_objects(settings, monkeypatch):
    database_path = settings.database_path
    monkeypatch.setattr(
        database_module,
        "MIGRATION_1",
        database_module.MIGRATION_1 + "\nTHIS IS NOT VALID SQL;\n",
    )
    with pytest.raises(sqlite3.DatabaseError):
        Database(settings).migrate()
    connection = sqlite3.connect(database_path)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
    finally:
        connection.close()
    assert tables == set()


def test_version_one_database_is_atomically_upgraded(settings):
    connection = sqlite3.connect(settings.database_path)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.executescript(
            database_module.MIGRATION_1
            + "\nINSERT INTO schema_migrations(version,applied_at) VALUES(1,0.0);"
        )
    finally:
        connection.close()
    database = Database(settings)
    database.migrate()
    assert database.schema_version() == SCHEMA_VERSION
    connection = database.connect()
    try:
        triggers = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger'"
            )
        }
    finally:
        connection.close()
    assert triggers == {"job_events_no_update", "job_events_no_delete"}


def test_version_two_database_preserves_jobs_and_accepts_forward(settings):
    connection = sqlite3.connect(settings.database_path)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.executescript(
            database_module.MIGRATION_1
            + "\nINSERT INTO schema_migrations(version,applied_at) VALUES(1,0.0);"
            + database_module.MIGRATION_2
            + "\nINSERT INTO schema_migrations(version,applied_at) VALUES(2,0.0);"
        )
        connection.execute(
            "INSERT INTO users(username,verifier_fingerprint,created_at,updated_at) "
            "VALUES('owner',?,0.0,0.0)",
            ("a" * 64,),
        )
        request = request_document("exact-zero.request.json")
        parsed = KernelRequest.from_mapping(request)
        connection.execute(
            "INSERT INTO jobs(id,owner_id,kind,idempotency_key,request_sha256,"
            "kernel_request_sha256,request_json,state,created_at,updated_at) "
            "VALUES('existing',1,'exact','legacy-key',?,?,?,'queued',0.0,0.0)",
            (
                hashlib.sha256(canonical_json_bytes(request)).hexdigest(),
                parsed.request_sha256,
                canonical_json_bytes(request),
            ),
        )
        connection.commit()
    finally:
        connection.close()

    database = Database(settings)
    database.migrate()

    assert database.schema_version() == SCHEMA_VERSION
    assert database.get_job("existing")["kind"] == "exact"
    connection = database.connect()
    try:
        sql = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='jobs'"
        ).fetchone()[0]
    finally:
        connection.close()
    assert "'forward'" in sql


def test_version_three_database_preserves_jobs_and_adds_experimental_exact(settings):
    connection = sqlite3.connect(settings.database_path)
    try:
        connection.execute("PRAGMA journal_mode=WAL")
        connection.executescript(
            database_module.MIGRATION_1
            + "\nINSERT INTO schema_migrations(version,applied_at) VALUES(1,0.0);"
            + database_module.MIGRATION_2
            + "\nINSERT INTO schema_migrations(version,applied_at) VALUES(2,0.0);"
            + database_module.MIGRATION_3
            + "\nINSERT INTO schema_migrations(version,applied_at) VALUES(3,0.0);"
        )
        connection.execute(
            "INSERT INTO users(username,verifier_fingerprint,created_at,updated_at) "
            "VALUES('owner',?,0.0,0.0)",
            ("b" * 64,),
        )
        request = request_document("exact-zero.request.json")
        parsed = KernelRequest.from_mapping(request)
        connection.execute(
            "INSERT INTO jobs(id,owner_id,kind,idempotency_key,request_sha256,"
            "kernel_request_sha256,request_json,state,created_at,updated_at) "
            "VALUES('v3-existing',1,'exact','v3-key',?,?,?,'queued',0.0,0.0)",
            (
                hashlib.sha256(canonical_json_bytes(request)).hexdigest(),
                parsed.request_sha256,
                canonical_json_bytes(request),
            ),
        )
        connection.commit()
    finally:
        connection.close()

    database = Database(settings)
    database.migrate()
    assert database.schema_version() == 4
    assert database.get_job("v3-existing")["kind"] == "exact"
    connection = database.connect()
    try:
        sql = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='jobs'"
        ).fetchone()[0]
    finally:
        connection.close()
    assert "'experimental_exact'" in sql
