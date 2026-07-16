from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from deployment.cloudflare_release import digest, release_state_fingerprint
from deployment.site_domain_migration import (
    TARGET_HOST,
    apply_command,
    build_domain_plan,
    rollback_command,
)


ACCOUNT = "a" * 32
ZONE = "b" * 32
CANONICAL = "11111111-1111-4111-8111-111111111111"


def _root_record() -> dict:
    return {
        "id": "root-record",
        "type": "CNAME",
        "name": "openfusionlab.com",
        "content": "openfusionlab.pages.dev",
        "proxied": True,
        "ttl": 1,
        "priority": None,
        "comment": None,
        "tags": [],
    }


def _api_record() -> dict:
    return {
        "id": "api-record",
        "type": "CNAME",
        "name": "api.openfusionlab.com",
        "content": "tunnel.cfargotunnel.com",
        "proxied": True,
        "ttl": 1,
        "priority": None,
        "comment": None,
        "tags": [],
    }


def _mail_record() -> dict:
    return {
        "id": "mail-record",
        "type": "MX",
        "name": "openfusionlab.com",
        "content": "mail.example.test",
        "proxied": False,
        "ttl": 1,
        "priority": 10,
        "comment": None,
        "tags": [],
    }


def _snapshot(*, domains: list[str] | None = None, records: list[dict] | None = None) -> dict:
    value = {
        "schema_version": "1.0",
        "captured_at": "2026-07-17T00:00:00+00:00",
        "account_id": ACCOUNT,
        "zone_id": ZONE,
        "zone_name": "openfusionlab.com",
        "probes": {
            "token_verify": "pass",
            "zone_read": "pass",
            "dns_read": "pass",
            "pages_read": "pass",
        },
        "pages": [
            {
                "name": "openfusionlab",
                "production_branch": "main",
                "subdomain": "openfusionlab.pages.dev",
                "domains": domains
                if domains is not None
                else ["openfusionlab.com", "openfusionlab.pages.dev"],
                "source_type": None,
                "canonical_deployment_id": CANONICAL,
                "canonical_deployment_url": "https://11111111.openfusionlab.pages.dev",
            }
        ],
        "dns_records": records if records is not None else [_api_record(), _mail_record(), _root_record()],
        "tunnels": [],
    }
    value["dns_records"].sort(key=lambda item: (item["name"], item["type"], item["id"]))
    value["dns_relevant"] = [
        item
        for item in value["dns_records"]
        if item["name"] in {"openfusionlab.com", "api.openfusionlab.com"}
    ]
    value["dns_all_digest"] = digest(value["dns_records"])
    value["dns_all_count"] = len(value["dns_records"])
    value["state_fingerprint"] = release_state_fingerprint(value)
    value["snapshot_sha256"] = digest(value)
    return value


def test_plan_allows_only_the_absent_target_domain() -> None:
    plan = build_domain_plan(_snapshot())
    assert plan["status"] == "ready"
    assert [item["resource"] for item in plan["operations"]] == [TARGET_HOST, TARGET_HOST]
    assert plan["before_domains"] == ["openfusionlab.com", "openfusionlab.pages.dev"]


@pytest.mark.parametrize("kind", ["A", "AAAA", "CNAME"])
def test_plan_blocks_unowned_target_address_record(kind: str) -> None:
    record = {
        "id": "conflict",
        "type": kind,
        "name": TARGET_HOST,
        "content": "192.0.2.10" if kind != "CNAME" else "wrong.pages.dev",
        "proxied": True,
    }
    plan = build_domain_plan(_snapshot(records=[_api_record(), _mail_record(), _root_record(), record]))
    assert plan["status"] == "blocked"
    assert any(item["id"] == "target-dns-conflict" for item in plan["blockers"])


def test_plan_blocks_pages_target_with_wrong_dns_projection() -> None:
    plan = build_domain_plan(
        _snapshot(
            domains=["openfusionlab.com", "openfusionlab.pages.dev", TARGET_HOST],
            records=[
                _api_record(),
                _mail_record(),
                _root_record(),
                {"id": "bad", "type": "CNAME", "name": TARGET_HOST, "content": "wrong.pages.dev", "proxied": True},
            ],
        )
    )
    assert plan["status"] == "blocked"
    assert any(item["id"] == "target-ownership" for item in plan["blockers"])


def test_plan_blocks_canonical_deployment_ambiguity() -> None:
    snapshot = _snapshot()
    snapshot["pages"][0]["canonical_deployment_id"] = None
    assert build_domain_plan(snapshot)["status"] == "blocked"


class FakeCloudflare:
    def __init__(self, snapshot: dict, journal: Path) -> None:
        self.base = json.loads(json.dumps(snapshot))
        self.domains: list[dict] = [
            {"name": "openfusionlab.com", "status": "active"}
        ]
        self.target_record: dict | None = None
        self.journal = journal
        self.calls: list[tuple[str, str]] = []

    def inventory(self) -> dict:
        value = json.loads(json.dumps(self.base))
        if any(item["name"] == TARGET_HOST for item in self.domains):
            value["pages"][0]["domains"].append(TARGET_HOST)
        if self.target_record is not None:
            value["dns_records"].append(dict(self.target_record))
        value["dns_records"].sort(key=lambda item: (item["name"], item["type"], item["id"]))
        value["dns_relevant"] = [
            item
            for item in value["dns_records"]
            if item["name"] in {"openfusionlab.com", "api.openfusionlab.com"}
        ]
        value["dns_all_digest"] = digest(value["dns_records"])
        value["dns_all_count"] = len(value["dns_records"])
        value["state_fingerprint"] = release_state_fingerprint(value)
        value["snapshot_sha256"] = digest({key: item for key, item in value.items() if key != "snapshot_sha256"})
        return value

    def list_all(self, path: str) -> list[dict]:
        assert path.endswith("/domains")
        return json.loads(json.dumps(self.domains))

    def request(self, method: str, path: str, *, body=None):
        self.calls.append((method, path))
        if method in {"POST", "DELETE"}:
            assert self.journal.is_file(), "private inverse journal must precede every write"
            state = json.loads(self.journal.read_text(encoding="utf-8"))
            assert state["status"] == "applying"
        if method == "POST" and path.endswith("/domains"):
            self.domains.append({"name": TARGET_HOST, "status": "pending"})
            return SimpleNamespace(result={"name": TARGET_HOST, "status": "pending"})
        if method == "POST" and path.endswith("/dns_records"):
            self.target_record = {
                "id": "target-record",
                "type": "CNAME",
                "name": TARGET_HOST,
                "content": "openfusionlab.pages.dev",
                "proxied": True,
                "ttl": 1,
                "priority": None,
                "comment": "Managed by OpenFusionLab OFL-DOMAIN-002",
                "tags": [],
            }
            return SimpleNamespace(result=dict(self.target_record))
        if method == "GET" and path.endswith(TARGET_HOST):
            return SimpleNamespace(result={"name": TARGET_HOST, "status": "active"})
        if method == "DELETE" and "/dns_records/" in path:
            self.target_record = None
            return SimpleNamespace(result={})
        if method == "DELETE" and path.endswith(TARGET_HOST):
            self.domains = [item for item in self.domains if item["name"] != TARGET_HOST]
            return SimpleNamespace(result={})
        raise AssertionError((method, path, body))


def _write_inputs(tmp_path: Path, snapshot: dict) -> tuple[Path, Path, Path]:
    env = tmp_path / ".env"
    env.write_text(
        "CLOUDFLARE_API_TOKEN=unit-test-token\n"
        f"CLOUDFLARE_ACCOUNT_ID={ACCOUNT}\n"
        "CLOUDFLARE_ZONE=openfusionlab.com\n",
        encoding="utf-8",
    )
    snapshot_path = tmp_path / "before.private.json"
    snapshot_path.write_text(json.dumps(snapshot), encoding="utf-8")
    plan = build_domain_plan(snapshot)
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")
    return env, snapshot_path, plan_path


def test_apply_and_rollback_are_journaled_and_preserve_all_other_state(
    tmp_path: Path, monkeypatch
) -> None:
    snapshot = _snapshot()
    env, snapshot_path, plan_path = _write_inputs(tmp_path, snapshot)
    apply_state = tmp_path / "apply.private.json"
    fake = FakeCloudflare(snapshot, apply_state)
    monkeypatch.setattr("deployment.site_domain_migration.CloudflareClient", lambda _token: fake)
    monkeypatch.setattr(
        "deployment.site_domain_migration.collect_inventory",
        lambda *_args, **_kwargs: (fake.inventory(), {}),
    )
    assert apply_command(SimpleNamespace(
        env=env,
        private_snapshot=snapshot_path,
        plan=plan_path,
        state_output=apply_state,
        redacted_output=tmp_path / "apply.redacted.json",
        timeout_seconds=1,
    )) == 0
    applied = fake.inventory()
    assert [item for item in applied["dns_records"] if item["name"] != TARGET_HOST] == snapshot["dns_records"]
    assert TARGET_HOST in applied["pages"][0]["domains"]

    rollback_state = tmp_path / "rollback.private.json"
    fake.journal = rollback_state
    assert rollback_command(SimpleNamespace(
        env=env,
        domain_state=apply_state,
        state_output=rollback_state,
        redacted_output=tmp_path / "rollback.redacted.json",
    )) == 0
    restored = fake.inventory()
    assert restored["dns_records"] == sorted(
        snapshot["dns_records"], key=lambda item: (item["name"], item["type"], item["id"])
    )
    assert restored["pages"] == snapshot["pages"]


def test_rollback_refuses_a_changed_task_record(tmp_path: Path, monkeypatch) -> None:
    snapshot = _snapshot()
    env, snapshot_path, plan_path = _write_inputs(tmp_path, snapshot)
    apply_state = tmp_path / "apply.private.json"
    fake = FakeCloudflare(snapshot, apply_state)
    monkeypatch.setattr("deployment.site_domain_migration.CloudflareClient", lambda _token: fake)
    monkeypatch.setattr(
        "deployment.site_domain_migration.collect_inventory",
        lambda *_args, **_kwargs: (fake.inventory(), {}),
    )
    apply_command(SimpleNamespace(
        env=env, private_snapshot=snapshot_path, plan=plan_path,
        state_output=apply_state, redacted_output=tmp_path / "apply.json", timeout_seconds=1,
    ))
    assert fake.target_record is not None
    fake.target_record["content"] = "attacker.invalid"
    with pytest.raises(Exception, match="drifted"):
        rollback_command(SimpleNamespace(
            env=env, domain_state=apply_state,
            state_output=tmp_path / "rollback.private.json",
            redacted_output=tmp_path / "rollback.json",
        ))


@pytest.mark.parametrize("failure_point", ["domain", "dns", "activation"])
def test_partial_apply_journal_is_recoverable(
    tmp_path: Path, monkeypatch, failure_point: str
) -> None:
    snapshot = _snapshot()
    env, snapshot_path, plan_path = _write_inputs(tmp_path, snapshot)
    apply_state = tmp_path / "apply.private.json"
    fake = FakeCloudflare(snapshot, apply_state)
    original_request = fake.request

    def interrupted(method: str, path: str, *, body=None):
        if failure_point == "domain" and method == "POST" and path.endswith("/domains"):
            original_request(method, path, body=body)
            raise RuntimeError("injected domain response loss")
        if failure_point == "dns" and method == "POST" and path.endswith("/dns_records"):
            original_request(method, path, body=body)
            raise RuntimeError("injected DNS response loss")
        if failure_point == "activation" and method == "GET" and path.endswith(TARGET_HOST):
            raise RuntimeError("injected activation read failure")
        return original_request(method, path, body=body)

    fake.request = interrupted
    monkeypatch.setattr("deployment.site_domain_migration.CloudflareClient", lambda _token: fake)
    monkeypatch.setattr(
        "deployment.site_domain_migration.collect_inventory",
        lambda *_args, **_kwargs: (fake.inventory(), {}),
    )
    with pytest.raises(RuntimeError, match="injected"):
        apply_command(SimpleNamespace(
            env=env,
            private_snapshot=snapshot_path,
            plan=plan_path,
            state_output=apply_state,
            redacted_output=tmp_path / "apply.json",
            timeout_seconds=1,
        ))
    interrupted_state = json.loads(apply_state.read_text(encoding="utf-8"))
    assert interrupted_state["status"] == "applying"
    assert interrupted_state["domain_create_started"] is True

    fake.request = original_request
    rollback_state = tmp_path / "rollback.private.json"
    fake.journal = rollback_state
    assert rollback_command(SimpleNamespace(
        env=env,
        domain_state=apply_state,
        state_output=rollback_state,
        redacted_output=tmp_path / "rollback.json",
    )) == 0
    assert fake.inventory()["pages"] == snapshot["pages"]
    assert fake.inventory()["dns_records"] == snapshot["dns_records"]


@pytest.mark.parametrize("failure_point", ["dns_delete", "domain_delete"])
def test_partial_rollback_journal_resumes_idempotently(
    tmp_path: Path, monkeypatch, failure_point: str
) -> None:
    snapshot = _snapshot()
    env, snapshot_path, plan_path = _write_inputs(tmp_path, snapshot)
    apply_state = tmp_path / "apply.private.json"
    fake = FakeCloudflare(snapshot, apply_state)
    monkeypatch.setattr("deployment.site_domain_migration.CloudflareClient", lambda _token: fake)
    monkeypatch.setattr(
        "deployment.site_domain_migration.collect_inventory",
        lambda *_args, **_kwargs: (fake.inventory(), {}),
    )
    assert apply_command(SimpleNamespace(
        env=env,
        private_snapshot=snapshot_path,
        plan=plan_path,
        state_output=apply_state,
        redacted_output=tmp_path / "apply.json",
        timeout_seconds=1,
    )) == 0

    original_request = fake.request
    rollback_state = tmp_path / "rollback.private.json"
    fake.journal = rollback_state

    def interrupted(method: str, path: str, *, body=None):
        dns_match = failure_point == "dns_delete" and method == "DELETE" and "/dns_records/" in path
        domain_match = failure_point == "domain_delete" and method == "DELETE" and path.endswith(TARGET_HOST)
        if dns_match or domain_match:
            original_request(method, path, body=body)
            raise RuntimeError("injected rollback response loss")
        return original_request(method, path, body=body)

    fake.request = interrupted
    with pytest.raises(RuntimeError, match="injected rollback"):
        rollback_command(SimpleNamespace(
            env=env,
            domain_state=apply_state,
            state_output=rollback_state,
            redacted_output=tmp_path / "rollback.json",
        ))
    assert json.loads(rollback_state.read_text(encoding="utf-8"))["status"] == "applying"

    fake.request = original_request
    assert rollback_command(SimpleNamespace(
        env=env,
        domain_state=apply_state,
        state_output=rollback_state,
        redacted_output=tmp_path / "rollback.json",
    )) == 0
    restored = fake.inventory()
    assert restored["pages"] == snapshot["pages"]
    assert restored["dns_records"] == snapshot["dns_records"]


def test_rollback_refuses_a_resume_journal_from_another_source(
    tmp_path: Path, monkeypatch
) -> None:
    snapshot = _snapshot()
    env, snapshot_path, plan_path = _write_inputs(tmp_path, snapshot)
    apply_state = tmp_path / "apply.private.json"
    fake = FakeCloudflare(snapshot, apply_state)
    monkeypatch.setattr("deployment.site_domain_migration.CloudflareClient", lambda _token: fake)
    monkeypatch.setattr(
        "deployment.site_domain_migration.collect_inventory",
        lambda *_args, **_kwargs: (fake.inventory(), {}),
    )
    assert apply_command(SimpleNamespace(
        env=env,
        private_snapshot=snapshot_path,
        plan=plan_path,
        state_output=apply_state,
        redacted_output=tmp_path / "apply.json",
        timeout_seconds=1,
    )) == 0
    rollback_state = tmp_path / "rollback.private.json"
    rollback_state.write_text(json.dumps({
        "schema_version": "1.0",
        "stage": "equilibrium_domain_rollback",
        "status": "applying",
        "source_state_sha256": "f" * 64,
        "target_host": TARGET_HOST,
        "account_id": ACCOUNT,
        "zone_id": ZONE,
        "dns_removed": False,
        "domain_removed": False,
    }), encoding="utf-8")
    # Use the same integrity writer as production so rejection tests identity,
    # not a malformed state file.
    from deployment.cloudflare_release import _write_state
    _write_state(rollback_state, json.loads(rollback_state.read_text()))
    fake.journal = rollback_state
    with pytest.raises(Exception, match="different migration"):
        rollback_command(SimpleNamespace(
            env=env,
            domain_state=apply_state,
            state_output=rollback_state,
            redacted_output=tmp_path / "rollback.json",
        ))
