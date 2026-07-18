"""FastAPI adapter; all scientific truth comes from ``solver.kernel``."""

from __future__ import annotations

from collections import defaultdict, deque
import asyncio
import hashlib
import hmac
import json
from pathlib import Path, PurePosixPath
import shutil
import threading
import time
from typing import Any, Callable, Mapping

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from urllib.parse import quote

from service import SERVICE_VERSION
from service.artifacts import (
    ArtifactIntegrityError,
    open_verified_download,
    read_verified_manifest,
)
from service.config import Settings
from service.database import (
    AdmissionLimited,
    Database,
    IdempotencyConflict,
    SCHEMA_VERSION,
)
from service.design import TargetDesignError, load_target_design_capability
from service.product import load_interactive_capability
from service.security import SecurityManager, Secrets
from solver.kernel import CONTRACT_VERSION, KERNEL_VERSION, KernelFacade, KernelRequest
from solver.kernel.contracts import ContractError, canonical_json_bytes, loads_strict


LOGIN_COOKIE = "__Host-ofl_login"
SESSION_COOKIE = "__Host-ofl_session"
STATE_CHANGING = {"POST", "PUT", "PATCH", "DELETE"}


class ServiceStartupError(RuntimeError):
    """The accepted Kernel/service identity cannot be established safely."""


def _error(status: int, code: str, message: str, **headers: str) -> HTTPException:
    return HTTPException(
        status_code=status,
        detail={"code": code, "message": message},
        headers=headers or None,
    )


class SlidingWindowLimiter:
    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window = float(window_seconds)
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, *, now: float | None = None) -> bool:
        when = time.monotonic() if now is None else now
        with self._lock:
            events = self._events[key]
            while events and events[0] <= when - self.window:
                events.popleft()
            if len(events) >= self.limit:
                return False
            events.append(when)
            return True


async def _bounded_json(request: Request, limit: int) -> Mapping[str, Any]:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        raise _error(415, "unsupported_media_type", "Content-Type must be application/json")
    length = request.headers.get("content-length")
    if length is not None:
        try:
            parsed_length = int(length)
            if parsed_length < 0:
                raise ValueError
            if parsed_length > limit:
                raise _error(413, "request_too_large", "request body exceeds limit")
        except ValueError as error:
            raise _error(400, "invalid_content_length", "invalid Content-Length") from error
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > limit:
            raise _error(413, "request_too_large", "request body exceeds limit")
    try:
        return loads_strict(bytes(body))
    except ContractError as error:
        raise _error(422, error.code, error.message) from error


def _public_job(job: Mapping[str, Any]) -> dict[str, Any]:
    result = {
        "id": job["id"],
        "kind": job["kind"],
        "state": job["state"],
        "attempt_count": job["attempt_count"],
        "created_at": job["created_at"],
        "updated_at": job["updated_at"],
        "started_at": job["started_at"],
        "finished_at": job["finished_at"],
        "progress": job["progress"],
        "kernel_status": job["kernel_status"],
        "error": None,
        "result": job.get("result"),
        "result_sha256": job["result_sha256"],
        "artifact_manifest_sha256": job["artifact_manifest_sha256"],
    }
    if job["error_code"]:
        result["error"] = {
            "code": job["error_code"],
            "message": job["error_message"],
        }
    return result


def create_app(
    settings: Settings | None = None,
    *,
    facade: KernelFacade | None = None,
    clock: Callable[[], float] = time.time,
) -> FastAPI:
    settings = Settings.from_environment() if settings is None else settings
    settings.initialize_api_directories()
    secrets_ = Secrets.from_files(
        settings.password_verifier_path, settings.token_pepper_path
    )
    security = SecurityManager(secrets_)
    database = Database(settings)
    database.migrate()
    owner_id = database.upsert_owner(
        settings.protected_username, security.verifier_fingerprint
    )
    facade = KernelFacade(repository=settings.repository_root) if facade is None else facade
    capability = facade.capabilities(request_id="service-startup")
    if not capability.success or capability.kernel_version != KERNEL_VERSION:
        raise ServiceStartupError("accepted Kernel capability identity is unavailable")
    interactive_capability = load_interactive_capability(settings.repository_root)
    try:
        target_design_capability = load_target_design_capability(
            settings.repository_root
        )
    except TargetDesignError as error:
        raise ServiceStartupError(
            "trusted target-design capability is unavailable"
        ) from error
    preview_request = loads_strict(
        (
            settings.repository_root
            / "reference/inputs/kernel_v1/preview-zero.request.json"
        ).read_bytes()
    )
    parsed_preview = KernelRequest.from_mapping(preview_request)
    if parsed_preview.operation != "preview":
        raise ServiceStartupError("trusted preview preparation request is invalid")
    prepared_preview = facade.execute(preview_request)
    if (
        not prepared_preview.success
        or prepared_preview.truth["is_equilibrium"]
        or prepared_preview.truth["geqdsk_export_allowed"]
    ):
        raise ServiceStartupError("accepted preview preparation failed")
    preview_ready = True
    del prepared_preview
    preview_lock = threading.Lock()
    login_limiter = SlidingWindowLimiter(
        settings.login_rate_limit, settings.rate_window_seconds
    )
    admission_limiter = SlidingWindowLimiter(
        settings.admission_rate_limit, settings.rate_window_seconds
    )

    app = FastAPI(
        title="OpenFusionLab local compute API",
        version=SERVICE_VERSION,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = settings
    app.state.database = database
    app.state.security = security
    app.state.facade = facade
    app.state.owner_id = owner_id
    app.state.interactive_capability = interactive_capability
    app.state.target_design_capability = target_design_capability

    @app.exception_handler(HTTPException)
    async def http_exception_handler(_request: Request, exception: HTTPException):
        detail = exception.detail
        if not isinstance(detail, Mapping) or set(detail) != {"code", "message"}:
            detail = {"code": "http_error", "message": "request failed"}
        return JSONResponse(
            status_code=exception.status_code,
            content={"error": dict(detail)},
            headers=exception.headers,
        )

    @app.middleware("http")
    async def exact_origin_and_cors(request: Request, call_next):
        path = request.url.path
        origin = request.headers.get("origin")
        protected = path.startswith("/v1/")
        if protected and origin not in settings.allowed_origins:
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "origin_rejected",
                        "message": "request Origin is not allowed",
                    }
                },
                headers={"Vary": "Origin"},
            )
        if request.method == "OPTIONS" and protected:
            requested_method = request.headers.get("access-control-request-method", "")
            requested_headers = {
                item.strip().lower()
                for item in request.headers.get("access-control-request-headers", "").split(",")
                if item.strip()
            }
            allowed_headers = {"content-type", "idempotency-key", "x-csrf-token"}
            if requested_method not in {"GET", "POST"} or not requested_headers <= allowed_headers:
                return JSONResponse(
                    status_code=403,
                    content={"error": {"code": "preflight_rejected", "message": "CORS preflight is not allowed"}},
                    headers={"Vary": "Origin"},
                )
            response: Response = Response(status_code=204)
            response.headers["Access-Control-Allow-Methods"] = "GET, POST"
            response.headers["Access-Control-Allow-Headers"] = ", ".join(sorted(allowed_headers))
            response.headers["Access-Control-Max-Age"] = "600"
        else:
            response = await call_next(request)
        if protected and origin in settings.allowed_origins:
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Credentials"] = "true"
            vary = {item.strip() for item in response.headers.get("Vary", "").split(",") if item.strip()}
            vary.add("Origin")
            response.headers["Vary"] = ", ".join(sorted(vary))
            response.headers["Cache-Control"] = "no-store"
        return response

    def require_session(request: Request, *, csrf: bool = False) -> dict[str, Any]:
        token = request.cookies.get(SESSION_COOKIE, "")
        session = database.authenticate_session(security.digest(token), now=clock())
        if session is None:
            raise _error(401, "authentication_required", "valid session required")
        if csrf:
            supplied = request.headers.get("x-csrf-token", "")
            if not security.matches_digest(supplied, session["csrf_digest"]):
                raise _error(403, "csrf_rejected", "session CSRF token is invalid")
        return session

    async def authenticated(request: Request) -> dict[str, Any]:
        return require_session(request)

    @app.get("/health/live")
    async def health_live() -> dict[str, Any]:
        return {"status": "live", "service_version": SERVICE_VERSION}

    @app.get("/health/ready")
    async def health_ready() -> Response:
        components = {
            "schema": False,
            "database": False,
            "kernel": capability.success,
            "preview": preview_ready,
            "worker": False,
            "storage": False,
        }
        try:
            integrity = database.integrity()
            components["schema"] = integrity["schema_version"] == SCHEMA_VERSION
            components["database"] = bool(integrity["success"])
            components["worker"] = database.worker_ready(
                service_version=SERVICE_VERSION,
                kernel_version=KERNEL_VERSION,
                now=clock(),
            )
            usage = shutil.disk_usage(settings.artifact_root)
            required_free = max(
                settings.disk_min_free_bytes,
                int(usage.total * settings.disk_min_free_fraction),
            )
            components["storage"] = (
                settings.artifact_root.is_dir() and usage.free >= required_free
            )
        except Exception:
            pass
        ready = all(components.values())
        return JSONResponse(
            status_code=200 if ready else 503,
            content={
                "status": "ready" if ready else "not_ready",
                "components": components,
                "service_version": SERVICE_VERSION,
                "kernel_version": KERNEL_VERSION,
                "schema_version": SCHEMA_VERSION,
            },
        )

    @app.get("/v1/auth/login-csrf")
    async def login_csrf(request: Request) -> Response:
        key = request.client.host if request.client else "unknown"
        if not login_limiter.allow("challenge:" + key):
            raise _error(429, "rate_limited", "too many authentication attempts", **{"Retry-After": "60"})
        binding = security.token()
        csrf = security.token()
        database.create_login_challenge(
            security.digest(binding),
            security.digest(csrf),
            clock() + settings.login_challenge_seconds,
        )
        response = JSONResponse({"csrf_token": csrf, "expires_in": settings.login_challenge_seconds})
        response.set_cookie(
            LOGIN_COOKIE,
            binding,
            max_age=settings.login_challenge_seconds,
            secure=settings.secure_cookies,
            httponly=True,
            samesite="strict",
            path="/",
        )
        return response

    @app.post("/v1/auth/login")
    async def login(request: Request) -> Response:
        key = request.client.host if request.client else "unknown"
        if not login_limiter.allow("login:" + key):
            raise _error(429, "rate_limited", "too many authentication attempts", **{"Retry-After": "60"})
        body = await _bounded_json(request, min(settings.max_request_bytes, 16 * 1024))
        if set(body) != {"username", "password"} or not all(
            isinstance(body.get(name), str) for name in ("username", "password")
        ):
            raise _error(422, "invalid_login", "login fields are invalid")
        binding = request.cookies.get(LOGIN_COOKIE, "")
        csrf = request.headers.get("x-csrf-token", "")
        valid_challenge = database.consume_login_challenge(
            security.digest(binding), security.digest(csrf), now=clock()
        )
        username_valid = hmac.compare_digest(
            body["username"].encode("utf-8"),
            settings.protected_username.encode("utf-8"),
        )
        password_valid = security.verify_password(body["password"])
        if not (valid_challenge and username_valid and password_valid):
            raise _error(401, "invalid_credentials", "credentials or login challenge are invalid")
        token = security.token()
        session_csrf = security.token()
        database.create_session(
            owner_id,
            security.digest(token),
            security.digest(session_csrf),
            now=clock(),
        )
        response = JSONResponse(
            {"authenticated": True, "username": settings.protected_username, "csrf_token": session_csrf}
        )
        response.delete_cookie(LOGIN_COOKIE, path="/", secure=settings.secure_cookies, httponly=True, samesite="strict")
        response.set_cookie(
            SESSION_COOKIE,
            token,
            max_age=settings.session_absolute_seconds,
            secure=settings.secure_cookies,
            httponly=True,
            samesite="strict",
            path="/",
        )
        return response

    @app.get("/v1/session")
    async def session_info(request: Request) -> dict[str, Any]:
        session = require_session(request)
        csrf = security.token()
        if not database.rotate_session_csrf(session["id"], security.digest(csrf)):
            raise _error(401, "authentication_required", "session expired")
        return {
            "authenticated": True,
            "username": session["username"],
            "csrf_token": csrf,
            "absolute_expires_at": session["absolute_expires_at"],
            "idle_expires_at": min(
                session["absolute_expires_at"], clock() + settings.session_idle_seconds
            ),
        }

    @app.post("/v1/auth/logout")
    async def logout(request: Request) -> Response:
        session = require_session(request, csrf=True)
        database.revoke_session(session["id"], now=clock())
        response = JSONResponse({"authenticated": False})
        response.delete_cookie(SESSION_COOKIE, path="/", secure=settings.secure_cookies, httponly=True, samesite="strict")
        return response

    @app.get("/v1/capabilities")
    async def capabilities(_session: dict[str, Any] = Depends(authenticated)) -> dict[str, Any]:
        response = facade.capabilities(request_id="service-capabilities")
        return {
            "kernel": response.to_mapping(),
            "service": {
                "service_version": SERVICE_VERSION,
                "contract_version": CONTRACT_VERSION,
                "schema_version": SCHEMA_VERSION,
                "limits": {
                    "request_bytes": settings.max_request_bytes,
                    "artifact_bytes": settings.max_artifact_bytes,
                    "queued_jobs": settings.max_queued_jobs,
                    "owner_nonterminal_jobs": settings.max_owner_nonterminal_jobs,
                    "attempts": settings.max_job_attempts,
                    "deadline_seconds": settings.job_deadline_seconds,
                },
            },
            "interactive": interactive_capability.to_mapping(),
            "target_design": target_design_capability.to_mapping(),
        }

    @app.post("/v1/preview")
    async def preview(request: Request, _session: dict[str, Any] = Depends(authenticated)) -> dict[str, Any]:
        require_session(request, csrf=True)
        body = await _bounded_json(request, settings.max_request_bytes)
        try:
            parsed = KernelRequest.from_mapping(body)
        except ContractError as error:
            raise _error(422, error.code, error.message) from error
        if parsed.operation != "preview":
            raise _error(422, "unsupported_operation", "preview endpoint accepts only preview")
        with preview_lock:
            response = facade.execute(body)
        return response.to_mapping()

    @app.post("/v1/jobs")
    async def submit_job(
        request: Request,
        idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
        session: dict[str, Any] = Depends(authenticated),
    ) -> Response:
        require_session(request, csrf=True)
        if (
            idempotency_key is None
            or not 16 <= len(idempotency_key) <= 128
            or any(ord(character) < 0x21 or ord(character) > 0x7E for character in idempotency_key)
        ):
            raise _error(422, "invalid_idempotency_key", "Idempotency-Key must be 16-128 printable ASCII characters")
        limiter_key = f"admit:{session['owner_id']}"
        if not admission_limiter.allow(limiter_key):
            raise _error(429, "rate_limited", "job admission rate limit reached", **{"Retry-After": "60"})
        body = await _bounded_json(request, settings.max_request_bytes)
        kernel_body: Mapping[str, Any] = body
        if isinstance(body, Mapping) and body.get("operation") == "forward":
            try:
                kernel_body = target_design_capability.reconstruct_kernel_request(body)
            except TargetDesignError as error:
                raise _error(422, error.code, str(error)) from error
        elif isinstance(body, Mapping) and body.get("operation") == "experimental_exact":
            try:
                kernel_body = target_design_capability.reconstruct_experimental_kernel_request(
                    body
                )
            except TargetDesignError as error:
                raise _error(422, error.code, str(error)) from error
        try:
            parsed = KernelRequest.from_mapping(kernel_body)
        except ContractError as error:
            raise _error(422, error.code, error.message) from error
        if parsed.operation not in {
            "forward",
            "exact",
            "exact_geqdsk",
            "experimental_exact",
        }:
            raise _error(
                422,
                "unsupported_operation",
                "job endpoint accepts forward, qualified exact and experimental exact operations",
            )
        usage = shutil.disk_usage(settings.artifact_root)
        required_free = max(
            settings.disk_min_free_bytes,
            int(usage.total * settings.disk_min_free_fraction),
        )
        if usage.free < required_free:
            raise _error(503, "disk_low", "insufficient free storage for a new job", **{"Retry-After": "300"})
        request_hash = hashlib.sha256(canonical_json_bytes(body)).hexdigest()
        try:
            submitted = database.submit_job(
                owner_id=session["owner_id"],
                kind=parsed.operation,
                idempotency_key=idempotency_key,
                request_sha256=request_hash,
                kernel_request_sha256=parsed.request_sha256,
                request=kernel_body,
            )
        except IdempotencyConflict as error:
            raise _error(409, "idempotency_conflict", str(error)) from error
        except AdmissionLimited as error:
            raise _error(429, "queue_limited", error.reason, **{"Retry-After": str(error.retry_after)}) from error
        status = 201 if submitted.created else 200
        return JSONResponse(
            status_code=status,
            content={"job": _public_job(submitted.job), "created": submitted.created},
            headers={"Location": f"/v1/jobs/{submitted.job['id']}"},
        )

    @app.get("/v1/jobs/{job_id}")
    async def get_job(job_id: str, session: dict[str, Any] = Depends(authenticated)) -> dict[str, Any]:
        job = database.get_job(job_id, owner_id=session["owner_id"])
        if job is None:
            raise _error(404, "job_not_found", "job does not exist")
        return {"job": _public_job(job)}

    @app.post("/v1/jobs/{job_id}/cancel")
    async def cancel_job(request: Request, job_id: str, session: dict[str, Any] = Depends(authenticated)) -> dict[str, Any]:
        require_session(request, csrf=True)
        job = database.request_cancel(job_id, owner_id=session["owner_id"])
        if job is None:
            raise _error(404, "job_not_found", "job does not exist")
        return {"job": _public_job(job)}

    @app.get("/v1/jobs/{job_id}/artifact-manifest")
    async def download_artifact_manifest(
        job_id: str,
        session: dict[str, Any] = Depends(authenticated),
    ) -> Response:
        bundle = database.bundle_for_job(job_id, owner_id=session["owner_id"])
        if bundle is None:
            raise _error(404, "artifact_manifest_not_found", "artifact manifest does not exist")
        try:
            data = read_verified_manifest(
                bundle,
                database.artifacts_for_bundle(str(bundle["manifest_sha256"])),
                settings=settings,
            )
        except ArtifactIntegrityError as error:
            raise _error(
                409,
                "artifact_integrity_failed",
                "artifact bundle integrity verification failed",
            ) from error
        return Response(
            content=data,
            media_type="application/json",
            headers={
                "Content-Length": str(len(data)),
                "Content-Disposition": "attachment; filename=manifest.json",
                "X-Content-SHA256": str(bundle["manifest_sha256"]),
            },
        )

    @app.get("/v1/jobs/{job_id}/artifacts/{relative_path:path}")
    async def download_artifact(
        job_id: str,
        relative_path: str,
        session: dict[str, Any] = Depends(authenticated),
    ) -> Response:
        pure = PurePosixPath(relative_path)
        if pure.is_absolute() or ".." in pure.parts or pure.as_posix() != relative_path:
            raise _error(404, "artifact_not_found", "artifact does not exist")
        descriptor = database.artifact_for_job(
            job_id, relative_path, owner_id=session["owner_id"]
        )
        if descriptor is None:
            raise _error(404, "artifact_not_found", "artifact does not exist")
        try:
            handle = open_verified_download(descriptor, settings=settings)
        except ArtifactIntegrityError as error:
            raise _error(409, "artifact_integrity_failed", "artifact integrity verification failed") from error
        async def chunks():
            try:
                while True:
                    chunk = handle.read(1024 * 1024)
                    if not chunk:
                        break
                    yield chunk
                    await asyncio.sleep(0)
            finally:
                handle.close()

        filename = quote(Path(relative_path).name, safe="")
        return StreamingResponse(
            chunks(),
            media_type=descriptor["media_type"],
            headers={
                "Content-Length": str(descriptor["size_bytes"]),
                "Content-Disposition": f"attachment; filename*=UTF-8''{filename}",
            },
        )

    return app
