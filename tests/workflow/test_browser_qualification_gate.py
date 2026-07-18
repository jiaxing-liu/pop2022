from __future__ import annotations

import json
from pathlib import Path

import scripts.run_browser_qualification as gate
import scripts.generate_browser_parity_corpus as parity
from solver.kernel import KERNEL_VERSION


def test_browser_parity_corpus_tracks_current_kernel_golden_version() -> None:
    expected = f"kernel_v{KERNEL_VERSION.replace('.', '_')}"
    assert parity.GOLDEN_ROOT.name == expected
    assert parity.GOLDEN_ROOT.is_dir()
    for name in parity._requests():
        assert (parity.GOLDEN_ROOT / name.replace(".request.json", ".golden.json")).is_file()
    browser_check = (
        Path(__file__).resolve().parents[2] / "web/scripts/check-live-parity.mjs"
    ).read_text(encoding="utf-8")
    assert "response_baseline: data.response_baseline" in browser_check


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
