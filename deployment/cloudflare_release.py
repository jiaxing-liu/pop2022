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
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import time
from typing import Any, Iterable, Mapping
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


API_ROOT = "https://api.cloudflare.com/client/v4"
EXPECTED_ZONE = "openfusionlab.com"
EXPECTED_PAGES_PROJECT = "openfusionlab"
EXPECTED_PAGES_HOST = f"{EXPECTED_PAGES_PROJECT}.pages.dev"
EXPECTED_TUNNEL = "openfusionlab-api"
EXPECTED_API_HOST = f"api.{EXPECTED_ZONE}"
EXPECTED_TUNNEL_CONFIG = {
    "ingress": [
        {"hostname": EXPECTED_API_HOST, "service": "http://api:8000"},
        {"service": "http_status:404"},
    ]
}
MAX_CONTAINER_EVIDENCE_AGE_SECONDS = 600
MAX_SMOKE_EVIDENCE_AGE_SECONDS = 4 * 60 * 60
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


def repository_root() -> Path:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise ReleaseError("cannot identify Git repository") from error
    return Path(result.stdout.strip()).resolve()


def require_outside_repository(path: Path, *, label: str) -> Path:
    resolved = path.expanduser().resolve()
    try:
        resolved.relative_to(repository_root())
    except ValueError:
        return resolved
    raise ReleaseError(f"{label} must stay outside Git")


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
        if any(marker in value for marker in ("${", "$(", "`")):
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
            # The Pages API currently rejects list sizes above its documented
            # response default with error 8000024, while the Zone and Tunnel
            # list APIs accept 100. Keep the endpoint distinction explicit so
            # permission failures are not misclassified as unavailable Pages.
            per_page = 10 if re.match(r"^/accounts/[^/]+/pages/", path) else 100
            parameters.update({"page": page, "per_page": per_page})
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
        (
            "id",
            "name",
            "status",
            "config_src",
            "remote_config",
            "created_at",
            "deleted_at",
        ),
    )
    result["id"] = tunnel_id if private else identifier_digest(tunnel_id)
    connections = tunnel.get("connections")
    result["connection_count"] = len(connections) if isinstance(connections, list) else None
    return result


def _write_json(path: Path, value: Mapping[str, Any], *, private: bool) -> None:
    resolved = path.expanduser().resolve()
    if private:
        require_outside_repository(resolved, label="private Cloudflare state")
    resolved.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if private:
        os.chmod(resolved.parent, 0o700)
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


def _write_secret(path: Path, value: str) -> str:
    """Create or verify a mode-0400 secret file outside Git without logging it."""

    if not value or any(character.isspace() for character in value):
        raise ReleaseError("Cloudflare Tunnel token shape is invalid")
    resolved = require_outside_repository(path, label="Tunnel token")
    resolved.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(resolved.parent, 0o700)
    if resolved.exists() or resolved.is_symlink():
        if resolved.is_symlink() or not resolved.is_file():
            raise ReleaseError("Tunnel token path is unsafe")
        if resolved.stat().st_mode & 0o777 != 0o400:
            raise ReleaseError("existing Tunnel token file must have mode 0400")
        if resolved.read_text(encoding="ascii") != value:
            raise ReleaseError("existing Tunnel token differs; explicit rotation is required")
        return hashlib.sha256(value.encode("ascii")).hexdigest()
    descriptor = os.open(resolved, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o400)
    try:
        with os.fdopen(descriptor, "w", encoding="ascii") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
    except Exception:
        resolved.unlink(missing_ok=True)
        raise
    return hashlib.sha256(value.encode("ascii")).hexdigest()


def build_asset_manifest(root: Path) -> dict[str, Any]:
    """Hash every deployable file and reject links or ambiguous paths."""

    resolved = root.resolve(strict=True)
    if not resolved.is_dir() or resolved.is_symlink():
        raise ReleaseError("asset root must be a real directory")
    files: list[dict[str, Any]] = []
    for directory, directories, filenames in os.walk(resolved, followlinks=False):
        current = Path(directory)
        for name in directories:
            candidate = current / name
            if candidate.is_symlink():
                raise ReleaseError("asset tree contains a symlink")
        for name in filenames:
            candidate = current / name
            if candidate.is_symlink():
                raise ReleaseError("asset tree contains a symlink")
            if not candidate.is_file():
                raise ReleaseError("asset tree contains a non-regular file")
            relative = candidate.relative_to(resolved).as_posix()
            pure = PurePosixPath(relative)
            if pure.is_absolute() or ".." in pure.parts or pure.as_posix() != relative:
                raise ReleaseError("asset tree contains an unsafe path")
            content = candidate.read_bytes()
            files.append(
                {
                    "relative_path": relative,
                    "size_bytes": len(content),
                    "sha256": hashlib.sha256(content).hexdigest(),
                }
            )
    files.sort(key=lambda item: item["relative_path"])
    if not files or not any(item["relative_path"] == "index.html" for item in files):
        raise ReleaseError("asset bundle must contain index.html")
    identity = {
        "format_version": "1.0",
        "file_count": len(files),
        "files": files,
    }
    return {**identity, "bundle_sha256": digest(identity)}


def verify_asset_manifest(root: Path, manifest: Mapping[str, Any]) -> None:
    actual = build_asset_manifest(root)
    if dict(manifest) != actual:
        raise ReleaseError("asset bundle differs from its frozen manifest")


def assets_command(args: argparse.Namespace) -> int:
    manifest = build_asset_manifest(args.root)
    _write_json(args.output, manifest, private=False)
    print(
        f"asset manifest created: files={manifest['file_count']} "
        f"sha256={manifest['bundle_sha256']}"
    )
    return 0


def verify_assets_command(args: argparse.Namespace) -> int:
    try:
        value = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read asset manifest") from error
    if not isinstance(value, dict):
        raise ReleaseError("asset manifest schema is invalid")
    verify_asset_manifest(args.root, value)
    print(f"asset manifest verified: sha256={value.get('bundle_sha256')}")
    return 0


def _snapshot_payload(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in snapshot.items() if key != "snapshot_sha256"}


def load_private_snapshot(path: Path) -> dict[str, Any]:
    require_outside_repository(path, label="private Cloudflare snapshot")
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
            "account_id": snapshot.get("account_id"),
            "zone_id": snapshot.get("zone_id"),
            "pages": snapshot.get("pages"),
            "dns_all_digest": snapshot.get("dns_all_digest"),
            "dns_all_count": snapshot.get("dns_all_count"),
            "tunnels": snapshot.get("tunnels"),
        }
    )


def _verify_active_token(
    client: CloudflareClient, account_id: str
) -> tuple[Mapping[str, Any], str]:
    """Verify either an account-owned or user-owned API token.

    Cloudflare exposes distinct verification endpoints for the two token
    ownership models. Account-owned tokens return 401/403 from the legacy user
    endpoint, while user-owned tokens may not access the account-token endpoint.
    Only an authentication/authorization response permits the compatibility
    fallback; transport and response failures remain fatal.
    """

    try:
        token = client.request(
            "GET", f"/accounts/{account_id}/tokens/verify"
        ).result
        scope = "account"
    except ReleaseError as error:
        if str(error) not in {
            "Cloudflare API request returned HTTP 401",
            "Cloudflare API request returned HTTP 403",
        }:
            raise
        token = client.request("GET", "/user/tokens/verify").result
        scope = "user"
    if not isinstance(token, Mapping) or token.get("status") != "active":
        raise ReleaseError("Cloudflare API token is not active")
    return token, scope


def collect_inventory(
    client: CloudflareClient,
    zone_name: str,
    *,
    expected_account_id: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    if zone_name.rstrip(".").lower() != EXPECTED_ZONE:
        raise ReleaseError(f"deployment zone must equal {EXPECTED_ZONE}")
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
    if expected_account_id is not None:
        if not re.fullmatch(r"[0-9a-f]{32}", expected_account_id):
            raise ReleaseError("configured Cloudflare account identity is invalid")
        if account_id != expected_account_id:
            raise ReleaseError(
                "Cloudflare zone belongs to a different configured account"
            )
    token, token_verification_scope = _verify_active_token(client, account_id)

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

    def optional_get(label: str, path: str) -> Any:
        try:
            value = client.request("GET", path).result
        except ReleaseError as error:
            message = str(error)
            if "HTTP 403" in message:
                probes[label] = "forbidden"
            elif "HTTP 401" in message:
                probes[label] = "unauthorized"
            else:
                probes[label] = "unavailable"
            return None
        probes[label] = "pass"
        return value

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
    matching_tunnel_raw = [
        item
        for item in tunnels_raw
        if isinstance(item, dict) and item.get("name") == EXPECTED_TUNNEL
    ]
    tunnel_configuration = None
    if len(matching_tunnel_raw) == 1:
        tunnel_id = str(matching_tunnel_raw[0].get("id") or "")
        if tunnel_id:
            tunnel_configuration = optional_get(
                "tunnel_config_read",
                f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}/configurations",
            )
    if tunnel_configuration is not None:
        for item in tunnels_private:
            if item.get("name") == EXPECTED_TUNNEL:
                item["configuration"] = tunnel_configuration
        for item in tunnels_redacted:
            if item.get("name") == EXPECTED_TUNNEL:
                item["configuration_sha256"] = digest(tunnel_configuration)

    relevant_names = {EXPECTED_ZONE, f"www.{EXPECTED_ZONE}", f"api.{EXPECTED_ZONE}"}
    relevant_private = [item for item in dns_private_all if item.get("name") in relevant_names]
    private = {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "zone_id": zone_id,
        "zone_name": EXPECTED_ZONE,
        "token_id_sha256": identifier_digest(str(token.get("id") or "")),
        "token_verification_scope": token_verification_scope,
        "probes": probes,
        "pages": pages,
        "dns_relevant": relevant_private,
        "dns_records": dns_private_all,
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
        "token_verification_scope": private["token_verification_scope"],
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
        required=(
            "CLOUDFLARE_API_TOKEN",
            "CLOUDFLARE_ACCOUNT_ID",
            "CLOUDFLARE_ZONE",
        ),
    )
    private, redacted = collect_inventory(
        CloudflareClient(values["CLOUDFLARE_API_TOKEN"]),
        values["CLOUDFLARE_ZONE"],
        expected_account_id=values["CLOUDFLARE_ACCOUNT_ID"],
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
    if any(item.get("name") == EXPECTED_TUNNEL for item in snapshot.get("tunnels") or []):
        required_probes += ("tunnel_config_read",)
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
    elif matching_pages and not (
        matching_pages[0].get("production_branch") == "main"
        and matching_pages[0].get("source_type") is None
    ):
        blockers.append(
            {
                "id": "pages-project-incompatible",
                "message": "The matching Pages project is not the accepted Direct Upload/main project.",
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
    tunnel_target = None
    if len(matching_tunnels) == 1:
        tunnel = matching_tunnels[0]
        try:
            tunnel_id = str(uuid.UUID(str(tunnel.get("id") or "")))
        except (ValueError, TypeError, AttributeError):
            tunnel_id = ""
        if not tunnel_id or not (
            tunnel.get("config_src") == "cloudflare"
            or tunnel.get("remote_config") is True
        ):
            blockers.append(
                {
                    "id": "tunnel-incompatible",
                    "message": "The matching Tunnel is not a valid remote-managed Tunnel.",
                }
            )
        else:
            tunnel_target = f"{tunnel_id}.cfargotunnel.com"
    relevant_dns = snapshot.get("dns_relevant") or []
    apex_address_dns = [
        item
        for item in relevant_dns
        if item.get("name") == EXPECTED_ZONE
        and str(item.get("type") or "").upper() in {"A", "AAAA", "CNAME"}
    ]
    pages_already_owns_apex = (
        len(matching_pages) == 1
        and EXPECTED_ZONE in set(matching_pages[0].get("domains") or [])
    )
    exact_pages_apex = (
        len(apex_address_dns) == 1
        and str(apex_address_dns[0].get("type") or "").upper() == "CNAME"
        and str(apex_address_dns[0].get("content") or "").rstrip(".").lower()
        == EXPECTED_PAGES_HOST
        and apex_address_dns[0].get("proxied") is True
    )
    if apex_address_dns and not (pages_already_owns_apex and exact_pages_apex):
        blockers.append(
            {
                "id": "apex-dns-conflict",
                "message": "openfusionlab.com has an existing A/AAAA/CNAME not owned by the matching Pages project.",
            }
        )
    api_name = f"api.{EXPECTED_ZONE}"
    api_dns = [item for item in relevant_dns if item.get("name") == api_name]
    exact_api_dns = (
        len(api_dns) == 1
        and tunnel_target is not None
        and str(api_dns[0].get("type") or "").upper() == "CNAME"
        and str(api_dns[0].get("content") or "").rstrip(".").lower()
        == tunnel_target
        and api_dns[0].get("proxied") is True
    )
    if api_dns and not exact_api_dns:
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
            "postcondition": "immutable preview alias passes static, header, accessibility and API-offline qualification",
            "rollback": "delete the preview deployment; no production/DNS effect",
        },
        {
            "stage": "production",
            "action": "wrangler_pages_deploy",
            "resource": "main",
            "precondition": "preview qualification passed",
            "postcondition": "successful noindex pages.dev production deployment before apex promotion",
            "rollback": "rollback to captured prior successful production deployment, or delete plan-created project",
        },
        {
            "stage": "promotion",
            "action": "create_or_verify_tunnel_cname",
            "resource": api_name,
            "precondition": "main Pages deployment exists, local API and connector are healthy, and no DNS conflict exists",
            "postcondition": "proxied CNAME plus complete pre-apex auth/exact/download qualification",
            "rollback": "restore captured prior CNAME or delete only the plan-created record",
        },
        {
            "stage": "promotion",
            "action": "associate_pages_domain",
            "resource": EXPECTED_ZONE,
            "precondition": "pre-apex production/API journey passed and no existing apex A/AAAA/CNAME conflict",
            "postcondition": "active Pages custom domain and Cloudflare-managed apex target",
            "rollback": "remove only plan-created domain association and its exact generated apex record",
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
    plan = {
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
    plan["plan_sha256"] = digest(plan)
    return plan


def load_release_plan(path: Path, snapshot: Mapping[str, Any]) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read Cloudflare release plan") from error
    if not isinstance(value, dict) or value.get("schema_version") != "1.0":
        raise ReleaseError("Cloudflare release plan schema is invalid")
    expected = value.get("plan_sha256")
    payload = {key: item for key, item in value.items() if key != "plan_sha256"}
    if not isinstance(expected, str) or digest(payload) != expected:
        raise ReleaseError("Cloudflare release plan integrity failed")
    if value.get("status") != "ready" or value.get("blockers"):
        raise ReleaseError("Cloudflare release plan is not ready")
    if (
        value.get("expected_state_fingerprint") != snapshot.get("state_fingerprint")
        or value.get("private_snapshot_sha256") != snapshot.get("snapshot_sha256")
    ):
        raise ReleaseError("Cloudflare release plan does not match its before snapshot")
    return value


def plan_command(args: argparse.Namespace) -> int:
    snapshot = load_private_snapshot(args.private_snapshot)
    plan = build_release_plan(snapshot)
    _write_json(args.output, plan, private=False)
    print(
        f"Cloudflare release plan: status={plan['status']} "
        f"operations={len(plan['operations'])} blockers={len(plan['blockers'])}"
    )
    return 0 if plan["status"] == "ready" else 2


def _state_payload(state: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in state.items() if key != "state_sha256"}


def _write_state(path: Path, state: dict[str, Any]) -> None:
    state.pop("state_sha256", None)
    state["state_sha256"] = digest(state)
    _write_json(path, state, private=True)


def load_private_state(path: Path, *, stage: str | None = None) -> dict[str, Any]:
    require_outside_repository(path, label="private deployment state")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read private deployment state") from error
    if not isinstance(value, dict) or value.get("schema_version") != "1.0":
        raise ReleaseError("private deployment state schema is invalid")
    expected = value.get("state_sha256")
    if not isinstance(expected, str) or digest(_state_payload(value)) != expected:
        raise ReleaseError("private deployment state integrity failed")
    if stage is not None and value.get("stage") != stage:
        raise ReleaseError("private deployment state has wrong stage")
    return value


def _matching(items: Iterable[Mapping[str, Any]], *, name: str) -> list[Mapping[str, Any]]:
    return [item for item in items if item.get("name") == name]


def _normal_tunnel_config(value: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if value is None:
        return None
    config = value.get("config") if "config" in value else value
    if not isinstance(config, Mapping):
        return None
    ingress = config.get("ingress")
    if not isinstance(ingress, list):
        return None
    normalized: list[dict[str, Any]] = []
    for rule in ingress:
        if not isinstance(rule, Mapping):
            return None
        allowed = {"hostname", "service", "path", "originRequest"}
        if set(rule) - allowed:
            return None
        projected = {
            key: rule[key]
            for key in ("hostname", "service", "path")
            if rule.get(key) not in (None, "")
        }
        origin_request = rule.get("originRequest")
        if origin_request not in (None, {}):
            projected["originRequest"] = origin_request
        normalized.append(projected)
    origin_request = config.get("originRequest")
    warp_routing = config.get("warp-routing")
    if (
        set(config) - {"ingress", "originRequest", "warp-routing"}
        or origin_request not in (None, {})
        or warp_routing not in (None, {}, {"enabled": False})
    ):
        return None
    return {"ingress": normalized}


def _uuid(value: Any, *, label: str) -> str:
    try:
        parsed = uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError) as error:
        raise ReleaseError(f"{label} identity is invalid") from error
    return str(parsed)


def bootstrap_command(args: argparse.Namespace) -> int:
    values = strict_dotenv(
        args.env, required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE")
    )
    before = load_private_snapshot(args.private_snapshot)
    plan = load_release_plan(args.plan, before)
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    current, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    if current.get("state_fingerprint") != before.get("state_fingerprint"):
        raise ReleaseError("Cloudflare live state drifted after the approved plan")
    if any(value != "pass" for value in current.get("probes", {}).values()):
        raise ReleaseError("Cloudflare effective access probes are not all passing")
    fresh_plan = build_release_plan(current)
    if fresh_plan.get("blockers"):
        raise ReleaseError("Cloudflare live ownership preconditions failed before bootstrap")

    account_id = str(current["account_id"])
    pages = _matching(current.get("pages") or [], name=EXPECTED_PAGES_PROJECT)
    tunnels = _matching(current.get("tunnels") or [], name=EXPECTED_TUNNEL)
    if len(pages) > 1 or len(tunnels) > 1:
        raise ReleaseError("Cloudflare bootstrap resource identity is ambiguous")
    prior_configuration = None
    tunnel_id: str | None = None
    if tunnels:
        tunnel = tunnels[0]
        tunnel_id = _uuid(tunnel.get("id"), label="Tunnel")
        prior_configuration = tunnel.get("configuration")
        if not isinstance(prior_configuration, Mapping):
            raise ReleaseError("existing Tunnel configuration was not captured")
    journal: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "bootstrap",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "before_snapshot_sha256": before["snapshot_sha256"],
        "before_state_fingerprint": before["state_fingerprint"],
        "plan_sha256": plan["plan_sha256"],
        "account_id": account_id,
        "zone_id": current["zone_id"],
        "pages_created": False,
        "pages_preexisted": bool(pages),
        "prior_pages_project": dict(pages[0]) if pages else None,
        "tunnel_created": False,
        "tunnel_preexisted": bool(tunnels),
        "tunnel_id": tunnel_id,
        "prior_tunnel_configuration": prior_configuration,
        "tunnel_config_changed": False,
    }
    _write_state(args.state_output, journal)

    if pages:
        page = pages[0]
        if page.get("production_branch") != "main" or page.get("source_type") is not None:
            raise ReleaseError("existing Pages project is not compatible Direct Upload state")
    else:
        created = client.request(
            "POST",
            f"/accounts/{account_id}/pages/projects",
            body={"name": EXPECTED_PAGES_PROJECT, "production_branch": "main"},
        ).result
        if not isinstance(created, Mapping):
            raise ReleaseError("Pages project creation returned invalid state")
        page = _page_projection(created)
        if (
            page.get("name") != EXPECTED_PAGES_PROJECT
            or page.get("production_branch") != "main"
            or page.get("source_type") is not None
        ):
            raise ReleaseError("created Pages project violates Direct Upload contract")
        journal["pages_created"] = True
        journal["pages_project"] = page
        _write_state(args.state_output, journal)

    if tunnels:
        tunnel = tunnels[0]
        if tunnel.get("config_src") != "cloudflare" and tunnel.get("remote_config") is not True:
            raise ReleaseError("existing Tunnel is not remotely managed")
    else:
        created = client.request(
            "POST",
            f"/accounts/{account_id}/cfd_tunnel",
            body={"name": EXPECTED_TUNNEL, "config_src": "cloudflare"},
        ).result
        if not isinstance(created, Mapping):
            raise ReleaseError("Tunnel creation returned invalid state")
        tunnel_id = _uuid(created.get("id"), label="Tunnel")
        if created.get("name") != EXPECTED_TUNNEL or created.get("config_src") != "cloudflare":
            raise ReleaseError("created Tunnel violates remote-management contract")
        journal["tunnel_created"] = True
        journal["tunnel_id"] = tunnel_id
        _write_state(args.state_output, journal)

    assert tunnel_id is not None
    journal["tunnel_id"] = tunnel_id
    journal["desired_tunnel_config"] = EXPECTED_TUNNEL_CONFIG
    _write_state(args.state_output, journal)

    if _normal_tunnel_config(prior_configuration) != EXPECTED_TUNNEL_CONFIG:
        configured = client.request(
            "PUT",
            f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}/configurations",
            body={"config": EXPECTED_TUNNEL_CONFIG},
        ).result
        if not isinstance(configured, Mapping) or _normal_tunnel_config(configured) != EXPECTED_TUNNEL_CONFIG:
            raise ReleaseError("Tunnel ingress postcondition failed")
        journal["tunnel_config_changed"] = True
        _write_state(args.state_output, journal)

    token = client.request(
        "GET", f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}/token"
    ).result
    if not isinstance(token, str):
        raise ReleaseError("Tunnel token endpoint returned invalid state")
    journal["tunnel_token_sha256"] = _write_secret(args.tunnel_token_file, token)
    journal["tunnel_token_file"] = str(args.tunnel_token_file.expanduser().resolve())
    journal["tunnel_token_required_uid"] = 65532
    _write_state(args.state_output, journal)

    after, after_redacted = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    matching_after_page = _matching(after.get("pages") or [], name=EXPECTED_PAGES_PROJECT)
    matching_after_tunnel = _matching(after.get("tunnels") or [], name=EXPECTED_TUNNEL)
    if len(matching_after_page) != 1 or len(matching_after_tunnel) != 1:
        raise ReleaseError("Cloudflare bootstrap resource postcondition failed")
    if _normal_tunnel_config(matching_after_tunnel[0].get("configuration")) != EXPECTED_TUNNEL_CONFIG:
        raise ReleaseError("Tunnel ingress read-back failed")
    journal.update(
        {
            "status": "succeeded",
            "completed_at": datetime.now(UTC).isoformat(),
            "after_snapshot_sha256": after["snapshot_sha256"],
            "after_state_fingerprint": after["state_fingerprint"],
        }
    )
    _write_state(args.state_output, journal)
    redacted = {
        "schema_version": "1.0",
        "stage": "bootstrap",
        "status": "succeeded",
        "pages_created": journal["pages_created"],
        "tunnel_created": journal["tunnel_created"],
        "tunnel_config_changed": journal["tunnel_config_changed"],
        "tunnel_id_sha256": identifier_digest(tunnel_id),
        "tunnel_config_sha256": digest(EXPECTED_TUNNEL_CONFIG),
        "tunnel_token_sha256": journal["tunnel_token_sha256"],
        "before_state_fingerprint": journal["before_state_fingerprint"],
        "after_state_fingerprint": journal["after_state_fingerprint"],
        "post_inventory_sha256": after_redacted["redacted_snapshot_sha256"],
    }
    redacted["evidence_sha256"] = digest(redacted)
    _write_json(args.redacted_output, redacted, private=False)
    print(
        "Cloudflare bootstrap succeeded: "
        f"pages_created={journal['pages_created']} tunnel_created={journal['tunnel_created']}"
    )
    return 0


def _deployment_projection(deployment: Mapping[str, Any], *, private: bool) -> dict[str, Any]:
    identity = str(deployment.get("id") or "")
    trigger = deployment.get("deployment_trigger")
    metadata = trigger.get("metadata") if isinstance(trigger, Mapping) else None
    stage = deployment.get("latest_stage")
    return {
        "id": identity if private else identifier_digest(identity),
        "url": deployment.get("url"),
        "environment": deployment.get("environment"),
        "created_on": deployment.get("created_on"),
        "modified_on": deployment.get("modified_on"),
        "branch": metadata.get("branch") if isinstance(metadata, Mapping) else None,
        "commit_hash": metadata.get("commit_hash") if isinstance(metadata, Mapping) else None,
        "commit_dirty": metadata.get("commit_dirty") if isinstance(metadata, Mapping) else None,
        "stage_name": stage.get("name") if isinstance(stage, Mapping) else None,
        "stage_status": stage.get("status") if isinstance(stage, Mapping) else None,
        "aliases": sorted(deployment.get("aliases") or []),
    }


def _load_asset_manifest(path: Path, root: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read asset manifest") from error
    if not isinstance(value, dict):
        raise ReleaseError("asset manifest schema is invalid")
    verify_asset_manifest(root, value)
    return value


def _git_identity() -> str:
    root = repository_root()
    try:
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError) as error:
        raise ReleaseError("cannot establish clean Git deployment identity") from error
    if dirty:
        raise ReleaseError("tracked worktree must be clean before Pages deployment")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ReleaseError("Git deployment identity is invalid")
    return commit


def _pages_deployments(client: CloudflareClient, account_id: str) -> list[dict[str, Any]]:
    values = client.list_all(
        f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/deployments"
    )
    if not all(isinstance(item, dict) for item in values):
        raise ReleaseError("Pages deployments endpoint returned invalid state")
    return [dict(item) for item in values]


def _latest_successful_production(
    deployments: Iterable[Mapping[str, Any]],
) -> Mapping[str, Any] | None:
    candidates = [
        item
        for item in deployments
        if item.get("environment") == "production"
        and isinstance(item.get("latest_stage"), Mapping)
        and item["latest_stage"].get("status") == "success"
    ]
    return max(candidates, key=lambda item: str(item.get("created_on") or ""), default=None)


def deploy_pages_command(args: argparse.Namespace) -> int:
    if args.timeout_seconds <= 0 or args.verify_timeout_seconds <= 0:
        raise ReleaseError("Pages deployment timeouts must be positive")
    if args.branch not in {"m14-preview", "main"}:
        raise ReleaseError("Pages branch must be m14-preview or main")
    values = strict_dotenv(
        args.env, required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE")
    )
    if values["CLOUDFLARE_ZONE"].rstrip(".").lower() != EXPECTED_ZONE:
        raise ReleaseError("Pages deployment zone is invalid")
    bootstrap = load_private_state(args.bootstrap_state, stage="bootstrap")
    if bootstrap.get("status") != "succeeded":
        raise ReleaseError("Cloudflare bootstrap has not succeeded")
    asset_manifest = _load_asset_manifest(args.asset_manifest, args.root)
    commit = _git_identity()
    account_id = str(bootstrap.get("account_id") or "")
    if not account_id:
        raise ReleaseError("bootstrap state omitted account identity")
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    projects = client.list_all(f"/accounts/{account_id}/pages/projects")
    matching = [item for item in projects if isinstance(item, dict) and item.get("name") == EXPECTED_PAGES_PROJECT]
    if len(matching) != 1:
        raise ReleaseError("Pages project post-bootstrap identity is not unique")
    project = _page_projection(matching[0])
    if project.get("production_branch") != "main" or project.get("source_type") is not None:
        raise ReleaseError("Pages project is not compatible Direct Upload state")
    before = _pages_deployments(client, account_id)
    before_ids = {str(item.get("id") or "") for item in before}
    prior_production = _latest_successful_production(before)
    if (
        args.branch == "main"
        and prior_production is None
        and bootstrap.get("pages_created") is not True
    ):
        raise ReleaseError(
            "first production upload to a pre-existing Pages project lacks a safe inverse"
        )

    state: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "pages_deployment",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "branch": args.branch,
        "git_commit": commit,
        "asset_bundle_sha256": asset_manifest["bundle_sha256"],
        "before_deployments": [
            _deployment_projection(item, private=True) for item in before
        ],
        "prior_successful_production": (
            _deployment_projection(prior_production, private=True)
            if prior_production is not None
            else None
        ),
        "inverse": (
            "rollback_to_prior_production"
            if args.branch == "main" and prior_production is not None
            else "delete_created_deployment_then_rollback_bootstrap_if_created"
        ),
    }
    _write_state(args.state_output, state)

    executable = args.wrangler.resolve(strict=True)
    if not executable.is_file():
        raise ReleaseError("pinned Wrangler executable is unavailable")
    config_home = require_outside_repository(args.xdg_config_home, label="Wrangler config")
    config_home.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(config_home, 0o700)
    environment = {
        "PATH": os.environ.get("PATH", ""),
        "CLOUDFLARE_API_TOKEN": values["CLOUDFLARE_API_TOKEN"],
        "CLOUDFLARE_ACCOUNT_ID": account_id,
        "XDG_CONFIG_HOME": str(config_home),
        "WRANGLER_LOG": "none",
        "CI": "true",
        "NO_COLOR": "1",
    }
    for name in (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "NO_PROXY",
        "http_proxy",
        "https_proxy",
        "no_proxy",
    ):
        if name in os.environ:
            environment[name] = os.environ[name]
    command = [
        str(executable),
        "pages",
        "deploy",
        str(args.root.resolve(strict=True)),
        "--project-name",
        EXPECTED_PAGES_PROJECT,
        "--branch",
        args.branch,
        "--commit-hash",
        commit,
        "--commit-message",
        f"OFL M14 {args.branch} {asset_manifest['bundle_sha256'][:12]}",
        "--commit-dirty=false",
        "--no-bundle",
    ]
    try:
        completed = subprocess.run(
            command,
            cwd=repository_root(),
            env=environment,
            check=False,
            capture_output=True,
            timeout=args.timeout_seconds,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise ReleaseError("Wrangler Direct Upload did not complete") from error
    if completed.returncode != 0:
        raise ReleaseError("Wrangler Direct Upload failed; captured output was suppressed")

    selected: Mapping[str, Any] | None = None
    expected_environment = "production" if args.branch == "main" else "preview"
    deadline = time.monotonic() + args.verify_timeout_seconds
    while time.monotonic() < deadline:
        after = _pages_deployments(client, account_id)
        matching_identity = []
        for item in after:
            projection = _deployment_projection(item, private=True)
            if (
                projection["id"] not in before_ids
                and projection["branch"] == args.branch
                and projection["commit_hash"] == commit
            ):
                matching_identity.append(item)
        if any(
            _deployment_projection(item, private=True)["environment"]
            != expected_environment
            for item in matching_identity
        ):
            raise ReleaseError("Pages deployment environment differs from its branch")
        candidates = matching_identity
        if len(candidates) > 1:
            raise ReleaseError("Pages deployment postcondition is ambiguous")
        if candidates:
            selected = candidates[0]
            stage = selected.get("latest_stage")
            status = stage.get("status") if isinstance(stage, Mapping) else None
            if status == "success":
                break
            if status in {"failure", "canceled"}:
                raise ReleaseError("Pages deployment reached a failed terminal state")
        time.sleep(2)
    if selected is None or _deployment_projection(selected, private=True)["stage_status"] != "success":
        raise ReleaseError("Pages deployment success was not observed before timeout")

    private_projection = _deployment_projection(selected, private=True)
    state.update({
        "status": "succeeded",
        "completed_at": datetime.now(UTC).isoformat(),
        "deployment": private_projection,
    })
    _write_state(args.state_output, state)
    redacted = {
        **{key: value for key, value in state.items() if key not in {"account_id", "deployment", "prior_successful_production", "state_sha256"}},
        "account_id_sha256": identifier_digest(account_id),
        "deployment": _deployment_projection(selected, private=False),
        "prior_successful_production": (
            _deployment_projection(prior_production, private=False)
            if prior_production is not None
            else None
        ),
    }
    redacted["evidence_sha256"] = digest(redacted)
    _write_json(args.redacted_output, redacted, private=False)
    print(
        f"Pages deployment succeeded: branch={args.branch} "
        f"asset_sha256={asset_manifest['bundle_sha256']}"
    )
    return 0


def _domain_projection(domain: Mapping[str, Any]) -> dict[str, Any]:
    validation = domain.get("validation_data")
    verification = domain.get("verification_data")
    return {
        "name": domain.get("name"),
        "status": domain.get("status"),
        "validation_status": (
            validation.get("status") if isinstance(validation, Mapping) else None
        ),
        "verification_status": (
            verification.get("status") if isinstance(verification, Mapping) else None
        ),
    }


def _dns_except(
    snapshot: Mapping[str, Any], allowed_changes: set[tuple[str, str]]
) -> list[dict[str, Any]]:
    records = snapshot.get("dns_records")
    if not isinstance(records, list):
        raise ReleaseError("private inventory omitted complete DNS state")
    return [
        dict(item)
        for item in records
        if (
            str(item.get("name") or ""),
            str(item.get("type") or "").upper(),
        )
        not in allowed_changes
    ]


def _apex_address_records(snapshot: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    records = snapshot.get("dns_records")
    if not isinstance(records, list):
        raise ReleaseError("private inventory omitted complete DNS state")
    return [
        item
        for item in records
        if isinstance(item, Mapping)
        and item.get("name") == EXPECTED_ZONE
        and str(item.get("type") or "").upper() in {"A", "AAAA", "CNAME"}
    ]


def associate_domain_command(args: argparse.Namespace) -> int:
    if args.timeout_seconds <= 0:
        raise ReleaseError("domain activation timeout must be positive")
    values = strict_dotenv(
        args.env, required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE")
    )
    bootstrap = load_private_state(args.bootstrap_state, stage="bootstrap")
    production = load_private_state(args.production_state, stage="pages_deployment")
    remote_evidence = _load_remote_evidence(args.pre_apex_remote)
    pre_apex_smoke = _load_smoke_evidence(args.pre_apex_smoke)
    if bootstrap.get("status") != "succeeded" or production.get("status") != "succeeded":
        raise ReleaseError("bootstrap and production Pages deployment must succeed first")
    if production.get("branch") != "main":
        raise ReleaseError("custom domain requires a production Pages deployment")
    production_deployment = production.get("deployment")
    if (
        not isinstance(production_deployment, Mapping)
        or production_deployment.get("environment") != "production"
    ):
        raise ReleaseError(
            "custom domain requires a production Pages deployment identity"
        )
    production_deployment_id = _uuid(
        production_deployment.get("id"), label="production Pages deployment"
    )
    production_origin = (
        str(production_deployment.get("url") or "").rstrip("/")
        if isinstance(production_deployment, Mapping)
        else ""
    )
    if remote_evidence.get("static_origin") != production_origin:
        raise ReleaseError("pre-apex remote evidence is not for the production deployment")
    if remote_evidence.get("asset_bundle_sha256") != production.get(
        "asset_bundle_sha256"
    ):
        raise ReleaseError("pre-apex remote evidence does not match the production bundle")
    if (
        pre_apex_smoke.get("api_origin") != "https://api.openfusionlab.com"
        or pre_apex_smoke.get("browser_origin") != remote_evidence.get("static_origin")
    ):
        raise ReleaseError("pre-apex smoke origins do not match the qualified deployment")
    account_id = str(bootstrap.get("account_id") or "")
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    before, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    projects = _matching(before.get("pages") or [], name=EXPECTED_PAGES_PROJECT)
    if (
        len(projects) != 1
        or projects[0].get("canonical_deployment_id") != production_deployment_id
    ):
        raise ReleaseError(
            "Pages project or canonical production identity drifted before domain association"
        )
    domains = client.list_all(
        f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains"
    )
    matching = [item for item in domains if isinstance(item, Mapping) and item.get("name") == EXPECTED_ZONE]
    if len(matching) > 1:
        raise ReleaseError("Pages custom domain identity is ambiguous")
    apex_before = _apex_address_records(before)
    if not matching and apex_before:
        raise ReleaseError(
            "apex A/AAAA/CNAME exists without matching Pages ownership; domain association is forbidden"
        )
    if matching and not (
        len(apex_before) == 1
        and str(apex_before[0].get("type") or "").upper() == "CNAME"
        and str(apex_before[0].get("content") or "").rstrip(".").lower()
        == EXPECTED_PAGES_HOST
        and apex_before[0].get("proxied") is True
    ):
        raise ReleaseError(
            "pre-existing Pages domain lacks its exact owned apex CNAME"
        )
    journal: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "pages_domain",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "zone_id": before["zone_id"],
        "domain_created": False,
        "domain_preexisted": bool(matching),
        "dns_created": False,
        "dns_preexisted": bool(apex_before),
        "dns_target": EXPECTED_PAGES_HOST,
        "before_domain": _domain_projection(matching[0]) if matching else None,
        "before_dns_records": before["dns_records"],
        "before_state_fingerprint": before["state_fingerprint"],
        "pre_apex_remote_sha256": digest(remote_evidence),
        "pre_apex_smoke_sha256": digest(pre_apex_smoke),
        "inverse": "remove_exact_created_apex_cname_then_domain_association",
    }
    _write_state(args.state_output, journal)
    created = False
    if matching:
        domain = matching[0]
    else:
        value = client.request(
            "POST",
            f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains",
            body={"name": EXPECTED_ZONE},
        ).result
        if not isinstance(value, Mapping) or value.get("name") != EXPECTED_ZONE:
            raise ReleaseError("Pages custom domain creation returned invalid state")
        domain = value
        created = True
        journal["domain_created"] = True
        journal["created_domain"] = _domain_projection(domain)
        _write_state(args.state_output, journal)
    apex_mutable = {(EXPECTED_ZONE, "CNAME")}
    if created:
        midpoint, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
        if _dns_except(before, apex_mutable) != _dns_except(midpoint, apex_mutable):
            raise ReleaseError(
                "unrelated DNS changed before Pages apex CNAME creation"
            )
        apex_midpoint = _apex_address_records(midpoint)
        if len(apex_midpoint) > 1:
            raise ReleaseError("Pages apex CNAME became ambiguous")
        if apex_midpoint:
            record = apex_midpoint[0]
        else:
            value = client.request(
                "POST",
                f"/zones/{before['zone_id']}/dns_records",
                body={
                    "type": "CNAME",
                    "name": EXPECTED_ZONE,
                    "content": EXPECTED_PAGES_HOST,
                    "ttl": 1,
                    "proxied": True,
                    "comment": "Managed by OpenFusionLab OFL-DEPLOY-001",
                },
            ).result
            if not isinstance(value, Mapping):
                raise ReleaseError("Pages apex DNS creation returned invalid state")
            record = _dns_projection(value, private=True)
        if not (
            str(record.get("type") or "").upper() == "CNAME"
            and str(record.get("name") or "") == EXPECTED_ZONE
            and str(record.get("content") or "").rstrip(".").lower()
            == EXPECTED_PAGES_HOST
            and record.get("proxied") is True
        ):
            raise ReleaseError("Pages apex DNS creation returned a wrong record")
        journal["dns_created"] = True
        journal["apex_record"] = dict(record)
        _write_state(args.state_output, journal)
    deadline = time.monotonic() + args.timeout_seconds
    while True:
        value = client.request(
            "GET",
            f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains/{EXPECTED_ZONE}",
        ).result
        if not isinstance(value, Mapping):
            raise ReleaseError("Pages custom domain read-back returned invalid state")
        domain = value
        status = domain.get("status")
        if status == "active":
            break
        if status in {"error", "blocked", "deactivated"}:
            raise ReleaseError("Pages custom domain reached a failed terminal state")
        if time.monotonic() >= deadline:
            raise ReleaseError("Pages custom domain did not become active before timeout")
        time.sleep(5)
    after, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    projects_after = _matching(after.get("pages") or [], name=EXPECTED_PAGES_PROJECT)
    if (
        len(projects_after) != 1
        or projects_after[0].get("canonical_deployment_id")
        != production_deployment_id
    ):
        raise ReleaseError(
            "canonical production drifted during Pages domain association"
        )
    if _dns_except(before, apex_mutable) != _dns_except(after, apex_mutable):
        raise ReleaseError("unrelated DNS changed during Pages domain association")
    apex_after = _apex_address_records(after)
    if not (
        len(apex_after) == 1
        and str(apex_after[0].get("type") or "").upper() == "CNAME"
        and str(apex_after[0].get("content") or "").rstrip(".").lower()
        == EXPECTED_PAGES_HOST
        and apex_after[0].get("proxied") is True
    ):
        raise ReleaseError("Pages apex CNAME postcondition is not exact")
    if matching and not created:
        apex_before = _apex_address_records(before)
        if apex_before != apex_after:
            raise ReleaseError("pre-existing Pages domain changed apex DNS unexpectedly")
    state = journal
    state.update({
        "status": "succeeded",
        "completed_at": datetime.now(UTC).isoformat(),
        "domain_created": created,
        "domain": _domain_projection(domain),
        "after_dns_records": after["dns_records"],
        "after_state_fingerprint": after["state_fingerprint"],
        "apex_record": dict(apex_after[0]),
    })
    _write_state(args.state_output, state)
    redacted = {
        "schema_version": "1.0",
        "stage": "pages_domain",
        "status": "succeeded",
        "domain_created": created,
        "dns_created": journal["dns_created"],
        "domain": state["domain"],
        "before_dns_sha256": digest(before["dns_records"]),
        "after_dns_sha256": digest(after["dns_records"]),
        "unrelated_dns_unchanged": True,
        "pre_apex_remote_sha256": state["pre_apex_remote_sha256"],
        "pre_apex_smoke_sha256": state["pre_apex_smoke_sha256"],
    }
    redacted["evidence_sha256"] = digest(redacted)
    _write_json(args.redacted_output, redacted, private=False)
    print(f"Pages domain active: name={EXPECTED_ZONE} created={created}")
    return 0


def _load_smoke_evidence(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read local deployment smoke evidence") from error
    if (
        not isinstance(value, dict)
        or value.get("schema_version") != "1.0"
        or value.get("success") is not True
    ):
        raise ReleaseError("local deployment smoke did not succeed")
    expected = value.get("evidence_sha256")
    payload = {key: item for key, item in value.items() if key != "evidence_sha256"}
    if not isinstance(expected, str) or digest(payload) != expected:
        raise ReleaseError("local deployment smoke evidence integrity failed")
    readiness = value.get("readiness")
    if not isinstance(readiness, dict) or not readiness or not all(readiness.values()):
        raise ReleaseError("local deployment smoke readiness is incomplete")
    exact = value.get("exact")
    if not isinstance(exact, dict) or exact.get("artifact_count", 0) <= 0:
        raise ReleaseError("local deployment smoke omitted exact artifact verification")
    if not all(
        isinstance(value.get(name), str) and value.get(name)
        for name in ("api_origin", "browser_origin", "service_version", "kernel_version")
    ):
        raise ReleaseError("local deployment smoke identity is incomplete")
    try:
        captured_at = datetime.fromisoformat(str(value.get("captured_at") or ""))
    except ValueError as error:
        raise ReleaseError("local deployment smoke timestamp is invalid") from error
    if captured_at.tzinfo is None:
        raise ReleaseError("local deployment smoke timestamp lacks timezone")
    age = (datetime.now(UTC) - captured_at.astimezone(UTC)).total_seconds()
    if age < -30 or age > MAX_SMOKE_EVIDENCE_AGE_SECONDS:
        raise ReleaseError("local deployment smoke evidence is stale")
    return value


def _load_remote_evidence(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read remote deployment evidence") from error
    static_origin = str(value.get("static_origin") or "") if isinstance(value, dict) else ""
    static_host = urlsplit(static_origin).hostname
    expected = value.get("evidence_sha256") if isinstance(value, dict) else None
    payload = (
        {key: item for key, item in value.items() if key != "evidence_sha256"}
        if isinstance(value, dict)
        else {}
    )
    if (
        not isinstance(value, dict)
        or not isinstance(expected, str)
        or digest(payload) != expected
        or value.get("success") is not True
        or value.get("static_only") is not False
        or value.get("cors") is not True
        or static_host is None
        or not (
            static_host == "openfusionlab.pages.dev"
            or static_host.endswith(".openfusionlab.pages.dev")
        )
    ):
        raise ReleaseError("pre-apex remote deployment evidence is incomplete")
    return value


def _load_container_evidence(path: Path) -> dict[str, Any]:
    require_outside_repository(path, label="container deployment evidence")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ReleaseError("cannot read container deployment evidence") from error
    if not isinstance(value, dict) or value.get("schema_version") != "1.0":
        raise ReleaseError("container deployment evidence schema is invalid")
    expected = value.get("evidence_sha256")
    payload = {key: item for key, item in value.items() if key != "evidence_sha256"}
    if not isinstance(expected, str) or digest(payload) != expected:
        raise ReleaseError("container deployment evidence integrity failed")
    if value.get("success") is not True:
        raise ReleaseError("container deployment evidence did not succeed")
    checks = value.get("checks")
    if not isinstance(checks, dict) or not checks or not all(checks.values()):
        raise ReleaseError("container deployment evidence checks are incomplete")
    allowed_origins = value.get("allowed_origins")
    if (
        not isinstance(allowed_origins, list)
        or not allowed_origins
        or not all(isinstance(item, str) and item for item in allowed_origins)
        or len(allowed_origins) != len(set(allowed_origins))
    ):
        raise ReleaseError("container deployment evidence allowed origins are invalid")
    try:
        captured_at = datetime.fromisoformat(str(value.get("captured_at") or ""))
    except ValueError as error:
        raise ReleaseError("container deployment evidence timestamp is invalid") from error
    if captured_at.tzinfo is None:
        raise ReleaseError("container deployment evidence timestamp lacks timezone")
    age = (datetime.now(UTC) - captured_at.astimezone(UTC)).total_seconds()
    if age < -30 or age > MAX_CONTAINER_EVIDENCE_AGE_SECONDS:
        raise ReleaseError("container deployment evidence is stale")
    return value


def promote_api_command(args: argparse.Namespace) -> int:
    values = strict_dotenv(
        args.env, required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE")
    )
    bootstrap = load_private_state(args.bootstrap_state, stage="bootstrap")
    production = load_private_state(args.production_state, stage="pages_deployment")
    smoke = _load_smoke_evidence(args.local_smoke)
    container_evidence = _load_container_evidence(args.container_evidence)
    if (
        bootstrap.get("status") != "succeeded"
        or production.get("status") != "succeeded"
        or production.get("branch") != "main"
    ):
        raise ReleaseError("bootstrap and production Pages deployment must succeed before API promotion")
    deployment = production.get("deployment")
    if not isinstance(deployment, Mapping) or deployment.get("environment") != "production":
        raise ReleaseError("API promotion requires a production Pages deployment")
    production_deployment_id = _uuid(
        deployment.get("id"), label="production Pages deployment"
    )
    production_origin = str(deployment.get("url") or "").rstrip("/")
    parsed_production = urlsplit(production_origin)
    if (
        parsed_production.scheme != "https"
        or parsed_production.hostname is None
        or not parsed_production.hostname.endswith(".openfusionlab.pages.dev")
        or parsed_production.path
        or parsed_production.query
        or parsed_production.fragment
    ):
        raise ReleaseError("production Pages deployment origin is invalid")
    if (
        smoke.get("api_origin") != "http://127.0.0.1:8000"
        or smoke.get("browser_origin") != production_origin
    ):
        raise ReleaseError(
            "API promotion requires a local exact smoke using the production Pages Origin"
        )
    if container_evidence.get("allowed_origins") != [production_origin]:
        raise ReleaseError("live API CORS is not restricted to the pre-apex production origin")
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    before, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    pages = _matching(before.get("pages") or [], name=EXPECTED_PAGES_PROJECT)
    if (
        len(pages) != 1
        or pages[0].get("canonical_deployment_id") != production_deployment_id
    ):
        raise ReleaseError("production Pages deployment is no longer canonical")
    tunnels = _matching(before.get("tunnels") or [], name=EXPECTED_TUNNEL)
    if len(tunnels) != 1:
        raise ReleaseError("Tunnel identity is not unique before API promotion")
    tunnel = tunnels[0]
    tunnel_id = _uuid(tunnel.get("id"), label="Tunnel")
    if tunnel.get("status") != "healthy":
        raise ReleaseError("Tunnel connector is not healthy; DNS promotion is forbidden")
    if _normal_tunnel_config(tunnel.get("configuration")) != EXPECTED_TUNNEL_CONFIG:
        raise ReleaseError("Tunnel ingress differs from the approved exact configuration")
    target = f"{tunnel_id}.cfargotunnel.com"
    records = [
        item for item in before.get("dns_relevant") or [] if item.get("name") == EXPECTED_API_HOST
    ]
    if len(records) > 1:
        raise ReleaseError("API DNS identity is ambiguous")
    state: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "api_promotion",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "account_id": before["account_id"],
        "zone_id": before["zone_id"],
        "tunnel_id": tunnel_id,
        "dns_created": False,
        "dns_preexisted": bool(records),
        "before_dns_records": before["dns_records"],
        "before_state_fingerprint": before["state_fingerprint"],
        "dns_target": target,
        "local_smoke_sha256": digest(smoke),
        "container_evidence_sha256": digest(container_evidence),
        "inverse": "remove_exact_created_api_cname",
    }
    _write_state(args.state_output, state)
    created = False
    if records:
        record = records[0]
        if not (
            record.get("type") == "CNAME"
            and str(record.get("content") or "").rstrip(".").lower() == target.lower()
            and record.get("proxied") is True
        ):
            raise ReleaseError("existing API DNS record differs; explicit owner decision is required")
    else:
        value = client.request(
            "POST",
            f"/zones/{before['zone_id']}/dns_records",
            body={
                "type": "CNAME",
                "name": EXPECTED_API_HOST,
                "content": target,
                "ttl": 1,
                "proxied": True,
                "comment": "Managed by OpenFusionLab OFL-DEPLOY-001",
            },
        ).result
        if not isinstance(value, Mapping):
            raise ReleaseError("API DNS creation returned invalid state")
        record = _dns_projection(value, private=True)
        created = True
        state["dns_created"] = True
        state["dns_record"] = record
        _write_state(args.state_output, state)
    after, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    pages_after = _matching(after.get("pages") or [], name=EXPECTED_PAGES_PROJECT)
    if (
        len(pages_after) != 1
        or pages_after[0].get("canonical_deployment_id")
        != production_deployment_id
    ):
        raise ReleaseError("canonical production drifted during API promotion")
    api_mutable = {(EXPECTED_API_HOST, "CNAME")}
    if _dns_except(before, api_mutable) != _dns_except(after, api_mutable):
        raise ReleaseError("unrelated DNS changed during API promotion")
    matching_after = [
        item for item in after.get("dns_relevant") or [] if item.get("name") == EXPECTED_API_HOST
    ]
    if len(matching_after) != 1:
        raise ReleaseError("API DNS read-back is not unique")
    record = matching_after[0]
    if not (
        record.get("type") == "CNAME"
        and str(record.get("content") or "").rstrip(".").lower() == target.lower()
        and record.get("proxied") is True
    ):
        raise ReleaseError("API DNS read-back postcondition failed")
    state.update({
        "status": "succeeded",
        "completed_at": datetime.now(UTC).isoformat(),
        "dns_created": created,
        "dns_record": record,
        "after_dns_records": after["dns_records"],
        "after_state_fingerprint": after["state_fingerprint"],
    })
    _write_state(args.state_output, state)
    redacted = {
        "schema_version": "1.0",
        "stage": "api_promotion",
        "status": "succeeded",
        "dns_created": created,
        "dns_record_id_sha256": identifier_digest(str(record.get("id") or "")),
        "dns_target_sha256": digest(target),
        "tunnel_id_sha256": identifier_digest(tunnel_id),
        "local_smoke_sha256": state["local_smoke_sha256"],
        "container_evidence_sha256": state["container_evidence_sha256"],
        "unrelated_dns_unchanged": True,
    }
    redacted["evidence_sha256"] = digest(redacted)
    _write_json(args.redacted_output, redacted, private=False)
    print(f"API Tunnel DNS promoted: created={created} proxied=True")
    return 0


def _complete_pages_noop_rollback(
    args: argparse.Namespace,
    source: Mapping[str, Any],
    *,
    account_id: str,
    current_id: str | None,
    target_id: str | None,
) -> int:
    rollback_state = {
        "schema_version": "1.0",
        "stage": "pages_rollback",
        "status": "succeeded",
        "started_at": datetime.now(UTC).isoformat(),
        "completed_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "branch": source["branch"],
        "from_deployment_id": current_id,
        "to_deployment_id": target_id,
        "source_state_sha256": source["state_sha256"],
        "no_external_change_observed": True,
    }
    _write_state(args.state_output, rollback_state)
    evidence = {
        "schema_version": "1.0",
        "stage": "pages_rollback",
        "status": "succeeded",
        "completed_at": rollback_state["completed_at"],
        "branch": source["branch"],
        "from_deployment_id_sha256": (
            identifier_digest(current_id) if current_id is not None else None
        ),
        "to_deployment_id_sha256": (
            identifier_digest(target_id) if target_id is not None else None
        ),
        "asset_bundle_sha256": source.get("asset_bundle_sha256"),
        "no_external_change_observed": True,
    }
    evidence["evidence_sha256"] = digest(evidence)
    _write_json(args.redacted_output, evidence, private=False)
    print("Pages deployment rollback found no external change")
    return 0


def rollback_pages_command(args: argparse.Namespace) -> int:
    values = strict_dotenv(
        args.env, required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE")
    )
    state = load_private_state(args.deployment_state, stage="pages_deployment")
    if state.get("status") not in {"applying", "succeeded"} or state.get("branch") not in {
        "main",
        "m14-preview",
    }:
        raise ReleaseError("task Pages deployment state cannot be rolled back")
    current = state.get("deployment")
    prior = state.get("prior_successful_production")
    account_id = str(state.get("account_id") or "")
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    deployments = _pages_deployments(client, account_id)
    if not isinstance(current, Mapping):
        before_values = state.get("before_deployments")
        before_ids = {
            str(item.get("id") or "")
            for item in before_values or []
            if isinstance(item, Mapping)
        }
        candidates = [
            item
            for item in deployments
            if str(item.get("id") or "") not in before_ids
            and _deployment_projection(item, private=True).get("branch")
            == state.get("branch")
            and _deployment_projection(item, private=True).get("commit_hash")
            == state.get("git_commit")
        ]
        if len(candidates) > 1:
            raise ReleaseError("Pages recovery deployment identity is ambiguous")
        current = (
            _deployment_projection(candidates[0], private=True) if candidates else None
        )
    current_id = (
        _uuid(current.get("id"), label="current Pages deployment")
        if isinstance(current, Mapping)
        else None
    )
    target_id = (
        _uuid(prior.get("id"), label="prior Pages deployment")
        if isinstance(prior, Mapping)
        else None
    )
    if current_id is None:
        return _complete_pages_noop_rollback(
            args,
            state,
            account_id=account_id,
            current_id=None,
            target_id=target_id,
        )
    live = [item for item in deployments if str(item.get("id") or "") == current_id]
    if not live and state["branch"] == "m14-preview":
        return _complete_pages_noop_rollback(
            args,
            state,
            account_id=account_id,
            current_id=current_id,
            target_id=target_id,
        )
    if len(live) != 1:
        raise ReleaseError("Pages deployment drifted; rollback is forbidden")
    live_projection = _deployment_projection(live[0], private=True)
    for key in ("id", "branch", "commit_hash", "environment"):
        if live_projection.get(key) != current.get(key):
            raise ReleaseError("Pages deployment identity drifted; rollback is forbidden")
    rollback_state: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "pages_rollback",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "branch": state["branch"],
        "from_deployment_id": current_id,
        "to_deployment_id": target_id,
        "source_state_sha256": state["state_sha256"],
    }
    _write_state(args.state_output, rollback_state)
    if state["branch"] == "m14-preview":
        client.request(
            "DELETE",
            f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/deployments/{current_id}",
        )
        remaining = _pages_deployments(client, account_id)
        if any(str(item.get("id") or "") == current_id for item in remaining):
            raise ReleaseError("Pages preview rollback postcondition failed")
        restored = None
    else:
        if target_id is None:
            raise ReleaseError(
                "first production deployment must be reversed with rollback-bootstrap"
            )
        project = client.request(
            "GET", f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}"
        ).result
        if not isinstance(project, Mapping):
            raise ReleaseError("Pages project read-back returned invalid state")
        projection = _page_projection(project)
        canonical_id = projection.get("canonical_deployment_id")
        if canonical_id == target_id:
            restored = projection
        elif canonical_id != current_id and state.get("status") == "applying":
            client.request(
                "DELETE",
                f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/deployments/{current_id}",
            )
            remaining = _pages_deployments(client, account_id)
            if any(str(item.get("id") or "") == current_id for item in remaining):
                raise ReleaseError("unpromoted Pages deployment rollback failed")
            restored = projection
        elif canonical_id != current_id:
            raise ReleaseError("Pages production deployment drifted; rollback is forbidden")
        else:
            result = client.request(
                "POST",
                f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/deployments/{target_id}/rollback",
                body={},
            ).result
            if not isinstance(result, Mapping):
                raise ReleaseError("Pages rollback returned invalid state")
            deadline = time.monotonic() + args.timeout_seconds
            restored = None
            while time.monotonic() < deadline:
                project = client.request(
                    "GET", f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}"
                ).result
                if isinstance(project, Mapping):
                    restored = _page_projection(project)
                    if restored.get("canonical_deployment_id") == target_id:
                        break
                time.sleep(2)
            if restored is None or restored.get("canonical_deployment_id") != target_id:
                raise ReleaseError("Pages rollback postcondition was not observed")
    rollback_state.update(
        {
            "status": "succeeded",
            "completed_at": datetime.now(UTC).isoformat(),
            "restored_project": restored,
        }
    )
    _write_state(args.state_output, rollback_state)
    evidence = {
        "schema_version": "1.0",
        "stage": "pages_rollback",
        "status": "succeeded",
        "completed_at": datetime.now(UTC).isoformat(),
        "branch": state["branch"],
        "from_deployment_id_sha256": identifier_digest(current_id),
        "to_deployment_id_sha256": (
            identifier_digest(target_id) if target_id is not None else None
        ),
        "asset_bundle_sha256": (
            prior.get("asset_bundle_sha256", state.get("asset_bundle_sha256"))
            if isinstance(prior, Mapping)
            else state.get("asset_bundle_sha256")
        ),
    }
    evidence["evidence_sha256"] = digest(evidence)
    _write_json(args.redacted_output, evidence, private=False)
    print("Pages production rollback succeeded")
    return 0


def rollback_api_command(args: argparse.Namespace) -> int:
    values = strict_dotenv(
        args.env, required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE")
    )
    state = load_private_state(args.promotion_state, stage="api_promotion")
    if state.get("status") not in {"applying", "succeeded"}:
        raise ReleaseError("API promotion state cannot be rolled back")
    task_owned = state.get("dns_preexisted") is False or state.get("dns_created") is True
    if not task_owned:
        raise ReleaseError("API DNS predated this task and cannot be removed automatically")
    expected = state.get("dns_record")
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    before, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    matching = [
        item for item in before.get("dns_relevant") or [] if item.get("name") == EXPECTED_API_HOST
    ]
    if len(matching) > 1:
        raise ReleaseError("API DNS drifted; automatic rollback is forbidden")
    if matching:
        live_record = matching[0]
        if isinstance(expected, Mapping):
            if live_record != dict(expected):
                raise ReleaseError("API DNS drifted; automatic rollback is forbidden")
        else:
            target = str(state.get("dns_target") or "").rstrip(".").lower()
            if not (
                live_record.get("type") == "CNAME"
                and str(live_record.get("content") or "").rstrip(".").lower()
                == target
                and live_record.get("proxied") is True
            ):
                raise ReleaseError("API DNS recovery ownership is not exact")
        expected = live_record
        record_id = str(live_record.get("id") or "")
        if not record_id:
            raise ReleaseError("API promotion state omitted DNS identity")
    else:
        expected = None
        record_id = ""
    baseline_records = state.get("after_dns_records")
    if not isinstance(baseline_records, list):
        baseline_records = state.get("before_dns_records")
    expected_after = {"dns_records": baseline_records}
    if _dns_except(before, {(EXPECTED_API_HOST, "CNAME")}) != _dns_except(
        expected_after, {(EXPECTED_API_HOST, "CNAME")}
    ):
        raise ReleaseError("unrelated DNS drifted after API promotion")
    rollback_state: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "api_rollback",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "zone_id": before["zone_id"],
        "record": dict(expected) if isinstance(expected, Mapping) else None,
        "before_dns_records": before["dns_records"],
        "source_state_sha256": state["state_sha256"],
    }
    _write_state(args.state_output, rollback_state)
    if record_id:
        client.request("DELETE", f"/zones/{before['zone_id']}/dns_records/{record_id}")
        after, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    else:
        after = before
    if any(item.get("name") == EXPECTED_API_HOST for item in after.get("dns_relevant") or []):
        raise ReleaseError("API DNS rollback postcondition failed")
    if _dns_except(before, {(EXPECTED_API_HOST, "CNAME")}) != _dns_except(
        after, {(EXPECTED_API_HOST, "CNAME")}
    ):
        raise ReleaseError("unrelated DNS changed during API rollback")
    rollback_state.update(
        {
            "status": "succeeded",
            "completed_at": datetime.now(UTC).isoformat(),
            "after_dns_records": after["dns_records"],
        }
    )
    _write_state(args.state_output, rollback_state)
    evidence = {
        "schema_version": "1.0",
        "stage": "api_rollback",
        "status": "succeeded",
        "completed_at": datetime.now(UTC).isoformat(),
        "removed_record_id_sha256": identifier_digest(record_id) if record_id else None,
        "unrelated_dns_unchanged": True,
    }
    evidence["evidence_sha256"] = digest(evidence)
    _write_json(args.redacted_output, evidence, private=False)
    print("API Tunnel DNS rollback succeeded")
    return 0


def rollback_domain_command(args: argparse.Namespace) -> int:
    values = strict_dotenv(
        args.env, required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE")
    )
    state = load_private_state(args.domain_state, stage="pages_domain")
    if state.get("status") not in {"applying", "succeeded"}:
        raise ReleaseError("Pages domain state cannot be rolled back")
    task_owned = state.get("domain_preexisted") is False or state.get("domain_created") is True
    if not task_owned:
        raise ReleaseError("Pages domain was not created by this task")
    expected_record = state.get("apex_record")
    account_id = str(state.get("account_id") or "")
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    before, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    domains = client.list_all(
        f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains"
    )
    matching = [
        item
        for item in domains
        if isinstance(item, Mapping) and item.get("name") == EXPECTED_ZONE
    ]
    if len(matching) > 1:
        raise ReleaseError("Pages domain drifted; automatic rollback is forbidden")
    apex = _apex_address_records(before)
    if len(apex) > 1:
        raise ReleaseError("Pages apex CNAME drifted; automatic rollback is forbidden")
    if apex:
        live_record = apex[0]
        if isinstance(expected_record, Mapping):
            if dict(live_record) != dict(expected_record):
                raise ReleaseError("Pages apex CNAME drifted; automatic rollback is forbidden")
        elif not (
            str(live_record.get("type") or "").upper() == "CNAME"
            and str(live_record.get("content") or "").rstrip(".").lower()
            == EXPECTED_PAGES_HOST
            and live_record.get("proxied") is True
        ):
            raise ReleaseError("Pages apex recovery ownership is not exact")
        expected_record = live_record
        record_id = str(live_record.get("id") or "")
        if not record_id:
            raise ReleaseError("Pages apex record identity is missing")
    else:
        expected_record = None
        record_id = ""
    baseline_records = state.get("after_dns_records")
    if not isinstance(baseline_records, list):
        baseline_records = state.get("before_dns_records")
    expected_after = {"dns_records": baseline_records}
    if _dns_except(before, {(EXPECTED_ZONE, "CNAME")}) != _dns_except(
        expected_after, {(EXPECTED_ZONE, "CNAME")}
    ):
        raise ReleaseError("unrelated DNS drifted after Pages domain association")
    rollback_state: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "domain_rollback",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "zone_id": before["zone_id"],
        "record": dict(expected_record) if isinstance(expected_record, Mapping) else None,
        "source_state_sha256": state["state_sha256"],
        "dns_removed": False,
        "domain_removed": False,
    }
    _write_state(args.state_output, rollback_state)
    if record_id:
        client.request("DELETE", f"/zones/{before['zone_id']}/dns_records/{record_id}")
        rollback_state["dns_removed"] = True
        _write_state(args.state_output, rollback_state)
    if matching:
        client.request(
            "DELETE",
            f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains/{EXPECTED_ZONE}",
        )
        rollback_state["domain_removed"] = True
        _write_state(args.state_output, rollback_state)
    if record_id or matching:
        after, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    else:
        after = before
    domains_after = client.list_all(
        f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains"
    )
    if any(
        isinstance(item, Mapping) and item.get("name") == EXPECTED_ZONE
        for item in domains_after
    ) or _apex_address_records(after):
        raise ReleaseError("Pages domain rollback postcondition failed")
    if _dns_except(before, {(EXPECTED_ZONE, "CNAME")}) != _dns_except(
        after, {(EXPECTED_ZONE, "CNAME")}
    ):
        raise ReleaseError("unrelated DNS changed during Pages domain rollback")
    rollback_state.update(
        {
            "status": "succeeded",
            "completed_at": datetime.now(UTC).isoformat(),
        }
    )
    _write_state(args.state_output, rollback_state)
    evidence = {
        "schema_version": "1.0",
        "stage": "domain_rollback",
        "status": "succeeded",
        "completed_at": rollback_state["completed_at"],
        "record_id_sha256": identifier_digest(record_id) if record_id else None,
        "unrelated_dns_unchanged": True,
    }
    evidence["evidence_sha256"] = digest(evidence)
    _write_json(args.redacted_output, evidence, private=False)
    print("Pages custom domain rollback succeeded")
    return 0


def _prior_tunnel_config_body(value: Mapping[str, Any]) -> dict[str, Any]:
    config = value.get("config") if "config" in value else value
    if not isinstance(config, Mapping):
        raise ReleaseError("prior Tunnel configuration is invalid")
    return {"config": dict(config)}


def _same_tunnel_configuration(left: Any, right: Any) -> bool:
    if not isinstance(left, Mapping) or not isinstance(right, Mapping):
        return False
    return _prior_tunnel_config_body(left) == _prior_tunnel_config_body(right)


def rollback_bootstrap_command(args: argparse.Namespace) -> int:
    values = strict_dotenv(
        args.env, required=("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ZONE")
    )
    state = load_private_state(args.bootstrap_state, stage="bootstrap")
    if state.get("status") not in {"applying", "succeeded"}:
        raise ReleaseError("bootstrap state cannot be rolled back")
    client = CloudflareClient(values["CLOUDFLARE_API_TOKEN"])
    before, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    if any(
        item.get("name") in {EXPECTED_API_HOST, EXPECTED_ZONE}
        and str(item.get("type") or "").upper() in {"A", "AAAA", "CNAME"}
        for item in before.get("dns_records") or []
    ):
        raise ReleaseError("public DNS must be rolled back before bootstrap resources")
    account_id = str(state.get("account_id") or "")
    pages = _matching(before.get("pages") or [], name=EXPECTED_PAGES_PROJECT)
    tunnels = _matching(before.get("tunnels") or [], name=EXPECTED_TUNNEL)
    pages_was_new = state.get("pages_preexisted") is False
    tunnel_was_new = state.get("tunnel_preexisted") is False
    if len(tunnels) > 1:
        raise ReleaseError("Tunnel drifted; bootstrap rollback is forbidden")
    if tunnels:
        live_tunnel_id = _uuid(tunnels[0].get("id"), label="Tunnel")
        recorded_tunnel_id = state.get("tunnel_id")
        if recorded_tunnel_id not in (None, "") and _uuid(
            recorded_tunnel_id, label="Tunnel"
        ) != live_tunnel_id:
            raise ReleaseError("Tunnel drifted; bootstrap rollback is forbidden")
        tunnel_id = live_tunnel_id
    else:
        tunnel_id = (
            _uuid(state.get("tunnel_id"), label="Tunnel")
            if state.get("tunnel_id")
            else None
        )
    if not tunnel_was_new and len(tunnels) != 1:
        raise ReleaseError("pre-existing Tunnel is missing")
    if pages_was_new and pages:
        if len(pages) != 1 or not (
            pages[0].get("production_branch") == "main"
            and pages[0].get("source_type") is None
        ):
            raise ReleaseError("Pages project drifted; bootstrap rollback is forbidden")
        domains = client.list_all(
            f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}/domains"
        )
        if any(
            isinstance(item, Mapping) and item.get("name") == EXPECTED_ZONE
            for item in domains
        ):
            raise ReleaseError("Pages custom domain must be rolled back first")
    elif not pages_was_new and len(pages) != 1:
        raise ReleaseError("pre-existing Pages project is no longer unique")
    rollback_state: dict[str, Any] = {
        "schema_version": "1.0",
        "stage": "bootstrap_rollback",
        "status": "applying",
        "started_at": datetime.now(UTC).isoformat(),
        "account_id": account_id,
        "tunnel_id": tunnel_id,
        "source_state_sha256": state["state_sha256"],
        "tunnel_restored": False,
        "tunnel_deleted": False,
        "pages_deleted": False,
    }
    _write_state(args.state_output, rollback_state)
    if tunnel_was_new and tunnels:
        if tunnels[0].get("status") == "healthy":
            raise ReleaseError("stop the Tunnel connector before bootstrap rollback")
        assert tunnel_id is not None
        client.request(
            "DELETE",
            f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}",
        )
        rollback_state["tunnel_deleted"] = True
        _write_state(args.state_output, rollback_state)
    elif not tunnel_was_new:
        prior = state.get("prior_tunnel_configuration")
        if not isinstance(prior, Mapping):
            raise ReleaseError("prior Tunnel configuration is unavailable")
        current_configuration = tunnels[0].get("configuration")
        already_prior = _same_tunnel_configuration(current_configuration, prior)
        at_task_target = (
            _normal_tunnel_config(current_configuration) == EXPECTED_TUNNEL_CONFIG
        )
        recorded_change = state.get("tunnel_config_changed") is True
        inferred_interrupted_change = (
            state.get("status") == "applying" and at_task_target and not already_prior
        )
        if recorded_change or inferred_interrupted_change:
            if not already_prior:
                if not at_task_target:
                    raise ReleaseError(
                        "Tunnel ingress drifted; bootstrap rollback is forbidden"
                    )
                result = client.request(
                    "PUT",
                    f"/accounts/{account_id}/cfd_tunnel/{tunnel_id}/configurations",
                    body=_prior_tunnel_config_body(prior),
                ).result
                if not isinstance(result, Mapping) or not _same_tunnel_configuration(
                    result, prior
                ):
                    raise ReleaseError("prior Tunnel ingress restore failed")
                rollback_state["tunnel_restored"] = True
                _write_state(args.state_output, rollback_state)
        elif not already_prior:
            raise ReleaseError("pre-existing Tunnel ingress drifted before rollback")
    if pages_was_new and pages:
        client.request(
            "DELETE",
            f"/accounts/{account_id}/pages/projects/{EXPECTED_PAGES_PROJECT}",
        )
        rollback_state["pages_deleted"] = True
        _write_state(args.state_output, rollback_state)
    after, _ = collect_inventory(client, values["CLOUDFLARE_ZONE"])
    pages_after = _matching(after.get("pages") or [], name=EXPECTED_PAGES_PROJECT)
    tunnels_after = _matching(after.get("tunnels") or [], name=EXPECTED_TUNNEL)
    if pages_was_new and pages_after:
        raise ReleaseError("Pages project deletion postcondition failed")
    if tunnel_was_new and tunnels_after:
        raise ReleaseError("Tunnel deletion postcondition failed")
    if not tunnel_was_new:
        if len(tunnels_after) != 1:
            raise ReleaseError("pre-existing Tunnel disappeared during rollback")
        prior = state.get("prior_tunnel_configuration")
        if not isinstance(prior, Mapping) or not _same_tunnel_configuration(
            tunnels_after[0].get("configuration"), prior
        ):
            raise ReleaseError("Tunnel configuration restore postcondition failed")
    if before.get("dns_records") != after.get("dns_records"):
        raise ReleaseError("DNS changed during bootstrap rollback")
    rollback_state.update(
        {
            "status": "succeeded",
            "completed_at": datetime.now(UTC).isoformat(),
            "tunnel_token_revoked": tunnel_was_new and bool(tunnels),
        }
    )
    _write_state(args.state_output, rollback_state)
    evidence = {
        "schema_version": "1.0",
        "stage": "bootstrap_rollback",
        "status": "succeeded",
        "completed_at": rollback_state["completed_at"],
        "pages_deleted": rollback_state["pages_deleted"],
        "tunnel_deleted": rollback_state["tunnel_deleted"],
        "tunnel_restored": rollback_state["tunnel_restored"],
        "tunnel_token_revoked": rollback_state["tunnel_token_revoked"],
        "dns_unchanged": True,
    }
    evidence["evidence_sha256"] = digest(evidence)
    _write_json(args.redacted_output, evidence, private=False)
    print("Cloudflare bootstrap rollback succeeded")
    return 0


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
    assets = commands.add_parser("assets")
    assets.add_argument("--root", type=Path, required=True)
    assets.add_argument("--output", type=Path, required=True)
    assets.set_defaults(handler=assets_command)
    verify_assets = commands.add_parser("verify-assets")
    verify_assets.add_argument("--root", type=Path, required=True)
    verify_assets.add_argument("--manifest", type=Path, required=True)
    verify_assets.set_defaults(handler=verify_assets_command)
    bootstrap = commands.add_parser("bootstrap")
    bootstrap.add_argument("--env", type=Path, default=Path(".env"))
    bootstrap.add_argument("--private-snapshot", type=Path, required=True)
    bootstrap.add_argument("--plan", type=Path, required=True)
    bootstrap.add_argument("--state-output", type=Path, required=True)
    bootstrap.add_argument("--redacted-output", type=Path, required=True)
    bootstrap.add_argument("--tunnel-token-file", type=Path, required=True)
    bootstrap.set_defaults(handler=bootstrap_command)
    deploy_pages = commands.add_parser("deploy-pages")
    deploy_pages.add_argument("--env", type=Path, default=Path(".env"))
    deploy_pages.add_argument("--bootstrap-state", type=Path, required=True)
    deploy_pages.add_argument("--root", type=Path, required=True)
    deploy_pages.add_argument("--asset-manifest", type=Path, required=True)
    deploy_pages.add_argument("--branch", required=True)
    deploy_pages.add_argument(
        "--wrangler",
        type=Path,
        default=Path("deployment/node_modules/.bin/wrangler"),
    )
    deploy_pages.add_argument("--xdg-config-home", type=Path, required=True)
    deploy_pages.add_argument("--state-output", type=Path, required=True)
    deploy_pages.add_argument("--redacted-output", type=Path, required=True)
    deploy_pages.add_argument("--timeout-seconds", type=int, default=900)
    deploy_pages.add_argument("--verify-timeout-seconds", type=int, default=180)
    deploy_pages.set_defaults(handler=deploy_pages_command)
    domain = commands.add_parser("associate-domain")
    domain.add_argument("--env", type=Path, default=Path(".env"))
    domain.add_argument("--bootstrap-state", type=Path, required=True)
    domain.add_argument("--production-state", type=Path, required=True)
    domain.add_argument("--pre-apex-remote", type=Path, required=True)
    domain.add_argument("--pre-apex-smoke", type=Path, required=True)
    domain.add_argument("--state-output", type=Path, required=True)
    domain.add_argument("--redacted-output", type=Path, required=True)
    domain.add_argument("--timeout-seconds", type=int, default=600)
    domain.set_defaults(handler=associate_domain_command)
    promote_api = commands.add_parser("promote-api")
    promote_api.add_argument("--env", type=Path, default=Path(".env"))
    promote_api.add_argument("--bootstrap-state", type=Path, required=True)
    promote_api.add_argument("--production-state", type=Path, required=True)
    promote_api.add_argument("--local-smoke", type=Path, required=True)
    promote_api.add_argument("--container-evidence", type=Path, required=True)
    promote_api.add_argument("--state-output", type=Path, required=True)
    promote_api.add_argument("--redacted-output", type=Path, required=True)
    promote_api.set_defaults(handler=promote_api_command)
    rollback_pages = commands.add_parser("rollback-pages")
    rollback_pages.add_argument("--env", type=Path, default=Path(".env"))
    rollback_pages.add_argument("--deployment-state", type=Path, required=True)
    rollback_pages.add_argument("--state-output", type=Path, required=True)
    rollback_pages.add_argument("--redacted-output", type=Path, required=True)
    rollback_pages.add_argument("--timeout-seconds", type=int, default=180)
    rollback_pages.set_defaults(handler=rollback_pages_command)
    rollback_api = commands.add_parser("rollback-api")
    rollback_api.add_argument("--env", type=Path, default=Path(".env"))
    rollback_api.add_argument("--promotion-state", type=Path, required=True)
    rollback_api.add_argument("--state-output", type=Path, required=True)
    rollback_api.add_argument("--redacted-output", type=Path, required=True)
    rollback_api.set_defaults(handler=rollback_api_command)
    rollback_domain = commands.add_parser("rollback-domain")
    rollback_domain.add_argument("--env", type=Path, default=Path(".env"))
    rollback_domain.add_argument("--domain-state", type=Path, required=True)
    rollback_domain.add_argument("--state-output", type=Path, required=True)
    rollback_domain.add_argument("--redacted-output", type=Path, required=True)
    rollback_domain.set_defaults(handler=rollback_domain_command)
    rollback_bootstrap = commands.add_parser("rollback-bootstrap")
    rollback_bootstrap.add_argument("--env", type=Path, default=Path(".env"))
    rollback_bootstrap.add_argument("--bootstrap-state", type=Path, required=True)
    rollback_bootstrap.add_argument("--state-output", type=Path, required=True)
    rollback_bootstrap.add_argument("--redacted-output", type=Path, required=True)
    rollback_bootstrap.set_defaults(handler=rollback_bootstrap_command)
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
