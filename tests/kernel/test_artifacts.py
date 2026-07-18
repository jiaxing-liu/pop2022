from __future__ import annotations

from pathlib import Path
import json

import pytest

from solver.kernel.artifacts import publish_artifacts, verify_artifact_bundle
from solver.kernel.contracts import ArtifactDescriptor


def test_atomic_artifact_manifest_detects_tamper_extra_and_overwrite(tmp_path) -> None:
    destination = tmp_path / "bundle"

    def producer(root: Path) -> None:
        (root / "nested").mkdir()
        (root / "nested/value.csv").write_text("x,y\n1,2\n", encoding="utf-8")
        (root / "result.json").write_text('{"success":true}\n', encoding="utf-8")

    descriptors, manifest_sha = publish_artifacts(
        destination,
        request_sha256="1" * 64,
        operation="forward",
        producer=producer,
    )
    assert len(descriptors) == 2
    assert verify_artifact_bundle(
        destination,
        expected_request_sha256="1" * 64,
        expected_operation="forward",
        expected_manifest_sha256=manifest_sha,
    ) == descriptors
    with pytest.raises(FileExistsError):
        publish_artifacts(
            destination,
            request_sha256="1" * 64,
            operation="forward",
            producer=producer,
        )

    (destination / "nested/value.csv").write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="content mismatch"):
        verify_artifact_bundle(destination)

    fresh = tmp_path / "extra"
    publish_artifacts(
        fresh,
        request_sha256="2" * 64,
        operation="preview",
        producer=producer,
    )
    (fresh / "unmanifested.txt").write_text("extra", encoding="utf-8")
    with pytest.raises(ValueError, match="unmanifested"):
        verify_artifact_bundle(fresh)


def test_symlink_and_traversal_are_rejected_without_destination(tmp_path) -> None:
    with pytest.raises(ValueError, match="unsafe"):
        ArtifactDescriptor("../escape", "text/plain", 1, "0" * 64)
    destination = tmp_path / "symlink-bundle"

    def producer(root: Path) -> None:
        target = root / "target.txt"
        target.write_text("target", encoding="utf-8")
        (root / "alias.txt").symlink_to(target)

    with pytest.raises(ValueError, match="symlink|regular"):
        publish_artifacts(
            destination,
            request_sha256="3" * 64,
            operation="exact",
            producer=producer,
        )
    assert not destination.exists()


def test_prepublication_verification_failure_leaves_no_destination(
    tmp_path, monkeypatch
) -> None:
    destination = tmp_path / "never-published"

    def producer(root: Path) -> None:
        (root / "value.txt").write_text("complete", encoding="utf-8")

    def reject(*args, **kwargs):
        raise ValueError("injected verification failure")

    monkeypatch.setattr("solver.kernel.artifacts.verify_artifact_bundle", reject)
    with pytest.raises(ValueError, match="injected verification"):
        publish_artifacts(
            destination,
            request_sha256="4" * 64,
            operation="exact",
            producer=producer,
        )
    assert not destination.exists()


def test_bundle_root_symlink_is_rejected(tmp_path) -> None:
    destination = tmp_path / "bundle"

    def producer(root: Path) -> None:
        (root / "value.txt").write_text("complete", encoding="utf-8")

    publish_artifacts(
        destination,
        request_sha256="5" * 64,
        operation="exact",
        producer=producer,
    )
    alias = tmp_path / "alias"
    alias.symlink_to(destination, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink"):
        verify_artifact_bundle(alias)


def test_destination_symlink_parent_and_empty_manifest_are_rejected(tmp_path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(real, target_is_directory=True)

    def producer(root: Path) -> None:
        (root / "value.txt").write_text("complete", encoding="utf-8")

    with pytest.raises(ValueError, match="symlink"):
        publish_artifacts(
            alias / "bundle",
            request_sha256="6" * 64,
            operation="exact",
            producer=producer,
        )
    assert not (real / "bundle").exists()

    destination = tmp_path / "manifest-bundle"
    publish_artifacts(
        destination,
        request_sha256="7" * 64,
        operation="exact",
        producer=producer,
    )
    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["artifacts"] = []
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="nonempty"):
        verify_artifact_bundle(destination)


def test_historical_manifest_requires_an_explicit_known_kernel_version(tmp_path) -> None:
    destination = tmp_path / "historical-bundle"

    def producer(root: Path) -> None:
        (root / "value.txt").write_text("immutable\n", encoding="utf-8")

    publish_artifacts(
        destination,
        request_sha256="8" * 64,
        operation="exact",
        producer=producer,
    )
    manifest_path = destination / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["kernel_version"] = "1.1.0"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    with pytest.raises(ValueError, match="version mismatch"):
        verify_artifact_bundle(destination)
    assert verify_artifact_bundle(
        destination, expected_kernel_version="1.1.0"
    )
    with pytest.raises(ValueError, match="unsupported"):
        verify_artifact_bundle(destination, expected_kernel_version="9.9.9")
