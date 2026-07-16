from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from deployment.cloudflare_release import (
    CloudflareClient,
    EXPECTED_TUNNEL_CONFIG,
    ReleaseError,
    _dns_projection,
    _load_container_evidence,
    _load_remote_evidence,
    _load_smoke_evidence,
    _normal_tunnel_config,
    _write_secret,
    bootstrap_command,
    build_asset_manifest,
    build_release_plan,
    deploy_pages_command,
    digest,
    load_release_plan,
    promote_api_command,
    release_state_fingerprint,
    strict_dotenv,
    verify_asset_manifest,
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
                }
            ],
        )
    )
    assert plan["status"] == "ready"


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
        },
        "version": 2,
    }
    assert _normal_tunnel_config(response) == EXPECTED_TUNNEL_CONFIG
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


def _promotion_inventory(status: str, *, record=None):
    tunnel_id = "11111111-1111-4111-8111-111111111111"
    records = [] if record is None else [record]
    value = _private_snapshot(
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
        deployment={"url": "https://build.openfusionlab.pages.dev"},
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
        deployment={"url": "https://build.openfusionlab.pages.dev"},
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
