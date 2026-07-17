from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from deployment.cloudflare_release import build_asset_manifest
from deployment.remote_validation import (
    RemoteValidationError,
    exact_api_origin,
    exact_https_origin,
    load_manifest,
    validate_remote,
    validate_protected_preflight,
    validate_static_headers,
)


BASE_HEADERS = {
    "content-security-policy": (
        "default-src 'self'; connect-src 'self' https://api.openfusionlab.com; "
        "frame-ancestors 'none'"
    ),
    "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "same-origin",
    "x-frame-options": "DENY",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "permissions-policy": "camera=()",
    "cache-control": "public, max-age=0, must-revalidate, no-transform",
}


def test_origins_are_exact_and_project_scoped() -> None:
    assert exact_https_origin(
        "https://abc.openfusionlab.pages.dev", allow_pages_preview=True
    ) == "https://abc.openfusionlab.pages.dev"
    assert exact_https_origin(
        "https://equilibrium.openfusionlab.com/", allow_pages_preview=False
    ) == "https://equilibrium.openfusionlab.com"
    assert exact_api_origin("https://api.openfusionlab.com") == (
        "https://api.openfusionlab.com"
    )
    with pytest.raises(RemoteValidationError):
        exact_https_origin("https://attacker.pages.dev", allow_pages_preview=True)
    with pytest.raises(RemoteValidationError):
        exact_https_origin("https://openfusionlab.com", allow_pages_preview=False)
    with pytest.raises(RemoteValidationError):
        exact_api_origin("https://openfusionlab.com")


def test_header_policy_distinguishes_html_preview_production_and_assets() -> None:
    preview = {**BASE_HEADERS, "x-robots-tag": "noindex"}
    validate_static_headers(preview, preview=True)
    production = {
        **BASE_HEADERS,
        "strict-transport-security": "max-age=31536000",
    }
    validate_static_headers(production, preview=False)
    asset = {
        **preview,
        "cache-control": "public, max-age=31556952, immutable",
    }
    validate_static_headers(asset, preview=True, asset=True)
    with pytest.raises(RemoteValidationError, match="indexable"):
        validate_static_headers(BASE_HEADERS, preview=True)
    with pytest.raises(RemoteValidationError, match="immutable-cached"):
        validate_static_headers(
            {**production, "cache-control": "immutable"}, preview=False
        )
    with pytest.raises(RemoteValidationError, match="transformation"):
        validate_static_headers(
            {key: value for key, value in production.items() if key != "cache-control"},
            preview=False,
        )


def test_header_policy_rejects_unsafe_csp() -> None:
    headers = {
        **BASE_HEADERS,
        "content-security-policy": BASE_HEADERS["content-security-policy"]
        + "; script-src 'unsafe-inline'",
        "x-robots-tag": "noindex",
    }
    with pytest.raises(RemoteValidationError, match="CSP"):
        validate_static_headers(headers, preview=True)


def test_protected_preflight_requires_exact_credentialed_policy() -> None:
    headers = {
        "access-control-allow-origin": "https://equilibrium.openfusionlab.com",
        "access-control-allow-credentials": "true",
        "access-control-allow-methods": "GET, POST",
        "access-control-allow-headers": "content-type, x-csrf-token",
        "vary": "Origin",
    }
    validate_protected_preflight(
        headers, status=204, origin="https://equilibrium.openfusionlab.com"
    )
    for name in (
        "access-control-allow-origin",
        "access-control-allow-credentials",
        "access-control-allow-methods",
        "access-control-allow-headers",
        "vary",
    ):
        mutated = dict(headers)
        mutated.pop(name)
        with pytest.raises(RemoteValidationError):
            validate_protected_preflight(
                mutated, status=204, origin="https://equilibrium.openfusionlab.com"
            )


def test_remote_manifest_loader_verifies_bundle_identity(tmp_path: Path) -> None:
    root = tmp_path / "dist"
    root.mkdir()
    (root / "index.html").write_text("ok\n", encoding="utf-8")
    manifest = build_asset_manifest(root)
    path = tmp_path / "assets.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    assert load_manifest(path)["bundle_sha256"] == manifest["bundle_sha256"]
    manifest["file_count"] = 2
    path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(RemoteValidationError, match="file count"):
        load_manifest(path)


def test_static_only_preview_never_contacts_api(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "dist"
    root.mkdir()
    index = b"<html>frozen</html>\n"
    (root / "index.html").write_bytes(index)
    manifest = build_asset_manifest(root)
    manifest_path = tmp_path / "assets.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    static_origin = "https://build.openfusionlab.pages.dev"
    preview_headers = {**BASE_HEADERS, "x-robots-tag": "noindex"}
    calls: list[tuple[str, str | None]] = []

    def fake_fetch(url: str, *, origin: str | None = None, **_kwargs):
        calls.append((url, origin))
        assert url in {f"{static_origin}/", f"{static_origin}/explorer"}
        return index, preview_headers, 200, url

    monkeypatch.setattr("deployment.remote_validation.fetch", fake_fetch)
    evidence = validate_remote(
        static_origin=static_origin,
        api_origin="https://api.openfusionlab.com",
        asset_manifest=manifest_path,
        preview=True,
        static_only=True,
    )
    assert evidence["static_only"] is True
    assert evidence["api_origin"] is None
    assert evidence["cors"] is None
    assert all("api.openfusionlab.com" not in url for url, _ in calls)


def _remote_fixture(tmp_path: Path) -> tuple[Path, bytes, bytes, str]:
    root = tmp_path / "dist"
    assets = root / "assets"
    assets.mkdir(parents=True)
    index = b"<html>frozen</html>\n"
    script = b"export const asymmetric = 'R + 10 Z';\n"
    (root / "index.html").write_bytes(index)
    (assets / "app.js").write_bytes(script)
    manifest_path = tmp_path / "assets.json"
    manifest_path.write_text(
        json.dumps(build_asset_manifest(root)), encoding="utf-8"
    )
    return manifest_path, index, script, "https://openfusionlab.pages.dev"


def test_remote_validation_separates_readiness_and_protected_cors(
    tmp_path: Path, monkeypatch
) -> None:
    manifest_path, index, script, static = _remote_fixture(tmp_path)
    preview_headers = {**BASE_HEADERS, "x-robots-tag": "noindex"}
    asset_headers = {
        **preview_headers,
        "cache-control": "public, max-age=31556952, immutable",
    }
    readiness = json.dumps(
        {
            "status": "ready",
            "components": {"database": True, "kernel": True, "worker": True},
            "service_version": "1.0.0",
            "kernel_version": "1.0.0",
        }
    ).encode()
    calls: list[tuple[str, str | None, str]] = []

    def fake_fetch(
        url: str,
        *,
        origin: str | None = None,
        method: str = "GET",
        request_headers=None,
        **_kwargs,
    ):
        calls.append((url, origin, method))
        if url == static + "/":
            return index, preview_headers, 200, url
        if url == static + "/explorer":
            return index, preview_headers, 200, url
        if url.startswith(static + "/assets/app.js?ofl-propagation="):
            return script, asset_headers, 200, url
        if url == static + "/assets/app.js":
            return script, asset_headers, 200, url
        if url == "https://api.openfusionlab.com/health/ready":
            assert origin is None
            return readiness, {}, 200, url
        assert url == "https://api.openfusionlab.com/v1/capabilities"
        assert origin == static and method == "OPTIONS"
        assert request_headers == {
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "x-csrf-token",
        }
        return b"", {
            "access-control-allow-origin": static,
            "access-control-allow-credentials": "true",
            "access-control-allow-methods": "GET, POST",
            "access-control-allow-headers": "content-type, x-csrf-token",
            "vary": "Origin",
        }, 204, url

    monkeypatch.setattr("deployment.remote_validation.fetch", fake_fetch)
    evidence = validate_remote(
        static_origin=static,
        api_origin="https://api.openfusionlab.com",
        asset_manifest=manifest_path,
        preview=True,
    )
    assert evidence["cors"] is True
    assert calls[-1][2] == "OPTIONS"


def test_asset_probe_waits_on_disposable_fallback_before_canonical_url(
    tmp_path: Path, monkeypatch
) -> None:
    manifest_path, index, script, static = _remote_fixture(tmp_path)
    preview_headers = {**BASE_HEADERS, "x-robots-tag": "noindex"}
    asset_headers = {
        **preview_headers,
        "cache-control": "public, max-age=31556952, immutable",
    }
    probes: list[str] = []
    sleeps: list[float] = []

    def fake_fetch(url: str, **_kwargs):
        if url in {static + "/", static + "/explorer"}:
            return index, preview_headers, 200, url
        if "?ofl-propagation=" in url:
            probes.append(url)
            payload = index if len(probes) == 1 else script
            return payload, asset_headers, 200, url
        assert url == static + "/assets/app.js"
        return script, asset_headers, 200, url

    monkeypatch.setattr("deployment.remote_validation.fetch", fake_fetch)
    monkeypatch.setattr(
        "deployment.remote_validation.time.sleep", lambda seconds: sleeps.append(seconds)
    )

    evidence = validate_remote(
        static_origin=static,
        api_origin="https://api.openfusionlab.com",
        asset_manifest=manifest_path,
        preview=True,
        static_only=True,
    )

    assert len(probes) == 2
    assert probes[0] != probes[1]
    assert sleeps == [2.0]
    assert evidence["asset_propagation_probe"] is True


@pytest.mark.parametrize("redirected_path", ["/explorer", "/assets/app.js"])
def test_remote_validation_rejects_cross_origin_deep_redirects(
    tmp_path: Path, monkeypatch, redirected_path: str
) -> None:
    manifest_path, index, script, static = _remote_fixture(tmp_path)
    preview_headers = {**BASE_HEADERS, "x-robots-tag": "noindex"}
    asset_headers = {
        **preview_headers,
        "cache-control": "public, max-age=31556952, immutable",
    }

    def fake_fetch(url: str, **_kwargs):
        path = urlsplit(url).path
        final = "https://attacker.invalid" + path if path == redirected_path else url
        if path in {"/", "/explorer"}:
            return index, preview_headers, 200, final
        if path == "/assets/app.js":
            return script, asset_headers, 200, final
        raise AssertionError(url)

    monkeypatch.setattr("deployment.remote_validation.fetch", fake_fetch)
    with pytest.raises(RemoteValidationError):
        validate_remote(
            static_origin=static,
            api_origin="https://api.openfusionlab.com",
            asset_manifest=manifest_path,
            preview=True,
            static_only=True,
        )
