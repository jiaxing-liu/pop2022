from __future__ import annotations

import copy
import json
from pathlib import Path

from scripts.check_single_kernel_architecture import validate, validate_documents


ROOT = Path(__file__).resolve().parents[2]


def _inputs() -> tuple[dict[str, str], dict[str, object], str, str]:
    documents = {
        "plan": (ROOT / "docs/PROGRAM_EXECUTION_PLAN.md").read_text(),
        "roadmap": (ROOT / "docs/ROADMAP.md").read_text(),
        "adr": (ROOT / "docs/ADR-002-SINGLE-PYTHON-KERNEL.md").read_text(),
        "local": (ROOT / "docs/LOCAL_CONTAINER_ARCHITECTURE.md").read_text(),
        "operations": (ROOT / "docs/OPERATIONS_AND_RECOVERY.md").read_text(),
        "deployment": (ROOT / "docs/DEPLOYMENT_AND_SECRETS.md").read_text(),
    }
    budget = json.loads(
        (ROOT / "reference/expected_outputs/m7_compute_budget.json").read_text()
    )
    return (
        documents,
        budget,
        (ROOT / ".env.example").read_text(),
        (ROOT / ".gitignore").read_text(),
    )


def test_single_kernel_architecture_and_remaining_task_crosswalk() -> None:
    result = validate()
    assert result["success"], result["errors"]
    assert result["task_crosswalk_count"] == 45
    assert result["single_python_kernel"] is True
    assert result["browser_scientific_kernel_rewrite"] is False
    assert result["storage"] == "same_host_sqlite_wal_and_content_addressed_files"
    assert result["exact_worker_concurrency"] == 1


def test_architecture_mutations_are_rejected() -> None:
    documents, budget, env_example, gitignore = _inputs()

    duplicate = copy.deepcopy(documents)
    duplicate["plan"] += "\n| 45 | PLANNED | duplicate |\n"
    assert not validate_documents(
        duplicate, budget=budget, env_example=env_example, gitignore=gitignore
    )["success"]

    browser_kernel = copy.deepcopy(documents)
    browser_kernel["roadmap"] += "\nPyodide scientific kernel\n"
    assert not validate_documents(
        browser_kernel, budget=budget, env_example=env_example, gitignore=gitignore
    )["success"]

    public_port = copy.deepcopy(documents)
    public_port["local"] += '\n  - 0.0.0.0:8000\n'
    assert not validate_documents(
        public_port, budget=budget, env_example=env_example, gitignore=gitignore
    )["success"]

    stale_fallback = copy.deepcopy(documents)
    stale_fallback["operations"] += "\nExact failure falls back to preview.\n"
    assert not validate_documents(
        stale_fallback, budget=budget, env_example=env_example, gitignore=gitignore
    )["success"]

    leaked_secret = env_example.replace(
        "CLOUDFLARE_API_TOKEN=", "CLOUDFLARE_API_TOKEN=not-a-real-token"
    )
    assert not validate_documents(
        documents, budget=budget, env_example=leaked_secret, gitignore=gitignore
    )["success"]

    wrong_budget = copy.deepcopy(budget)
    wrong_budget["interpretation"]["browser_scientific_kernel_rewrite"] = True
    assert not validate_documents(
        documents, budget=wrong_budget, env_example=env_example, gitignore=gitignore
    )["success"]

    document_secret = copy.deepcopy(documents)
    document_secret["local"] += (
        "\nOPENFUSIONLAB_PROTECTED_PASSWORD=sentinel-not-real\n"
    )
    result = validate_documents(
        document_secret,
        budget=budget,
        env_example=env_example,
        gitignore=gitignore,
    )
    assert not result["success"]
    assert any("non-empty protected secret" in error for error in result["errors"])


def test_each_review_repair_is_a_required_architecture_invariant() -> None:
    documents, budget, env_example, gitignore = _inputs()
    mutations = {
        "local": (
            "disposable child process",
            "hard 15-minute deadline",
            "`origin_net`",
            "`network_mode: none`",
            "`Idempotency-Key`",
            "global queued limit: 4",
            "per-owner nonterminal exact-job limit: 2",
            "maximum execution attempts: 2",
            "`__Host-ofl_session`",
            "`Origin: null`",
            "fixed non-root UID/GID",
            "read-only root filesystem",
            "`cap_drop: ALL`",
            "`no-new-privileges`",
        ),
        "operations": ("separate encrypted/offline operator channel",),
    }
    for document_name, phrases in mutations.items():
        for phrase in phrases:
            mutated = copy.deepcopy(documents)
            assert phrase in mutated[document_name]
            mutated[document_name] = mutated[document_name].replace(phrase, "")
            result = validate_documents(
                mutated,
                budget=budget,
                env_example=env_example,
                gitignore=gitignore,
            )
            assert not result["success"], phrase
