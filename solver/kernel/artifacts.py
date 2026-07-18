"""Atomic, content-addressed artifact publication for Kernel callers."""

from __future__ import annotations

import hashlib
import json
import mimetypes
import os
from pathlib import Path
import shutil
import tempfile
from typing import Callable

from solver.kernel.contracts import (
    CONTRACT_VERSION,
    KERNEL_VERSION,
    OPERATIONS,
    SHA256_RE,
    ArtifactDescriptor,
    loads_strict,
)


MANIFEST_NAME = "manifest.json"
KNOWN_ARTIFACT_KERNEL_VERSIONS = frozenset({"1.0.0", "1.1.0", "1.2.0"})


def _canonical_path(path: str | Path, *, must_exist: bool) -> Path:
    requested = Path(path)
    if any(part == ".." for part in requested.parts):
        raise ValueError("artifact path traversal is forbidden")
    absolute = requested if requested.is_absolute() else Path.cwd() / requested
    try:
        resolved = absolute.resolve(strict=must_exist)
    except OSError as error:
        raise ValueError("artifact path does not exist") from error
    if absolute != resolved:
        raise ValueError("artifact path must not contain symlinks")
    return resolved


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _media_type(path: Path) -> str:
    overrides = {
        ".npz": "application/x-npz",
        ".csv": "text/csv",
        ".json": "application/json",
        ".png": "image/png",
    }
    if path.name == "gfile" or path.suffix.lower() in {".geqdsk", ".gfile"}:
        return "application/x-geqdsk"
    return overrides.get(
        path.suffix.lower(),
        mimetypes.guess_type(path.name)[0] or "application/octet-stream",
    )


def _regular_files(root: Path, *, include_manifest: bool = False) -> list[Path]:
    files: list[Path] = []
    for directory, names, filenames in os.walk(root, followlinks=False):
        current = Path(directory)
        for name in names:
            candidate = current / name
            if candidate.is_symlink():
                raise ValueError(f"artifact directory symlink is forbidden: {candidate}")
        for name in filenames:
            candidate = current / name
            if candidate.is_symlink() or not candidate.is_file():
                raise ValueError(f"artifact must be a regular file: {candidate}")
            relative = candidate.relative_to(root).as_posix()
            if relative == MANIFEST_NAME and not include_manifest:
                continue
            ArtifactDescriptor(
                relative_path=relative,
                media_type="application/octet-stream",
                size_bytes=0,
                sha256="0" * 64,
            )
            files.append(candidate)
    return sorted(files, key=lambda item: item.relative_to(root).as_posix())


def _descriptors(root: Path) -> tuple[ArtifactDescriptor, ...]:
    return tuple(
        ArtifactDescriptor(
            relative_path=path.relative_to(root).as_posix(),
            media_type=_media_type(path),
            size_bytes=path.stat().st_size,
            sha256=_sha256_file(path),
        )
        for path in _regular_files(root)
    )


def _fsync_tree(root: Path) -> None:
    for path in _regular_files(root, include_manifest=True):
        with path.open("rb") as stream:
            os.fsync(stream.fileno())
    directories = sorted(
        [path for path in root.rglob("*") if path.is_dir()],
        key=lambda path: len(path.parts),
        reverse=True,
    )
    for path in (*directories, root):
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def publish_artifacts(
    destination: str | Path,
    *,
    request_sha256: str,
    operation: str,
    producer: Callable[[Path], None],
) -> tuple[tuple[ArtifactDescriptor, ...], str]:
    """Produce a fresh bundle, verify it, and atomically install it."""

    requested_output = Path(destination)
    if requested_output.name in {"", ".", ".."}:
        raise ValueError("artifact destination name is invalid")
    parent = _canonical_path(requested_output.parent, must_exist=True)
    output = parent / requested_output.name
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"artifact destination already exists: {output}")
    if not parent.is_dir() or parent.is_symlink():
        raise ValueError("artifact destination parent must be an existing real directory")
    temporary = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=parent))
    installed = False
    try:
        producer(temporary)
        descriptors = _descriptors(temporary)
        if not descriptors:
            raise ValueError("successful artifact producer created no files")
        manifest = {
            "format_version": CONTRACT_VERSION,
            "kernel_version": KERNEL_VERSION,
            "request_sha256": request_sha256,
            "operation": operation,
            "artifacts": [item.to_mapping() for item in descriptors],
        }
        manifest_bytes = (
            json.dumps(
                manifest,
                indent=2,
                sort_keys=True,
                ensure_ascii=False,
                allow_nan=False,
            )
            + "\n"
        ).encode("utf-8")
        manifest_path = temporary / MANIFEST_NAME
        manifest_path.write_bytes(manifest_bytes)
        manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        _fsync_tree(temporary)
        verify_artifact_bundle(
            temporary,
            expected_request_sha256=request_sha256,
            expected_operation=operation,
            expected_manifest_sha256=manifest_sha256,
        )
        os.replace(temporary, output)
        installed = True
        parent_fd = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(parent_fd)
        finally:
            os.close(parent_fd)
    except Exception:
        # Both paths are Kernel-created fresh directories.  A failed call must
        # never leave a directory that a caller could mistake for a published
        # result, including the rare case where the parent fsync fails after
        # rename.
        shutil.rmtree(output if installed else temporary, ignore_errors=True)
        raise
    return descriptors, manifest_sha256


def verify_artifact_bundle(
    directory: str | Path,
    *,
    expected_request_sha256: str | None = None,
    expected_operation: str | None = None,
    expected_manifest_sha256: str | None = None,
    expected_kernel_version: str = KERNEL_VERSION,
) -> tuple[ArtifactDescriptor, ...]:
    root = _canonical_path(directory, must_exist=True)
    if not root.is_dir() or root.is_symlink():
        raise ValueError("artifact bundle must be a real directory")
    manifest_path = root / MANIFEST_NAME
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise ValueError("artifact manifest is missing or unsafe")
    manifest_bytes = manifest_path.read_bytes()
    actual_manifest_sha = hashlib.sha256(manifest_bytes).hexdigest()
    if expected_manifest_sha256 is not None and actual_manifest_sha != expected_manifest_sha256:
        raise ValueError("artifact manifest SHA-256 mismatch")
    manifest = loads_strict(manifest_bytes)
    if set(manifest) != {
        "format_version",
        "kernel_version",
        "request_sha256",
        "operation",
        "artifacts",
    }:
        raise ValueError("artifact manifest fields are invalid")
    if expected_kernel_version not in KNOWN_ARTIFACT_KERNEL_VERSIONS:
        raise ValueError("expected artifact kernel version is unsupported")
    if (
        manifest["format_version"] != CONTRACT_VERSION
        or manifest["kernel_version"] != expected_kernel_version
    ):
        raise ValueError("artifact manifest version mismatch")
    if (
        not isinstance(manifest["request_sha256"], str)
        or not SHA256_RE.fullmatch(manifest["request_sha256"])
        or not isinstance(manifest["operation"], str)
        or manifest["operation"] not in set(OPERATIONS) - {"capabilities"}
    ):
        raise ValueError("artifact manifest identity is invalid")
    if expected_request_sha256 is not None and manifest["request_sha256"] != expected_request_sha256:
        raise ValueError("artifact manifest request identity mismatch")
    if expected_operation is not None and manifest["operation"] != expected_operation:
        raise ValueError("artifact manifest operation mismatch")
    raw_descriptors = manifest["artifacts"]
    if not isinstance(raw_descriptors, list) or not raw_descriptors:
        raise ValueError("artifact manifest descriptors must be a nonempty array")
    descriptors: list[ArtifactDescriptor] = []
    for index, value in enumerate(raw_descriptors):
        if not isinstance(value, dict) or set(value) != {
            "relative_path",
            "media_type",
            "size_bytes",
            "sha256",
        }:
            raise ValueError(f"artifact descriptor {index} fields are invalid")
        descriptor = ArtifactDescriptor(
            relative_path=value["relative_path"],
            media_type=value["media_type"],
            size_bytes=value["size_bytes"],
            sha256=value["sha256"],
        )
        path = root / descriptor.relative_path
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"artifact is missing or unsafe: {descriptor.relative_path}")
        if path.stat().st_size != descriptor.size_bytes or _sha256_file(path) != descriptor.sha256:
            raise ValueError(f"artifact content mismatch: {descriptor.relative_path}")
        descriptors.append(descriptor)
    actual_paths = {
        path.relative_to(root).as_posix()
        for path in _regular_files(root, include_manifest=True)
        if path.name != MANIFEST_NAME
    }
    expected_paths = {item.relative_path for item in descriptors}
    if actual_paths != expected_paths:
        raise ValueError("artifact bundle has missing or unmanifested files")
    if len(expected_paths) != len(descriptors):
        raise ValueError("artifact manifest has duplicate paths")
    return tuple(descriptors)
