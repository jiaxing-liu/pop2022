from __future__ import annotations

import json
from pathlib import Path

import pytest

from deployment.cloudflare_release import (
    CloudflareClient,
    ReleaseError,
    _dns_projection,
    build_release_plan,
    digest,
    release_state_fingerprint,
    strict_dotenv,
)


def test_strict_dotenv_selects_required_without_exposing_unrequested(tmp_path: Path) -> None:
    path = tmp_path / ".env"
    path.write_text(
        "# comment\nCLOUDFLARE_ZONE=openfusionlab.com\n"
        "CLOUDFLARE_API_TOKEN='secret-value'\nUNRELATED=private\n",
        encoding="utf-8",
    )
    assert strict_dotenv(
        path, required=("CLOUDFLARE_ZONE", "CLOUDFLARE_API_TOKEN")
    ) == {
        "CLOUDFLARE_ZONE": "openfusionlab.com",
        "CLOUDFLARE_API_TOKEN": "secret-value",
    }


@pytest.mark.parametrize(
    "contents,match",
    [
        ("export TOKEN=x\n", "invalid dotenv assignment"),
        ("TOKEN=x\nTOKEN=y\n", "duplicate dotenv key TOKEN"),
        ("TOKEN=$(whoami)\n", "interpolation is forbidden"),
        ("TOKEN=${HOME}\n", "interpolation is forbidden"),
        ("not a key=x\n", "invalid dotenv key"),
    ],
)
def test_strict_dotenv_rejects_shell_and_ambiguity(
    tmp_path: Path, contents: str, match: str
) -> None:
    path = tmp_path / ".env"
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(ReleaseError, match=match):
        strict_dotenv(path, required=("TOKEN",))


def test_strict_dotenv_error_never_contains_secret(tmp_path: Path) -> None:
    secret = "never-emit-this"
    path = tmp_path / ".env"
    path.write_text(f"TOKEN={secret}\nTOKEN=second\n", encoding="utf-8")
    with pytest.raises(ReleaseError) as caught:
        strict_dotenv(path, required=("TOKEN",))
    assert secret not in str(caught.value)


def test_dns_redaction_keeps_shape_but_hashes_identifier_and_content() -> None:
    record = {
        "id": "record-id",
        "type": "TXT",
        "name": "selector._domainkey.openfusionlab.com",
        "content": "sensitive-dkim-material",
        "proxied": False,
        "ttl": 1,
    }
    redacted = _dns_projection(record, private=False)
    encoded = json.dumps(redacted)
    assert "record-id" not in encoded
    assert "sensitive-dkim-material" not in encoded
    assert redacted["content_sha256"] == digest(record["content"])
    assert redacted["name"] == record["name"]


def test_client_rejects_path_injection_without_network() -> None:
    client = CloudflareClient("non-secret-test-token")
    with pytest.raises(ReleaseError, match="invalid Cloudflare API path"):
        client.request("GET", "/zones?leak=true")


def test_client_rejects_whitespace_token() -> None:
    with pytest.raises(ReleaseError, match="token shape"):
        CloudflareClient("secret token")


def test_api_failure_text_cannot_embed_resource_identifier(monkeypatch) -> None:
    from urllib.error import HTTPError

    def forbidden(*_args, **_kwargs):
        raise HTTPError("https://example.invalid", 403, "forbidden", {}, None)

    monkeypatch.setattr("deployment.cloudflare_release.urlopen", forbidden)
    identifier = "sensitive-account-identifier"
    client = CloudflareClient("non-secret-test-token")
    with pytest.raises(ReleaseError) as caught:
        client.request("GET", f"/accounts/{identifier}/pages/projects")
    assert identifier not in str(caught.value)
    assert str(caught.value) == "Cloudflare API request returned HTTP 403"


def _snapshot(**overrides):
    value = {
        "schema_version": "1.0",
        "zone_name": "openfusionlab.com",
        "pages": [],
        "tunnels": [],
        "dns_relevant": [],
        "dns_all_digest": digest([]),
        "dns_all_count": 0,
        "probes": {
            "token_verify": "pass",
            "zone_read": "pass",
            "dns_read": "pass",
            "pages_read": "pass",
            "tunnel_read": "pass",
        },
    }
    value.update(overrides)
    value["state_fingerprint"] = release_state_fingerprint(value)
    return value


def test_release_plan_is_ready_only_with_all_read_preconditions() -> None:
    plan = build_release_plan(_snapshot())
    assert plan["status"] == "ready"
    assert not plan["blockers"]
    assert [item["stage"] for item in plan["operations"][:3]] == [
        "bootstrap",
        "bootstrap",
        "bootstrap",
    ]
    assert plan["analytics"]["enabled"] is False


def test_release_plan_blocks_forbidden_pages_and_tunnel_without_claiming_absence() -> None:
    snapshot = _snapshot()
    snapshot["probes"]["pages_read"] = "forbidden"
    snapshot["probes"]["tunnel_read"] = "forbidden"
    plan = build_release_plan(snapshot)
    assert plan["status"] == "blocked"
    assert plan["blockers"][0]["missing_probes"] == ["pages_read", "tunnel_read"]


def test_release_plan_blocks_preexisting_api_non_cname() -> None:
    plan = build_release_plan(
        _snapshot(
            dns_relevant=[
                {
                    "id": "id",
                    "type": "A",
                    "name": "api.openfusionlab.com",
                    "content": "192.0.2.1",
                }
            ]
        )
    )
    assert plan["status"] == "blocked"
    assert any(item["id"] == "api-dns-conflict" for item in plan["blockers"])
