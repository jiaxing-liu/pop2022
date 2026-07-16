"""Exercise a deployed OpenFusionLab API without logging credentials.

The script performs the real login-CSRF/session flow, capabilities, preview and
optionally one bounded exact-GEQDSK job.  Password input is always hidden and is
never stored in the evidence JSON.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from getpass import getpass
import hashlib
import http.client
from http.cookies import SimpleCookie
import json
from pathlib import Path, PurePosixPath
import ssl
import secrets
import sys
import time
from typing import Any, Mapping
from urllib.parse import quote, urlsplit

from deployment.cloudflare_release import ReleaseError, strict_dotenv


MAX_RESPONSE_BYTES = 512 * 1024 * 1024


class SmokeFailure(RuntimeError):
    pass


def load_smoke_credentials(dotenv: Path | None, username: str) -> tuple[str, str]:
    """Load credentials without placing the password in argv or evidence."""

    if dotenv is None:
        return username, getpass("Protected-surface password: ")
    try:
        values = strict_dotenv(
            dotenv,
            required=(
                "OPENFUSIONLAB_PROTECTED_USERNAME",
                "OPENFUSIONLAB_PROTECTED_PASSWORD",
            ),
        )
    except ReleaseError as error:
        raise SmokeFailure("protected smoke credentials are unavailable") from error
    return (
        values["OPENFUSIONLAB_PROTECTED_USERNAME"],
        values["OPENFUSIONLAB_PROTECTED_PASSWORD"],
    )


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def seal_evidence(value: Mapping[str, Any]) -> dict[str, Any]:
    """Return a self-digesting copy so promotion can detect later mutation."""

    if "evidence_sha256" in value:
        raise SmokeFailure("deployment smoke evidence was already sealed")
    sealed = dict(value)
    sealed["evidence_sha256"] = hashlib.sha256(canonical_bytes(sealed)).hexdigest()
    return sealed


def api_target(value: str) -> tuple[str, str, int]:
    parsed = urlsplit(value.rstrip("/"))
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise SmokeFailure("API origin must be absolute HTTP(S)")
    if parsed.path or parsed.query or parsed.fragment or parsed.username or parsed.password:
        raise SmokeFailure("API origin must not contain path, credentials, query or fragment")
    if parsed.scheme == "http" and parsed.hostname not in {"127.0.0.1", "localhost"}:
        raise SmokeFailure("plain HTTP is allowed only for localhost maintenance")
    return parsed.scheme, parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80)


def cookie_value(headers: list[tuple[str, str]], name: str) -> str:
    jar = SimpleCookie()
    for key, value in headers:
        if key.lower() == "set-cookie":
            jar.load(value)
    morsel = jar.get(name)
    if morsel is None or not morsel.value:
        raise SmokeFailure(f"response did not set required cookie {name}")
    return morsel.value


class Api:
    def __init__(self, api_origin: str, browser_origin: str) -> None:
        self.scheme, self.host, self.port = api_target(api_origin)
        browser = urlsplit(browser_origin)
        if (
            browser.scheme != "https"
            or not browser.hostname
            or browser.path not in {"", "/"}
            or browser.query
            or browser.fragment
            or browser.username
            or browser.password
        ):
            raise SmokeFailure("browser origin must be an exact HTTPS origin")
        self.browser_origin = f"https://{browser.hostname}"
        if browser.port:
            self.browser_origin += f":{browser.port}"
        self.session_cookie = ""
        self.csrf = ""

    def _connection(self) -> http.client.HTTPConnection:
        if self.scheme == "https":
            return http.client.HTTPSConnection(
                self.host,
                self.port,
                timeout=30,
                context=ssl.create_default_context(),
            )
        return http.client.HTTPConnection(self.host, self.port, timeout=30)

    def request(
        self,
        method: str,
        path: str,
        *,
        body: Mapping[str, Any] | None = None,
        headers: Mapping[str, str] | None = None,
        expected: tuple[int, ...] = (200,),
        raw: bool = False,
    ) -> tuple[Any, list[tuple[str, str]], int]:
        if not path.startswith("/") or "//" in path:
            raise SmokeFailure("invalid API path")
        sent_headers = {
            "Accept": "application/json",
            "Origin": self.browser_origin,
            **(headers or {}),
        }
        if self.session_cookie:
            sent_headers["Cookie"] = f"__Host-ofl_session={self.session_cookie}"
        encoded = canonical_bytes(body) if body is not None else None
        if encoded is not None:
            sent_headers["Content-Type"] = "application/json"
            sent_headers["Content-Length"] = str(len(encoded))
        connection = self._connection()
        try:
            connection.request(method, path, body=encoded, headers=sent_headers)
            response = connection.getresponse()
            response_headers = response.getheaders()
            length = response.getheader("Content-Length")
            if length is not None and int(length) > MAX_RESPONSE_BYTES:
                raise SmokeFailure("API response exceeds smoke-test limit")
            data = response.read(MAX_RESPONSE_BYTES + 1)
        finally:
            connection.close()
        if len(data) > MAX_RESPONSE_BYTES:
            raise SmokeFailure("API response exceeds smoke-test limit")
        if response.status not in expected:
            # Error bodies can contain request-derived text and are not emitted.
            raise SmokeFailure(f"{method} {path} returned HTTP {response.status}")
        if raw:
            return data, response_headers, response.status
        try:
            decoded = json.loads(data)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise SmokeFailure(f"{method} {path} returned invalid JSON") from error
        return decoded, response_headers, response.status

    def login(self, username: str, password: str) -> None:
        challenge, headers, _ = self.request("GET", "/v1/auth/login-csrf")
        binding = cookie_value(headers, "__Host-ofl_login")
        csrf = challenge.get("csrf_token") if isinstance(challenge, dict) else None
        if not isinstance(csrf, str) or not csrf:
            raise SmokeFailure("login challenge omitted CSRF")
        result, response_headers, _ = self.request(
            "POST",
            "/v1/auth/login",
            body={"username": username, "password": password},
            headers={
                "Cookie": f"__Host-ofl_login={binding}",
                "X-CSRF-Token": csrf,
            },
        )
        if result.get("authenticated") is not True or result.get("username") != username:
            raise SmokeFailure("login response identity mismatch")
        self.session_cookie = cookie_value(response_headers, "__Host-ofl_session")
        self.csrf = str(result.get("csrf_token") or "")
        if not self.csrf:
            raise SmokeFailure("login response omitted session CSRF")

    def csrf_headers(self) -> dict[str, str]:
        if not self.csrf:
            raise SmokeFailure("session CSRF unavailable")
        return {"X-CSRF-Token": self.csrf}


def _load_request(path: Path, expected_operation: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SmokeFailure(f"cannot load request fixture: {path}") from error
    if not isinstance(value, dict) or value.get("operation") != expected_operation:
        raise SmokeFailure(f"request fixture must have operation={expected_operation}")
    return value


def artifact_descriptor(descriptor: Mapping[str, Any]) -> tuple[str, str, int]:
    path = descriptor.get("relative_path")
    expected_sha = descriptor.get("sha256")
    expected_size = descriptor.get("size_bytes")
    if not isinstance(path, str) or not path:
        raise SmokeFailure("artifact descriptor is incomplete")
    pure = PurePosixPath(path)
    if pure.is_absolute() or ".." in pure.parts or pure.as_posix() != path:
        raise SmokeFailure("artifact descriptor path is unsafe")
    if (
        not isinstance(expected_sha, str)
        or len(expected_sha) != 64
        or any(character not in "0123456789abcdef" for character in expected_sha)
    ):
        raise SmokeFailure("artifact descriptor hash is invalid")
    if isinstance(expected_size, bool) or not isinstance(expected_size, int) or expected_size < 0:
        raise SmokeFailure("artifact descriptor size is invalid")
    return path, expected_sha, expected_size


def verify_optional_content_hash_header(
    headers: list[tuple[str, str]], actual_sha: str, *, artifact_path: str
) -> None:
    """Validate the download hash header when an endpoint elects to send one."""

    header_sha = {key.lower(): value for key, value in headers}.get("x-content-sha256")
    if header_sha is not None and header_sha != actual_sha:
        raise SmokeFailure(f"artifact response hash mismatch: {artifact_path}")


def _verify_manifest(api: Api, job_id: str) -> dict[str, Any]:
    data, headers, _ = api.request(
        "GET", f"/v1/jobs/{job_id}/artifact-manifest", raw=True
    )
    header_map = {key.lower(): value for key, value in headers}
    manifest_sha = hashlib.sha256(data).hexdigest()
    if header_map.get("x-content-sha256") != manifest_sha:
        raise SmokeFailure("artifact manifest header/hash mismatch")
    manifest = json.loads(data)
    descriptors = manifest.get("artifacts")
    if not isinstance(descriptors, list) or not descriptors:
        raise SmokeFailure("artifact manifest has no descriptors")
    verified: list[dict[str, Any]] = []
    for descriptor in descriptors:
        if not isinstance(descriptor, Mapping):
            raise SmokeFailure("artifact descriptor is incomplete")
        path, expected_sha, expected_size = artifact_descriptor(descriptor)
        encoded_path = quote(path, safe="/")
        artifact, artifact_headers, _ = api.request(
            "GET", f"/v1/jobs/{job_id}/artifacts/{encoded_path}", raw=True
        )
        actual_sha = hashlib.sha256(artifact).hexdigest()
        if actual_sha != expected_sha or len(artifact) != expected_size:
            raise SmokeFailure(f"artifact verification failed: {path}")
        verify_optional_content_hash_header(
            artifact_headers, actual_sha, artifact_path=path
        )
        verified.append({"path": path, "sha256": actual_sha, "size_bytes": len(artifact)})
    return {
        "manifest_sha256": manifest_sha,
        "artifact_count": len(verified),
        "artifacts": verified,
    }


def require_successful_job(job: Mapping[str, Any]) -> Mapping[str, Any]:
    """Fail closed unless the public job and embedded Kernel result agree."""

    state = job.get("state")
    if state != "succeeded":
        raise SmokeFailure(f"exact job ended in non-success state {state}")
    result = job.get("result")
    if not isinstance(result, Mapping) or result.get("success") is not True:
        raise SmokeFailure("succeeded job omitted a successful scientific result")
    status = result.get("status")
    if not isinstance(status, str) or job.get("kernel_status") != status:
        raise SmokeFailure("job and scientific result status disagree")
    for field in ("result_sha256", "artifact_manifest_sha256"):
        value = job.get(field)
        if not isinstance(value, str) or len(value) != 64:
            raise SmokeFailure(f"succeeded job omitted {field}")
    return result


def run(args: argparse.Namespace, password: str) -> dict[str, Any]:
    api = Api(args.api_origin, args.browser_origin)
    started = time.monotonic()
    ready, _, _ = api.request("GET", "/health/ready")
    if ready.get("status") != "ready" or not all(ready.get("components", {}).values()):
        raise SmokeFailure("API readiness components are not all ready")
    api.login(args.username, password)
    capabilities, _, _ = api.request("GET", "/v1/capabilities")
    preview_request = _load_request(args.preview_request, "preview")
    preview, _, _ = api.request(
        "POST",
        "/v1/preview",
        body=preview_request,
        headers=api.csrf_headers(),
    )
    if preview.get("status") != "success" or preview.get("success") is not True:
        raise SmokeFailure("preview did not return success")
    evidence: dict[str, Any] = {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "api_origin": args.api_origin,
        "browser_origin": args.browser_origin,
        "service_version": ready.get("service_version"),
        "kernel_version": ready.get("kernel_version"),
        "schema_identity": ready.get("schema_version"),
        "readiness": ready.get("components"),
        "capabilities_sha256": hashlib.sha256(canonical_bytes(capabilities)).hexdigest(),
        "preview_request_sha256": preview.get("request_sha256"),
        "preview_response_sha256": hashlib.sha256(canonical_bytes(preview)).hexdigest(),
        "exact": None,
    }
    if args.exact_request is not None:
        exact_request = _load_request(args.exact_request, "exact_geqdsk")
        request_hash = hashlib.sha256(canonical_bytes(exact_request)).hexdigest()
        # A new smoke execution must not be pinned to an earlier terminal job.
        # The opaque suffix is not persisted and carries no scientific meaning.
        key = f"ofl-deploy-{request_hash[:12]}-{secrets.token_hex(8)}"
        submitted, _, status = api.request(
            "POST",
            "/v1/jobs",
            body=exact_request,
            headers={**api.csrf_headers(), "Idempotency-Key": key},
            expected=(200, 201),
        )
        job = submitted.get("job")
        if not isinstance(job, dict) or not isinstance(job.get("id"), str):
            raise SmokeFailure("exact admission omitted job identity")
        deadline = time.monotonic() + args.timeout_seconds
        states: list[str] = []
        while True:
            polled, _, _ = api.request("GET", f"/v1/jobs/{job['id']}")
            job = polled.get("job")
            if not isinstance(job, dict):
                raise SmokeFailure("job poll omitted job")
            state = str(job.get("state"))
            if not states or states[-1] != state:
                states.append(state)
            if state in {"succeeded", "failed", "cancelled"}:
                break
            if time.monotonic() >= deadline:
                raise SmokeFailure("exact job exceeded smoke timeout")
            time.sleep(args.poll_seconds)
        require_successful_job(job)
        bundle = _verify_manifest(api, job["id"])
        evidence["exact"] = {
            "admission_status": status,
            "job_id_sha256": hashlib.sha256(job["id"].encode()).hexdigest(),
            "request_sha256": request_hash,
            "states": states,
            "attempt_count": job.get("attempt_count"),
            "result_sha256": job.get("result_sha256"),
            "artifact_manifest_sha256": job.get("artifact_manifest_sha256"),
            **bundle,
        }
    api.request(
        "POST",
        "/v1/auth/logout",
        headers=api.csrf_headers(),
    )
    evidence["elapsed_seconds"] = time.monotonic() - started
    evidence["success"] = True
    return seal_evidence(evidence)


def _write_evidence(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_bytes(json.dumps(value, indent=2, sort_keys=True).encode() + b"\n")
    temporary.replace(path)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-origin", required=True)
    parser.add_argument("--browser-origin", default="https://openfusionlab.com")
    parser.add_argument("--username", default="jxliu")
    parser.add_argument(
        "--env",
        type=Path,
        help="strict dotenv source for protected credentials; otherwise prompt",
    )
    parser.add_argument(
        "--preview-request",
        type=Path,
        default=Path("reference/inputs/kernel_v1/preview-zero.request.json"),
    )
    parser.add_argument("--exact-request", type=Path)
    parser.add_argument("--timeout-seconds", type=float, default=900.0)
    parser.add_argument("--poll-seconds", type=float, default=2.0)
    parser.add_argument("--evidence", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.username, password = load_smoke_credentials(args.env, args.username)
        evidence = run(args, password)
        _write_evidence(args.evidence, evidence)
        print(
            "deployment smoke passed: "
            f"kernel={evidence['kernel_version']} exact={evidence['exact'] is not None} "
            f"elapsed={evidence['elapsed_seconds']:.2f}s"
        )
        return 0
    except SmokeFailure as error:
        print(f"deployment smoke failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
