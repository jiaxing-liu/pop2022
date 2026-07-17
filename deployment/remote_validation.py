"""Independent HTTPS validation for a deployed Pages bundle and API readiness."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path, PurePosixPath
import ssl
import time
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


MAX_RESPONSE_BYTES = 32 * 1024 * 1024
CONTROL_FILES = frozenset({"_headers", "_redirects"})
ASSET_PROPAGATION_ATTEMPTS = 8
ASSET_PROPAGATION_INTERVAL_SECONDS = 2.0


class RemoteValidationError(RuntimeError):
    pass


def canonical_digest(value: Any) -> str:
    data = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def exact_https_origin(value: str, *, allow_pages_preview: bool) -> str:
    parsed = urlsplit(value.rstrip("/"))
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
    ):
        raise RemoteValidationError("remote origin must be an exact HTTPS origin")
    host = parsed.hostname.lower()
    if allow_pages_preview:
        if host != "openfusionlab.pages.dev" and not host.endswith(
            ".openfusionlab.pages.dev"
        ):
            raise RemoteValidationError("preview origin is outside the Pages project")
    elif host != "equilibrium.openfusionlab.com":
        raise RemoteValidationError(
            "production origin must be equilibrium.openfusionlab.com"
        )
    return f"https://{host}"


def exact_api_origin(value: str) -> str:
    parsed = urlsplit(value.rstrip("/"))
    if (
        parsed.scheme != "https"
        or parsed.hostname != "api.openfusionlab.com"
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
    ):
        raise RemoteValidationError("API origin must be api.openfusionlab.com")
    return "https://api.openfusionlab.com"


def fetch(
    url: str,
    *,
    origin: str | None = None,
    method: str = "GET",
    request_headers: Mapping[str, str] | None = None,
    timeout_seconds: float = 30.0,
) -> tuple[bytes, dict[str, str], int, str]:
    headers = {"Accept": "*/*", "User-Agent": "OpenFusionLab-Remote-Validation/1.0"}
    if origin is not None:
        headers["Origin"] = origin
    for name, value in (request_headers or {}).items():
        if "\r" in name or "\n" in name or "\r" in value or "\n" in value:
            raise RemoteValidationError("remote request header is invalid")
        headers[name] = value
    request = Request(url, headers=headers, method=method.upper())
    try:
        with urlopen(
            request, timeout=timeout_seconds, context=ssl.create_default_context()
        ) as response:
            length = response.headers.get("Content-Length")
            if length is not None and int(length) > MAX_RESPONSE_BYTES:
                raise RemoteValidationError("remote response exceeds validation limit")
            data = response.read(MAX_RESPONSE_BYTES + 1)
            response_headers = {key.lower(): value for key, value in response.headers.items()}
            status = response.status
            final_url = response.url
    except HTTPError as error:
        raise RemoteValidationError(f"remote request returned HTTP {error.code}") from None
    except (URLError, TimeoutError, OSError) as error:
        raise RemoteValidationError("remote request was unreachable") from error
    if len(data) > MAX_RESPONSE_BYTES:
        raise RemoteValidationError("remote response exceeds validation limit")
    return data, response_headers, status, final_url


def validate_protected_preflight(
    headers: Mapping[str, str], *, status: int, origin: str
) -> None:
    if status != 204:
        raise RemoteValidationError("protected API preflight returned non-success")
    if headers.get("access-control-allow-origin") != origin:
        raise RemoteValidationError("protected API CORS origin differs from the client")
    if headers.get("access-control-allow-credentials", "").lower() != "true":
        raise RemoteValidationError("protected API credentialed CORS is missing")
    methods = {
        item.strip().upper()
        for item in headers.get("access-control-allow-methods", "").split(",")
        if item.strip()
    }
    allowed_headers = {
        item.strip().lower()
        for item in headers.get("access-control-allow-headers", "").split(",")
        if item.strip()
    }
    vary = {
        item.strip().lower()
        for item in headers.get("vary", "").split(",")
        if item.strip()
    }
    if "GET" not in methods or "x-csrf-token" not in allowed_headers or "origin" not in vary:
        raise RemoteValidationError("protected API preflight policy is incomplete")


def validate_static_headers(
    headers: Mapping[str, str], *, preview: bool, asset: bool = False
) -> None:
    required = {
        "content-security-policy",
        "cross-origin-opener-policy",
        "cross-origin-resource-policy",
        "x-frame-options",
        "x-content-type-options",
        "referrer-policy",
        "permissions-policy",
    }
    missing = sorted(required - set(headers))
    if missing:
        raise RemoteValidationError(f"static response omitted security headers: {','.join(missing)}")
    csp = headers["content-security-policy"]
    if (
        "unsafe-inline" in csp
        or "unsafe-eval" in csp
        or "connect-src 'self' https://api.openfusionlab.com" not in csp
        or "frame-ancestors 'none'" not in csp
    ):
        raise RemoteValidationError("deployed CSP differs from the accepted policy")
    if headers["x-frame-options"].upper() != "DENY":
        raise RemoteValidationError("deployed clickjacking policy is invalid")
    if headers["x-content-type-options"].lower() != "nosniff":
        raise RemoteValidationError("deployed MIME policy is invalid")
    cache = headers.get("cache-control", "").lower()
    if asset:
        if "immutable" not in cache or "max-age=31556952" not in cache:
            raise RemoteValidationError("hashed asset cache policy is not immutable")
    elif "immutable" in cache:
        raise RemoteValidationError("HTML/control response must not be immutable-cached")
    elif "no-transform" not in cache:
        raise RemoteValidationError(
            "HTML/control response permits edge content transformation"
        )
    if preview:
        if "noindex" not in headers.get("x-robots-tag", "").lower():
            raise RemoteValidationError("Pages preview is indexable")
    elif "max-age=31536000" not in headers.get("strict-transport-security", "").lower():
        raise RemoteValidationError("production HSTS policy is missing")


def load_manifest(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise RemoteValidationError("cannot read frozen asset manifest") from error
    if not isinstance(value, dict) or value.get("format_version") != "1.0":
        raise RemoteValidationError("asset manifest schema is invalid")
    files = value.get("files")
    if not isinstance(files, list) or value.get("file_count") != len(files):
        raise RemoteValidationError("asset manifest file count is invalid")
    identity = {key: item for key, item in value.items() if key != "bundle_sha256"}
    if value.get("bundle_sha256") != canonical_digest(identity):
        raise RemoteValidationError("asset manifest bundle identity is invalid")
    return value


def validate_remote(
    *,
    static_origin: str,
    api_origin: str,
    asset_manifest: Path,
    preview: bool,
    static_only: bool = False,
) -> dict[str, Any]:
    static = exact_https_origin(static_origin, allow_pages_preview=preview)
    api = None if static_only else exact_api_origin(api_origin)
    manifest = load_manifest(asset_manifest)
    index_descriptor = next(
        (item for item in manifest["files"] if item.get("relative_path") == "index.html"),
        None,
    )
    if not isinstance(index_descriptor, dict):
        raise RemoteValidationError("asset manifest omitted index.html")
    root_url = static + "/"
    index, headers, status, final_url = fetch(root_url)
    if status != 200 or final_url != root_url:
        raise RemoteValidationError("static root status or redirect target is invalid")
    validate_static_headers(headers, preview=preview)
    if (
        len(index) != index_descriptor.get("size_bytes")
        or hashlib.sha256(index).hexdigest() != index_descriptor.get("sha256")
    ):
        raise RemoteValidationError("deployed index differs from the frozen bundle")
    explorer_url = static + "/explorer"
    explorer, explorer_headers, explorer_status, explorer_final = fetch(explorer_url)
    if explorer_status != 200 or explorer_final != explorer_url or explorer != index:
        raise RemoteValidationError("Pages SPA fallback differs from index.html")
    validate_static_headers(explorer_headers, preview=preview)

    verified = 0
    for descriptor in manifest["files"]:
        relative = descriptor.get("relative_path")
        if not isinstance(relative, str):
            raise RemoteValidationError("asset descriptor path is invalid")
        pure = PurePosixPath(relative)
        if pure.is_absolute() or ".." in pure.parts or pure.as_posix() != relative:
            raise RemoteValidationError("asset descriptor path is unsafe")
        if relative in CONTROL_FILES or relative == "index.html":
            continue
        item_url = static + "/" + quote(relative, safe="/")
        probe_matched = False
        for attempt in range(ASSET_PROPAGATION_ATTEMPTS):
            probe_url = (
                f"{item_url}?ofl-propagation="
                f"{manifest['bundle_sha256'][:16]}-{attempt}"
            )
            probe_data, _, probe_status, probe_final = fetch(
                probe_url,
                request_headers={"Cache-Control": "no-cache"},
            )
            if probe_status != 200 or probe_final != probe_url:
                raise RemoteValidationError(
                    "deployed asset propagation probe redirected or failed"
                )
            if (
                len(probe_data) == descriptor.get("size_bytes")
                and hashlib.sha256(probe_data).hexdigest()
                == descriptor.get("sha256")
            ):
                probe_matched = True
                break
            if attempt + 1 < ASSET_PROPAGATION_ATTEMPTS:
                time.sleep(ASSET_PROPAGATION_INTERVAL_SECONDS)
        if not probe_matched:
            raise RemoteValidationError(
                f"deployed asset did not propagate before validation: {relative}"
            )
        data, item_headers, item_status, item_final = fetch(item_url)
        if item_status != 200 or item_final != item_url:
            raise RemoteValidationError("deployed asset returned non-success")
        if (
            len(data) != descriptor.get("size_bytes")
            or hashlib.sha256(data).hexdigest() != descriptor.get("sha256")
        ):
            raise RemoteValidationError(f"deployed asset hash mismatch: {relative}")
        if relative.startswith("assets/"):
            validate_static_headers(item_headers, preview=preview, asset=True)
        verified += 1

    readiness = None
    if api is not None:
        readiness_data, _, api_status, api_final = fetch(api + "/health/ready")
        if api_status != 200 or api_final != api + "/health/ready":
            raise RemoteValidationError("API readiness status or redirect is invalid")
        try:
            readiness = json.loads(readiness_data)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise RemoteValidationError("API readiness returned invalid JSON") from error
        if (
            not isinstance(readiness, dict)
            or readiness.get("status") != "ready"
            or not all((readiness.get("components") or {}).values())
        ):
            raise RemoteValidationError("API readiness components are incomplete")
        preflight_url = api + "/v1/capabilities"
        _, cors_headers, cors_status, cors_final = fetch(
            preflight_url,
            origin=static,
            method="OPTIONS",
            request_headers={
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "x-csrf-token",
            },
        )
        if cors_final != preflight_url:
            raise RemoteValidationError("protected API preflight redirected")
        validate_protected_preflight(cors_headers, status=cors_status, origin=static)
    evidence = {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "static_origin": static,
        "api_origin": api,
        "preview": preview,
        "static_only": static_only,
        "asset_bundle_sha256": manifest["bundle_sha256"],
        "remote_asset_count": verified,
        "index_sha256": hashlib.sha256(index).hexdigest(),
        "spa_fallback": True,
        "asset_propagation_probe": True,
        "security_headers": True,
        "cors": None if readiness is None else True,
        "readiness": None if readiness is None else readiness.get("components"),
        "service_version": None if readiness is None else readiness.get("service_version"),
        "kernel_version": None if readiness is None else readiness.get("kernel_version"),
        "success": True,
    }
    evidence["evidence_sha256"] = canonical_digest(evidence)
    return evidence


def write_evidence(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static-origin", required=True)
    parser.add_argument("--api-origin", default="https://api.openfusionlab.com")
    parser.add_argument("--asset-manifest", type=Path, required=True)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--static-only", action="store_true")
    parser.add_argument("--evidence", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        evidence = validate_remote(
            static_origin=args.static_origin,
            api_origin=args.api_origin,
            asset_manifest=args.asset_manifest,
            preview=args.preview,
            static_only=args.static_only,
        )
        write_evidence(args.evidence, evidence)
    except RemoteValidationError as error:
        print(f"remote deployment validation failed: {error}")
        return 1
    print(
        "remote deployment validation passed: "
        f"assets={evidence['remote_asset_count']} kernel={evidence['kernel_version']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
