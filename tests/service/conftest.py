from __future__ import annotations

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from service.api import create_app
from service.config import Settings
from service.security import provision_secret_files
from _service_helpers import ORIGIN, ROOT, TEST_PASSWORD, TEST_USERNAME
from solver.kernel import KernelFacade
from solver.kernel.contracts import OperationOutcome


class PreviewBackend:
    def execute(self, operation, payload):
        assert operation == "preview"
        return OperationOutcome(
            model="frozen_source_preview",
            success=True,
            status="preview_success",
            is_equilibrium=False,
            geqdsk_export_allowed=False,
            qualification_status="non_equilibrium_preview",
            provenance={"fixture": "transport-only"},
            data={
                "delta_currents_hat": dict(payload["delta_currents_hat"]),
                "axis_order": ["Z", "R"],
            },
        )


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    data = tmp_path / "data"
    verifier = tmp_path / "secrets" / "password.verifier"
    pepper = tmp_path / "secrets" / "token.pepper"
    provision_secret_files(
        verifier,
        pepper,
        password=TEST_PASSWORD,
        confirm=TEST_PASSWORD,
    )
    value = Settings(
        repository_root=ROOT,
        data_root=data,
        allowed_origins=(ORIGIN,),
        protected_username=TEST_USERNAME,
        password_verifier_path=verifier,
        token_pepper_path=pepper,
        disk_min_free_bytes=0,
        disk_min_free_fraction=0.0,
        worker_stale_seconds=5,
        worker_lease_seconds=2,
        job_deadline_seconds=4,
        terminate_grace_seconds=1,
        login_rate_limit=50,
        admission_rate_limit=50,
    )
    value.initialize_directories()
    return value


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(settings: Settings) -> AsyncClient:
    app = create_app(settings, facade=KernelFacade(backend=PreviewBackend()))
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="https://api.openfusionlab.test",
    ) as value:
        value.app = app
        yield value
