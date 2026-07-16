from __future__ import annotations

import json
from pathlib import Path

import pytest

from deployment.cloudflare_release import build_asset_manifest
from deployment.remote_validation import (
    RemoteValidationError,
    exact_api_origin,
    exact_https_origin,
    load_manifest,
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
}


def test_origins_are_exact_and_project_scoped() -> None:
    assert exact_https_origin(
        "https://abc.openfusionlab.pages.dev", allow_pages_preview=True
    ) == "https://abc.openfusionlab.pages.dev"
    assert exact_https_origin(
        "https://openfusionlab.com/", allow_pages_preview=False
    ) == "https://openfusionlab.com"
    assert exact_api_origin("https://api.openfusionlab.com") == (
        "https://api.openfusionlab.com"
    )
    with pytest.raises(RemoteValidationError):
        exact_https_origin("https://attacker.pages.dev", allow_pages_preview=True)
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


def test_header_policy_rejects_unsafe_csp() -> None:
    headers = {
        **BASE_HEADERS,
        "content-security-policy": BASE_HEADERS["content-security-policy"]
        + "; script-src 'unsafe-inline'",
        "x-robots-tag": "noindex",
    }
    with pytest.raises(RemoteValidationError, match="CSP"):
        validate_static_headers(headers, preview=True)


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
