from __future__ import annotations

import pytest

from scripts.run_deployment_smoke import SmokeFailure, api_target, cookie_value


@pytest.mark.parametrize(
    "value,expected",
    [
        ("https://api.openfusionlab.com", ("https", "api.openfusionlab.com", 443)),
        ("http://127.0.0.1:8000/", ("http", "127.0.0.1", 8000)),
    ],
)
def test_api_target_accepts_only_exact_origins(value, expected) -> None:
    assert api_target(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "http://api.openfusionlab.com",
        "https://api.openfusionlab.com/v1",
        "https://user:password@api.openfusionlab.com",
        "file:///tmp/api",
    ],
)
def test_api_target_rejects_insecure_or_ambiguous_values(value) -> None:
    with pytest.raises(SmokeFailure):
        api_target(value)


def test_cookie_value_extracts_cookie_without_returning_attributes() -> None:
    headers = [
        (
            "Set-Cookie",
            "__Host-ofl_session=opaque-value; HttpOnly; Path=/; SameSite=strict; Secure",
        )
    ]
    assert cookie_value(headers, "__Host-ofl_session") == "opaque-value"


def test_cookie_value_fails_closed_when_missing() -> None:
    with pytest.raises(SmokeFailure, match="required cookie"):
        cookie_value([], "__Host-ofl_session")
