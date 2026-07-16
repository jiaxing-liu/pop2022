from __future__ import annotations

import pytest

from scripts.run_deployment_smoke import (
    SmokeFailure,
    api_target,
    artifact_descriptor,
    cookie_value,
    load_smoke_credentials,
    require_successful_job,
    seal_evidence,
    verify_optional_content_hash_header,
)


@pytest.mark.parametrize(
    "value,expected",
    [
        ("https://api.openfusionlab.com", ("https", "api.openfusionlab.com", 443)),
        ("http://127.0.0.1:8000/", ("http", "127.0.0.1", 8000)),
    ],
)
def test_api_target_accepts_only_exact_origins(value, expected) -> None:
    assert api_target(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "http://api.openfusionlab.com",
        "https://api.openfusionlab.com/v1",
        "https://user:password@api.openfusionlab.com",
        "file:///tmp/api",
    ],
)
def test_api_target_rejects_insecure_or_ambiguous_values(value) -> None:
    with pytest.raises(SmokeFailure):
        api_target(value)


def test_cookie_value_extracts_cookie_without_returning_attributes() -> None:
    headers = [
        (
            "Set-Cookie",
            "__Host-ofl_session=opaque-value; HttpOnly; Path=/; SameSite=strict; Secure",
        )
    ]
    assert cookie_value(headers, "__Host-ofl_session") == "opaque-value"


def test_cookie_value_fails_closed_when_missing() -> None:
    with pytest.raises(SmokeFailure, match="required cookie"):
        cookie_value([], "__Host-ofl_session")


def test_artifact_descriptor_uses_frozen_manifest_field_names() -> None:
    descriptor = {
        "relative_path": "nested/result.json",
        "sha256": "a" * 64,
        "size_bytes": 42,
    }
    assert artifact_descriptor(descriptor) == ("nested/result.json", "a" * 64, 42)


@pytest.mark.parametrize(
    "descriptor,match",
    [
        ({"path": "old-name", "sha256": "a" * 64, "size_bytes": 1}, "incomplete"),
        (
            {"relative_path": "../escape", "sha256": "a" * 64, "size_bytes": 1},
            "unsafe",
        ),
        (
            {"relative_path": "result", "sha256": "A" * 64, "size_bytes": 1},
            "hash",
        ),
        (
            {"relative_path": "result", "sha256": "a" * 64, "size_bytes": True},
            "size",
        ),
    ],
)
def test_artifact_descriptor_fails_closed(descriptor, match: str) -> None:
    with pytest.raises(SmokeFailure, match=match):
        artifact_descriptor(descriptor)


def test_download_hash_header_is_optional_but_must_agree_when_present() -> None:
    verify_optional_content_hash_header([], "a" * 64, artifact_path="result")
    verify_optional_content_hash_header(
        [("X-Content-SHA256", "a" * 64)], "a" * 64, artifact_path="result"
    )
    with pytest.raises(SmokeFailure, match="response hash mismatch"):
        verify_optional_content_hash_header(
            [("X-Content-SHA256", "b" * 64)], "a" * 64, artifact_path="result"
        )


def test_smoke_evidence_is_sealed_before_publication() -> None:
    value = {"schema_version": "1.0", "success": True}
    sealed = seal_evidence(value)
    assert "evidence_sha256" not in value
    assert len(sealed["evidence_sha256"]) == 64
    with pytest.raises(SmokeFailure, match="already sealed"):
        seal_evidence(sealed)


def test_smoke_credentials_are_loaded_without_entering_error_text(tmp_path) -> None:
    dotenv = tmp_path / ".env"
    password = "dummy-local-smoke-password"
    dotenv.write_text(
        "OPENFUSIONLAB_PROTECTED_USERNAME=test-owner\n"
        f"OPENFUSIONLAB_PROTECTED_PASSWORD={password}\n",
        encoding="utf-8",
    )
    assert load_smoke_credentials(dotenv, "ignored") == ("test-owner", password)

    dotenv.write_text(
        f"OPENFUSIONLAB_PROTECTED_PASSWORD={password}\n", encoding="utf-8"
    )
    with pytest.raises(SmokeFailure) as caught:
        load_smoke_credentials(dotenv, "ignored")
    assert password not in str(caught.value)


def successful_public_job() -> dict[str, object]:
    return {
        "state": "succeeded",
        "kernel_status": "qualified_exact",
        "result": {"success": True, "status": "qualified_exact"},
        "result_sha256": "1" * 64,
        "artifact_manifest_sha256": "2" * 64,
    }


def test_successful_job_uses_public_api_contract() -> None:
    job = successful_public_job()
    assert require_successful_job(job) is job["result"]


@pytest.mark.parametrize(
    "field,value,match",
    [
        ("state", "failed", "non-success state"),
        ("result", None, "successful scientific result"),
        ("kernel_status", "success", "status disagree"),
        ("result_sha256", None, "result_sha256"),
        ("artifact_manifest_sha256", "short", "artifact_manifest_sha256"),
    ],
)
def test_successful_job_fails_closed_on_inconsistent_publication(
    field: str, value: object, match: str
) -> None:
    job = successful_public_job()
    job[field] = value
    with pytest.raises(SmokeFailure, match=match):
        require_successful_job(job)
