"""Strict Kernel-response validation and content-addressed publication."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
from typing import Any, BinaryIO, Mapping, Protocol

from jsonschema import Draft202012Validator

from service.config import Settings
from solver.kernel.artifacts import (
    KNOWN_ARTIFACT_KERNEL_VERSIONS,
    MANIFEST_NAME,
    verify_artifact_bundle,
)
from solver.kernel.contracts import canonical_json_bytes, loads_strict


class ArtifactIntegrityError(ValueError):
    pass


_FORWARD_COIL_CURRENT_PATH = "forward/coil_currents.csv"
_FORWARD_EXPERIMENTAL_GEQDSK_PATHS = frozenset(
    {
        "experimental_geqdsk/gfile",
        "experimental_geqdsk/gfile.metadata.json",
        "experimental_geqdsk/gfile.components.npz",
    }
)


class ArtifactDatabase(Protocol):
    def completed_bundles(self) -> list[dict[str, Any]]: ...

    def artifacts_for_bundle(self, manifest_sha256: str) -> list[dict[str, Any]]: ...


def _real_directory(path: Path) -> Path:
    if not path.is_dir() or path.is_symlink() or path.resolve() != path:
        raise ArtifactIntegrityError(f"unsafe artifact directory: {path.name}")
    return path


def _stored_kernel_version(result: Mapping[str, Any]) -> str:
    version = result.get("kernel_version")
    if version not in KNOWN_ARTIFACT_KERNEL_VERSIONS:
        raise ArtifactIntegrityError("stored result kernel version is unsupported")
    return str(version)


def load_and_validate_response(
    response_path: Path,
    *,
    settings: Settings,
    expected_operation: str,
    expected_request_sha256: str,
    expected_case: Mapping[str, Any] | None = None,
    expected_forward_physical_config_sha256: str | None = None,
    expected_forward_physical_export_request_sha256: str | None = None,
) -> tuple[dict[str, Any], str]:
    if (
        not response_path.is_file()
        or response_path.is_symlink()
        or response_path.stat().st_size > settings.max_request_bytes * 64
    ):
        raise ArtifactIntegrityError("child response is missing, unsafe, or oversized")
    response = loads_strict(response_path.read_bytes())
    schema_path = (
        settings.repository_root
        / "reference/contracts/kernel/v1/kernel-response.schema.json"
    )
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    errors = sorted(
        Draft202012Validator(schema).iter_errors(response), key=lambda item: list(item.path)
    )
    if errors:
        raise ArtifactIntegrityError(f"child response schema mismatch: {errors[0].message}")
    if (
        response.get("operation") != expected_operation
        or response.get("request_sha256") != expected_request_sha256
    ):
        raise ArtifactIntegrityError("child response request identity mismatch")
    if not response.get("success"):
        return dict(response), hashlib.sha256(canonical_json_bytes(response)).hexdigest()
    if expected_case is not None and expected_operation not in {
        "forward",
        "experimental_exact",
    }:
        raise ArtifactIntegrityError(
            "case identity cannot be supplied for this response operation"
        )
    expected_case_id: str | None = None
    expected_case_sha256: str | None = None
    expected_group_ids: list[str] | None = None
    if expected_case is not None:
        case_id = expected_case.get("case_id")
        coils = expected_case.get("coils")
        groups = coils.get("current_groups") if isinstance(coils, Mapping) else None
        if (
            not isinstance(case_id, str)
            or not case_id
            or not isinstance(groups, list)
            or not groups
            or any(
                not isinstance(group, Mapping)
                or not isinstance(group.get("id"), str)
                or not group["id"]
                for group in groups
            )
        ):
            raise ArtifactIntegrityError("admitted case identity is malformed")
        expected_case_id = case_id
        expected_case_sha256 = hashlib.sha256(
            canonical_json_bytes(expected_case)
        ).hexdigest()
        expected_group_ids = [str(group["id"]) for group in groups]
        if len(expected_group_ids) != len(set(expected_group_ids)):
            raise ArtifactIntegrityError("admitted case repeats current groups")
    truth = response.get("truth", {})
    if expected_operation == "forward":
        status = response.get("status")
        warnings = response.get("warnings", [])
        if (
            not truth.get("is_equilibrium")
            or truth.get("geqdsk_export_allowed")
            or truth.get("qualification_status")
            != "numerically_validated_forward_only"
        ):
            raise ArtifactIntegrityError("forward success has invalid truth policy")
        if (
            status not in {"success", "success_with_warnings"}
            or (status == "success" and bool(warnings))
            or (status == "success_with_warnings" and not warnings)
        ):
            raise ArtifactIntegrityError(
                "forward success status and warnings are inconsistent"
            )
        provenance = response.get("provenance", {})
        data = response.get("data", {})
        if (
            provenance.get("case_id") != data.get("case_id")
            or not isinstance(provenance.get("input_sha256"), str)
            or re.fullmatch(r"[0-9a-f]{64}", provenance["input_sha256"]) is None
        ):
            raise ArtifactIntegrityError("forward result identity is inconsistent")
        response_baseline = data.get("response_baseline")
        pf_currents = data.get("pf_currents_hat")
        if not isinstance(response_baseline, Mapping) or not isinstance(
            pf_currents, Mapping
        ):
            raise ArtifactIntegrityError("forward response baseline is missing")
        groups = response_baseline.get("group_ids")
        baseline_currents = response_baseline.get("baseline_currents_hat")
        scales = response_baseline.get("per_group_scale_hat")
        available = response_baseline.get("available")
        anchor_id = response_baseline.get("anchor_id")
        if (
            not isinstance(groups, list)
            or not isinstance(baseline_currents, list)
            or not isinstance(scales, list)
            # Canonical JSON sorts mapping keys, so the serialized order of
            # pf_currents_hat is not a scientific ordering contract.  The
            # explicit group_ids array is the ordering contract.
            or len(groups) != len(pf_currents)
            or set(groups) != set(pf_currents)
            or len(baseline_currents) != len(groups)
            or any(
                baseline_currents[index] != pf_currents[group]
                for index, group in enumerate(groups)
            )
            or (
                available is True
                and (
                    not isinstance(anchor_id, str)
                    or re.fullmatch(r"[0-9a-f]{64}", anchor_id) is None
                    or len(scales) != len(groups)
                    or any(
                        isinstance(value, bool)
                        or not isinstance(value, (int, float))
                        or value <= 0
                        for value in scales
                    )
                )
            )
            or (
                available is False
                and (anchor_id is not None or scales)
            )
            or available not in {True, False}
        ):
            raise ArtifactIntegrityError("forward response baseline identity is inconsistent")
        if expected_case is not None and (
            provenance.get("case_id") != expected_case_id
            or provenance.get("input_sha256") != expected_case_sha256
            or groups != expected_group_ids
        ):
            raise ArtifactIntegrityError(
                "forward response differs from the admitted case identity"
            )
    elif expected_operation == "experimental_exact":
        if (
            not truth.get("is_equilibrium")
            or truth.get("geqdsk_export_allowed")
            or truth.get("qualification_status") != "experimental_unqualified"
            or response.get("status") != "experimental_exact"
        ):
            raise ArtifactIntegrityError(
                "experimental exact success has invalid truth policy"
            )
        provenance = response.get("provenance", {})
        data = response.get("data", {})
        if (
            provenance.get("state_id") != data.get("state_id")
            or provenance.get("case_id") != data.get("case_id")
            or provenance.get("qualification_status") != "experimental_unqualified"
            or not isinstance(provenance.get("input_sha256"), str)
            or re.fullmatch(r"[0-9a-f]{64}", provenance["input_sha256"]) is None
            or not isinstance(provenance.get("forward_anchor_id"), str)
            or re.fullmatch(r"[0-9a-f]{64}", provenance["forward_anchor_id"])
            is None
            or not isinstance(provenance.get("exact_anchor_id"), str)
            or re.fullmatch(r"[0-9a-f]{64}", provenance["exact_anchor_id"])
            is None
            or provenance.get("bridge_status") != "success"
        ):
            raise ArtifactIntegrityError(
                "experimental exact state or case identity is inconsistent"
            )
        if expected_case is not None and (
            provenance.get("case_id") != expected_case_id
            or provenance.get("input_sha256") != expected_case_sha256
            or data.get("group_ids") != expected_group_ids
        ):
            raise ArtifactIntegrityError(
                "experimental exact response differs from the admitted case identity"
            )
    else:
        if not truth.get("is_equilibrium") or not truth.get("geqdsk_export_allowed"):
            raise ArtifactIntegrityError("exact success lacks equilibrium/export truth")
    if not response.get("artifact_manifest_sha256") or not response.get("artifacts"):
        raise ArtifactIntegrityError("successful response lacks artifact identity")
    artifact_paths = [str(item["relative_path"]) for item in response["artifacts"]]
    if len(artifact_paths) != len(set(artifact_paths)):
        raise ArtifactIntegrityError("successful response has duplicate artifact paths")
    if expected_operation == "forward":
        if _FORWARD_COIL_CURRENT_PATH not in artifact_paths:
            raise ArtifactIntegrityError("forward success lacks coil-current artifact")
        experimental_paths = {
            path
            for path in artifact_paths
            if path.startswith("experimental_geqdsk/")
        }
        physical_config_sha256 = response.get("provenance", {}).get(
            "physical_config_sha256"
        )
        physical_export_sha256 = response.get("provenance", {}).get(
            "physical_export_request_sha256"
        )
        if (
            expected_forward_physical_config_sha256 is not None
            and expected_forward_physical_export_request_sha256 is not None
        ):
            raise ArtifactIntegrityError(
                "forward cannot expect both concrete and scale-request GEQDSK identity"
            )
        if (
            expected_forward_physical_config_sha256 is None
            and expected_forward_physical_export_request_sha256 is None
        ):
            if (
                physical_config_sha256 is not None
                or physical_export_sha256 is not None
                or experimental_paths
            ):
                raise ArtifactIntegrityError(
                    "ordinary forward response contains unrequested experimental GEQDSK evidence"
                )
        elif expected_forward_physical_config_sha256 is not None:
            if (
                re.fullmatch(
                    r"[0-9a-f]{64}", expected_forward_physical_config_sha256
                )
                is None
            ):
                raise ArtifactIntegrityError(
                    "expected forward physical-config identity is invalid"
                )
            if physical_config_sha256 != expected_forward_physical_config_sha256:
                raise ArtifactIntegrityError(
                    "forward physical-config provenance does not match the admitted request"
                )
            if experimental_paths != _FORWARD_EXPERIMENTAL_GEQDSK_PATHS:
                raise ArtifactIntegrityError(
                    "forward experimental GEQDSK artifact set is incomplete or unexpected"
                )
            if physical_export_sha256 is not None:
                raise ArtifactIntegrityError(
                    "concrete forward physical config has unexpected scale-request identity"
                )
        else:
            expected_scale_sha = expected_forward_physical_export_request_sha256
            if re.fullmatch(r"[0-9a-f]{64}", str(expected_scale_sha)) is None:
                raise ArtifactIntegrityError(
                    "expected forward physical-export request identity is invalid"
                )
            if physical_export_sha256 != expected_scale_sha:
                raise ArtifactIntegrityError(
                    "forward physical-export provenance does not match the admitted request"
                )
            if re.fullmatch(r"[0-9a-f]{64}", str(physical_config_sha256)) is None:
                raise ArtifactIntegrityError(
                    "forward resolved physical-config identity is invalid"
                )
            export_data = response.get("data", {}).get("physical_export")
            if not isinstance(export_data, Mapping):
                raise ArtifactIntegrityError("forward response lacks resolved physical-export data")
            request_data = export_data.get("request")
            if (
                not isinstance(request_data, Mapping)
                or request_data.get("physical_export_request_sha256") != expected_scale_sha
                or request_data.get("resolved_physical_config_sha256") != physical_config_sha256
                or export_data.get("physical_config_sha256") != physical_config_sha256
            ):
                raise ArtifactIntegrityError(
                    "forward physical-export response identities are inconsistent"
                )
            if experimental_paths != _FORWARD_EXPERIMENTAL_GEQDSK_PATHS:
                raise ArtifactIntegrityError(
                    "forward experimental GEQDSK artifact set is incomplete or unexpected"
                )
    elif (
        expected_forward_physical_config_sha256 is not None
        or expected_forward_physical_export_request_sha256 is not None
    ):
        raise ArtifactIntegrityError(
            "forward physical identity cannot be used for a non-forward response"
        )
    if expected_operation in {"exact", "exact_geqdsk"}:
        if response.get("status") != "qualified_exact" or truth.get(
            "qualification_status"
        ) != "qualified_local_v1":
            raise ArtifactIntegrityError("exact success lacks frozen qualification")
        provenance = response.get("provenance", {})
        data = response.get("data", {})
        if provenance.get("state_id") != data.get("state_id"):
            raise ArtifactIntegrityError("exact state identity is internally inconsistent")
        if expected_operation == "exact_geqdsk" and not data.get("geqdsk", {}).get(
            "production_ready"
        ):
            raise ArtifactIntegrityError("GEQDSK success is not production-ready")
    return dict(response), hashlib.sha256(canonical_json_bytes(response)).hexdigest()


def install_verified_bundle(
    bundle: Path,
    *,
    response: Mapping[str, Any],
    settings: Settings,
    operation: str,
    request_sha256: str,
) -> tuple[str, list[dict[str, Any]]]:
    root = _real_directory(bundle)
    manifest_sha = str(response["artifact_manifest_sha256"])
    descriptors = verify_artifact_bundle(
        root,
        expected_request_sha256=request_sha256,
        expected_operation=operation,
        expected_manifest_sha256=manifest_sha,
    )
    response_descriptors = list(response["artifacts"])
    actual = [item.to_mapping() for item in descriptors]
    if response_descriptors != actual:
        raise ArtifactIntegrityError("response and bundle artifact descriptors differ")
    if any(item.size_bytes > settings.max_artifact_bytes for item in descriptors):
        raise ArtifactIntegrityError("artifact exceeds configured size ceiling")
    storage_base = settings.artifact_root.resolve()
    if storage_base != settings.artifact_root or storage_base.is_symlink():
        raise ArtifactIntegrityError("artifact root is unsafe")
    relative = PurePosixPath("sha256") / manifest_sha[:2] / manifest_sha
    parent = storage_base / "sha256" / manifest_sha[:2]
    parent.mkdir(parents=True, exist_ok=True, mode=0o750)
    _real_directory(parent)
    destination = storage_base / Path(relative)
    if destination.exists() or destination.is_symlink():
        verify_artifact_bundle(
            destination,
            expected_request_sha256=request_sha256,
            expected_operation=operation,
            expected_manifest_sha256=manifest_sha,
        )
        shutil.rmtree(root)
    else:
        os.replace(root, destination)
        descriptor = os.open(parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        verify_artifact_bundle(
            destination,
            expected_request_sha256=request_sha256,
            expected_operation=operation,
            expected_manifest_sha256=manifest_sha,
        )
    return relative.as_posix(), actual


def open_verified_download(
    descriptor: Mapping[str, Any], *, settings: Settings
) -> BinaryIO:
    relative = PurePosixPath(str(descriptor["relative_path"]))
    storage = PurePosixPath(str(descriptor["storage_relpath"]))
    if relative.is_absolute() or storage.is_absolute() or ".." in (*relative.parts, *storage.parts):
        raise ArtifactIntegrityError("stored artifact path is unsafe")
    base = settings.artifact_root.resolve()
    path = base / Path(storage) / Path(relative)
    try:
        path.resolve(strict=True).relative_to(base)
    except (OSError, ValueError) as error:
        raise ArtifactIntegrityError("stored artifact escapes artifact root") from error
    if not path.is_file() or path.is_symlink():
        raise ArtifactIntegrityError("stored artifact is missing or unsafe")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor_fd = os.open(path, flags)
    except OSError as error:
        raise ArtifactIntegrityError("stored artifact could not be opened safely") from error
    handle = os.fdopen(descriptor_fd, "rb")
    try:
        size = os.fstat(descriptor_fd).st_size
        if size != descriptor["size_bytes"]:
            raise ArtifactIntegrityError("stored artifact size mismatch")
        if size > settings.max_artifact_bytes:
            raise ArtifactIntegrityError("stored artifact exceeds download ceiling")
        digest = hashlib.sha256()
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != descriptor["sha256"]:
            raise ArtifactIntegrityError("stored artifact hash mismatch")
        handle.seek(0)
        return handle
    except Exception:
        handle.close()
        raise


def read_verified_manifest(
    bundle: Mapping[str, Any],
    stored_artifacts: list[Mapping[str, Any]],
    *,
    settings: Settings,
) -> bytes:
    """Reverify a complete published bundle before returning its real manifest."""

    manifest_sha = str(bundle["manifest_sha256"])
    if len(manifest_sha) != 64 or any(c not in "0123456789abcdef" for c in manifest_sha):
        raise ArtifactIntegrityError("stored manifest identity is invalid")
    expected_storage = PurePosixPath("sha256") / manifest_sha[:2] / manifest_sha
    storage = PurePosixPath(str(bundle["storage_relpath"]))
    if storage != expected_storage:
        raise ArtifactIntegrityError("stored manifest path is noncanonical")
    if (
        str(bundle.get("job_kind")) != str(bundle["operation"])
        or str(bundle.get("kernel_request_sha256")) != str(bundle["request_sha256"])
    ):
        raise ArtifactIntegrityError("job and stored bundle identity differ")
    try:
        stored_result = bundle["result_json"]
        result_bytes = (
            stored_result.encode("utf-8")
            if isinstance(stored_result, str)
            else bytes(stored_result)
        )
        result = loads_strict(result_bytes)
    except (KeyError, TypeError, ValueError) as error:
        raise ArtifactIntegrityError("stored result is invalid") from error
    if (
        hashlib.sha256(canonical_json_bytes(result)).hexdigest()
        != str(bundle.get("result_sha256"))
        or result.get("operation") != bundle["operation"]
        or result.get("request_sha256") != bundle["request_sha256"]
        or result.get("artifact_manifest_sha256") != manifest_sha
    ):
        raise ArtifactIntegrityError("stored result and bundle identity differ")
    stored_kernel_version = _stored_kernel_version(result)
    root = settings.artifact_root.resolve()
    directory = root / Path(storage)
    try:
        directory.resolve(strict=True).relative_to(root)
    except (OSError, ValueError) as error:
        raise ArtifactIntegrityError("stored manifest escapes artifact root") from error
    try:
        verified = verify_artifact_bundle(
            directory,
            expected_request_sha256=str(bundle["request_sha256"]),
            expected_operation=str(bundle["operation"]),
            expected_manifest_sha256=manifest_sha,
            expected_kernel_version=stored_kernel_version,
        )
    except (OSError, ValueError) as error:
        raise ArtifactIntegrityError("stored artifact bundle failed verification") from error
    actual = [item.to_mapping() for item in verified]
    expected = [
        {
            "relative_path": str(item["relative_path"]),
            "media_type": str(item["media_type"]),
            "size_bytes": int(item["size_bytes"]),
            "sha256": str(item["sha256"]),
        }
        for item in stored_artifacts
    ]
    if actual != expected:
        raise ArtifactIntegrityError("stored artifact descriptors differ from database")
    if result.get("artifacts") != actual:
        raise ArtifactIntegrityError("stored result and artifact descriptors differ")
    manifest_path = directory / MANIFEST_NAME
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor_fd = os.open(manifest_path, flags)
    except OSError as error:
        raise ArtifactIntegrityError("stored manifest could not be opened safely") from error
    with os.fdopen(descriptor_fd, "rb") as stream:
        size = os.fstat(descriptor_fd).st_size
        if size <= 0 or size > settings.max_artifact_bytes:
            raise ArtifactIntegrityError("stored manifest exceeds download ceiling")
        data = stream.read(settings.max_artifact_bytes + 1)
    if len(data) != size or hashlib.sha256(data).hexdigest() != manifest_sha:
        raise ArtifactIntegrityError("stored manifest changed during verification")
    return data


def audit_artifact_store(
    database: ArtifactDatabase, *, settings: Settings
) -> dict[str, Any]:
    """Verify every referenced bundle and report any unreferenced publication."""

    root = _real_directory(settings.artifact_root)
    referenced: dict[str, dict[str, Any]] = {
        str(row["manifest_sha256"]): row for row in database.completed_bundles()
    }
    actual: set[str] = set()
    errors: list[str] = []
    sha_root = root / "sha256"
    if sha_root.exists():
        try:
            _real_directory(sha_root)
            for prefix in sha_root.iterdir():
                if prefix.is_symlink() or not prefix.is_dir():
                    errors.append("artifact hash root contains unsafe entry")
                    continue
                for bundle in prefix.iterdir():
                    if bundle.is_symlink() or not bundle.is_dir():
                        errors.append("artifact prefix contains unsafe entry")
                        continue
                    manifest_sha = bundle.name
                    if (
                        len(manifest_sha) != 64
                        or any(c not in "0123456789abcdef" for c in manifest_sha)
                        or prefix.name != manifest_sha[:2]
                    ):
                        errors.append("artifact bundle path is not content-addressed")
                        continue
                    actual.add(manifest_sha)
        except ArtifactIntegrityError as error:
            errors.append(str(error))

    for manifest_sha, row in referenced.items():
        expected_path = PurePosixPath("sha256") / manifest_sha[:2] / manifest_sha
        if row["storage_relpath"] != expected_path.as_posix():
            errors.append(f"bundle {manifest_sha} has a noncanonical storage path")
            continue
        try:
            stored_result = row["result_json"]
            result_bytes = (
                stored_result.encode("utf-8")
                if isinstance(stored_result, str)
                else bytes(stored_result)
            )
            result = loads_strict(result_bytes)
            stored_kernel_version = _stored_kernel_version(result)
            descriptors = verify_artifact_bundle(
                root / Path(expected_path),
                expected_request_sha256=row["request_sha256"],
                expected_operation=row["operation"],
                expected_manifest_sha256=manifest_sha,
                expected_kernel_version=stored_kernel_version,
            )
        except Exception:
            errors.append(f"bundle {manifest_sha} failed content verification")
            continue
        stored = database.artifacts_for_bundle(manifest_sha)
        verified = [
            {
                "relative_path": item.relative_path,
                "media_type": item.media_type,
                "size_bytes": item.size_bytes,
                "sha256": item.sha256,
            }
            for item in descriptors
        ]
        if stored != verified:
            errors.append(f"bundle {manifest_sha} database descriptors differ")

    unreferenced = sorted(actual - set(referenced))
    missing = sorted(set(referenced) - actual)
    if unreferenced:
        errors.append("unreferenced immutable artifact bundles exist")
    if missing:
        errors.append("referenced immutable artifact bundles are missing")
    return {
        "success": not errors,
        "referenced_bundle_count": len(referenced),
        "actual_bundle_count": len(actual),
        "unreferenced_manifest_sha256": unreferenced,
        "missing_manifest_sha256": missing,
        "errors": errors,
    }
