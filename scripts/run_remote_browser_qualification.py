#!/usr/bin/env python3
"""Run the live Pages/browser acceptance without exposing owner credentials."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from getpass import getpass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Mapping
import uuid
from urllib.parse import urlsplit

from deployment.cloudflare_release import ReleaseError, digest, strict_dotenv


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
MODES = frozenset({"preview", "production", "outage"})


class RemoteBrowserError(RuntimeError):
    pass


def loopback_proxy(value: str) -> str:
    """Accept only an unauthenticated process-local HTTP CONNECT proxy."""

    parsed = urlsplit(value.strip())
    try:
        port = parsed.port
    except ValueError as error:
        raise RemoteBrowserError(
            "remote browser proxy must be an exact loopback HTTP origin"
        ) from error
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost"}
        or port is None
        or parsed.path not in {"", "/"}
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
    ):
        raise RemoteBrowserError("remote browser proxy must be an exact loopback HTTP origin")
    return f"http://{parsed.hostname}:{port}"


def exact_remote_origin(value: str, *, mode: str) -> str:
    if mode not in MODES:
        raise RemoteBrowserError("remote browser mode is invalid")
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.port not in (None, 443)
        or parsed.path
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
    ):
        raise RemoteBrowserError("remote browser origin must be exact HTTPS")
    host = parsed.hostname.lower()
    preview = host == "openfusionlab.pages.dev" or host.endswith(
        ".openfusionlab.pages.dev"
    )
    if (mode == "preview" and not preview) or (
        mode != "preview" and host != "equilibrium.openfusionlab.com"
    ):
        raise RemoteBrowserError("remote browser origin is outside the accepted host")
    return f"https://{host}"


def _atomic_json(path: Path, value: dict[str, object]) -> None:
    path = path.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def run_qualification(
    *,
    origin: str,
    mode: str,
    dotenv: Path,
    output: Path,
    credentials_override: Mapping[str, str] | None = None,
    runner=subprocess.run,
) -> dict[str, object]:
    exact_origin = exact_remote_origin(origin, mode=mode)
    credentials: dict[str, str] = {}
    if mode == "production":
        if credentials_override is not None:
            credentials = {
                "OPENFUSIONLAB_PROTECTED_USERNAME": credentials_override.get(
                    "OPENFUSIONLAB_PROTECTED_USERNAME", ""
                ),
                "OPENFUSIONLAB_PROTECTED_PASSWORD": credentials_override.get(
                    "OPENFUSIONLAB_PROTECTED_PASSWORD", ""
                ),
            }
            if not all(credentials.values()) or any(
                "\n" in value or "\r" in value for value in credentials.values()
            ):
                raise RemoteBrowserError("protected browser credentials are unavailable")
        else:
            try:
                credentials = strict_dotenv(
                    dotenv,
                    required=(
                        "OPENFUSIONLAB_PROTECTED_USERNAME",
                        "OPENFUSIONLAB_PROTECTED_PASSWORD",
                    ),
                )
            except ReleaseError as error:
                raise RemoteBrowserError("protected browser credentials are unavailable") from error
    evidence_path = output.expanduser().resolve()
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    nonce = uuid.uuid4().hex
    report_path = evidence_path.parent / f"playwright-{mode}-{nonce}.json"
    artifact_dir = evidence_path.parent / f"playwright-{mode}-{nonce}"
    command = [
        str(WEB / "node_modules" / ".bin" / "playwright"),
        "test",
        "--config=playwright.remote.config.ts",
    ]
    environment = {
        **os.environ,
        "PLAYWRIGHT_BROWSERS_PATH": str(ROOT / "design" / ".browsers"),
        "OFL_REMOTE_STATIC_ORIGIN": exact_origin,
        "OFL_REMOTE_MODE": mode,
        "OFL_REMOTE_REPORT": str(report_path),
        "OFL_REMOTE_OUTPUT": str(artifact_dir),
    }
    proxy = os.environ.get("OFL_REMOTE_PROXY_SERVER", "").strip()
    if proxy:
        environment["OFL_REMOTE_PROXY_SERVER"] = loopback_proxy(proxy)
    if credentials:
        environment["OFL_REMOTE_USERNAME"] = credentials[
            "OPENFUSIONLAB_PROTECTED_USERNAME"
        ]
        environment["OFL_REMOTE_PASSWORD"] = credentials[
            "OPENFUSIONLAB_PROTECTED_PASSWORD"
        ]
    started = time.perf_counter()
    try:
        completed = runner(command, cwd=WEB, env=environment, check=False)
        returncode = int(completed.returncode)
    except OSError as error:
        raise RemoteBrowserError("remote Chromium runner could not start") from error
    elapsed = time.perf_counter() - started
    report_bytes = report_path.read_bytes() if report_path.is_file() else b""
    password = credentials.get("OPENFUSIONLAB_PROTECTED_PASSWORD", "")
    if password and password.encode("utf-8") in report_bytes:
        report_path.unlink(missing_ok=True)
        raise RemoteBrowserError("remote browser report contained protected input and was purged")
    try:
        report = json.loads(report_bytes) if report_bytes else {}
    except json.JSONDecodeError as error:
        raise RemoteBrowserError("remote Chromium report is invalid") from error
    stats = report.get("stats") if isinstance(report, dict) else None
    success = (
        returncode == 0
        and isinstance(stats, dict)
        and int(stats.get("unexpected", -1)) == 0
        and int(stats.get("expected", 0)) >= 2
    )
    evidence: dict[str, object] = {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "mode": mode,
        "static_origin": exact_origin,
        "browser": "chromium",
        "playwright_version": "1.61.1",
        "credentials_transport": "dotenv_to_child_environment_only" if credentials else None,
        "network_resolution": "loopback_connect_proxy" if proxy else "system_dns",
        "elapsed_time_s": elapsed,
        "returncode": returncode,
        "stats": stats if isinstance(stats, dict) else None,
        "report_sha256": hashlib.sha256(report_bytes).hexdigest() if report_bytes else None,
        "success": success,
    }
    evidence["evidence_sha256"] = digest(evidence)
    _atomic_json(evidence_path, evidence)
    if not success:
        raise RemoteBrowserError("remote Chromium qualification failed")
    return evidence


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--mode", choices=sorted(MODES), required=True)
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    parser.add_argument(
        "--prompt-credentials",
        action="store_true",
        help="read production credentials from the hidden terminal instead of dotenv",
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        credentials_override = None
        if args.prompt_credentials:
            if args.mode != "production":
                raise RemoteBrowserError(
                    "interactive credentials are valid only in production mode"
                )
            username = input("Protected-surface username [jxliu]: ").strip() or "jxliu"
            credentials_override = {
                "OPENFUSIONLAB_PROTECTED_USERNAME": username,
                "OPENFUSIONLAB_PROTECTED_PASSWORD": getpass(
                    "Protected-surface password: "
                ),
            }
        evidence = run_qualification(
            origin=args.origin,
            mode=args.mode,
            dotenv=args.env,
            output=args.output,
            credentials_override=credentials_override,
        )
    except RemoteBrowserError as error:
        print(f"remote browser qualification failed: {error}", file=sys.stderr)
        return 1
    print(
        f"remote browser qualification PASS: mode={evidence['mode']} "
        f"elapsed={evidence['elapsed_time_s']:.2f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
