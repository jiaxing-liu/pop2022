from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_pages_headers_freeze_security_and_cache_boundary() -> None:
    headers = (ROOT / "web/public/_headers").read_text(encoding="utf-8")
    assert "default-src 'self'" in headers
    assert "script-src 'self'" in headers
    assert "connect-src 'self' https://api.openfusionlab.com" in headers
    assert "frame-ancestors 'none'" in headers
    assert "object-src 'none'" in headers
    assert "unsafe-inline" not in headers
    assert "unsafe-eval" not in headers
    assert "X-Frame-Options: DENY" in headers
    assert "X-Content-Type-Options: nosniff" in headers
    assert "Referrer-Policy: no-referrer" in headers
    assert "Cache-Control: public, max-age=0, must-revalidate, no-transform" in headers
    assert "/assets/*\n  Cache-Control: public, max-age=31556952, immutable" in headers
    assert headers.split("\n\n", 1)[0].count("Cache-Control") == 1
    assert "https://openfusionlab.com/*\n  Strict-Transport-Security" in headers
    assert "includeSubDomains" not in headers
    assert headers.count("X-Robots-Tag: noindex") == 2


def test_built_site_contains_cloudflare_control_files() -> None:
    # Vite copies public/ verbatim. This test also catches accidental relocation.
    assert (ROOT / "web/public/_redirects").read_text().strip() == "/* /index.html 200"
    assert (ROOT / "web/public/_headers").is_file()
