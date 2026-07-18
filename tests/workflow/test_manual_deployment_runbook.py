from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RUNBOOK = ROOT / "docs" / "MANUAL_DEPLOYMENT_UPDATE.md"


def _shell_blocks(text: str) -> str:
    return "\n".join(re.findall(r"```bash\n(.*?)```", text, flags=re.DOTALL))


def test_manual_deployment_runbook_contract() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    shell = _shell_blocks(text)

    for marker in (
        "Cloudflare Pages Direct Upload",
        "https://equilibrium.openfusionlab.com",
        "https://api.openfusionlab.com/health/ready",
        "openfusionlab-equilibrium-service:1.4.0-rsp004-r2",
        "58e73569287f14a7566c28f47702eaae215cf4f26201b0ca447b7a759c2cc135",
        "/home/cloud/software/openfusionlab/equilibrium/.venv/bin/python",
        "/home/cloud/software/openfusionlab/equilibrium/runtime/deployment.env",
        "/srv/openfusionlab/runtime/cloudflare/bootstrap-retry.private.json",
        "--branch m14-preview",
        "--branch main",
        "rollback-pages",
        "verify-backup",
        "deployment.container_evidence",
        "scripts.run_deployment_smoke",
        "scripts.run_remote_browser_qualification",
        "reference/original_checksums.sha256",
        "one-Python-Kernel",
        "COMPOSE=(",
        '"${COMPOSE[@]}" --profile maintenance',
    ):
        assert marker in text, marker

    for marker in (
        "source .env",
        ". .env",
        "git add .",
        "docker compose down -v",
        "docker volume prune",
        "git reset --hard",
        "web/src/path/to/edited-file",
        "$COMPOSE ",
    ):
        assert marker not in shell, marker


def test_manual_deployment_runbook_relative_links_exist() -> None:
    text = RUNBOOK.read_text(encoding="utf-8")
    for target in re.findall(r"\[[^]]+\]\(([^)]+)\)", text):
        if "://" in target or target.startswith("#"):
            continue
        assert (RUNBOOK.parent / target.split("#", 1)[0]).resolve().is_file(), target


def test_manual_deployment_runbook_referenced_repository_paths_exist() -> None:
    for relative in (
        "deployment/compose.yaml",
        "output/deployment/ui003-web-dist-manifest.json",
        "reference/inputs/kernel_v1/exact-geqdsk-zero.request.json",
        "scripts/check_single_kernel_architecture.py",
        "reference/original_checksums.sha256",
    ):
        assert (ROOT / relative).is_file(), relative
