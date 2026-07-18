"""Online SQLite backup and checksum-verified fresh-root restore."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import tempfile
import time
from typing import Iterable
import uuid

from service.config import Settings
from service.database import Database
from service.artifacts import _stored_kernel_version
from solver.kernel.artifacts import verify_artifact_bundle
from solver.kernel.contracts import loads_strict


MANIFEST = "MANIFEST.sha256"
COMPLETE = "COMPLETE"


class BackupError(ValueError):
    pass


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fsync_file(path: Path) -> None:
    with path.open("rb") as stream:
        os.fsync(stream.fileno())


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _safe_relative(text: str) -> PurePosixPath:
    path = PurePosixPath(text)
    if path.is_absolute() or ".." in path.parts or path.as_posix() != text:
        raise BackupError("backup contains an unsafe relative path")
    return path


def _regular_tree(root: Path) -> list[Path]:
    paths: list[Path] = []
    for directory, directories, filenames in os.walk(root, followlinks=False):
        current = Path(directory)
        for name in directories:
            candidate = current / name
            if candidate.is_symlink():
                raise BackupError("backup tree contains a symlink")
        for name in filenames:
            candidate = current / name
            if candidate.is_symlink() or not candidate.is_file():
                raise BackupError("backup tree contains a non-regular file")
            paths.append(candidate)
    return sorted(paths, key=lambda item: item.relative_to(root).as_posix())


def _snapshot_bundles(snapshot_db: Path) -> list[tuple[str, str, str, str, str]]:
    connection = sqlite3.connect(snapshot_db)
    try:
        rows = connection.execute(
            "SELECT b.manifest_sha256,b.request_sha256,b.operation,"
            "b.storage_relpath,(SELECT j2.result_json FROM jobs j2 "
            "WHERE j2.artifact_manifest_sha256=b.manifest_sha256 "
            "AND j2.state='succeeded' ORDER BY j2.id LIMIT 1) AS result_json "
            "FROM artifact_bundles b WHERE EXISTS (SELECT 1 FROM jobs j "
            "WHERE j.artifact_manifest_sha256=b.manifest_sha256 "
            "AND j.state='succeeded') ORDER BY b.manifest_sha256"
        ).fetchall()
        result: list[tuple[str, str, str, str, str]] = []
        for row in rows:
            stored = row[4]
            result_mapping = loads_strict(
                stored.encode("utf-8") if isinstance(stored, str) else bytes(stored)
            )
            result.append((row[0], row[1], row[2], row[3], _stored_kernel_version(result_mapping)))
        return result
    finally:
        connection.close()


def _validate_snapshot_semantics(snapshot_db: Path) -> None:
    connection = sqlite3.connect(snapshot_db)
    try:
        error_count = connection.execute(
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
            )
            """
        ).fetchone()[0]
        if error_count:
            raise BackupError("SQLite snapshot contains inconsistent job publication state")
    finally:
        connection.close()


def create_backup(settings: Settings, destination: Path) -> Path:
    if (
        not settings.db_dir.is_dir()
        or settings.db_dir.is_symlink()
        or not settings.artifact_root.is_dir()
        or settings.artifact_root.is_symlink()
    ):
        raise BackupError("live database/artifact roots must be pre-created and real")
    final = destination.absolute()
    if final.exists() or final.is_symlink():
        raise FileExistsError("backup destination already exists")
    parent = final.parent.resolve(strict=True)
    if final.parent != parent:
        raise BackupError("backup destination parent must not contain symlinks")
    try:
        parent.relative_to(settings.data_root.resolve())
    except ValueError:
        pass
    else:
        raise BackupError("backup destination must be outside the live data root")
    temporary = parent / f".{final.name}.incomplete-{uuid.uuid4()}"
    temporary.mkdir(mode=0o700)
    installed = False
    try:
        database_dir = temporary / "db"
        database_dir.mkdir()
        snapshot = database_dir / settings.database_name
        source = sqlite3.connect(
            f"file:{settings.database_path}?mode=ro", uri=True, timeout=5.0
        )
        try:
            source.execute("PRAGMA foreign_keys=ON")
            target = sqlite3.connect(snapshot)
            try:
                source.backup(target)
            finally:
                target.close()
        finally:
            source.close()
        check = sqlite3.connect(snapshot)
        try:
            if [row[0] for row in check.execute("PRAGMA integrity_check")] != ["ok"]:
                raise BackupError("SQLite snapshot failed integrity_check")
            if list(check.execute("PRAGMA foreign_key_check")):
                raise BackupError("SQLite snapshot failed foreign_key_check")
        finally:
            check.close()
        _validate_snapshot_semantics(snapshot)

        artifact_backup = temporary / "artifacts"
        for (
            manifest_sha,
            request_sha,
            operation,
            storage_relpath,
            kernel_version,
        ) in _snapshot_bundles(snapshot):
            relative = _safe_relative(storage_relpath)
            source_bundle = settings.artifact_root / Path(relative)
            verify_artifact_bundle(
                source_bundle,
                expected_request_sha256=request_sha,
                expected_operation=operation,
                expected_manifest_sha256=manifest_sha,
                expected_kernel_version=kernel_version,
            )
            target_bundle = artifact_backup / Path(relative)
            target_bundle.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source_bundle, target_bundle, symlinks=False)
            verify_artifact_bundle(
                target_bundle,
                expected_request_sha256=request_sha,
                expected_operation=operation,
                expected_manifest_sha256=manifest_sha,
                expected_kernel_version=kernel_version,
            )

        files = _regular_tree(temporary)
        lines = [
            f"{_sha(path)}  {path.relative_to(temporary).as_posix()}"
            for path in files
        ]
        manifest = temporary / MANIFEST
        manifest.write_text("\n".join(lines) + "\n", encoding="ascii")
        for path in (*files, manifest):
            _fsync_file(path)
        for directory in sorted(
            [path for path in temporary.rglob("*") if path.is_dir()],
            key=lambda item: len(item.parts),
            reverse=True,
        ):
            _fsync_directory(directory)
        complete = temporary / COMPLETE
        complete.write_text("verified\n", encoding="ascii")
        _fsync_file(complete)
        _fsync_directory(temporary)
        os.replace(temporary, final)
        installed = True
        _fsync_directory(parent)
        return final
    except sqlite3.Error as error:
        shutil.rmtree(final if installed else temporary, ignore_errors=True)
        raise BackupError("online SQLite backup failed") from error
    except Exception:
        shutil.rmtree(final if installed else temporary, ignore_errors=True)
        raise


def verify_backup(backup: Path) -> dict[str, object]:
    root = backup.resolve(strict=True)
    if root != backup.absolute() or not root.is_dir() or root.is_symlink():
        raise BackupError("backup root is unsafe")
    if not (root / COMPLETE).is_file() or (root / COMPLETE).is_symlink():
        raise BackupError("backup is incomplete")
    manifest_path = root / MANIFEST
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise BackupError("backup manifest is missing")
    expected: dict[str, str] = {}
    for line in manifest_path.read_text(encoding="ascii").splitlines():
        try:
            digest, relative = line.split("  ", 1)
        except ValueError as error:
            raise BackupError("backup manifest line is malformed") from error
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise BackupError("backup manifest digest is malformed")
        safe = _safe_relative(relative).as_posix()
        if safe in expected:
            raise BackupError("backup manifest has duplicate destinations")
        expected[safe] = digest
    actual = {
        path.relative_to(root).as_posix()
        for path in _regular_tree(root)
        if path.relative_to(root).as_posix() not in {MANIFEST, COMPLETE}
    }
    if actual != set(expected):
        raise BackupError("backup manifest and files differ")
    for relative, digest in expected.items():
        path = root / Path(PurePosixPath(relative))
        try:
            path.resolve(strict=True).relative_to(root)
        except (OSError, ValueError) as error:
            raise BackupError("backup file escapes backup root") from error
        if _sha(path) != digest:
            raise BackupError("backup file hash mismatch")
    return {"success": True, "file_count": len(expected), "backup": root.name}


def restore_backup(backup: Path, destination: Path, template: Settings) -> Path:
    verify_backup(backup)
    root = backup.resolve(strict=True)
    final = destination.absolute()
    if final.exists() or final.is_symlink():
        raise FileExistsError("restore destination must be fresh")
    parent = final.parent.resolve(strict=True)
    if final.parent != parent:
        raise BackupError("restore destination parent must not contain symlinks")
    temporary = parent / f".{final.name}.restore-{uuid.uuid4()}"
    temporary.mkdir(mode=0o700)
    installed = False
    try:
        for source in _regular_tree(root):
            if source.relative_to(root).as_posix() in {MANIFEST, COMPLETE}:
                continue
            relative = _safe_relative(source.relative_to(root).as_posix())
            target = temporary / Path(relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target, follow_symlinks=False)
            if _sha(source) != _sha(target):
                raise BackupError("restored file hash mismatch")
        for name in ("work", "locks"):
            (temporary / name).mkdir(mode=0o750)
        (temporary / "artifacts").mkdir(exist_ok=True, mode=0o750)
        os.replace(temporary, final)
        installed = True
        restored = Settings(
            repository_root=template.repository_root,
            data_root=final,
            allowed_origins=template.allowed_origins,
            protected_username=template.protected_username,
            password_verifier_path=template.password_verifier_path,
            token_pepper_path=template.token_pepper_path,
            database_name=template.database_name,
            disk_min_free_bytes=template.disk_min_free_bytes,
        )
        restored.initialize_directories()
        database = Database(restored)
        database.migrate()
        database.sanitize_restored_state()
        integrity = database.integrity()
        if not integrity["success"]:
            raise BackupError("restored database integrity failed")
        for (
            manifest_sha,
            request_sha,
            operation,
            storage_relpath,
            kernel_version,
        ) in _snapshot_bundles(restored.database_path):
            verify_artifact_bundle(
                restored.artifact_root / Path(_safe_relative(storage_relpath)),
                expected_request_sha256=request_sha,
                expected_operation=operation,
                expected_manifest_sha256=manifest_sha,
                expected_kernel_version=kernel_version,
            )
        return final
    except Exception:
        shutil.rmtree(final if installed else temporary, ignore_errors=True)
        raise
