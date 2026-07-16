from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from deployment.cloudflare_release import (
    ApiResult,
    CloudflareClient,
    EXPECTED_TUNNEL_CONFIG,
    ReleaseError,
    _dns_projection,
    _load_container_evidence,
    _load_remote_evidence,
    _load_smoke_evidence,
    _normal_tunnel_config,
    _verify_active_token,
    _write_secret,
    associate_domain_command,
    bootstrap_command,
    build_asset_manifest,
    build_release_plan,
    deploy_pages_command,
    digest,
    load_release_plan,
    promote_api_command,
    release_state_fingerprint,
    rollback_api_command,
    rollback_bootstrap_command,
    rollback_domain_command,
    rollback_pages_command,
    strict_dotenv,
    verify_asset_manifest,
)


PRODUCTION_DEPLOYMENT_ID = "33333333-3333-4333-8333-333333333333"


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


def test_secret_writer_restricts_existing_parent_directory(tmp_path: Path) -> None:
    parent = tmp_path / "cloudflare"
    parent.mkdir(mode=0o755)
    token = parent / "tunnel.token"
    _write_secret(token, "opaque-test-token")
    assert parent.stat().st_mode & 0o777 == 0o700
    assert token.stat().st_mode & 0o777 == 0o400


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


def test_client_uses_pages_compatible_pagination(monkeypatch) -> None:
    client = CloudflareClient("non-secret-test-token")
    observed: list[tuple[str, dict]] = []

    def request(_method: str, path: str, *, query=None, body=None):
        del body
        observed.append((path, dict(query or {})))
        return ApiResult(result=[], result_info={"total_pages": 0})

    monkeypatch.setattr(client, "request", request)
    assert client.list_all("/accounts/" + "a" * 32 + "/pages/projects") == []
    assert observed[-1][1] == {"page": 1, "per_page": 10}
    assert client.list_all("/zones") == []
    assert observed[-1][1] == {"page": 1, "per_page": 100}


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


class FakeTokenVerificationClient:
    def __init__(self, account_result, user_result=None) -> None:
        self.account_result = account_result
        self.user_result = user_result
        self.paths: list[str] = []

    def request(self, _method: str, path: str):
        self.paths.append(path)
        result = self.account_result if "/accounts/" in path else self.user_result
        if isinstance(result, Exception):
            raise result
        return SimpleNamespace(result=result)


def test_account_owned_token_uses_account_verification_endpoint() -> None:
    client = FakeTokenVerificationClient({"id": "account-token", "status": "active"})
    token, scope = _verify_active_token(client, "a" * 32)
    assert token["id"] == "account-token"
    assert scope == "account"
    assert client.paths == [f"/accounts/{'a' * 32}/tokens/verify"]


def test_user_owned_token_falls_back_only_after_account_auth_rejection() -> None:
    client = FakeTokenVerificationClient(
        ReleaseError("Cloudflare API request returned HTTP 401"),
        {"id": "user-token", "status": "active"},
    )
    token, scope = _verify_active_token(client, "b" * 32)
    assert token["id"] == "user-token"
    assert scope == "user"
    assert client.paths == [
        f"/accounts/{'b' * 32}/tokens/verify",
        "/user/tokens/verify",
    ]


def test_token_verification_does_not_mask_transport_failure() -> None:
    client = FakeTokenVerificationClient(ReleaseError("Cloudflare API request failed"))
    with pytest.raises(ReleaseError, match="request failed"):
        _verify_active_token(client, "c" * 32)
    assert client.paths == [f"/accounts/{'c' * 32}/tokens/verify"]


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


def test_release_plan_blocks_unowned_apex_address_record() -> None:
    plan = build_release_plan(
        _snapshot(
            dns_relevant=[
                {
                    "id": "apex-id",
                    "type": "A",
                    "name": "openfusionlab.com",
                    "content": "192.0.2.10",
                }
            ]
        )
    )
    assert plan["status"] == "blocked"
    assert any(item["id"] == "apex-dns-conflict" for item in plan["blockers"])


def test_release_plan_allows_apex_record_owned_by_matching_pages_project() -> None:
    plan = build_release_plan(
        _snapshot(
            pages=[
                {
                    "name": "openfusionlab",
                    "production_branch": "main",
                    "domains": ["openfusionlab.com", "openfusionlab.pages.dev"],
                }
            ],
            dns_relevant=[
                {
                    "id": "pages-apex-id",
                    "type": "CNAME",
                    "name": "openfusionlab.com",
                    "content": "openfusionlab.pages.dev",
                    "proxied": True,
                }
            ],
        )
    )
    assert plan["status"] == "ready"


def test_release_plan_blocks_incompatible_existing_pages_project() -> None:
    plan = build_release_plan(
        _snapshot(
            pages=[
                {
                    "name": "openfusionlab",
                    "production_branch": "production",
                    "source_type": "github",
                    "domains": [],
                }
            ]
        )
    )
    assert plan["status"] == "blocked"
    assert any(item["id"] == "pages-project-incompatible" for item in plan["blockers"])


def test_release_plan_blocks_local_config_tunnel_before_any_write() -> None:
    plan = build_release_plan(
        _snapshot(
            tunnels=[
                {
                    "id": "11111111-1111-4111-8111-111111111111",
                    "name": "openfusionlab-api",
                    "config_src": "local",
                    "remote_config": False,
                    "configuration": None,
                }
            ]
        )
    )
    assert plan["status"] == "blocked"
    assert any(item["id"] == "tunnel-incompatible" for item in plan["blockers"])


def test_release_plan_blocks_unrelated_existing_api_cname() -> None:
    plan = build_release_plan(
        _snapshot(
            dns_relevant=[
                {
                    "id": "api-id",
                    "type": "CNAME",
                    "name": "api.openfusionlab.com",
                    "content": "unrelated.example.com",
                    "proxied": True,
                }
            ]
        )
    )
    assert plan["status"] == "blocked"
    assert any(item["id"] == "api-dns-conflict" for item in plan["blockers"])


def test_release_plan_allows_only_exact_existing_tunnel_cname() -> None:
    tunnel_id = "11111111-1111-4111-8111-111111111111"
    snapshot = _snapshot(
        tunnels=[
            {
                "id": tunnel_id,
                "name": "openfusionlab-api",
                "config_src": "cloudflare",
                "remote_config": True,
                "configuration": {"config": EXPECTED_TUNNEL_CONFIG},
            }
        ],
        dns_relevant=[
            {
                "id": "api-id",
                "type": "CNAME",
                "name": "api.openfusionlab.com",
                "content": f"{tunnel_id}.cfargotunnel.com",
                "proxied": True,
            }
        ],
    )
    snapshot["probes"]["tunnel_config_read"] = "pass"
    plan = build_release_plan(snapshot)
    assert plan["status"] == "ready"


@pytest.mark.parametrize(
    "mutation",
    [
        {"type": "A", "content": "192.0.2.1", "proxied": True},
        {"type": "CNAME", "content": "wrong.pages.dev", "proxied": True},
        {"type": "CNAME", "content": "openfusionlab.pages.dev", "proxied": False},
    ],
)
def test_release_plan_requires_exact_reused_pages_apex(mutation: dict) -> None:
    plan = build_release_plan(
        _snapshot(
            pages=[
                {
                    "name": "openfusionlab",
                    "production_branch": "main",
                    "source_type": None,
                    "domains": ["openfusionlab.com"],
                }
            ],
            dns_relevant=[
                {"id": "apex-id", "name": "openfusionlab.com", **mutation}
            ],
        )
    )
    assert plan["status"] == "blocked"
    assert any(item["id"] == "apex-dns-conflict" for item in plan["blockers"])


def test_asset_manifest_is_deterministic_and_detects_mutation(tmp_path: Path) -> None:
    root = tmp_path / "dist"
    (root / "assets").mkdir(parents=True)
    (root / "index.html").write_text("<html></html>\n", encoding="utf-8")
    (root / "assets/app.123.js").write_text("export {}\n", encoding="utf-8")
    first = build_asset_manifest(root)
    second = build_asset_manifest(root)
    assert first == second
    assert [item["relative_path"] for item in first["files"]] == [
        "assets/app.123.js",
        "index.html",
    ]
    verify_asset_manifest(root, first)
    (root / "index.html").write_text("changed\n", encoding="utf-8")
    with pytest.raises(ReleaseError, match="differs"):
        verify_asset_manifest(root, first)


def test_asset_manifest_rejects_symlink(tmp_path: Path) -> None:
    root = tmp_path / "dist"
    root.mkdir()
    (root / "index.html").write_text("ok\n", encoding="utf-8")
    (root / "linked").symlink_to(root / "index.html")
    with pytest.raises(ReleaseError, match="symlink"):
        build_asset_manifest(root)


def test_release_plan_is_hash_bound_to_before_snapshot(tmp_path: Path) -> None:
    snapshot = _snapshot(snapshot_sha256="a" * 64)
    plan = build_release_plan(snapshot)
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    assert load_release_plan(path, snapshot)["plan_sha256"] == plan["plan_sha256"]
    plan["operations"][0]["resource"] = "changed"
    path.write_text(json.dumps(plan), encoding="utf-8")
    with pytest.raises(ReleaseError, match="integrity"):
        load_release_plan(path, snapshot)


def test_tunnel_config_normalization_accepts_only_exact_semantics() -> None:
    response = {
        "config": {
            "ingress": [
                {
                    "hostname": "api.openfusionlab.com",
                    "service": "http://api:8000",
                    "originRequest": {},
                },
                {"service": "http_status:404"},
            ],
            "originRequest": {},
            "warp-routing": {"enabled": False},
        },
        "version": 2,
    }
    assert _normal_tunnel_config(response) == EXPECTED_TUNNEL_CONFIG
    response["config"]["warp-routing"] = {"enabled": True}
    assert _normal_tunnel_config(response) is None
    response["config"]["warp-routing"] = {"enabled": False}
    response["config"]["ingress"][0]["path"] = "/only"
    assert _normal_tunnel_config(response) != EXPECTED_TUNNEL_CONFIG


def _private_snapshot(**overrides):
    defaults = {
        "account_id": "account-id",
        "zone_id": "zone-id",
        "dns_records": [],
    }
    defaults.update(overrides)
    value = _snapshot(**defaults)
    value.pop("snapshot_sha256", None)
    value["snapshot_sha256"] = digest(value)
    return value


class FakeBootstrapClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, object]] = []

    def request(self, method, path, *, query=None, body=None):
        self.calls.append((method, path, body))
        if method == "POST" and path.endswith("/pages/projects"):
            result = {
                "name": "openfusionlab",
                "production_branch": "main",
                "source": None,
                "domains": [],
            }
        elif method == "POST" and path.endswith("/cfd_tunnel"):
            result = {
                "id": "11111111-1111-4111-8111-111111111111",
                "name": "openfusionlab-api",
                "config_src": "cloudflare",
            }
        elif method == "PUT" and path.endswith("/configurations"):
            result = {"config": EXPECTED_TUNNEL_CONFIG}
        elif method == "GET" and path.endswith("/token"):
            result = "opaque-test-tunnel-token"
        else:
            raise AssertionError((method, path, body))
        return SimpleNamespace(result=result, result_info={})


def test_bootstrap_journals_mutations_and_never_persists_raw_token(
    tmp_path: Path, monkeypatch
) -> None:
    before = _private_snapshot()
    after = _private_snapshot(
        pages=[
            {
                "name": "openfusionlab",
                "production_branch": "main",
                "source_type": None,
            }
        ],
        tunnels=[
            {
                "id": "11111111-1111-4111-8111-111111111111",
                "name": "openfusionlab-api",
                "config_src": "cloudflare",
                "configuration": {"config": EXPECTED_TUNNEL_CONFIG},
            }
        ],
    )
    inventory_values = iter([(before, {}), (after, {"redacted_snapshot_sha256": "r" * 64})])
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: next(inventory_values),
    )
    fake = FakeBootstrapClient()
    monkeypatch.setattr("deployment.cloudflare_release.CloudflareClient", lambda _token: fake)
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=opaque-api-token\n",
        encoding="utf-8",
    )
    snapshot = tmp_path / "before.json"
    snapshot.write_text(json.dumps(before), encoding="utf-8")
    plan_value = build_release_plan(before)
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps(plan_value), encoding="utf-8")
    state = tmp_path / "state.json"
    evidence = tmp_path / "evidence.json"
    token_file = tmp_path / "tunnel.token"
    result = bootstrap_command(
        SimpleNamespace(
            env=env,
            private_snapshot=snapshot,
            plan=plan,
            state_output=state,
            redacted_output=evidence,
            tunnel_token_file=token_file,
        )
    )
    assert result == 0
    encoded = state.read_text() + evidence.read_text()
    assert "opaque-test-tunnel-token" not in encoded
    assert "opaque-api-token" not in encoded
    assert token_file.read_text() == "opaque-test-tunnel-token"
    assert token_file.stat().st_mode & 0o777 == 0o400
    assert [call[0] for call in fake.calls] == ["POST", "POST", "PUT", "GET"]


class FakePagesClient:
    def __init__(self, deployment: dict) -> None:
        self.deployment = deployment
        self.deployment_lists = 0

    def list_all(self, path, *, query=None):
        if path.endswith("/pages/projects"):
            return [
                {
                    "name": "openfusionlab",
                    "production_branch": "main",
                    "source": None,
                }
            ]
        if path.endswith("/deployments"):
            self.deployment_lists += 1
            return [] if self.deployment_lists == 1 else [self.deployment]
        raise AssertionError(path)


def test_pages_deploy_passes_token_only_in_subprocess_environment(
    tmp_path: Path, monkeypatch
) -> None:
    root = tmp_path / "dist"
    root.mkdir()
    (root / "index.html").write_text("ok\n", encoding="utf-8")
    manifest_value = build_asset_manifest(root)
    manifest = tmp_path / "assets.json"
    manifest.write_text(json.dumps(manifest_value), encoding="utf-8")
    bootstrap_state = {
        "schema_version": "1.0",
        "stage": "bootstrap",
        "status": "succeeded",
        "account_id": "account-id",
    }
    bootstrap_state["state_sha256"] = digest(bootstrap_state)
    bootstrap = tmp_path / "bootstrap.json"
    bootstrap.write_text(json.dumps(bootstrap_state), encoding="utf-8")
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=opaque-api-token\n",
        encoding="utf-8",
    )
    deployment = {
        "id": "22222222-2222-4222-8222-222222222222",
        "url": "https://preview.openfusionlab.pages.dev",
        "environment": "preview",
        "created_on": "2026-01-01T00:00:00Z",
        "deployment_trigger": {
            "metadata": {
                "branch": "m14-preview",
                "commit_hash": "a" * 40,
                "commit_dirty": False,
            }
        },
        "latest_stage": {"name": "deploy", "status": "success"},
    }
    fake = FakePagesClient(deployment)
    monkeypatch.setattr("deployment.cloudflare_release.CloudflareClient", lambda _token: fake)
    monkeypatch.setattr("deployment.cloudflare_release._git_identity", lambda: "a" * 40)
    monkeypatch.setattr(
        "deployment.cloudflare_release.repository_root",
        lambda: Path(__file__).resolve().parents[2],
    )
    wrangler = tmp_path / "wrangler"
    wrangler.write_text("tool\n", encoding="utf-8")
    observed = {}

    def run(command, **kwargs):
        journal = json.loads((tmp_path / "pages.private.json").read_text())
        assert journal["status"] == "applying"
        assert journal["inverse"] == "delete_created_deployment_then_rollback_bootstrap_if_created"
        observed["command"] = command
        observed["env"] = kwargs["env"]
        return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")

    monkeypatch.setattr("deployment.cloudflare_release.subprocess.run", run)
    deploy_pages_command(
        SimpleNamespace(
            env=env,
            bootstrap_state=bootstrap,
            root=root,
            asset_manifest=manifest,
            branch="m14-preview",
            wrangler=wrangler,
            xdg_config_home=tmp_path / "wrangler-config",
            state_output=tmp_path / "pages.private.json",
            redacted_output=tmp_path / "pages.redacted.json",
            timeout_seconds=30,
            verify_timeout_seconds=30,
        )
    )
    assert "opaque-api-token" not in " ".join(observed["command"])
    assert observed["env"]["CLOUDFLARE_API_TOKEN"] == "opaque-api-token"
    evidence = (tmp_path / "pages.redacted.json").read_text()
    assert "opaque-api-token" not in evidence


def test_pages_deploy_rejects_environment_mismatched_to_branch(
    tmp_path: Path, monkeypatch
) -> None:
    root = tmp_path / "dist"
    root.mkdir()
    (root / "index.html").write_text("ok\n", encoding="utf-8")
    manifest_value = build_asset_manifest(root)
    manifest = tmp_path / "assets.json"
    manifest.write_text(json.dumps(manifest_value), encoding="utf-8")
    bootstrap = _write_private_state(
        tmp_path / "bootstrap.json",
        "bootstrap",
        status="succeeded",
        account_id="account-id",
    )
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    deployment = {
        "id": "22222222-2222-4222-8222-222222222222",
        "url": "https://wrong.openfusionlab.pages.dev",
        "environment": "production",
        "deployment_trigger": {
            "metadata": {
                "branch": "m14-preview",
                "commit_hash": "a" * 40,
                "commit_dirty": False,
            }
        },
        "latest_stage": {"name": "deploy", "status": "success"},
    }
    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient",
        lambda _token: FakePagesClient(deployment),
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release._git_identity", lambda: "a" * 40
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release.repository_root",
        lambda: Path(__file__).resolve().parents[2],
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release.subprocess.run",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=0, stdout=b"", stderr=b""
        ),
    )
    wrangler = tmp_path / "wrangler"
    wrangler.write_text("tool\n", encoding="utf-8")
    with pytest.raises(ReleaseError, match="environment differs"):
        deploy_pages_command(
            SimpleNamespace(
                env=env,
                bootstrap_state=bootstrap,
                root=root,
                asset_manifest=manifest,
                branch="m14-preview",
                wrangler=wrangler,
                xdg_config_home=tmp_path / "wrangler-config",
                state_output=tmp_path / "pages.private.json",
                redacted_output=tmp_path / "pages.redacted.json",
                timeout_seconds=30,
                verify_timeout_seconds=30,
            )
        )


def _write_private_state(path: Path, stage: str, **values) -> Path:
    state = {"schema_version": "1.0", "stage": stage, **values}
    state["state_sha256"] = digest(state)
    path.write_text(json.dumps(state), encoding="utf-8")
    return path


def _smoke_evidence(path: Path) -> Path:
    value = {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "api_origin": "http://127.0.0.1:8000",
        "browser_origin": "https://build.openfusionlab.pages.dev",
        "service_version": "1.0.0",
        "kernel_version": "1.0.0",
        "success": True,
        "readiness": {"database": True, "kernel": True, "worker": True},
        "exact": {"artifact_count": 8},
    }
    value["evidence_sha256"] = digest(value)
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def _container_evidence(path: Path, *, captured_at: datetime | None = None) -> Path:
    value = {
        "schema_version": "1.0",
        "captured_at": (captured_at or datetime.now(UTC)).isoformat(),
        "compose_project": "openfusionlab-equilibrium",
        "success": True,
        "allowed_origins": ["https://build.openfusionlab.pages.dev"],
        "checks": {
            "api_healthy": True,
            "api_no_public_ports": True,
            "worker_network_none": True,
            "connector_running": True,
            "connector_token_only_mount": True,
        },
    }
    value["evidence_sha256"] = digest(value)
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def test_container_evidence_rejects_stale_capture(tmp_path: Path) -> None:
    evidence = _container_evidence(
        tmp_path / "container.json",
        captured_at=datetime.now(UTC) - timedelta(minutes=11),
    )
    with pytest.raises(ReleaseError, match="stale"):
        _load_container_evidence(evidence)


def test_smoke_evidence_rejects_post_capture_mutation(tmp_path: Path) -> None:
    evidence = _smoke_evidence(tmp_path / "smoke.json")
    value = json.loads(evidence.read_text())
    value["exact"]["artifact_count"] = 9
    evidence.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ReleaseError, match="integrity"):
        _load_smoke_evidence(evidence)


def test_remote_evidence_rejects_post_capture_mutation(tmp_path: Path) -> None:
    value = {
        "schema_version": "1.0",
        "static_origin": "https://build.openfusionlab.pages.dev",
        "api_origin": "https://api.openfusionlab.com",
        "static_only": False,
        "cors": True,
        "success": True,
    }
    value["evidence_sha256"] = digest(value)
    evidence = tmp_path / "remote.json"
    evidence.write_text(json.dumps(value), encoding="utf-8")
    value["cors"] = False
    evidence.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ReleaseError, match="incomplete"):
        _load_remote_evidence(evidence)


def _promotion_inventory(
    status: str,
    *,
    record=None,
    canonical_id: str = PRODUCTION_DEPLOYMENT_ID,
):
    tunnel_id = "11111111-1111-4111-8111-111111111111"
    records = [] if record is None else [record]
    value = _private_snapshot(
        pages=[
            {
                "name": "openfusionlab",
                "production_branch": "main",
                "source_type": None,
                "canonical_deployment_id": canonical_id,
            }
        ],
        tunnels=[
            {
                "id": tunnel_id,
                "name": "openfusionlab-api",
                "status": status,
                "config_src": "cloudflare",
                "configuration": {"config": EXPECTED_TUNNEL_CONFIG},
            }
        ],
        dns_relevant=records,
        dns_records=records,
    )
    return value


def test_api_promotion_refuses_dns_write_until_tunnel_is_healthy(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    bootstrap = _write_private_state(
        tmp_path / "bootstrap.json", "bootstrap", status="succeeded", account_id="account-id"
    )
    production = _write_private_state(
        tmp_path / "production.json",
        "pages_deployment",
        status="succeeded",
        branch="main",
        deployment={
            "id": PRODUCTION_DEPLOYMENT_ID,
            "url": "https://build.openfusionlab.pages.dev",
            "environment": "production",
        },
    )
    smoke = _smoke_evidence(tmp_path / "smoke.json")
    containers = _container_evidence(tmp_path / "containers.json")
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: (_promotion_inventory("down"), {}),
    )
    with pytest.raises(ReleaseError, match="not healthy"):
        promote_api_command(
            SimpleNamespace(
                env=env,
                bootstrap_state=bootstrap,
                production_state=production,
                local_smoke=smoke,
                container_evidence=containers,
                state_output=tmp_path / "promotion.json",
                redacted_output=tmp_path / "promotion-redacted.json",
            )
        )


def test_api_promotion_refuses_noncanonical_production(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    bootstrap = _write_private_state(
        tmp_path / "bootstrap.json",
        "bootstrap",
        status="succeeded",
        account_id="account-id",
    )
    production = _write_private_state(
        tmp_path / "production.json",
        "pages_deployment",
        status="succeeded",
        branch="main",
        deployment={
            "id": PRODUCTION_DEPLOYMENT_ID,
            "url": "https://build.openfusionlab.pages.dev",
            "environment": "production",
        },
    )
    smoke = _smoke_evidence(tmp_path / "smoke.json")
    containers = _container_evidence(tmp_path / "containers.json")
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: (
            _promotion_inventory(
                "healthy",
                canonical_id="44444444-4444-4444-8444-444444444444",
            ),
            {},
        ),
    )
    with pytest.raises(ReleaseError, match="no longer canonical"):
        promote_api_command(
            SimpleNamespace(
                env=env,
                bootstrap_state=bootstrap,
                production_state=production,
                local_smoke=smoke,
                container_evidence=containers,
                state_output=tmp_path / "promotion.json",
                redacted_output=tmp_path / "promotion-redacted.json",
            )
        )


def test_api_promotion_creates_only_exact_proxied_tunnel_cname(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    bootstrap = _write_private_state(
        tmp_path / "bootstrap.json", "bootstrap", status="succeeded", account_id="account-id"
    )
    production = _write_private_state(
        tmp_path / "production.json",
        "pages_deployment",
        status="succeeded",
        branch="main",
        deployment={
            "id": PRODUCTION_DEPLOYMENT_ID,
            "url": "https://build.openfusionlab.pages.dev",
            "environment": "production",
        },
    )
    smoke = _smoke_evidence(tmp_path / "smoke.json")
    containers = _container_evidence(tmp_path / "containers.json")
    target = "11111111-1111-4111-8111-111111111111.cfargotunnel.com"
    record = {
        "id": "record-id",
        "type": "CNAME",
        "name": "api.openfusionlab.com",
        "content": target,
        "proxied": True,
        "ttl": 1,
        "priority": None,
        "comment": "Managed by OpenFusionLab OFL-DEPLOY-001",
        "tags": [],
    }
    inventories = iter(
        [
            (_promotion_inventory("healthy"), {}),
            (_promotion_inventory("healthy", record=record), {}),
        ]
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: next(inventories),
    )

    class Client:
        def __init__(self):
            self.body = None

        def request(self, method, path, *, body=None, query=None):
            assert method == "POST" and path.endswith("/dns_records")
            journal = json.loads((tmp_path / "promotion.json").read_text())
            assert journal["status"] == "applying"
            assert journal["dns_created"] is False
            self.body = body
            return SimpleNamespace(result=record, result_info={})

    client = Client()
    monkeypatch.setattr("deployment.cloudflare_release.CloudflareClient", lambda _token: client)
    promote_api_command(
        SimpleNamespace(
            env=env,
            bootstrap_state=bootstrap,
            production_state=production,
            local_smoke=smoke,
            container_evidence=containers,
            state_output=tmp_path / "promotion.json",
            redacted_output=tmp_path / "promotion-redacted.json",
        )
    )
    assert client.body == {
        "type": "CNAME",
        "name": "api.openfusionlab.com",
        "content": target,
        "ttl": 1,
        "proxied": True,
        "comment": "Managed by OpenFusionLab OFL-DEPLOY-001",
    }
    assert "record-id" not in (tmp_path / "promotion-redacted.json").read_text()


def test_api_promotion_detects_canonical_race_after_dns_write(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    bootstrap = _write_private_state(
        tmp_path / "bootstrap.json",
        "bootstrap",
        status="succeeded",
        account_id="account-id",
    )
    production = _write_private_state(
        tmp_path / "production.json",
        "pages_deployment",
        status="succeeded",
        branch="main",
        deployment={
            "id": PRODUCTION_DEPLOYMENT_ID,
            "url": "https://build.openfusionlab.pages.dev",
            "environment": "production",
        },
    )
    smoke = _smoke_evidence(tmp_path / "smoke.json")
    containers = _container_evidence(tmp_path / "containers.json")
    target = "11111111-1111-4111-8111-111111111111.cfargotunnel.com"
    record = {
        "id": "record-id",
        "type": "CNAME",
        "name": "api.openfusionlab.com",
        "content": target,
        "proxied": True,
        "ttl": 1,
        "priority": None,
        "comment": "Managed by OpenFusionLab OFL-DEPLOY-001",
        "tags": [],
    }
    inventories = iter(
        [
            (_promotion_inventory("healthy"), {}),
            (
                _promotion_inventory(
                    "healthy",
                    record=record,
                    canonical_id="44444444-4444-4444-8444-444444444444",
                ),
                {},
            ),
        ]
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: next(inventories),
    )

    class Client:
        def request(self, method, path, *, body=None, query=None):
            assert method == "POST" and path.endswith("/dns_records")
            return SimpleNamespace(result=record, result_info={})

    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient", lambda _token: Client()
    )
    state_path = tmp_path / "promotion.json"
    with pytest.raises(ReleaseError, match="drifted during API promotion"):
        promote_api_command(
            SimpleNamespace(
                env=env,
                bootstrap_state=bootstrap,
                production_state=production,
                local_smoke=smoke,
                container_evidence=containers,
                state_output=state_path,
                redacted_output=tmp_path / "promotion-redacted.json",
            )
        )
    journal = json.loads(state_path.read_text())
    assert journal["status"] == "applying"
    assert journal["dns_created"] is True
    assert journal["dns_record"] == record


def _remote_evidence(path: Path, bundle: str = "bundle-sha") -> Path:
    value = {
        "schema_version": "1.0",
        "static_origin": "https://build.openfusionlab.pages.dev",
        "api_origin": "https://api.openfusionlab.com",
        "asset_bundle_sha256": bundle,
        "static_only": False,
        "cors": True,
        "success": True,
    }
    value["evidence_sha256"] = digest(value)
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def _apex_record() -> dict:
    return {
        "id": "apex-record-id",
        "type": "CNAME",
        "name": "openfusionlab.com",
        "content": "openfusionlab.pages.dev",
        "proxied": True,
        "ttl": 1,
        "priority": None,
        "comment": None,
        "tags": [],
    }


def test_domain_association_journals_before_write_and_owns_exact_apex(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    bootstrap = _write_private_state(
        tmp_path / "bootstrap.json", "bootstrap", status="succeeded", account_id="account-id"
    )
    production = _write_private_state(
        tmp_path / "production.json",
        "pages_deployment",
        status="succeeded",
        branch="main",
        asset_bundle_sha256="bundle-sha",
        deployment={
            "id": PRODUCTION_DEPLOYMENT_ID,
            "url": "https://build.openfusionlab.pages.dev",
            "environment": "production",
        },
    )
    smoke = _smoke_evidence(tmp_path / "smoke.json")
    smoke_value = json.loads(smoke.read_text())
    smoke_value["api_origin"] = "https://api.openfusionlab.com"
    smoke_value["evidence_sha256"] = digest(
        {key: value for key, value in smoke_value.items() if key != "evidence_sha256"}
    )
    smoke.write_text(json.dumps(smoke_value), encoding="utf-8")
    remote = _remote_evidence(tmp_path / "remote.json")
    before = _private_snapshot(
        pages=[
            {
                "name": "openfusionlab",
                "production_branch": "main",
                "source_type": None,
                "canonical_deployment_id": PRODUCTION_DEPLOYMENT_ID,
            }
        ],
        dns_records=[],
    )
    record = _apex_record()
    after = _private_snapshot(
        pages=[
            {
                "name": "openfusionlab",
                "production_branch": "main",
                "source_type": None,
                "canonical_deployment_id": PRODUCTION_DEPLOYMENT_ID,
                "domains": ["openfusionlab.com"],
            }
        ],
        dns_relevant=[record],
        dns_records=[record],
    )
    inventories = iter([(before, {}), (before, {}), (after, {})])
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: next(inventories),
    )
    state_path = tmp_path / "domain.private.json"

    class Client:
        def __init__(self):
            self.posts = []

        def list_all(self, path, *, query=None):
            assert path.endswith("/domains")
            return []

        def request(self, method, path, *, body=None, query=None):
            if method == "POST":
                journal = json.loads(state_path.read_text())
                assert journal["status"] == "applying"
                self.posts.append((path, body))
                if path.endswith("/domains"):
                    assert journal["domain_created"] is False
                    assert journal["dns_created"] is False
                    return SimpleNamespace(result={"name": "openfusionlab.com", "status": "pending"})
                assert path.endswith("/dns_records")
                assert journal["domain_created"] is True
                assert journal["dns_created"] is False
                return SimpleNamespace(result=record)
            assert method == "GET"
            return SimpleNamespace(result={"name": "openfusionlab.com", "status": "active"})

    client = Client()
    monkeypatch.setattr("deployment.cloudflare_release.CloudflareClient", lambda _token: client)
    associate_domain_command(
        SimpleNamespace(
            env=env,
            bootstrap_state=bootstrap,
            production_state=production,
            pre_apex_remote=remote,
            pre_apex_smoke=smoke,
            state_output=state_path,
            redacted_output=tmp_path / "domain.redacted.json",
            timeout_seconds=30,
        )
    )
    state = json.loads(state_path.read_text())
    assert state["status"] == "succeeded"
    assert state["apex_record"] == record
    assert state["dns_created"] is True
    assert client.posts == [
        (
            "/accounts/account-id/pages/projects/openfusionlab/domains",
            {"name": "openfusionlab.com"},
        ),
        (
            "/zones/zone-id/dns_records",
            {
                "type": "CNAME",
                "name": "openfusionlab.com",
                "content": "openfusionlab.pages.dev",
                "ttl": 1,
                "proxied": True,
                "comment": "Managed by OpenFusionLab OFL-DEPLOY-001",
            },
        ),
    ]


def test_preview_rollback_journals_before_delete(tmp_path: Path, monkeypatch) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    deployment = {
        "id": "22222222-2222-4222-8222-222222222222",
        "url": "https://preview.openfusionlab.pages.dev",
        "environment": "preview",
        "branch": "m14-preview",
        "commit_hash": "a" * 40,
    }
    source = _write_private_state(
        tmp_path / "deployment.json",
        "pages_deployment",
        status="succeeded",
        account_id="account-id",
        branch="m14-preview",
        asset_bundle_sha256="bundle",
        deployment=deployment,
        prior_successful_production=None,
    )
    rollback_state = tmp_path / "rollback.json"

    class Client:
        calls = 0

        def list_all(self, path, *, query=None):
            if not path.endswith("/deployments"):
                raise AssertionError(path)
            self.calls += 1
            if self.calls == 1:
                return [{
                    "id": deployment["id"],
                    "url": deployment["url"],
                    "environment": "preview",
                    "deployment_trigger": {"metadata": {"branch": "m14-preview", "commit_hash": "a" * 40}},
                    "latest_stage": {"name": "deploy", "status": "success"},
                }]
            return []

        def request(self, method, path, *, body=None, query=None):
            assert method == "DELETE"
            assert json.loads(rollback_state.read_text())["status"] == "applying"
            return SimpleNamespace(result={}, result_info={})

    client = Client()
    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient", lambda _token: client
    )
    rollback_pages_command(
        SimpleNamespace(
            env=env,
            deployment_state=source,
            state_output=rollback_state,
            redacted_output=tmp_path / "rollback.redacted.json",
            timeout_seconds=30,
        )
    )
    assert json.loads(rollback_state.read_text())["status"] == "succeeded"
    replay_state = tmp_path / "rollback-replay.json"
    rollback_pages_command(
        SimpleNamespace(
            env=env,
            deployment_state=source,
            state_output=replay_state,
            redacted_output=tmp_path / "rollback-replay.redacted.json",
            timeout_seconds=30,
        )
    )
    replay = json.loads(replay_state.read_text())
    assert replay["status"] == "succeeded"
    assert replay["no_external_change_observed"] is True


def test_api_rollback_journals_before_delete(tmp_path: Path, monkeypatch) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    record = {
        "id": "api-record-id", "type": "CNAME", "name": "api.openfusionlab.com",
        "content": "11111111-1111-4111-8111-111111111111.cfargotunnel.com", "proxied": True,
    }
    source = _write_private_state(
        tmp_path / "promotion.json", "api_promotion", status="succeeded",
        dns_created=True, dns_preexisted=False, dns_record=record,
        before_dns_records=[], after_dns_records=[record],
    )
    before = _private_snapshot(dns_relevant=[record], dns_records=[record])
    after = _private_snapshot(dns_records=[])
    inventories = iter([(before, {}), (after, {})])
    monkeypatch.setattr("deployment.cloudflare_release.collect_inventory", lambda *_args, **_kwargs: next(inventories))
    journal = tmp_path / "rollback.json"

    class Client:
        def request(self, method, path, **_kwargs):
            assert method == "DELETE"
            assert json.loads(journal.read_text())["status"] == "applying"
            return SimpleNamespace(result={})

    monkeypatch.setattr("deployment.cloudflare_release.CloudflareClient", lambda _token: Client())
    rollback_api_command(SimpleNamespace(
        env=env, promotion_state=source, state_output=journal,
        redacted_output=tmp_path / "rollback.redacted.json",
    ))
    assert json.loads(journal.read_text())["status"] == "succeeded"


def test_api_rollback_refuses_unrelated_dns_drift(tmp_path: Path, monkeypatch) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    record = {
        "id": "api-record-id",
        "type": "CNAME",
        "name": "api.openfusionlab.com",
        "content": "11111111-1111-4111-8111-111111111111.cfargotunnel.com",
        "proxied": True,
    }
    original_mx = {
        "id": "mx",
        "type": "MX",
        "name": "openfusionlab.com",
        "content": "mail.example",
        "proxied": False,
    }
    drifted_mx = {**original_mx, "content": "other.example"}
    source = _write_private_state(
        tmp_path / "promotion.json",
        "api_promotion",
        status="succeeded",
        dns_created=True,
        dns_preexisted=False,
        dns_record=record,
        before_dns_records=[original_mx],
        after_dns_records=[original_mx, record],
    )
    current = _private_snapshot(
        dns_relevant=[record], dns_records=[drifted_mx, record]
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: (current, {}),
    )

    class Client:
        def request(self, *_args, **_kwargs):
            raise AssertionError("rollback must not write after unrelated DNS drift")

    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient", lambda _token: Client()
    )
    with pytest.raises(ReleaseError, match="unrelated DNS drifted"):
        rollback_api_command(
            SimpleNamespace(
                env=env,
                promotion_state=source,
                state_output=tmp_path / "rollback.json",
                redacted_output=tmp_path / "rollback.redacted.json",
            )
        )


def test_api_rollback_recovers_write_after_interrupted_journal(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    target = "11111111-1111-4111-8111-111111111111.cfargotunnel.com"
    record = {
        "id": "api-record-id",
        "type": "CNAME",
        "name": "api.openfusionlab.com",
        "content": target,
        "proxied": True,
    }
    source = _write_private_state(
        tmp_path / "promotion.json",
        "api_promotion",
        status="applying",
        dns_created=False,
        dns_preexisted=False,
        dns_target=target,
        before_dns_records=[],
    )
    inventories = iter(
        [
            (_private_snapshot(dns_relevant=[record], dns_records=[record]), {}),
            (_private_snapshot(dns_records=[]), {}),
        ]
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: next(inventories),
    )
    journal = tmp_path / "rollback.json"

    class Client:
        def request(self, method, path, **_kwargs):
            assert method == "DELETE" and path.endswith("/api-record-id")
            assert json.loads(journal.read_text())["status"] == "applying"
            return SimpleNamespace(result={})

    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient", lambda _token: Client()
    )
    rollback_api_command(
        SimpleNamespace(
            env=env,
            promotion_state=source,
            state_output=journal,
            redacted_output=tmp_path / "rollback.redacted.json",
        )
    )
    assert json.loads(journal.read_text())["status"] == "succeeded"


def test_domain_rollback_removes_only_record_created_by_task(tmp_path: Path, monkeypatch) -> None:
    env = tmp_path / ".env"
    env.write_text("CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n", encoding="utf-8")
    record = _apex_record()
    unrelated = {"id": "mx", "type": "MX", "name": "openfusionlab.com", "content": "mail.example", "proxied": False}
    source = _write_private_state(
        tmp_path / "domain.json", "pages_domain", status="succeeded",
        account_id="account-id", domain_created=True, apex_record=record,
        after_dns_records=[record, unrelated],
    )
    before = _private_snapshot(dns_relevant=[record, unrelated], dns_records=[record, unrelated])
    after = _private_snapshot(dns_relevant=[unrelated], dns_records=[unrelated])
    inventories = iter([(before, {}), (after, {})])
    monkeypatch.setattr("deployment.cloudflare_release.collect_inventory", lambda *_args, **_kwargs: next(inventories))
    journal = tmp_path / "rollback.json"

    class Client:
        lists = 0
        def list_all(self, path, *, query=None):
            self.lists += 1
            return [{"name": "openfusionlab.com", "status": "active"}] if self.lists == 1 else []
        def request(self, method, path, **_kwargs):
            assert method == "DELETE"
            assert json.loads(journal.read_text())["status"] == "applying"
            return SimpleNamespace(result={})

    monkeypatch.setattr("deployment.cloudflare_release.CloudflareClient", lambda _token: Client())
    rollback_domain_command(SimpleNamespace(
        env=env, domain_state=source, state_output=journal,
        redacted_output=tmp_path / "rollback.redacted.json",
    ))
    assert json.loads(journal.read_text())["status"] == "succeeded"


def test_domain_rollback_recovers_write_after_interrupted_journal(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    record = _apex_record()
    source = _write_private_state(
        tmp_path / "domain.json",
        "pages_domain",
        status="applying",
        account_id="account-id",
        domain_preexisted=False,
        domain_created=False,
        before_dns_records=[],
    )
    inventories = iter(
        [
            (_private_snapshot(dns_relevant=[record], dns_records=[record]), {}),
            (_private_snapshot(dns_records=[]), {}),
        ]
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: next(inventories),
    )
    journal = tmp_path / "rollback.json"

    class Client:
        lists = 0
        deletes = 0

        def list_all(self, path, *, query=None):
            self.lists += 1
            return (
                [{"name": "openfusionlab.com", "status": "active"}]
                if self.lists == 1
                else []
            )

        def request(self, method, path, **_kwargs):
            assert method == "DELETE"
            assert json.loads(journal.read_text())["status"] == "applying"
            self.deletes += 1
            return SimpleNamespace(result={})

    client = Client()
    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient", lambda _token: client
    )
    rollback_domain_command(
        SimpleNamespace(
            env=env,
            domain_state=source,
            state_output=journal,
            redacted_output=tmp_path / "rollback.redacted.json",
        )
    )
    assert client.deletes == 2
    assert json.loads(journal.read_text())["status"] == "succeeded"


def test_bootstrap_rollback_deletes_only_task_created_resources(tmp_path: Path, monkeypatch) -> None:
    env = tmp_path / ".env"
    env.write_text("CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n", encoding="utf-8")
    tunnel_id = "11111111-1111-4111-8111-111111111111"
    source = _write_private_state(
        tmp_path / "bootstrap.json", "bootstrap", status="succeeded",
        account_id="account-id", tunnel_id=tunnel_id, pages_created=True,
        pages_preexisted=False, tunnel_preexisted=False,
        tunnel_created=True, tunnel_config_changed=True,
    )
    before = _private_snapshot(
        pages=[{"name": "openfusionlab", "production_branch": "main", "source_type": None}],
        tunnels=[{"id": tunnel_id, "name": "openfusionlab-api", "status": "down", "config_src": "cloudflare", "configuration": {"config": EXPECTED_TUNNEL_CONFIG}}],
        dns_records=[],
    )
    after = _private_snapshot(pages=[], tunnels=[], dns_records=[])
    inventories = iter([(before, {}), (after, {})])
    monkeypatch.setattr("deployment.cloudflare_release.collect_inventory", lambda *_args, **_kwargs: next(inventories))
    journal = tmp_path / "rollback.json"

    class Client:
        def list_all(self, path, *, query=None):
            assert path.endswith("/domains")
            return []
        def request(self, method, path, *, query=None, **_kwargs):
            assert method == "DELETE"
            assert query is None
            assert json.loads(journal.read_text())["status"] == "applying"
            return SimpleNamespace(result={})

    monkeypatch.setattr("deployment.cloudflare_release.CloudflareClient", lambda _token: Client())
    rollback_bootstrap_command(SimpleNamespace(
        env=env, bootstrap_state=source, state_output=journal,
        redacted_output=tmp_path / "rollback.redacted.json",
    ))
    state = json.loads(journal.read_text())
    assert state["status"] == "succeeded"
    assert state["pages_deleted"] is True and state["tunnel_deleted"] is True


def test_bootstrap_rollback_restores_captured_prior_tunnel_ingress(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    tunnel_id = "11111111-1111-4111-8111-111111111111"
    prior = {"config": {"ingress": [{"service": "http_status:404"}]}}
    source = _write_private_state(
        tmp_path / "bootstrap.json",
        "bootstrap",
        status="succeeded",
        account_id="account-id",
        tunnel_id=tunnel_id,
        pages_preexisted=True,
        tunnel_preexisted=True,
        pages_created=False,
        tunnel_created=False,
        tunnel_config_changed=True,
        prior_tunnel_configuration=prior,
    )
    page = {"name": "openfusionlab", "production_branch": "main", "source_type": None}
    current_tunnel = {
        "id": tunnel_id,
        "name": "openfusionlab-api",
        "status": "down",
        "config_src": "cloudflare",
        "configuration": {"config": EXPECTED_TUNNEL_CONFIG},
    }
    restored_tunnel = {**current_tunnel, "configuration": prior}
    before = _private_snapshot(pages=[page], tunnels=[current_tunnel], dns_records=[])
    after = _private_snapshot(pages=[page], tunnels=[restored_tunnel], dns_records=[])
    inventories = iter([(before, {}), (after, {})])
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: next(inventories),
    )
    journal = tmp_path / "rollback.json"

    class Client:
        def request(self, method, path, *, body=None, query=None):
            assert method == "PUT" and path.endswith("/configurations")
            assert body == prior
            assert json.loads(journal.read_text())["status"] == "applying"
            return SimpleNamespace(result=prior)

    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient", lambda _token: Client()
    )
    rollback_bootstrap_command(
        SimpleNamespace(
            env=env,
            bootstrap_state=source,
            state_output=journal,
            redacted_output=tmp_path / "rollback.redacted.json",
        )
    )
    state = json.loads(journal.read_text())
    assert state["status"] == "succeeded"
    assert state["tunnel_restored"] is True
    assert state["pages_deleted"] is False


def test_bootstrap_rollback_recovers_interrupted_tunnel_config_journal(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    tunnel_id = "11111111-1111-4111-8111-111111111111"
    prior = {"config": {"ingress": [{"service": "http_status:404"}]}}
    source = _write_private_state(
        tmp_path / "bootstrap.json",
        "bootstrap",
        status="applying",
        account_id="account-id",
        tunnel_id=tunnel_id,
        pages_preexisted=True,
        tunnel_preexisted=True,
        pages_created=False,
        tunnel_created=False,
        tunnel_config_changed=False,
        prior_tunnel_configuration=prior,
    )
    page = {
        "name": "openfusionlab",
        "production_branch": "main",
        "source_type": None,
    }
    target_tunnel = {
        "id": tunnel_id,
        "name": "openfusionlab-api",
        "status": "down",
        "config_src": "cloudflare",
        "configuration": {"config": EXPECTED_TUNNEL_CONFIG},
    }
    restored_tunnel = {**target_tunnel, "configuration": prior}
    inventories = iter(
        [
            (_private_snapshot(pages=[page], tunnels=[target_tunnel]), {}),
            (_private_snapshot(pages=[page], tunnels=[restored_tunnel]), {}),
        ]
    )
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: next(inventories),
    )
    journal = tmp_path / "rollback.json"

    class Client:
        def request(self, method, path, *, body=None, query=None):
            assert method == "PUT" and path.endswith("/configurations")
            assert body == prior
            assert json.loads(journal.read_text())["status"] == "applying"
            return SimpleNamespace(result=prior)

    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient", lambda _token: Client()
    )
    rollback_bootstrap_command(
        SimpleNamespace(
            env=env,
            bootstrap_state=source,
            state_output=journal,
            redacted_output=tmp_path / "rollback.redacted.json",
        )
    )
    state = json.loads(journal.read_text())
    assert state["status"] == "succeeded"
    assert state["tunnel_restored"] is True


def test_bootstrap_rollback_replay_accepts_already_restored_tunnel(
    tmp_path: Path, monkeypatch
) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_ZONE=openfusionlab.com\nCLOUDFLARE_API_TOKEN=token\n",
        encoding="utf-8",
    )
    tunnel_id = "11111111-1111-4111-8111-111111111111"
    prior = {"config": {"ingress": [{"service": "http_status:404"}]}}
    source = _write_private_state(
        tmp_path / "bootstrap.json",
        "bootstrap",
        status="succeeded",
        account_id="account-id",
        tunnel_id=tunnel_id,
        pages_preexisted=True,
        tunnel_preexisted=True,
        tunnel_config_changed=True,
        prior_tunnel_configuration=prior,
    )
    page = {
        "name": "openfusionlab",
        "production_branch": "main",
        "source_type": None,
    }
    tunnel = {
        "id": tunnel_id,
        "name": "openfusionlab-api",
        "status": "down",
        "config_src": "cloudflare",
        "configuration": prior,
    }
    snapshot = _private_snapshot(pages=[page], tunnels=[tunnel])
    monkeypatch.setattr(
        "deployment.cloudflare_release.collect_inventory",
        lambda *_args, **_kwargs: (snapshot, {}),
    )

    class Client:
        def request(self, *_args, **_kwargs):
            raise AssertionError("already restored Tunnel must not be written")

    monkeypatch.setattr(
        "deployment.cloudflare_release.CloudflareClient", lambda _token: Client()
    )
    journal = tmp_path / "rollback.json"
    rollback_bootstrap_command(
        SimpleNamespace(
            env=env,
            bootstrap_state=source,
            state_output=journal,
            redacted_output=tmp_path / "rollback.redacted.json",
        )
    )
    state = json.loads(journal.read_text())
    assert state["status"] == "succeeded"
    assert state["tunnel_restored"] is False
