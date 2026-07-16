from __future__ import annotations

import json
from pathlib import Path

import scripts.run_browser_qualification as gate


def test_failed_browser_gate_writes_atomic_machine_summary(monkeypatch, tmp_path: Path) -> None:
    output = tmp_path / "qualification"
    gfile = tmp_path / "gfile"
    gfile.write_bytes(b"frozen-test-gfile")
    monkeypatch.setattr(gate, "OUTPUT", output)
    monkeypatch.setattr(gate, "WEBKIT_OUTPUT", output / "webkit")
    monkeypatch.setattr(gate, "GFILE", gfile)

    failed = {
        "name": "deliberate review failure",
        "command": ["false"],
        "elapsed_time_s": 0.0,
        "returncode": 9,
        "passed": False,
    }

    def fail_immediately(*args, **kwargs):
        raise gate.GateFailure(failed)

    monkeypatch.setattr(gate, "run", fail_immediately)
    assert gate.main() == 1
    report = json.loads((output / "qualification-summary.json").read_text(encoding="utf8"))
    assert report["success"] is False
    assert report["verdict"] == "FAIL"
    assert report["checks"] == [failed]
    assert report["failure"] == "qualification failed at deliberate review failure (exit 9)"
    assert report["webkit_container"].endswith(
        "@sha256:5b8f294aff9041b7191c34a4bab3ac270157a28774d4b0660e9743297b697e48"
    )
    assert not (output / ".qualification-summary.json.tmp").exists()
