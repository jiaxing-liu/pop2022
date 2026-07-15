#!/usr/bin/env python3
"""Machine-check the accepted single-Kernel architecture and plan crosswalk."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def validate_documents(
    documents: dict[str, str],
    *,
    budget: dict[str, object],
    env_example: str,
    gitignore: str,
) -> dict[str, object]:
    """Validate supplied document text so mutation tests are independent of I/O."""

    plan = documents["plan"]
    roadmap = documents["roadmap"]
    adr = documents["adr"]
    local = documents["local"]
    operations = documents["operations"]
    deployment = documents["deployment"]
    errors: list[str] = []

    rows = [
        int(match.group(1))
        for match in re.finditer(r"^\|\s*(\d+)\s*\|", plan, flags=re.MULTILINE)
        if 1 <= int(match.group(1)) <= 45
    ]
    if rows != list(range(1, 46)):
        errors.append("requested-task crosswalk must contain tasks 1 through 45 exactly once")

    for phrase in (
        "Benchmark pure TypeScript, Rust/WASM",
        "portable forward/response core in Web Worker",
        "Generate JSON, all requested CSVs, binary flux, PNG/SVG, GEQDSK, and a manifest-hashed ZIP entirely in-browser",
        "Pyodide scientific kernel",
    ):
        if phrase in plan + roadmap:
            errors.append(f"obsolete browser-scientific plan remains: {phrase}")

    required = {
        "ADR single source": (adr, "exactly one scientific source of truth"),
        "Kernel independence": (adr, "without HTTP, Docker, Cloudflare or a browser"),
        "thin client": (adr + roadmap, "thin browser"),
        "outbound Tunnel": (adr + local, "outbound-only"),
        "internal API": (local, "no public host port"),
        "single worker": (local, "initial concurrency is exactly one"),
        "SQLite WAL local-only": (local, "WAL is forbidden on NFS/network mounts"),
        "atomic success": (local, "atomic artifact manifest"),
        "online backup": (operations, "sqlite3.Connection.backup"),
        "restore drill": (operations, "Restore drill"),
        "second backup medium": (operations, "physically separate/off-host backup target"),
        "protected compute": (deployment, "Initial live compute is"),
        "no stale result": (operations, "no false success"),
        "deferred distributed stores": (
            adr + local,
            "Redis/PostgreSQL are deliberately deferred",
        ),
        "hard job isolation": (local, "disposable child process"),
        "hard deadline": (local, "hard 15-minute deadline"),
        "Tunnel origin network": (local, "`origin_net`"),
        "worker network isolation": (local, "`network_mode: none`"),
        "idempotent job submission": (local, "`Idempotency-Key`"),
        "numeric queue bound": (local, "global queued limit: 4"),
        "numeric owner bound": (local, "per-owner nonterminal exact-job limit: 2"),
        "numeric attempt bound": (local, "maximum execution attempts: 2"),
        "host-only session": (local, "`__Host-ofl_session`"),
        "null-origin rejection": (local, "`Origin: null`"),
        "non-root containers": (local, "fixed non-root UID/GID"),
        "read-only root": (local, "read-only root filesystem"),
        "capability drop": (local, "`cap_drop: ALL`"),
        "privilege escalation guard": (local, "`no-new-privileges`"),
        "secret recovery": (operations, "separate encrypted/offline operator channel"),
    }
    for name, (document, phrase) in required.items():
        if phrase not in document:
            errors.append(f"missing architecture invariant: {name}")

    if (
        budget.get("interpretation", {}).get("owner_decision")
        != "single_python_kernel_on_local_containerized_server"
        or budget.get("interpretation", {}).get("browser_scientific_kernel_rewrite")
        is not False
    ):
        errors.append("architecture disagrees with the accepted M7 workload decision")

    for key in (
        "CLOUDFLARE_API_TOKEN",
        "OPENFUSIONLAB_PROTECTED_PASSWORD",
    ):
        match = re.search(rf"^{key}=(.*)$", env_example, flags=re.MULTILINE)
        if match is None or match.group(1).strip():
            errors.append(f"tracked secret example {key} must exist and remain empty")

    secret_assignment = re.compile(
        r"(?mi)^\s*(?:export\s+)?"
        r"(CLOUDFLARE_API_TOKEN|CLOUDFLARE_TUNNEL_TOKEN|"
        r"OPENFUSIONLAB_PROTECTED_PASSWORD|OPENFUSIONLAB_SESSION_SECRET)"
        r"[\t ]*=[\t ]*([^\s#]+)"
    )
    supplied_text = "\n".join(documents.values()) + "\n" + env_example
    for match in secret_assignment.finditer(supplied_text):
        value = match.group(2).strip().strip("'\"")
        if value:
            errors.append(
                f"non-empty protected secret assignment found for {match.group(1)}"
            )

    ignored_lines = {
        line.strip()
        for line in gitignore.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    if not ({".env", "/.env"} & ignored_lines):
        errors.append("repository-local .env must be ignored")

    if re.search(r"(?m)^\s*-?\s*0\.0\.0\.0:\d+", local):
        errors.append("architecture must not publish an API port on 0.0.0.0")

    if re.search(r"(?i)(?<!no )exact failure falls back", adr + local + operations):
        errors.append("architecture contains an exact-to-preview stale fallback")

    return {
        "success": not errors,
        "status": "pass" if not errors else "fail",
        "task_crosswalk_count": len(rows),
        "single_python_kernel": "exactly one scientific source of truth" in adr,
        "browser_scientific_kernel_rewrite": False,
        "storage": "same_host_sqlite_wal_and_content_addressed_files",
        "exact_worker_concurrency": 1,
        "errors": errors,
    }


def validate() -> dict[str, object]:
    return validate_documents(
        {
            "plan": _read("docs/PROGRAM_EXECUTION_PLAN.md"),
            "roadmap": _read("docs/ROADMAP.md"),
            "adr": _read("docs/ADR-002-SINGLE-PYTHON-KERNEL.md"),
            "local": _read("docs/LOCAL_CONTAINER_ARCHITECTURE.md"),
            "operations": _read("docs/OPERATIONS_AND_RECOVERY.md"),
            "deployment": _read("docs/DEPLOYMENT_AND_SECRETS.md"),
        },
        budget=json.loads(_read("reference/expected_outputs/m7_compute_budget.json")),
        env_example=_read(".env.example"),
        gitignore=_read(".gitignore"),
    )


def main() -> int:
    result = validate()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
