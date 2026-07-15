from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from solver.kernel.schema import contract_artifacts, write_contract_artifacts


ROOT = Path(__file__).resolve().parents[2]
CONTRACT_ROOT = ROOT / "reference/contracts/kernel/v1"


def test_clean_import_and_capabilities_load_no_science_or_service_stack() -> None:
    code = r'''
import sys
import solver.kernel
response = solver.kernel.KernelFacade().capabilities()
assert response.success
for name in sys.modules:
    assert not name.startswith(("solver.reference", "solver.response", "solver.free_boundary", "solver.geqdsk")), name
    assert name.split(".")[0] not in {"fastapi", "sqlite3", "docker", "cloudflare", "starlette", "uvicorn", "sqlalchemy"}, name
'''
    process = subprocess.run(
        [sys.executable, "-c", code],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert process.returncode == 0, process.stderr


def test_generated_contracts_are_byte_exact_closed_and_transport_only(tmp_path) -> None:
    write_contract_artifacts(CONTRACT_ROOT, check=True)
    write_contract_artifacts(tmp_path)
    expected = contract_artifacts()
    assert {path.name for path in tmp_path.iterdir()} == set(expected)
    for name, content in expected.items():
        assert (tmp_path / name).read_bytes() == content
        assert (CONTRACT_ROOT / name).read_bytes() == content

    request = json.loads((CONTRACT_ROOT / "kernel-request.schema.json").read_text())
    assert request["$schema"].endswith("2020-12/schema")
    assert len(request["oneOf"]) == 5
    assert all(branch["additionalProperties"] is False for branch in request["oneOf"])
    assert request["$defs"]["forward_case"]["additionalProperties"] is False
    assert request["$defs"]["physical_config"]["additionalProperties"] is False

    declarations = (CONTRACT_ROOT / "kernel-contracts.ts").read_text()
    lowered = declarations.lower()
    for forbidden in (
        "scipy",
        "numpy",
        "ellipk",
        "green_function",
        "grad_shafranov",
        "solovev_basis",
        "function solve",
        "webassembly",
    ):
        assert forbidden not in lowered
