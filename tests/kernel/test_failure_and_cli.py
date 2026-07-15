from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from solver.kernel.contracts import OperationOutcome
from solver.kernel.cli import response_exit_code
from solver.kernel.facade import KernelFacade


ROOT = Path(__file__).resolve().parents[2]


class AlternatingBackend:
    def __init__(self) -> None:
        self.calls = 0

    def execute(self, operation, payload):
        self.calls += 1
        if self.calls == 1:
            return OperationOutcome(
                model="solovev_free_boundary_fixed_ip_paxis",
                success=True,
                status="qualified_exact",
                is_equilibrium=True,
                geqdsk_export_allowed=True,
                qualification_status="qualified_local_v1",
                provenance={"state_id": "a" * 64},
                data={"observables": {"axis_R_hat": 1.0}},
            )
        return OperationOutcome(
            model="solovev_free_boundary_fixed_ip_paxis",
            success=False,
            status="topology_changed",
            is_equilibrium=False,
            geqdsk_export_allowed=False,
            qualification_status="failed",
            provenance={},
            data={},
            errors=("topology_changed:injected",),
        )


class UnsafeArtifactBackend:
    def execute(self, operation, payload):
        def writer(root: Path) -> None:
            (root / "value.txt").write_text("value", encoding="utf-8")
            (root / "alias.txt").symlink_to(root / "value.txt")

        return OperationOutcome(
            model="solovev_free_boundary_fixed_ip_paxis",
            success=True,
            status="qualified_exact",
            is_equilibrium=True,
            geqdsk_export_allowed=True,
            qualification_status="qualified_local_v1",
            provenance={},
            data={"state_id": "a" * 64},
            artifact_writer=writer,
        )


def _exact_request(request_id: str):
    return {
        "contract_version": "1.0.0",
        "request_id": request_id,
        "operation": "exact",
        "payload": {
            "domain_certificate_id": "1" * 64,
            "exact_anchor_id": "2" * 64,
            "delta_currents_hat": {"PF": 0.0},
        },
    }


def test_injected_topology_failure_cannot_reuse_prior_success() -> None:
    facade = KernelFacade(AlternatingBackend())
    success = facade.execute(_exact_request("first"))
    assert success.success and success.data
    failure = facade.execute(_exact_request("second"))
    assert not failure.success
    assert failure.status == "topology_changed"
    assert failure.data == {}
    assert failure.artifacts == ()
    assert not failure.truth["is_equilibrium"]
    assert not failure.truth["geqdsk_export_allowed"]
    assert response_exit_code(failure) == 1


def test_cli_capabilities_and_duplicate_json_exit_codes(tmp_path) -> None:
    capability = subprocess.run(
        [sys.executable, "-m", "solver.kernel.cli", "capabilities"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert capability.returncode == 0, capability.stderr
    document = json.loads(capability.stdout)
    assert document["success"] is True
    assert document["data"]["scientific_kernel_count"] == 1

    request = tmp_path / "duplicate.json"
    request.write_text(
        '{"contract_version":"1.0.0","request_id":"a","request_id":"b",'
        '"operation":"capabilities","payload":{}}',
        encoding="utf-8",
    )
    failed = subprocess.run(
        [
            sys.executable,
            "-m",
            "solver.kernel.cli",
            "execute",
            "--request",
            str(request),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert failed.returncode == 2
    error = json.loads(failed.stderr)
    assert error["status"] == "invalid_request"
    assert error["data"] == {}

    capability_request = tmp_path / "capabilities.json"
    capability_request.write_text(
        json.dumps(
            {
                "contract_version": "1.0.0",
                "request_id": "artifact-flag",
                "operation": "capabilities",
                "payload": {},
            }
        ),
        encoding="utf-8",
    )
    artifact_flag = subprocess.run(
        [
            sys.executable,
            "-m",
            "solver.kernel.cli",
            "execute",
            "--request",
            str(capability_request),
            "--artifacts",
            str(tmp_path / "not-created"),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert artifact_flag.returncode == 2
    assert json.loads(artifact_flag.stderr)["status"] == "invalid_request"


def test_artifact_failure_is_diagnostic_only_and_redacts_host_path(tmp_path) -> None:
    facade = KernelFacade(UnsafeArtifactBackend())
    output = tmp_path / "private-host-output"
    response = facade.execute(
        _exact_request("unsafe-artifact"), artifact_directory=output
    )
    assert not response.success
    assert response.status == "artifact_io_failed"
    assert response.data == {}
    assert response.artifacts == ()
    assert not response.truth["is_equilibrium"]
    assert not output.exists()
    assert str(tmp_path) not in " ".join(response.errors)
