"""Fail-closed migration of the Explorer Pages domain to its product subdomain.

Only the exact ``equilibrium.openfusionlab.com`` Pages association and proxied
CNAME may change. Private identifiers and inverse journals must live outside
Git; repository evidence contains hashes and semantic projections only.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
import time
from typing import Any, Iterable, Mapping

from deployment.cloudflare_release import (
    CloudflareClient,
    EXPECTED_PAGES_HOST,
    EXPECTED_PAGES_PROJECT,
    EXPECTED_ZONE,
    ReleaseError,
    _dns_projection,
    _domain_projection,
    _write_json,
    _write_state,
    collect_inventory,
    digest,
    identifier_digest,
    load_private_snapshot,
    load_private_state,
    release_state_fingerprint,
    strict_dotenv,
)


TARGET_HOST = f"equilibrium.{EXPECTED_ZONE}"
LEGACY_HOST = EXPECTED_ZONE
API_HOST = f"api.{EXPECTED_ZONE}"
PLAN_SCHEMA = "1.0"


def _page(snapshot: Mapping[str, Any]) -> Mapping[str, Any]:
    pages = [
        item
        for item in snapshot.get("pages") or []
        if isinstance(item, Mapping) and item.get("name") == EXPECTED_PAGES_PROJECT
    ]
    if len(pages) != 1:
        raise ReleaseError("Pages project identity is not unique")
    return pages[0]


def _address_records(snapshot: Mapping[str, Any], host: str) -> list[Mapping[str, Any]]:
    records = snapshot.get("dns_records")
    if not isinstance(records, list):
        raise ReleaseError("private inventory omitted complete DNS state")
    return [
        item
        for item in records
        if isinstance(item, Mapping)
        and item.get("name") == host
        and str(item.get("type") or "").upper() in {"A", "AAAA", "CNAME"}
    ]


def _is_exact_target_record(record: Mapping[str, Any]) -> bool:
    return (
        str(record.get("type") or "").upper() == "CNAME"
        and record.get("name") == TARGET_HOST
        and str(record.get("content") or "").rstrip(".").lower()
        == EXPECTED_PAGES_HOST
        and record.get("proxied") is True
    )


def _dns_without_target(snapshot: Mapping[str, Any]) -> list[dict[str, Any]]:
    records = snapshot.get("dns_records")
    if not isinstance(records, list):
        raise ReleaseError("private inventory omitted complete DNS state")
    return [
        dict(item)
        for item in records
        if not (
            item.get("name") == TARGET_HOST
            and str(item.get("type") or "").upper() in {"A", "AAAA", "CNAME"}
        )
    ]


def _pages_without_target(snapshot: Mapping[str, Any]) -> list[dict[str, Any]]:
    pages = snapshot.get("pages")
    if not isinstance(pages, list):
        raise ReleaseError("private inventory omitted complete Pages state")
    result: list[dict[str, Any]] = []
    for item in pages:
        if not isinstance(item, Mapping):
            raise ReleaseError("private inventory contains invalid Pages state")
        value = dict(item)
        domains = value.get("domains")
        if not isinstance(domains, list):
            raise ReleaseError("private inventory omitted Pages domains")
        value["domains"] = sorted(
            domain for domain in domains if domain != TARGET_HOST
        )
        result.append(value)
    return result


def _plan_payload(plan: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in plan.items() if key != "plan_sha256"}


def build_domain_plan(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    blockers: list[dict[str, str]] = []
    probes = snapshot.get("probes")
    if not isinstance(probes, Mapping) or any(
        probes.get(name) != "pass"
        for name in ("token_verify", "zone_read", "dns_read", "pages_read")
    ):
        blockers.append(
            {
                "id": "effective-scope",
                "message": "Token cannot read every resource that may be changed.",
            }
        )
    try:
        page = _page(snapshot)
    except ReleaseError as error:
        blockers.append({"id": "pages-project", "message": str(error)})
        page = {}
    domains = set(page.get("domains") or [])
    if page and not (
        page.get("production_branch") == "main"
        and page.get("source_type") is None
        and LEGACY_HOST in domains
        and EXPECTED_PAGES_HOST in domains
        and isinstance(page.get("canonical_deployment_id"), str)
        and bool(page.get("canonical_deployment_id"))
    ):
        blockers.append(
            {
                "id": "pages-baseline",
                "message": "Pages project differs from the accepted Direct Upload/root-domain baseline.",
            }
        )
    target_records = _address_records(snapshot, TARGET_HOST)
    target_preexisted = TARGET_HOST in domains
    if target_preexisted:
        if len(target_records) != 1 or not _is_exact_target_record(target_records[0]):
            blockers.append(
                {
                    "id": "target-ownership",
                    "message": "Existing target Pages domain does not own one exact proxied CNAME.",
                }
            )
    elif target_records:
        blockers.append(
            {
                "id": "target-dns-conflict",
                "message": "Target A/AAAA/CNAME exists without matching Pages ownership.",
            }
        )
    plan: dict[str, Any] = {
        "schema_version": PLAN_SCHEMA,
        "created_at": datetime.now(UTC).isoformat(),
        "status": "blocked" if blockers else "ready",
        "target_host": TARGET_HOST,
        "pages_project": EXPECTED_PAGES_PROJECT,
        "dns_target": EXPECTED_PAGES_HOST,
        "snapshot_sha256": snapshot.get("snapshot_sha256"),
        "state_fingerprint": snapshot.get("state_fingerprint")
        or release_state_fingerprint(snapshot),
        "canonical_deployment_id": page.get("canonical_deployment_id"),
        "target_preexisted": target_preexisted,
        "before_domains": sorted(domains),
        "before_dns_sha256": digest(snapshot.get("dns_records") or []),
        "operations": []
        if blockers or target_preexisted
        else [
            {
                "action": "create_pages_domain",
                "resource": TARGET_HOST,
            },
            {
                "action": "ensure_exact_proxied_cname",
                "resource": TARGET_HOST,
                "target": EXPECTED_PAGES_HOST,
            },
        ],
        "blockers": blockers,
    }
    plan["plan_sha256"] = digest(plan)
    return plan


def load_domain_plan(path: Path, snapshot: Mapping[str, Any]) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read domain migration plan") from error
    if not isinstance(value, dict) or value.get("schema_version") != PLAN_SCHEMA:
        raise ReleaseError("domain migration plan schema is invalid")
    if value.get("plan_sha256") != digest(_plan_payload(value)):
        raise ReleaseError("domain migration plan integrity failed")
    if (
        value.get("snapshot_sha256") != snapshot.get("snapshot_sha256")
        or value.get("state_fingerprint")
        != (snapshot.get("state_fingerprint") or release_state_fingerprint(snapshot))
    ):
        raise ReleaseError("domain migration plan does not bind this inventory")
    if value.get("status") != "ready" or value.get("blockers"):
        raise ReleaseError("domain migration plan is not ready")
    return value


def _verify_baseline_identity(
    snapshot: Mapping[str, Any], *, canonical_deployment_id: str
) -> Mapping[str, Any]:
    page = _page(snapshot)
    if (
        page.get("canonical_deployment_id") != canonical_deployment_id
        or page.get("production_branch") != "main"
        or page.get("source_type") is not None
        or LEGACY_HOST not in set(page.get("domains") or [])
        or EXPECTED_PAGES_HOST not in set(page.get("domains") or [])
    ):
        raise ReleaseError("accepted Pages/root-domain identity drifted")
    return page


def _domains(client: CloudflareClient, account_id: str) -> list[Mapping[str, Any]]:
    values = client.list_all(
        f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains"
    )
    return [item for item in values if isinstance(item, Mapping)]


def _target_domains(values: Iterable[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [item for item in values if item.get("name") == TARGET_HOST]


def plan_command(args: argparse.Namespace) -> int:
    snapshot = load_private_snapshot(args.private_snapshot)
    plan = build_domain_plan(snapshot)
    _write_json(args.output, plan, private=False)
    print(
        f"equilibrium domain plan: status={plan['status']} "
        f"operations={len(plan['operations'])} blockers={len(plan['blockers'])}"
    )
    return 0 if plan["status"] == "ready" else 2


def apply_command(args: argparse.Namespace) -> int:
    if args.timeout_seconds <= 0:
        raise ReleaseError("domain activation timeout must be positive")
    values = strict_dotenv(
        args.env,
        required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_ZONE"),
    )
    snapshot = load_private_snapshot(args.private_snapshot)
    plan = load_domain_plan(args.plan, snapshot)
    if plan.get("target_preexisted"):
        raise ReleaseError("target domain already existed; no task-owned migration is available")
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    before, _ = collect_inventory(
        client,
        values["CLOUDFLARE_ZONE"],
        expected_account_id=values["CLOUDFLARE_ACCOUNT_ID"],
    )
    if release_state_fingerprint(before) != plan["state_fingerprint"]:
        raise ReleaseError("Cloudflare state drifted after the migration plan")
    canonical = str(plan["canonical_deployment_id"])
    _verify_baseline_identity(before, canonical_deployment_id=canonical)
    if _address_records(before, TARGET_HOST):
        raise ReleaseError("target address record appeared after the migration plan")
    account_id = str(before.get("account_id") or "")
    live_domains = _target_domains(_domains(client, account_id))
    if live_domains:
        raise ReleaseError("target Pages domain appeared after the migration plan")

    journal: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "equilibrium_domain",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "zone_id": before["zone_id"],
        "target_host": TARGET_HOST,
        "dns_target": EXPECTED_PAGES_HOST,
        "source_snapshot_sha256": snapshot["snapshot_sha256"],
        "plan_sha256": plan["plan_sha256"],
        "canonical_deployment_id": canonical,
        "before_pages": before["pages"],
        "before_dns_records": before["dns_records"],
        "domain_create_started": False,
        "domain_created": False,
        "dns_create_started": False,
        "dns_created": False,
        "inverse": "delete_exact_task_target_cname_then_pages_domain",
    }
    # This durable inverse journal must exist before the first external write.
    _write_state(args.state_output, journal)

    journal["domain_create_started"] = True
    _write_state(args.state_output, journal)
    created = client.request(
        "POST",
        f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains",
        body={"name": TARGET_HOST},
    ).result
    if not isinstance(created, Mapping) or created.get("name") != TARGET_HOST:
        raise ReleaseError("Pages target-domain creation returned invalid state")
    journal["domain_created"] = True
    journal["created_domain"] = _domain_projection(created)
    _write_state(args.state_output, journal)

    midpoint, _ = collect_inventory(
        client,
        values["CLOUDFLARE_ZONE"],
        expected_account_id=values["CLOUDFLARE_ACCOUNT_ID"],
    )
    _verify_baseline_identity(midpoint, canonical_deployment_id=canonical)
    if _dns_without_target(before) != _dns_without_target(midpoint):
        raise ReleaseError("unrelated DNS changed during Pages-domain creation")
    midpoint_records = _address_records(midpoint, TARGET_HOST)
    if len(midpoint_records) > 1:
        raise ReleaseError("target address record became ambiguous")
    if midpoint_records:
        record = midpoint_records[0]
        creation_source = "pages_auto"
    else:
        journal["dns_create_started"] = True
        _write_state(args.state_output, journal)
        value = client.request(
            "POST",
            f"/zones/{before['zone_id']}/dns_records",
            body={
                "type": "CNAME",
                "name": TARGET_HOST,
                "content": EXPECTED_PAGES_HOST,
                "ttl": 1,
                "proxied": True,
                "comment": "Managed by OpenFusionLab OFL-DOMAIN-002",
            },
        ).result
        if not isinstance(value, Mapping):
            raise ReleaseError("target DNS creation returned invalid state")
        record = _dns_projection(value, private=True)
        creation_source = "explicit"
    if not _is_exact_target_record(record):
        raise ReleaseError("target DNS creation returned a wrong record")
    journal["dns_created"] = True
    journal["dns_creation_source"] = creation_source
    journal["target_record"] = dict(record)
    _write_state(args.state_output, journal)

    deadline = time.monotonic() + args.timeout_seconds
    while True:
        current = client.request(
            "GET",
            f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains/{TARGET_HOST}",
        ).result
        if not isinstance(current, Mapping):
            raise ReleaseError("Pages target-domain read-back returned invalid state")
        status = current.get("status")
        if status == "active":
            break
        if status in {"error", "blocked", "deactivated"}:
            raise ReleaseError("Pages target domain reached a failed terminal state")
        if time.monotonic() >= deadline:
            raise ReleaseError("Pages target domain did not become active before timeout")
        time.sleep(5)

    after, _ = collect_inventory(
        client,
        values["CLOUDFLARE_ZONE"],
        expected_account_id=values["CLOUDFLARE_ACCOUNT_ID"],
    )
    page_after = _verify_baseline_identity(after, canonical_deployment_id=canonical)
    if TARGET_HOST not in set(page_after.get("domains") or []):
        raise ReleaseError("Pages target domain is absent after activation")
    target_after = _address_records(after, TARGET_HOST)
    if len(target_after) != 1 or not _is_exact_target_record(target_after[0]):
        raise ReleaseError("target CNAME postcondition is not exact")
    if _dns_without_target(before) != _dns_without_target(after):
        raise ReleaseError("unrelated DNS changed during target-domain activation")
    journal.update(
        {
            "status": "succeeded",
            "completed_at": datetime.now(UTC).isoformat(),
            "domain": _domain_projection(current),
            "target_record": dict(target_after[0]),
            "after_pages": after["pages"],
            "after_dns_records": after["dns_records"],
        }
    )
    _write_state(args.state_output, journal)
    evidence: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "equilibrium_domain",
        "status": "succeeded",
        "target_host": TARGET_HOST,
        "dns_target": EXPECTED_PAGES_HOST,
        "domain": journal["domain"],
        "domain_created": True,
        "dns_created": True,
        "dns_creation_source": creation_source,
        "canonical_deployment_sha256": identifier_digest(canonical),
        "before_dns_sha256": digest(before["dns_records"]),
        "after_dns_sha256": digest(after["dns_records"]),
        "unrelated_dns_unchanged": True,
        "legacy_domain_preserved": True,
        "api_dns_preserved": True,
    }
    evidence["evidence_sha256"] = digest(evidence)
    _write_json(args.redacted_output, evidence, private=False)
    print(f"Pages target domain active: name={TARGET_HOST}")
    return 0


def rollback_command(args: argparse.Namespace) -> int:
    values = strict_dotenv(
        args.env,
        required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_ZONE"),
    )
    state = load_private_state(args.domain_state, stage="equilibrium_domain")
    if state.get("status") not in {"applying", "succeeded"}:
        raise ReleaseError("target domain state is not a recoverable task migration")
    if args.domain_state.resolve() == args.state_output.resolve():
        raise ReleaseError("domain source and rollback journal must be different files")
    before_pages = state.get("before_pages")
    before_dns_records = state.get("before_dns_records")
    if not isinstance(before_pages, list) or not isinstance(before_dns_records, list):
        raise ReleaseError("target domain state omitted its pre-migration baseline")
    domain_owned = bool(
        state.get("domain_create_started") or state.get("domain_created")
    )
    dns_owned = bool(
        state.get("dns_create_started")
        or state.get("dns_created")
        or domain_owned
    )
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    before, _ = collect_inventory(
        client,
        values["CLOUDFLARE_ZONE"],
        expected_account_id=values["CLOUDFLARE_ACCOUNT_ID"],
    )
    canonical = str(state.get("canonical_deployment_id") or "")
    page = _verify_baseline_identity(before, canonical_deployment_id=canonical)
    if before.get("account_id") != state.get("account_id") or before.get(
        "zone_id"
    ) != state.get("zone_id"):
        raise ReleaseError("target domain account or zone identity drifted")
    if _dns_without_target(before) != _dns_without_target(
        {"dns_records": before_dns_records}
    ):
        raise ReleaseError("unrelated DNS drifted after target-domain activation")
    if _pages_without_target(before) != _pages_without_target(
        {"pages": before_pages}
    ):
        raise ReleaseError("Pages project drifted after target-domain activation")
    domains = _target_domains(_domains(client, str(state.get("account_id") or "")))
    if len(domains) > 1:
        raise ReleaseError("target Pages domain identity drifted before rollback")
    if domains and TARGET_HOST not in set(page.get("domains") or []):
        raise ReleaseError("target Pages domain inventory is inconsistent")
    if domains and not domain_owned:
        raise ReleaseError("target Pages domain is not proven task-owned")
    records = _address_records(before, TARGET_HOST)
    if len(records) > 1:
        raise ReleaseError("target CNAME identity drifted before rollback")
    expected_record = state.get("target_record")
    if records:
        if not dns_owned or not _is_exact_target_record(records[0]):
            raise ReleaseError("target CNAME drifted or is not proven task-owned")
        if isinstance(expected_record, Mapping) and dict(records[0]) != dict(
            expected_record
        ):
            raise ReleaseError("target CNAME drifted before rollback")

    if args.state_output.exists():
        rollback = load_private_state(
            args.state_output, stage="equilibrium_domain_rollback"
        )
        if rollback.get("status") not in {"applying", "succeeded"}:
            raise ReleaseError("rollback journal is not resumable")
        if rollback.get("source_state_sha256") != state.get("state_sha256"):
            raise ReleaseError("rollback journal belongs to a different migration")
        if (
            rollback.get("target_host") != TARGET_HOST
            or rollback.get("account_id") != state.get("account_id")
            or rollback.get("zone_id") != state.get("zone_id")
        ):
            raise ReleaseError("rollback journal identity drifted")
    else:
        rollback = {
            "schema_version": "1.0",
            "stage": "equilibrium_domain_rollback",
            "status": "applying",
            "started_at": datetime.now(UTC).isoformat(),
            "source_state_sha256": state["state_sha256"],
            "target_host": TARGET_HOST,
            "account_id": state["account_id"],
            "zone_id": state["zone_id"],
            "target_record": dict(records[0]) if records else None,
            "dns_removed": False,
            "domain_removed": False,
        }
        _write_state(args.state_output, rollback)

    if rollback.get("dns_removed") and records:
        raise ReleaseError("target CNAME reappeared after recorded removal")
    if rollback.get("domain_removed") and domains:
        raise ReleaseError("target Pages domain reappeared after recorded removal")

    if not records:
        rollback["dns_removed"] = True
        rollback["status"] = "applying"
        _write_state(args.state_output, rollback)
    elif not rollback.get("dns_removed"):
        record_id = str(records[0].get("id") or "")
        if not record_id:
            raise ReleaseError("target CNAME identity is missing")
        client.request(
            "DELETE", f"/zones/{state['zone_id']}/dns_records/{record_id}"
        )
        rollback["dns_removed"] = True
        rollback["status"] = "applying"
        _write_state(args.state_output, rollback)

    domains = _target_domains(_domains(client, str(state.get("account_id") or "")))
    if len(domains) > 1:
        raise ReleaseError("target Pages domain identity drifted during rollback")
    if not domains:
        rollback["domain_removed"] = True
        rollback["status"] = "applying"
        _write_state(args.state_output, rollback)
    elif not rollback.get("domain_removed"):
        client.request(
            "DELETE",
            f"/accounts/{state['account_id']}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains/{TARGET_HOST}",
        )
        rollback["domain_removed"] = True
        rollback["status"] = "applying"
        _write_state(args.state_output, rollback)

    after, _ = collect_inventory(
        client,
        values["CLOUDFLARE_ZONE"],
        expected_account_id=values["CLOUDFLARE_ACCOUNT_ID"],
    )
    _verify_baseline_identity(after, canonical_deployment_id=canonical)
    if _address_records(after, TARGET_HOST) or TARGET_HOST in set(
        _page(after).get("domains") or []
    ):
        raise ReleaseError("target domain rollback postcondition failed")
    if after.get("dns_records") != state.get("before_dns_records"):
        raise ReleaseError("DNS did not return to the pre-migration snapshot")
    if after.get("pages") != state.get("before_pages"):
        raise ReleaseError("Pages project did not return to the pre-migration snapshot")
    rollback.update(
        {"status": "succeeded", "completed_at": datetime.now(UTC).isoformat()}
    )
    _write_state(args.state_output, rollback)
    evidence: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "equilibrium_domain_rollback",
        "status": "succeeded",
        "target_host": TARGET_HOST,
        "record_id_sha256": (
            identifier_digest(str(expected_record.get("id") or ""))
            if isinstance(expected_record, Mapping)
            and str(expected_record.get("id") or "")
            else None
        ),
        "unrelated_dns_unchanged": True,
        "legacy_domain_preserved": True,
        "api_dns_preserved": True,
    }
    evidence["evidence_sha256"] = digest(evidence)
    _write_json(args.redacted_output, evidence, private=False)
    print("equilibrium Pages domain rollback succeeded")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan")
    plan.add_argument("--private-snapshot", type=Path, required=True)
    plan.add_argument("--output", type=Path, required=True)
    plan.set_defaults(handler=plan_command)
    apply = commands.add_parser("apply")
    apply.add_argument("--env", type=Path, default=Path(".env"))
    apply.add_argument("--private-snapshot", type=Path, required=True)
    apply.add_argument("--plan", type=Path, required=True)
    apply.add_argument("--state-output", type=Path, required=True)
    apply.add_argument("--redacted-output", type=Path, required=True)
    apply.add_argument("--timeout-seconds", type=int, default=600)
    apply.set_defaults(handler=apply_command)
    rollback = commands.add_parser("rollback")
    rollback.add_argument("--env", type=Path, default=Path(".env"))
    rollback.add_argument("--domain-state", type=Path, required=True)
    rollback.add_argument("--state-output", type=Path, required=True)
    rollback.add_argument("--redacted-output", type=Path, required=True)
    rollback.set_defaults(handler=rollback_command)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except ReleaseError as error:
        print(f"site-domain migration failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
