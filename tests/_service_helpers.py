from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from httpx import AsyncClient


ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://openfusionlab.com"
TEST_USERNAME = "test-owner"
TEST_PASSWORD = "correct-test-password-123!"


async def login(client: AsyncClient) -> str:
    challenge = await client.get("/v1/auth/login-csrf", headers={"Origin": ORIGIN})
    assert challenge.status_code == 200
    csrf = challenge.json()["csrf_token"]
    response = await client.post(
        "/v1/auth/login",
        headers={"Origin": ORIGIN, "X-CSRF-Token": csrf},
        json={"username": TEST_USERNAME, "password": TEST_PASSWORD},
    )
    assert response.status_code == 200, response.text
    return response.json()["csrf_token"]


def request_document(name: str) -> dict[str, Any]:
    return json.loads((ROOT / "reference/inputs/kernel_v1" / name).read_text())
