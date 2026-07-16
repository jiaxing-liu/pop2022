#!/usr/bin/env python3
"""Run the complete M13 browser release-qualification gate.

The command intentionally regenerates live Python evidence before exercising
the async service, thin browser, independent GEQDSK readers and all three
pinned browser engines.  It never starts a second scientific implementation.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
OUTPUT = ROOT / "output" / "browser_qualification"
WEBKIT_OUTPUT = OUTPUT / "playwright-webkit"
GFILE = ROOT / "output" / "symmetric_baseline" / "gfile"
EXPECTED_GFILE_SHA256 = "878f333142a0071e35ad1bb3d3a6a5664fa363425919c4f1307f3d8a676c78b5"
WEBKIT_IMAGE = "mcr.microsoft.com/playwright:v1.61.1-noble@sha256:5b8f294aff9041b7191c34a4bab3ac270157a28774d4b0660e9743297b697e48"


class GateFailure(RuntimeError):
    def __init__(self, result: dict[str, object]):
        super().__init__(f"qualification failed at {result['name']} (exit {result['returncode']})")
        self.result = result


def run(
    name: str,
    command: list[str],
    *,
    cwd: Path = ROOT,
    env: dict[str, str] | None = None,
) -> dict[str, object]:
    started = time.perf_counter()
    print(f"\n== {name} ==", flush=True)
    try:
        completed = subprocess.run(command, cwd=cwd, env=env, check=False)
        returncode = completed.returncode
    except OSError as error:
        returncode = 127
        print(f"qualification command could not start: {error}", file=sys.stderr)
    elapsed = time.perf_counter() - started
    result = {
        "name": name,
        "command": command,
        "elapsed_time_s": elapsed,
        "returncode": returncode,
        "passed": returncode == 0,
    }
    if returncode:
        raise GateFailure(result)
    return result


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_summary(
    checks: list[dict[str, object]],
    *,
    success: bool,
    failure: str | None = None,
) -> None:
    passed_names = {str(check["name"]) for check in checks if check["passed"] is True}

    def optional_report(name: str, producing_gate: str) -> object | None:
        path = OUTPUT / name
        return (
            json.loads(path.read_text(encoding="utf8"))
            if producing_gate in passed_names and path.is_file()
            else None
        )

    gfile_sha256 = sha256(GFILE) if GFILE.is_file() else None
    summary = {
        "format": "openfusionlab_browser_qualification",
        "format_version": "1.0.0",
        "success": success,
        "verdict": "PASS" if success else "FAIL",
        "failure": failure,
        "python": sys.version.split()[0],
        "playwright": "1.61.1",
        "webkit_container": WEBKIT_IMAGE,
        "checks": checks,
        "parity": optional_report("parity-report.json", "browser semantic parity"),
        "build_performance": optional_report(
            "build-performance.json", "production build and byte budgets"
        ),
        "runtime_performance": optional_report(
            "runtime-performance.json", "Chromium and Firefox qualification"
        ),
        "canonical_gfile_sha256": gfile_sha256,
    }
    target = OUTPUT / "qualification-summary.json"
    temporary = OUTPUT / ".qualification-summary.json.tmp"
    temporary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")
    temporary.replace(target)


def main() -> int:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    WEBKIT_OUTPUT.mkdir(parents=True, exist_ok=True)
    host_env = {
        **os.environ,
        "PLAYWRIGHT_BROWSERS_PATH": str(ROOT / "design" / ".browsers"),
        "OFL_TEST_OUTPUT": str(OUTPUT / "playwright-host"),
    }
    checks: list[dict[str, object]] = []
    try:
        checks.append(
            run(
                "live Python browser corpus",
                [sys.executable, "scripts/generate_browser_parity_corpus.py"],
            )
        )
        checks.append(run("browser semantic parity", ["npm", "run", "test:parity"], cwd=WEB))
        checks.append(run("browser unit tests", ["npm", "run", "test:unit"], cwd=WEB))
        checks.append(run("production build and byte budgets", ["npm", "run", "build"], cwd=WEB))
        checks.append(run("async service boundary", [sys.executable, "-m", "pytest", "tests/service", "-q"]))
        checks.append(
            run(
                "independent GEQDSK compatibility",
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "tests/geqdsk",
                    "-m",
                    "external_geqdsk",
                    "-q",
                ],
            )
        )
        checks.append(run("strict Chromium regression matrix", ["npm", "run", "test:e2e"], cwd=WEB, env=host_env))
        checks.append(run("Chromium and Firefox qualification", ["npx", "playwright", "test", "--config=playwright.qualification.config.ts", "--project=chromium", "--project=firefox"], cwd=WEB, env=host_env))
        checks.append(
            run(
                "WebKit qualification in pinned official container",
                [
                    "docker",
                    "run",
                    "--rm",
                    "--ipc=host",
                    "-v",
                    f"{ROOT}:/work:ro",
                    "-v",
                    f"{WEBKIT_OUTPUT}:/results:rw",
                    "-w",
                    "/work/web",
                    "-e",
                    "PLAYWRIGHT_BROWSERS_PATH=/ms-playwright",
                    "-e",
                    "OFL_TEST_OUTPUT=/results",
                    "-e",
                    "OFL_READONLY_PREVIEW=1",
                    WEBKIT_IMAGE,
                    "npx",
                    "playwright",
                    "test",
                    "--config=playwright.qualification.config.ts",
                    "--project=webkit",
                ],
            )
        )
        checks.append(run("single Python Kernel architecture", [sys.executable, "scripts/check_single_kernel_architecture.py"]))
        checks.append(run("original source checksums", ["sha256sum", "-c", "--quiet", "reference/original_checksums.sha256"]))
        checks.append(run("complete Python repository", [sys.executable, "-m", "pytest", "-q"]))
        gfile_sha256 = sha256(GFILE)
        if gfile_sha256 != EXPECTED_GFILE_SHA256:
            raise GateFailure(
                {
                    "name": "canonical gfile identity",
                    "command": ["sha256", str(GFILE)],
                    "elapsed_time_s": 0.0,
                    "returncode": 1,
                    "passed": False,
                    "observed_sha256": gfile_sha256,
                }
            )
    except GateFailure as failure:
        checks.append(failure.result)
        write_summary(checks, success=False, failure=str(failure))
        print(str(failure), file=sys.stderr)
        return 1

    write_summary(checks, success=True)
    print(f"\nM13 qualification PASS ({len(checks)} gates)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
