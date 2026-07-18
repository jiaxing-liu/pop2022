"""SQLite WAL state machine for sessions, jobs, workers, and artifacts."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import stat
import time
from typing import Any, Iterator, Mapping
import uuid

from service.config import Settings


SCHEMA_VERSION = 4
NONTERMINAL_STATES = ("queued", "running", "cancel_requested")
TERMINAL_STATES = (
    "succeeded",
    "failed",
    "cancelled",
    "timed_out",
    "interrupted",
)
JOB_STATES = (*NONTERMINAL_STATES, *TERMINAL_STATES)


class DatabaseError(RuntimeError):
    pass


class IdempotencyConflict(DatabaseError):
    pass


class AdmissionLimited(DatabaseError):
    def __init__(self, reason: str, retry_after: int = 30) -> None:
        super().__init__(reason)
        self.reason = reason
        self.retry_after = retry_after


class StateConflict(DatabaseError):
    pass


def _canonical_json(value: Mapping[str, Any]) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _mount_type(path: Path) -> str | None:
    """Return Linux mount fstype for the longest containing mount, if available."""

    mountinfo = Path("/proc/self/mountinfo")
    if not mountinfo.is_file():
        return None
    resolved = path.resolve()
    matches: list[tuple[int, str]] = []
    for line in mountinfo.read_text(encoding="utf-8").splitlines():
        fields = line.split()
        try:
            separator = fields.index("-")
            mount_point = Path(fields[4].replace("\\040", " ")).resolve()
            resolved.relative_to(mount_point)
        except (ValueError, OSError):
            continue
        matches.append((len(mount_point.parts), fields[separator + 1]))
    return max(matches)[1] if matches else None


def ensure_local_filesystem(path: Path) -> None:
    fstype = _mount_type(path)
    forbidden = {"nfs", "nfs4", "cifs", "smb3", "9p", "ceph", "fuse.sshfs"}
    if fstype in forbidden:
        raise DatabaseError(f"SQLite WAL data root uses forbidden filesystem {fstype}")


MIGRATION_1 = """
CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at REAL NOT NULL
) STRICT;

CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    verifier_fingerprint TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)),
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
) STRICT;

CREATE TABLE login_challenges (
    binding_digest TEXT PRIMARY KEY,
    csrf_digest TEXT NOT NULL,
    expires_at REAL NOT NULL,
    consumed_at REAL,
    created_at REAL NOT NULL
) STRICT;

CREATE TABLE sessions (
    id TEXT PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    token_digest TEXT NOT NULL UNIQUE,
    csrf_digest TEXT NOT NULL,
    created_at REAL NOT NULL,
    last_seen_at REAL NOT NULL,
    idle_expires_at REAL NOT NULL,
    absolute_expires_at REAL NOT NULL,
    revoked_at REAL
) STRICT;

CREATE TABLE jobs (
    id TEXT PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    kind TEXT NOT NULL CHECK(kind IN ('exact','exact_geqdsk')),
    idempotency_key TEXT NOT NULL,
    request_sha256 TEXT NOT NULL,
    kernel_request_sha256 TEXT NOT NULL,
    request_json BLOB NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('queued','running','cancel_requested','succeeded','failed','cancelled','timed_out','interrupted')),
    version INTEGER NOT NULL DEFAULT 0,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    started_at REAL,
    finished_at REAL,
    lease_owner TEXT,
    lease_expires_at REAL,
    heartbeat_at REAL,
    child_pid INTEGER CHECK(child_pid IS NULL OR child_pid > 0),
    child_start_ticks INTEGER CHECK(child_start_ticks IS NULL OR child_start_ticks > 0),
    progress REAL NOT NULL DEFAULT 0.0 CHECK(progress >= 0.0 AND progress <= 1.0),
    kernel_status TEXT,
    error_code TEXT,
    error_message TEXT,
    result_json BLOB,
    result_sha256 TEXT,
    artifact_manifest_sha256 TEXT,
    UNIQUE(owner_id, kind, idempotency_key)
) STRICT;

CREATE INDEX jobs_queue_idx ON jobs(state, created_at);
CREATE INDEX jobs_owner_state_idx ON jobs(owner_id, state);

CREATE TABLE job_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL REFERENCES jobs(id),
    sequence INTEGER NOT NULL,
    from_state TEXT,
    to_state TEXT NOT NULL,
    category TEXT NOT NULL,
    detail TEXT,
    created_at REAL NOT NULL,
    UNIQUE(job_id, sequence)
) STRICT;

CREATE TABLE workers (
    id TEXT PRIMARY KEY,
    service_version TEXT NOT NULL,
    kernel_version TEXT NOT NULL,
    status TEXT NOT NULL,
    heartbeat_at REAL NOT NULL,
    current_job_id TEXT REFERENCES jobs(id)
) STRICT;

CREATE TABLE artifact_bundles (
    manifest_sha256 TEXT PRIMARY KEY,
    request_sha256 TEXT NOT NULL,
    operation TEXT NOT NULL,
    storage_relpath TEXT NOT NULL UNIQUE,
    created_at REAL NOT NULL
) STRICT;

CREATE TABLE artifacts (
    id TEXT PRIMARY KEY,
    manifest_sha256 TEXT NOT NULL REFERENCES artifact_bundles(manifest_sha256),
    relative_path TEXT NOT NULL,
    media_type TEXT NOT NULL,
    size_bytes INTEGER NOT NULL CHECK(size_bytes >= 0),
    sha256 TEXT NOT NULL,
    UNIQUE(manifest_sha256, relative_path)
) STRICT;

CREATE TABLE job_artifacts (
    job_id TEXT NOT NULL REFERENCES jobs(id),
    artifact_id TEXT NOT NULL REFERENCES artifacts(id),
    PRIMARY KEY(job_id, artifact_id)
) STRICT;
"""


MIGRATION_2 = """
CREATE TRIGGER job_events_no_update
BEFORE UPDATE ON job_events
BEGIN
    SELECT RAISE(ABORT, 'job_events are append-only');
END;

CREATE TRIGGER job_events_no_delete
BEFORE DELETE ON job_events
BEGIN
    SELECT RAISE(ABORT, 'job_events are append-only');
END;
"""


MIGRATION_3 = """
CREATE TABLE jobs_v3 (
    id TEXT PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    kind TEXT NOT NULL CHECK(kind IN ('forward','exact','exact_geqdsk')),
    idempotency_key TEXT NOT NULL,
    request_sha256 TEXT NOT NULL,
    kernel_request_sha256 TEXT NOT NULL,
    request_json BLOB NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('queued','running','cancel_requested','succeeded','failed','cancelled','timed_out','interrupted')),
    version INTEGER NOT NULL DEFAULT 0,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    started_at REAL,
    finished_at REAL,
    lease_owner TEXT,
    lease_expires_at REAL,
    heartbeat_at REAL,
    child_pid INTEGER CHECK(child_pid IS NULL OR child_pid > 0),
    child_start_ticks INTEGER CHECK(child_start_ticks IS NULL OR child_start_ticks > 0),
    progress REAL NOT NULL DEFAULT 0.0 CHECK(progress >= 0.0 AND progress <= 1.0),
    kernel_status TEXT,
    error_code TEXT,
    error_message TEXT,
    result_json BLOB,
    result_sha256 TEXT,
    artifact_manifest_sha256 TEXT,
    UNIQUE(owner_id, kind, idempotency_key)
) STRICT;

INSERT INTO jobs_v3 SELECT * FROM jobs;
DROP TABLE jobs;
ALTER TABLE jobs_v3 RENAME TO jobs;
CREATE INDEX jobs_queue_idx ON jobs(state, created_at);
CREATE INDEX jobs_owner_state_idx ON jobs(owner_id, state);
"""


MIGRATION_4 = """
CREATE TABLE jobs_v4 (
    id TEXT PRIMARY KEY,
    owner_id INTEGER NOT NULL REFERENCES users(id),
    kind TEXT NOT NULL CHECK(kind IN ('forward','exact','exact_geqdsk','experimental_exact')),
    idempotency_key TEXT NOT NULL,
    request_sha256 TEXT NOT NULL,
    kernel_request_sha256 TEXT NOT NULL,
    request_json BLOB NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('queued','running','cancel_requested','succeeded','failed','cancelled','timed_out','interrupted')),
    version INTEGER NOT NULL DEFAULT 0,
    attempt_count INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    started_at REAL,
    finished_at REAL,
    lease_owner TEXT,
    lease_expires_at REAL,
    heartbeat_at REAL,
    child_pid INTEGER CHECK(child_pid IS NULL OR child_pid > 0),
    child_start_ticks INTEGER CHECK(child_start_ticks IS NULL OR child_start_ticks > 0),
    progress REAL NOT NULL DEFAULT 0.0 CHECK(progress >= 0.0 AND progress <= 1.0),
    kernel_status TEXT,
    error_code TEXT,
    error_message TEXT,
    result_json BLOB,
    result_sha256 TEXT,
    artifact_manifest_sha256 TEXT,
    UNIQUE(owner_id, kind, idempotency_key)
) STRICT;

INSERT INTO jobs_v4 SELECT * FROM jobs;
DROP TABLE jobs;
ALTER TABLE jobs_v4 RENAME TO jobs;
CREATE INDEX jobs_queue_idx ON jobs(state, created_at);
CREATE INDEX jobs_owner_state_idx ON jobs(owner_id, state);
"""


@dataclass(frozen=True)
class Submission:
    job: dict[str, Any]
    created: bool


class Database:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(
            self.settings.database_path,
            timeout=self.settings.sqlite_busy_timeout_ms / 1000,
            isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute(f"PRAGMA busy_timeout={self.settings.sqlite_busy_timeout_ms}")
        return connection

    @contextmanager
    def immediate(self) -> Iterator[sqlite3.Connection]:
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def migrate(self) -> None:
        if not self.settings.db_dir.is_dir() or self.settings.db_dir.is_symlink():
            raise DatabaseError("database directory must be pre-created and real")
        ensure_local_filesystem(self.settings.db_dir)
        lock_path = self.settings.db_dir / ".schema-migration.lock"
        flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(lock_path, flags, 0o600)
        except OSError as error:
            raise DatabaseError("cannot open the schema migration lock") from error
        try:
            if not stat.S_ISREG(os.fstat(descriptor).st_mode):
                raise DatabaseError("schema migration lock is not a regular file")
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            self._migrate_locked()
        except OSError as error:
            raise DatabaseError("cannot acquire the schema migration lock") from error
        finally:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
            finally:
                os.close(descriptor)

    def _migrate_locked(self) -> None:
        """Apply migrations while holding the data-root process lock."""

        connection = self.connect()
        try:
            mode = connection.execute("PRAGMA journal_mode=WAL").fetchone()[0]
            if str(mode).lower() != "wal":
                raise DatabaseError("SQLite refused WAL mode")
            connection.execute("PRAGMA synchronous=FULL")
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            if "schema_migrations" not in tables:
                try:
                    connection.executescript(
                        "BEGIN IMMEDIATE;\n"
                        + MIGRATION_1
                        + "\nINSERT INTO schema_migrations(version,applied_at) "
                        + f"VALUES(1,{time.time():.9f});\nCOMMIT;\n"
                    )
                except Exception:
                    if connection.in_transaction:
                        connection.rollback()
                    raise
            versions = [
                row[0]
                for row in connection.execute(
                    "SELECT version FROM schema_migrations ORDER BY version"
                )
            ]
            if versions == [1]:
                try:
                    connection.executescript(
                        "BEGIN IMMEDIATE;\n"
                        + MIGRATION_2
                        + "\nINSERT INTO schema_migrations(version,applied_at) "
                        + f"VALUES(2,{time.time():.9f});\nCOMMIT;\n"
                    )
                except Exception:
                    if connection.in_transaction:
                        connection.rollback()
                    raise
            versions = [
                row[0]
                for row in connection.execute(
                    "SELECT version FROM schema_migrations ORDER BY version"
                )
            ]
            if versions == [1, 2]:
                try:
                    connection.execute("PRAGMA foreign_keys=OFF")
                    connection.executescript(
                        "BEGIN IMMEDIATE;\n"
                        + MIGRATION_3
                        + "\nINSERT INTO schema_migrations(version,applied_at) "
                        + f"VALUES(3,{time.time():.9f});\nCOMMIT;\n"
                    )
                except Exception:
                    if connection.in_transaction:
                        connection.rollback()
                    raise
                finally:
                    connection.execute("PRAGMA foreign_keys=ON")
                foreign_key_errors = connection.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall()
                if foreign_key_errors:
                    raise DatabaseError(
                        "schema migration left invalid foreign keys"
                    )
            versions = [
                row[0]
                for row in connection.execute(
                    "SELECT version FROM schema_migrations ORDER BY version"
                )
            ]
            if versions == [1, 2, 3]:
                try:
                    connection.execute("PRAGMA foreign_keys=OFF")
                    connection.executescript(
                        "BEGIN IMMEDIATE;\n"
                        + MIGRATION_4
                        + "\nINSERT INTO schema_migrations(version,applied_at) "
                        + f"VALUES(4,{time.time():.9f});\nCOMMIT;\n"
                    )
                except Exception:
                    if connection.in_transaction:
                        connection.rollback()
                    raise
                finally:
                    connection.execute("PRAGMA foreign_keys=ON")
                foreign_key_errors = connection.execute(
                    "PRAGMA foreign_key_check"
                ).fetchall()
                if foreign_key_errors:
                    raise DatabaseError(
                        "schema migration left invalid foreign keys"
                    )
            versions = [
                row[0]
                for row in connection.execute(
                    "SELECT version FROM schema_migrations ORDER BY version"
                )
            ]
            if versions != list(range(1, SCHEMA_VERSION + 1)):
                raise DatabaseError(f"unsupported schema migration set: {versions}")
            fk = connection.execute("PRAGMA foreign_keys").fetchone()[0]
            journal = connection.execute("PRAGMA journal_mode").fetchone()[0]
            if fk != 1 or str(journal).lower() != "wal":
                raise DatabaseError("required SQLite PRAGMAs are inactive")
        finally:
            connection.close()

    def sanitize_restored_state(self, *, now: float | None = None) -> dict[str, int]:
        """Remove live authority from a cold restore before it can be served."""

        when = time.time() if now is None else now
        counts = {"sessions_revoked": 0, "challenges_deleted": 0, "jobs_recovered": 0}
        with self.immediate() as connection:
            counts["sessions_revoked"] = connection.execute(
                "UPDATE sessions SET revoked_at=? WHERE revoked_at IS NULL", (when,)
            ).rowcount
            counts["challenges_deleted"] = connection.execute(
                "DELETE FROM login_challenges"
            ).rowcount
            active = connection.execute(
                "SELECT id,state FROM jobs WHERE state IN ('running','cancel_requested') "
                "ORDER BY created_at,id"
            ).fetchall()
            for row in active:
                target = "cancelled" if row["state"] == "cancel_requested" else "interrupted"
                code = "restore_cancelled" if target == "cancelled" else "restore_interrupted"
                message = "active execution authority was invalidated by cold restore"
                connection.execute(
                    "UPDATE jobs SET state=?,version=version+1,updated_at=?,finished_at=?,"
                    "lease_owner=NULL,lease_expires_at=NULL,heartbeat_at=NULL,"
                    "child_pid=NULL,child_start_ticks=NULL,error_code=?,error_message=? "
                    "WHERE id=? AND state=?",
                    (target, when, when, code, message, row["id"], row["state"]),
                )
                self._event(
                    connection,
                    row["id"],
                    row["state"],
                    target,
                    code,
                    message,
                    when,
                )
                counts["jobs_recovered"] += 1
            connection.execute(
                "UPDATE workers SET status='offline',current_job_id=NULL"
            )
        return counts

    def schema_version(self) -> int:
        connection = self.connect()
        try:
            row = connection.execute("SELECT MAX(version) FROM schema_migrations").fetchone()
            return int(row[0] or 0)
        finally:
            connection.close()

    def integrity(self) -> dict[str, Any]:
        connection = self.connect()
        try:
            quick = [row[0] for row in connection.execute("PRAGMA integrity_check")]
            foreign = [tuple(row) for row in connection.execute("PRAGMA foreign_key_check")]
            journal = str(connection.execute("PRAGMA journal_mode").fetchone()[0]).lower()
            state_errors = connection.execute(
                """
                SELECT COUNT(*) FROM jobs j
                WHERE (
                    j.state='succeeded' AND (
                        j.result_json IS NULL OR j.result_sha256 IS NULL
                        OR j.artifact_manifest_sha256 IS NULL
                        OR NOT EXISTS (
                            SELECT 1 FROM artifact_bundles b
                            WHERE b.manifest_sha256=j.artifact_manifest_sha256
                        )
                        OR NOT EXISTS (
                            SELECT 1 FROM job_artifacts ja WHERE ja.job_id=j.id
                        )
                    )
                ) OR (
                    j.state!='succeeded' AND (
                        j.result_json IS NOT NULL OR j.result_sha256 IS NOT NULL
                        OR j.artifact_manifest_sha256 IS NOT NULL
                    )
                ) OR (
                    (j.child_pid IS NULL) != (j.child_start_ticks IS NULL)
                ) OR (
                    j.state NOT IN ('running','cancel_requested')
                    AND j.child_pid IS NOT NULL
                )
                """
            ).fetchone()[0]
            return {
                "success": quick == ["ok"] and not foreign and journal == "wal" and state_errors == 0,
                "integrity": quick,
                "foreign_key_errors": foreign,
                "job_state_errors": int(state_errors),
                "journal_mode": journal,
                "schema_version": self.schema_version(),
            }
        finally:
            connection.close()

    def upsert_owner(self, username: str, verifier_fingerprint: str) -> int:
        now = time.time()
        with self.immediate() as connection:
            row = connection.execute(
                "SELECT id,verifier_fingerprint FROM users WHERE username=?", (username,)
            ).fetchone()
            if row is None:
                cursor = connection.execute(
                    "INSERT INTO users(username,verifier_fingerprint,created_at,updated_at) VALUES(?,?,?,?)",
                    (username, verifier_fingerprint, now, now),
                )
                return int(cursor.lastrowid)
            if row["verifier_fingerprint"] != verifier_fingerprint:
                connection.execute(
                    "UPDATE users SET verifier_fingerprint=?,updated_at=? WHERE id=?",
                    (verifier_fingerprint, now, row["id"]),
                )
                connection.execute(
                    "UPDATE sessions SET revoked_at=? WHERE owner_id=? AND revoked_at IS NULL",
                    (now, row["id"]),
                )
            return int(row["id"])

    def create_login_challenge(
        self, binding_digest: str, csrf_digest: str, expires_at: float
    ) -> None:
        now = time.time()
        with self.immediate() as connection:
            connection.execute(
                "DELETE FROM login_challenges WHERE expires_at <= ? OR consumed_at IS NOT NULL",
                (now,),
            )
            connection.execute(
                "INSERT INTO login_challenges(binding_digest,csrf_digest,expires_at,created_at) VALUES(?,?,?,?)",
                (binding_digest, csrf_digest, expires_at, now),
            )

    def consume_login_challenge(
        self, binding_digest: str, csrf_digest: str, *, now: float
    ) -> bool:
        with self.immediate() as connection:
            cursor = connection.execute(
                "UPDATE login_challenges SET consumed_at=? WHERE binding_digest=? AND csrf_digest=? AND consumed_at IS NULL AND expires_at>?",
                (now, binding_digest, csrf_digest, now),
            )
            return cursor.rowcount == 1

    def create_session(
        self,
        owner_id: int,
        token_digest: str,
        csrf_digest: str,
        *,
        now: float,
    ) -> str:
        session_id = str(uuid.uuid4())
        with self.immediate() as connection:
            connection.execute(
                "UPDATE sessions SET revoked_at=? WHERE owner_id=? AND revoked_at IS NULL",
                (now, owner_id),
            )
            connection.execute(
                "INSERT INTO sessions(id,owner_id,token_digest,csrf_digest,created_at,last_seen_at,idle_expires_at,absolute_expires_at) VALUES(?,?,?,?,?,?,?,?)",
                (
                    session_id,
                    owner_id,
                    token_digest,
                    csrf_digest,
                    now,
                    now,
                    now + self.settings.session_idle_seconds,
                    now + self.settings.session_absolute_seconds,
                ),
            )
        return session_id

    def authenticate_session(
        self, token_digest: str, *, now: float, touch: bool = True
    ) -> dict[str, Any] | None:
        with self.immediate() as connection:
            row = connection.execute(
                "SELECT s.*,u.username,u.enabled FROM sessions s JOIN users u ON u.id=s.owner_id WHERE s.token_digest=?",
                (token_digest,),
            ).fetchone()
            if row is None:
                return None
            if (
                row["revoked_at"] is not None
                or not row["enabled"]
                or row["idle_expires_at"] <= now
                or row["absolute_expires_at"] <= now
            ):
                if row["revoked_at"] is None:
                    connection.execute(
                        "UPDATE sessions SET revoked_at=? WHERE id=?", (now, row["id"])
                    )
                return None
            if touch:
                idle = min(
                    row["absolute_expires_at"], now + self.settings.session_idle_seconds
                )
                connection.execute(
                    "UPDATE sessions SET last_seen_at=?,idle_expires_at=? WHERE id=?",
                    (now, idle, row["id"]),
                )
            return dict(row)

    def revoke_session(self, session_id: str, *, now: float) -> None:
        with self.immediate() as connection:
            connection.execute(
                "UPDATE sessions SET revoked_at=? WHERE id=? AND revoked_at IS NULL",
                (now, session_id),
            )

    def rotate_session_csrf(self, session_id: str, csrf_digest: str) -> bool:
        with self.immediate() as connection:
            cursor = connection.execute(
                "UPDATE sessions SET csrf_digest=? WHERE id=? AND revoked_at IS NULL",
                (csrf_digest, session_id),
            )
            return cursor.rowcount == 1

    @staticmethod
    def _event(
        connection: sqlite3.Connection,
        job_id: str,
        from_state: str | None,
        to_state: str,
        category: str,
        detail: str | None,
        now: float,
    ) -> None:
        sequence = connection.execute(
            "SELECT COALESCE(MAX(sequence),0)+1 FROM job_events WHERE job_id=?",
            (job_id,),
        ).fetchone()[0]
        connection.execute(
            "INSERT INTO job_events(job_id,sequence,from_state,to_state,category,detail,created_at) VALUES(?,?,?,?,?,?,?)",
            (job_id, sequence, from_state, to_state, category, detail, now),
        )

    def submit_job(
        self,
        *,
        owner_id: int,
        kind: str,
        idempotency_key: str,
        request_sha256: str,
        kernel_request_sha256: str,
        request: Mapping[str, Any],
    ) -> Submission:
        now = time.time()
        encoded = _canonical_json(request)
        with self.immediate() as connection:
            existing = connection.execute(
                "SELECT * FROM jobs WHERE owner_id=? AND kind=? AND idempotency_key=?",
                (owner_id, kind, idempotency_key),
            ).fetchone()
            if existing is not None:
                if existing["request_sha256"] != request_sha256:
                    raise IdempotencyConflict("idempotency key has different content")
                return Submission(self._job_mapping(existing), False)
            queued = connection.execute(
                "SELECT COUNT(*) FROM jobs WHERE state='queued'"
            ).fetchone()[0]
            if queued >= self.settings.max_queued_jobs:
                raise AdmissionLimited("global queue limit reached")
            placeholders = ",".join("?" for _ in NONTERMINAL_STATES)
            owner_active = connection.execute(
                f"SELECT COUNT(*) FROM jobs WHERE owner_id=? AND state IN ({placeholders})",
                (owner_id, *NONTERMINAL_STATES),
            ).fetchone()[0]
            if owner_active >= self.settings.max_owner_nonterminal_jobs:
                raise AdmissionLimited("owner nonterminal job limit reached")
            job_id = str(uuid.uuid4())
            connection.execute(
                "INSERT INTO jobs(id,owner_id,kind,idempotency_key,request_sha256,kernel_request_sha256,request_json,state,created_at,updated_at) VALUES(?,?,?,?,?,?,?,'queued',?,?)",
                (
                    job_id,
                    owner_id,
                    kind,
                    idempotency_key,
                    request_sha256,
                    kernel_request_sha256,
                    encoded,
                    now,
                    now,
                ),
            )
            self._event(connection, job_id, None, "queued", "admitted", None, now)
            row = connection.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            return Submission(self._job_mapping(row), True)

    @staticmethod
    def _job_mapping(row: sqlite3.Row) -> dict[str, Any]:
        result = dict(row)
        for key in ("request_json", "result_json"):
            raw = result.get(key)
            if raw is not None:
                result[key.removesuffix("_json")] = json.loads(raw)
            result.pop(key, None)
        return result

    def get_job(self, job_id: str, *, owner_id: int | None = None) -> dict[str, Any] | None:
        connection = self.connect()
        try:
            if owner_id is None:
                row = connection.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            else:
                row = connection.execute(
                    "SELECT * FROM jobs WHERE id=? AND owner_id=?", (job_id, owner_id)
                ).fetchone()
            return None if row is None else self._job_mapping(row)
        finally:
            connection.close()

    def request_cancel(self, job_id: str, *, owner_id: int) -> dict[str, Any] | None:
        now = time.time()
        with self.immediate() as connection:
            row = connection.execute(
                "SELECT * FROM jobs WHERE id=? AND owner_id=?", (job_id, owner_id)
            ).fetchone()
            if row is None:
                return None
            current = row["state"]
            target = "cancelled" if current == "queued" else (
                "cancel_requested" if current == "running" else current
            )
            if target != current:
                finished = now if target == "cancelled" else None
                connection.execute(
                    "UPDATE jobs SET state=?,updated_at=?,finished_at=COALESCE(?,finished_at),version=version+1 WHERE id=? AND state=?",
                    (target, now, finished, job_id, current),
                )
                self._event(
                    connection, job_id, current, target, "cancel_requested", None, now
                )
            updated = connection.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            return self._job_mapping(updated)

    def claim_job(self, worker_id: str) -> dict[str, Any] | None:
        now = time.time()
        with self.immediate() as connection:
            active = connection.execute(
                "SELECT 1 FROM jobs WHERE state IN ('running','cancel_requested') AND lease_expires_at>? LIMIT 1",
                (now,),
            ).fetchone()
            if active is not None:
                return None
            row = connection.execute(
                "SELECT * FROM jobs WHERE state='queued' ORDER BY created_at,id LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            cursor = connection.execute(
                "UPDATE jobs SET state='running',version=version+1,attempt_count=attempt_count+1,started_at=COALESCE(started_at,?),updated_at=?,heartbeat_at=?,lease_owner=?,lease_expires_at=? WHERE id=? AND state='queued' AND version=?",
                (
                    now,
                    now,
                    now,
                    worker_id,
                    now + self.settings.worker_lease_seconds,
                    row["id"],
                    row["version"],
                ),
            )
            if cursor.rowcount != 1:
                return None
            self._event(
                connection, row["id"], "queued", "running", "claimed", worker_id, now
            )
            connection.execute(
                "UPDATE workers SET current_job_id=?,heartbeat_at=? WHERE id=?",
                (row["id"], now, worker_id),
            )
            claimed = connection.execute("SELECT * FROM jobs WHERE id=?", (row["id"],)).fetchone()
            return self._job_mapping(claimed)

    def heartbeat(self, worker_id: str, service_version: str, kernel_version: str, current_job_id: str | None) -> None:
        now = time.time()
        with self.immediate() as connection:
            connection.execute(
                "INSERT INTO workers(id,service_version,kernel_version,status,heartbeat_at,current_job_id) VALUES(?,?,?,'online',?,?) ON CONFLICT(id) DO UPDATE SET service_version=excluded.service_version,kernel_version=excluded.kernel_version,status='online',heartbeat_at=excluded.heartbeat_at,current_job_id=excluded.current_job_id",
                (worker_id, service_version, kernel_version, now, current_job_id),
            )
            if current_job_id is not None:
                connection.execute(
                    "UPDATE jobs SET heartbeat_at=?,lease_expires_at=?,updated_at=? WHERE id=? AND lease_owner=? AND state IN ('running','cancel_requested')",
                    (
                        now,
                        now + self.settings.worker_lease_seconds,
                        now,
                        current_job_id,
                        worker_id,
                    ),
                )

    def record_child_process(
        self,
        job_id: str,
        worker_id: str,
        *,
        pid: int,
        start_ticks: int,
    ) -> None:
        """Bind an active lease to a Linux process identity, not a reusable PID alone."""

        if pid <= 0 or start_ticks <= 0:
            raise ValueError("child process identity must be positive")
        now = time.time()
        with self.immediate() as connection:
            cursor = connection.execute(
                "UPDATE jobs SET child_pid=?,child_start_ticks=?,updated_at=? "
                "WHERE id=? AND lease_owner=? AND state IN ('running','cancel_requested') "
                "AND child_pid IS NULL AND child_start_ticks IS NULL",
                (pid, start_ticks, now, job_id, worker_id),
            )
            if cursor.rowcount != 1:
                raise StateConflict("job lost its lease before child registration")

    def clear_child_process(
        self,
        job_id: str,
        *,
        pid: int,
        start_ticks: int,
    ) -> None:
        """Clear only the exact recorded process identity after it is gone."""

        with self.immediate() as connection:
            cursor = connection.execute(
                "UPDATE jobs SET child_pid=NULL,child_start_ticks=NULL "
                "WHERE id=? AND child_pid=? AND child_start_ticks=?",
                (job_id, pid, start_ticks),
            )
            if cursor.rowcount != 1:
                raise StateConflict("recorded child identity changed before cleanup")

    def expired_child_processes(self, *, now: float | None = None) -> list[dict[str, Any]]:
        """Return recorded children whose worker lease is proven expired."""

        when = time.time() if now is None else now
        connection = self.connect()
        try:
            return [
                dict(row)
                for row in connection.execute(
                    "SELECT id,lease_owner,child_pid,child_start_ticks "
                    "FROM jobs WHERE state IN ('running','cancel_requested') "
                    "AND lease_expires_at IS NOT NULL AND lease_expires_at<=? "
                    "AND child_pid IS NOT NULL AND child_start_ticks IS NOT NULL "
                    "ORDER BY created_at,id",
                    (when,),
                )
            ]
        finally:
            connection.close()

    def worker_ready(
        self,
        *,
        service_version: str,
        kernel_version: str,
        now: float | None = None,
    ) -> bool:
        when = time.time() if now is None else now
        connection = self.connect()
        try:
            row = connection.execute(
                "SELECT MAX(heartbeat_at) FROM workers WHERE status='online' "
                "AND service_version=? AND kernel_version=?",
                (service_version, kernel_version),
            ).fetchone()
            return row[0] is not None and row[0] > when - self.settings.worker_stale_seconds
        finally:
            connection.close()

    def state(self, job_id: str) -> str | None:
        connection = self.connect()
        try:
            row = connection.execute("SELECT state FROM jobs WHERE id=?", (job_id,)).fetchone()
            return None if row is None else str(row[0])
        finally:
            connection.close()

    def finish_failure(
        self,
        job_id: str,
        worker_id: str,
        *,
        target: str,
        error_code: str,
        error_message: str,
        kernel_status: str | None = None,
    ) -> None:
        if target not in {"failed", "cancelled", "timed_out", "interrupted"}:
            raise ValueError("invalid failure target")
        now = time.time()
        with self.immediate() as connection:
            row = connection.execute("SELECT state FROM jobs WHERE id=?", (job_id,)).fetchone()
            if row is None or row["state"] not in {"running", "cancel_requested"}:
                raise StateConflict("job is not active")
            cursor = connection.execute(
                "UPDATE jobs SET state=?,version=version+1,updated_at=?,finished_at=?,lease_owner=NULL,lease_expires_at=NULL,heartbeat_at=NULL,child_pid=NULL,child_start_ticks=NULL,error_code=?,error_message=?,kernel_status=?,result_json=NULL,result_sha256=NULL,artifact_manifest_sha256=NULL WHERE id=? AND lease_owner=?",
                (
                    target,
                    now,
                    now,
                    error_code,
                    error_message[:1000],
                    kernel_status,
                    job_id,
                    worker_id,
                ),
            )
            if cursor.rowcount != 1:
                raise StateConflict("job lost its active lease before failure finalization")
            self._event(
                connection, job_id, row["state"], target, error_code, error_message[:500], now
            )

    def interrupt_or_requeue(
        self, job_id: str, worker_id: str, *, error_message: str
    ) -> str:
        """Recover a proven child/infrastructure crash, at most once."""

        now = time.time()
        with self.immediate() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if (
                row is None
                or row["state"] not in {"running", "cancel_requested"}
                or row["lease_owner"] != worker_id
            ):
                raise StateConflict("job lost its active lease during interruption")
            if row["state"] == "cancel_requested":
                target = "cancelled"
            elif (
                row["attempt_count"] < self.settings.max_job_attempts
                and row["artifact_manifest_sha256"] is None
            ):
                target = "queued"
            else:
                target = "interrupted"
            cursor = connection.execute(
                "UPDATE jobs SET state=?,version=version+1,updated_at=?,finished_at=?,lease_owner=NULL,lease_expires_at=NULL,heartbeat_at=NULL,child_pid=NULL,child_start_ticks=NULL,error_code=?,error_message=? WHERE id=? AND lease_owner=? AND state IN ('running','cancel_requested')",
                (
                    target,
                    now,
                    None if target == "queued" else now,
                    "worker_interrupted",
                    error_message[:1000],
                    job_id,
                    worker_id,
                ),
            )
            if cursor.rowcount != 1:
                raise StateConflict("interruption compare-and-swap failed")
            self._event(
                connection,
                job_id,
                row["state"],
                target,
                "worker_interrupted",
                error_message[:500],
                now,
            )
            return target

    def finish_success(
        self,
        job_id: str,
        worker_id: str,
        *,
        result: Mapping[str, Any],
        result_sha256: str,
        manifest_sha256: str,
        operation: str,
        storage_relpath: str,
        artifacts: list[Mapping[str, Any]],
    ) -> None:
        now = time.time()
        encoded = _canonical_json(result)
        with self.immediate() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if row is None or row["state"] != "running" or row["lease_owner"] != worker_id:
                raise StateConflict("job lost its active lease before publication")
            connection.execute(
                "INSERT OR IGNORE INTO artifact_bundles(manifest_sha256,request_sha256,operation,storage_relpath,created_at) VALUES(?,?,?,?,?)",
                (manifest_sha256, row["kernel_request_sha256"], operation, storage_relpath, now),
            )
            for descriptor in artifacts:
                artifact_id = str(uuid.uuid5(uuid.NAMESPACE_URL, manifest_sha256 + ":" + descriptor["relative_path"]))
                connection.execute(
                    "INSERT OR IGNORE INTO artifacts(id,manifest_sha256,relative_path,media_type,size_bytes,sha256) VALUES(?,?,?,?,?,?)",
                    (
                        artifact_id,
                        manifest_sha256,
                        descriptor["relative_path"],
                        descriptor["media_type"],
                        descriptor["size_bytes"],
                        descriptor["sha256"],
                    ),
                )
                connection.execute(
                    "INSERT INTO job_artifacts(job_id,artifact_id) VALUES(?,?)",
                    (job_id, artifact_id),
                )
            cursor = connection.execute(
                "UPDATE jobs SET state='succeeded',version=version+1,updated_at=?,finished_at=?,progress=1.0,lease_owner=NULL,lease_expires_at=NULL,heartbeat_at=NULL,child_pid=NULL,child_start_ticks=NULL,kernel_status=?,error_code=NULL,error_message=NULL,result_json=?,result_sha256=?,artifact_manifest_sha256=? WHERE id=? AND state='running' AND lease_owner=?",
                (
                    now,
                    now,
                    result["status"],
                    encoded,
                    result_sha256,
                    manifest_sha256,
                    job_id,
                    worker_id,
                ),
            )
            if cursor.rowcount != 1:
                raise StateConflict("success finalization compare-and-swap failed")
            self._event(
                connection, job_id, "running", "succeeded", "published", manifest_sha256, now
            )

    def artifact_for_job(
        self, job_id: str, relative_path: str, *, owner_id: int
    ) -> dict[str, Any] | None:
        connection = self.connect()
        try:
            row = connection.execute(
                "SELECT a.*,b.storage_relpath,j.state FROM jobs j JOIN job_artifacts ja ON ja.job_id=j.id JOIN artifacts a ON a.id=ja.artifact_id JOIN artifact_bundles b ON b.manifest_sha256=a.manifest_sha256 WHERE j.id=? AND j.owner_id=? AND j.state='succeeded' AND a.relative_path=?",
                (job_id, owner_id, relative_path),
            ).fetchone()
            return None if row is None else dict(row)
        finally:
            connection.close()

    def bundle_for_job(self, job_id: str, *, owner_id: int) -> dict[str, Any] | None:
        """Return the immutable bundle identity for an owner's published job."""

        connection = self.connect()
        try:
            row = connection.execute(
                "SELECT b.*,j.id AS job_id,j.kind AS job_kind,j.kernel_request_sha256,"
                "j.result_json,j.result_sha256 "
                "FROM jobs j JOIN artifact_bundles b "
                "ON b.manifest_sha256=j.artifact_manifest_sha256 "
                "WHERE j.id=? AND j.owner_id=? AND j.state='succeeded'",
                (job_id, owner_id),
            ).fetchone()
            return None if row is None else dict(row)
        finally:
            connection.close()

    def recover_expired_leases(self, *, now: float | None = None) -> dict[str, int]:
        when = time.time() if now is None else now
        recovered = {"requeued": 0, "cancelled": 0, "interrupted": 0}
        with self.immediate() as connection:
            rows = connection.execute(
                "SELECT * FROM jobs WHERE state IN ('running','cancel_requested') AND lease_expires_at IS NOT NULL AND lease_expires_at<=? AND child_pid IS NULL AND child_start_ticks IS NULL",
                (when,),
            ).fetchall()
            for row in rows:
                if row["state"] == "cancel_requested":
                    target = "cancelled"
                elif row["attempt_count"] < self.settings.max_job_attempts and row["artifact_manifest_sha256"] is None:
                    target = "queued"
                else:
                    target = "interrupted"
                connection.execute(
                    "UPDATE jobs SET state=?,version=version+1,updated_at=?,finished_at=?,lease_owner=NULL,lease_expires_at=NULL,heartbeat_at=NULL,child_pid=NULL,child_start_ticks=NULL,error_code=?,error_message=? WHERE id=?",
                    (
                        target,
                        when,
                        when if target != "queued" else None,
                        "worker_interrupted" if target != "cancelled" else "cancelled",
                        "expired worker lease",
                        row["id"],
                    ),
                )
                self._event(
                    connection,
                    row["id"],
                    row["state"],
                    target,
                    "lease_recovery",
                    "expired worker lease",
                    when,
                )
                recovered["requeued" if target == "queued" else target] += 1
        return recovered

    def completed_bundles(self) -> list[dict[str, Any]]:
        connection = self.connect()
        try:
            return [
                dict(row)
                for row in connection.execute(
                    "SELECT b.*,(SELECT j2.result_json FROM jobs j2 "
                    "WHERE j2.artifact_manifest_sha256=b.manifest_sha256 "
                    "AND j2.state='succeeded' ORDER BY j2.id LIMIT 1) AS result_json "
                    "FROM artifact_bundles b WHERE EXISTS (SELECT 1 FROM jobs j "
                    "WHERE j.artifact_manifest_sha256=b.manifest_sha256 "
                    "AND j.state='succeeded') ORDER BY b.manifest_sha256"
                )
            ]
        finally:
            connection.close()

    def artifacts_for_bundle(self, manifest_sha256: str) -> list[dict[str, Any]]:
        connection = self.connect()
        try:
            return [
                dict(row)
                for row in connection.execute(
                    "SELECT relative_path,media_type,size_bytes,sha256 "
                    "FROM artifacts WHERE manifest_sha256=? ORDER BY relative_path",
                    (manifest_sha256,),
                )
            ]
        finally:
            connection.close()

    def job_events(self, job_id: str) -> list[dict[str, Any]]:
        connection = self.connect()
        try:
            return [
                dict(row)
                for row in connection.execute(
                    "SELECT * FROM job_events WHERE job_id=? ORDER BY sequence", (job_id,)
                )
            ]
        finally:
            connection.close()
