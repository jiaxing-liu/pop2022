"""Secret-safe, preconditioned Cloudflare release operations.

This module deliberately uses only the Python standard library.  It never logs
credentials or raw Cloudflare responses and stores rollback-bearing state only
outside the Git worktree.  Mutation commands are added only after a redacted
inventory and an explicit plan exist.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Iterable, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API_ROOT = "https://api.cloudflare.com/client/v4"
EXPECTED_ZONE = "openfusionlab.com"
EXPECTED_PAGES_PROJECT = "openfusionlab"
EXPECTED_TUNNEL = "openfusionlab-api"
ENV_KEY_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
SAFE_VALUE_RE = re.compile(r"^[^\x00\r\n]*$")
SECRET_NAMES = frozenset(
    {
        "CLOUDFLARE_API_TOKEN",
        "OPENFUSIONLAB_PROTECTED_PASSWORD",
        "CLOUDFLARE_TUNNEL_TOKEN",
    }
)


class ReleaseError(RuntimeError):
    """A release precondition failed without exposing sensitive material."""


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")


def digest(value: Any) -> str:
    """Return a stable SHA-256 for redacted state comparisons."""

    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def identifier_digest(value: str) -> str:
    return f"sha256:{hashlib.sha256(value.encode('utf-8')).hexdigest()}"


def strict_dotenv(path: Path, *, required: Iterable[str]) -> dict[str, str]:
    """Load only literal dotenv assignments; never execute shell syntax.

    Values may be optionally wrapped in one matching quote pair.  Interpolation,
    command substitution, export syntax, duplicate keys and multiline values are
    rejected.  Error messages contain a line number/key but never a value.
    """

    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise ReleaseError(f"cannot read dotenv file: {path}") from error
    parsed: dict[str, str] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or "=" not in line:
            raise ReleaseError(f"invalid dotenv assignment at line {number}")
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not ENV_KEY_RE.fullmatch(key):
            raise ReleaseError(f"invalid dotenv key at line {number}")
        if key in parsed:
            raise ReleaseError(f"duplicate dotenv key {key}")
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if not SAFE_VALUE_RE.fullmatch(value):
            raise ReleaseError(f"invalid dotenv value for {key}")
        if any(marker in value for marker in ("$(`", "${", "$(", "`")):
            raise ReleaseError(f"dotenv interpolation is forbidden for {key}")
        parsed[key] = value
    selected: dict[str, str] = {}
    for key in required:
        value = parsed.get(key, "")
        if not value:
            raise ReleaseError(f"missing required dotenv key {key}")
        selected[key] = value
    return selected


@dataclass(frozen=True)
class ApiResult:
    result: Any
    result_info: Mapping[str, Any]


class CloudflareClient:
    """Small Cloudflare API client with sanitized failures and bounded I/O."""

    def __init__(self, token: str, *, timeout_seconds: float = 20.0) -> None:
        if not token or any(character.isspace() for character in token):
            raise ReleaseError("Cloudflare token shape is invalid")
        self._token = token
        self._timeout = timeout_seconds

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Mapping[str, str | int | bool] | None = None,
        body: Mapping[str, Any] | None = None,
    ) -> ApiResult:
        if not path.startswith("/") or "//" in path or "?" in path:
            raise ReleaseError("invalid Cloudflare API path")
        url = API_ROOT + path
        if query:
            url += "?" + urlencode(query)
        payload = None if body is None else _canonical_bytes(body)
        request = Request(
            url,
            data=payload,
            method=method.upper(),
            headers={
                "Authorization": f"Bearer {self._token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "OpenFusionLab-Release/1.0",
            },
        )
        try:
            with urlopen(request, timeout=self._timeout) as response:
                raw = response.read(16 * 1024 * 1024 + 1)
                if len(raw) > 16 * 1024 * 1024:
                    raise ReleaseError("Cloudflare response exceeds safe limit")
        except HTTPError as error:
            # The response body can reflect request data and is intentionally not
            # surfaced.  Status and endpoint class are sufficient evidence.
            raise ReleaseError(f"Cloudflare API request returned HTTP {error.code}") from None
        except (URLError, TimeoutError, OSError) as error:
            raise ReleaseError("Cloudflare API request was unreachable") from error
        try:
            envelope = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ReleaseError("Cloudflare API returned invalid JSON") from error
        if not isinstance(envelope, dict) or envelope.get("success") is not True:
            codes = sorted(
                {
                    str(item.get("code"))
                    for item in envelope.get("errors", [])
                    if isinstance(item, dict) and item.get("code") is not None
                }
            )
            suffix = f" (codes {','.join(codes)})" if codes else ""
            raise ReleaseError(f"Cloudflare API rejected the request{suffix}")
        info = envelope.get("result_info")
        return ApiResult(
            result=envelope.get("result"),
            result_info=info if isinstance(info, dict) else {},
        )

    def list_all(
        self,
        path: str,
        *,
        query: Mapping[str, str | int | bool] | None = None,
    ) -> list[Any]:
        values: list[Any] = []
        page = 1
        while True:
            parameters = dict(query or {})
            parameters.update({"page": page, "per_page": 100})
            response = self.request("GET", path, query=parameters)
            if not isinstance(response.result, list):
                raise ReleaseError(f"Cloudflare list endpoint returned non-list: {path}")
            values.extend(response.result)
            total_pages = response.result_info.get("total_pages", 1)
            try:
                total_pages_int = int(total_pages)
            except (TypeError, ValueError) as error:
                raise ReleaseError("Cloudflare pagination metadata is invalid") from error
            if page >= total_pages_int:
                break
            page += 1
            if page > 10_000:
                raise ReleaseError("Cloudflare pagination exceeds safe bound")
        return values


def _select(mapping: Mapping[str, Any], names: Iterable[str]) -> dict[str, Any]:
    return {name: mapping.get(name) for name in names}


def _page_projection(project: Mapping[str, Any]) -> dict[str, Any]:
    source = project.get("source")
    canonical = project.get("canonical_deployment")
    return {
        "name": project.get("name"),
        "production_branch": project.get("production_branch"),
        "subdomain": project.get("subdomain"),
        "domains": sorted(project.get("domains") or []),
        "source_type": source.get("type") if isinstance(source, dict) else None,
        "canonical_deployment_id": (
            canonical.get("id") if isinstance(canonical, dict) else None
        ),
        "canonical_deployment_url": (
            canonical.get("url") if isinstance(canonical, dict) else None
        ),
    }


def _dns_projection(record: Mapping[str, Any], *, private: bool) -> dict[str, Any]:
    content = str(record.get("content") or "")
    result = _select(
        record,
        ("id", "type", "name", "proxied", "ttl", "priority", "comment", "tags"),
    )
    if private:
        result["content"] = content
        if record.get("data") is not None:
            result["data"] = record.get("data")
    else:
        result["id"] = identifier_digest(str(record.get("id") or ""))
        result["content_sha256"] = digest(content)
        if record.get("data") is not None:
            result["data_sha256"] = digest(record.get("data"))
    return result


def _tunnel_projection(tunnel: Mapping[str, Any], *, private: bool) -> dict[str, Any]:
    tunnel_id = str(tunnel.get("id") or "")
    result = _select(
        tunnel,
        ("id", "name", "status", "remote_config", "created_at", "deleted_at"),
    )
    result["id"] = tunnel_id if private else identifier_digest(tunnel_id)
    connections = tunnel.get("connections")
    result["connection_count"] = len(connections) if isinstance(connections, list) else None
    return result


def _write_json(path: Path, value: Mapping[str, Any], *, private: bool) -> None:
    resolved = path.expanduser().resolve()
    if private:
        repository = Path(
            subprocess.run(
                ["git", "rev-parse", "--show-toplevel"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        ).resolve()
        try:
            resolved.relative_to(repository)
        except ValueError:
            pass
        else:
            raise ReleaseError("private Cloudflare state must stay outside Git")
    resolved.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    temporary = resolved.with_name(f".{resolved.name}.tmp-{os.getpid()}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    descriptor = os.open(temporary, flags, 0o600 if private else 0o644)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, resolved)
        os.chmod(resolved, 0o600 if private else 0o644)
    finally:
        if temporary.exists():
            temporary.unlink()


def _snapshot_payload(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in snapshot.items() if key != "snapshot_sha256"}


def load_private_snapshot(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read private Cloudflare snapshot") from error
    if not isinstance(value, dict) or value.get("schema_version") != "1.0":
        raise ReleaseError("private Cloudflare snapshot schema is invalid")
    expected = value.get("snapshot_sha256")
    if not isinstance(expected, str) or digest(_snapshot_payload(value)) != expected:
        raise ReleaseError("private Cloudflare snapshot integrity failed")
    if value.get("zone_name") != EXPECTED_ZONE:
        raise ReleaseError("private Cloudflare snapshot has wrong zone")
    return value


def release_state_fingerprint(snapshot: Mapping[str, Any]) -> str:
    return digest(
        {
            "pages": snapshot.get("pages"),
            "dns_all_digest": snapshot.get("dns_all_digest"),
            "dns_all_count": snapshot.get("dns_all_count"),
            "tunnels": snapshot.get("tunnels"),
        }
    )


def collect_inventory(client: CloudflareClient, zone_name: str) -> tuple[dict[str, Any], dict[str, Any]]:
    if zone_name.rstrip(".").lower() != EXPECTED_ZONE:
        raise ReleaseError(f"deployment zone must equal {EXPECTED_ZONE}")
    token = client.request("GET", "/user/tokens/verify").result
    if not isinstance(token, dict) or token.get("status") != "active":
        raise ReleaseError("Cloudflare API token is not active")
    zones = client.list_all(
        "/zones", query={"name": EXPECTED_ZONE, "status": "active"}
    )
    exact = [zone for zone in zones if zone.get("name") == EXPECTED_ZONE]
    if len(exact) != 1:
        raise ReleaseError("Cloudflare zone discovery was not unique")
    zone = exact[0]
    zone_id = str(zone.get("id") or "")
    account = zone.get("account")
    account_id = str(account.get("id") if isinstance(account, dict) else "")
    if not zone_id or not account_id:
        raise ReleaseError("Cloudflare zone did not expose account and zone IDs")

    probes: dict[str, str] = {
        "token_verify": "pass",
        "zone_read": "pass",
    }

    def optional_list(label: str, path: str, query: Mapping[str, Any] | None = None) -> list[Any]:
        try:
            values = client.list_all(path, query=query)
        except ReleaseError as error:
            message = str(error)
            if "HTTP 403" in message:
                probes[label] = "forbidden"
            elif "HTTP 401" in message:
                probes[label] = "unauthorized"
            else:
                probes[label] = "unavailable"
            return []
        probes[label] = "pass"
        return values

    pages_raw = optional_list("pages_read", f"/accounts/{account_id}/pages/projects")
    dns_raw = optional_list("dns_read", f"/zones/{zone_id}/dns_records")
    tunnels_raw = optional_list(
        "tunnel_read",
        f"/accounts/{account_id}/cfd_tunnel",
        {"is_deleted": "false"},
    )

    pages = sorted(
        (_page_projection(item) for item in pages_raw if isinstance(item, dict)),
        key=lambda item: str(item.get("name")),
    )
    dns_private_all = sorted(
        (_dns_projection(item, private=True) for item in dns_raw if isinstance(item, dict)),
        key=lambda item: (str(item.get("name")), str(item.get("type")), str(item.get("id"))),
    )
    dns_redacted = [
        _dns_projection(item, private=False) for item in dns_raw if isinstance(item, dict)
    ]
    dns_redacted.sort(
        key=lambda item: (str(item.get("name")), str(item.get("type")), str(item.get("id")))
    )
    tunnels_private = sorted(
        (_tunnel_projection(item, private=True) for item in tunnels_raw if isinstance(item, dict)),
        key=lambda item: str(item.get("name")),
    )
    tunnels_redacted = sorted(
        (_tunnel_projection(item, private=False) for item in tunnels_raw if isinstance(item, dict)),
        key=lambda item: str(item.get("name")),
    )

    relevant_names = {EXPECTED_ZONE, f"www.{EXPECTED_ZONE}", f"api.{EXPECTED_ZONE}"}
    relevant_private = [item for item in dns_private_all if item.get("name") in relevant_names]
    private = {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "zone_id": zone_id,
        "zone_name": EXPECTED_ZONE,
        "token_id_sha256": identifier_digest(str(token.get("id") or "")),
        "probes": probes,
        "pages": pages,
        "dns_relevant": relevant_private,
        "dns_all_digest": digest(dns_private_all),
        "dns_all_count": len(dns_private_all),
        "tunnels": tunnels_private,
    }
    private["state_fingerprint"] = release_state_fingerprint(private)
    redacted = {
        "schema_version": "1.0",
        "captured_at": private["captured_at"],
        "account_id_sha256": identifier_digest(account_id),
        "zone_id_sha256": identifier_digest(zone_id),
        "zone_name": EXPECTED_ZONE,
        "token_id_sha256": private["token_id_sha256"],
        "probes": probes,
        "pages": pages,
        "dns_records": dns_redacted,
        "dns_all_digest": private["dns_all_digest"],
        "dns_all_count": private["dns_all_count"],
        "tunnels": tunnels_redacted,
        "state_fingerprint": private["state_fingerprint"],
    }
    private["snapshot_sha256"] = digest(private)
    redacted["private_snapshot_sha256"] = private["snapshot_sha256"]
    redacted["redacted_snapshot_sha256"] = digest(redacted)
    return private, redacted


def inventory_command(args: argparse.Namespace) -> int:
    values = strict_dotenv(
        args.env,
        required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE"),
    )
    private, redacted = collect_inventory(
        CloudflareClient(values["CLOUDFLARE_API_TOKEN"]),
        values["CLOUDFLARE_ZONE"],
    )
    _write_json(args.private_output, private, private=True)
    _write_json(args.redacted_output, redacted, private=False)
    pages_count = (
        str(len(redacted["pages"]))
        if redacted["probes"].get("pages_read") == "pass"
        else "unknown"
    )
    tunnels_count = (
        str(len(redacted["tunnels"]))
        if redacted["probes"].get("tunnel_read") == "pass"
        else "unknown"
    )
    print(
        "Cloudflare inventory captured: "
        f"zone={redacted['zone_name']} pages={pages_count} "
        f"dns={redacted['dns_all_count']} tunnels={tunnels_count}"
    )
    print(f"redacted snapshot sha256={redacted['redacted_snapshot_sha256']}")
    return 0


def build_release_plan(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    probes = snapshot.get("probes")
    if not isinstance(probes, dict):
        raise ReleaseError("private Cloudflare snapshot omitted probes")
    required_probes = ("token_verify", "zone_read", "dns_read", "pages_read", "tunnel_read")
    missing = [name for name in required_probes if probes.get(name) != "pass"]
    blockers: list[dict[str, Any]] = []
    if missing:
        blockers.append(
            {
                "id": "cloudflare-token-effective-scope",
                "missing_probes": missing,
                "required_permissions": [
                    "Account / Cloudflare Pages / Edit",
                    "Account / Cloudflare Tunnel / Edit",
                    "Zone / DNS / Edit restricted to openfusionlab.com",
                    "Zone / Zone / Read restricted to openfusionlab.com",
                ],
                "message": "Token cannot read every resource that would be mutated; external writes are forbidden.",
            }
        )
    pages = snapshot.get("pages") or []
    matching_pages = [item for item in pages if item.get("name") == EXPECTED_PAGES_PROJECT]
    if len(matching_pages) > 1:
        blockers.append(
            {
                "id": "pages-project-ambiguous",
                "message": "More than one matching Pages project was returned.",
            }
        )
    tunnels = snapshot.get("tunnels") or []
    matching_tunnels = [item for item in tunnels if item.get("name") == EXPECTED_TUNNEL]
    if len(matching_tunnels) > 1:
        blockers.append(
            {
                "id": "tunnel-ambiguous",
                "message": "More than one matching Tunnel was returned.",
            }
        )
    relevant_dns = snapshot.get("dns_relevant") or []
    api_name = f"api.{EXPECTED_ZONE}"
    api_dns = [item for item in relevant_dns if item.get("name") == api_name]
    if len(api_dns) > 1 or any(item.get("type") != "CNAME" for item in api_dns):
        blockers.append(
            {
                "id": "api-dns-conflict",
                "message": "api.openfusionlab.com has ambiguous or non-CNAME live state.",
            }
        )
    operations = [
        {
            "stage": "bootstrap",
            "action": "create_pages_project" if not matching_pages else "reuse_pages_project",
            "resource": EXPECTED_PAGES_PROJECT,
            "precondition": "unique inventory and no incompatible existing project",
            "postcondition": "Direct Upload-capable project with production branch main",
            "rollback": "delete only if created by this plan and no prior project existed",
        },
        {
            "stage": "bootstrap",
            "action": "create_tunnel" if not matching_tunnels else "reuse_tunnel",
            "resource": EXPECTED_TUNNEL,
            "precondition": "unique remote-managed Tunnel inventory",
            "postcondition": "remote-managed tunnel token stored outside Git with mode 0400",
            "rollback": "restore prior ingress or delete only a plan-created inactive tunnel",
        },
        {
            "stage": "bootstrap",
            "action": "put_tunnel_ingress",
            "resource": api_name,
            "precondition": "exact tunnel identity and captured prior configuration",
            "postcondition": "api hostname -> http://api:8000 followed by http_status:404",
            "rollback": "PUT captured prior configuration",
        },
        {
            "stage": "preview",
            "action": "wrangler_pages_deploy",
            "resource": "m14-preview",
            "precondition": "hash-bound web/dist and bootstrap success",
            "postcondition": "immutable preview alias passes remote qualification",
            "rollback": "delete the preview deployment; no production/DNS effect",
        },
        {
            "stage": "production",
            "action": "wrangler_pages_deploy",
            "resource": "main",
            "precondition": "preview qualification passed",
            "postcondition": "successful production deployment",
            "rollback": "rollback to captured prior successful production deployment, or delete plan-created project",
        },
        {
            "stage": "promotion",
            "action": "associate_pages_domain",
            "resource": EXPECTED_ZONE,
            "precondition": "production deployment passed and no existing apex A/AAAA/CNAME conflict",
            "postcondition": "active Pages custom domain and Cloudflare-managed apex target",
            "rollback": "remove only plan-created domain association and its exact generated apex record",
        },
        {
            "stage": "promotion",
            "action": "create_or_verify_tunnel_cname",
            "resource": api_name,
            "precondition": "local API healthy, connector token provisioned and no DNS conflict",
            "postcondition": "proxied CNAME to exact tunnel UUID.cfargotunnel.com",
            "rollback": "restore captured prior CNAME or delete only the plan-created record",
        },
        {
            "stage": "rollback_rehearsal",
            "action": "rehearse_and_restore",
            "resource": "Pages plus Tunnel/DNS",
            "precondition": "production smoke passed",
            "postcondition": "inverse actions verified and accepted deployment restored/re-smoked",
            "rollback": "stop and preserve last known-good state on any failed restore",
        },
    ]
    return {
        "schema_version": "1.0",
        "created_at": datetime.now(UTC).isoformat(),
        "zone": EXPECTED_ZONE,
        "expected_state_fingerprint": snapshot.get("state_fingerprint"),
        "private_snapshot_sha256": snapshot.get("snapshot_sha256"),
        "status": "blocked" if blockers else "ready",
        "blockers": blockers,
        "operations": operations,
        "analytics": {
            "enabled": False,
            "reason": "No analytics beacon is permitted until CSP/privacy effects are accepted.",
        },
    }


def plan_command(args: argparse.Namespace) -> int:
    snapshot = load_private_snapshot(args.private_snapshot)
    plan = build_release_plan(snapshot)
    _write_json(args.output, plan, private=False)
    print(
        f"Cloudflare release plan: status={plan['status']} "
        f"operations={len(plan['operations'])} blockers={len(plan['blockers'])}"
    )
    return 0 if plan["status"] == "ready" else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inventory = commands.add_parser("inventory")
    inventory.add_argument("--env", type=Path, default=Path(".env"))
    inventory.add_argument("--private-output", type=Path, required=True)
    inventory.add_argument("--redacted-output", type=Path, required=True)
    inventory.set_defaults(handler=inventory_command)
    plan = commands.add_parser("plan")
    plan.add_argument("--private-snapshot", type=Path, required=True)
    plan.add_argument("--output", type=Path, required=True)
    plan.set_defaults(handler=plan_command)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except ReleaseError as error:
        print(f"deployment operation failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
