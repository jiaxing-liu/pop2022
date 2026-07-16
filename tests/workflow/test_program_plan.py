from __future__ import annotations

import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def test_requested_tasks_are_mapped_exactly_once() -> None:
    plan = (ROOT / "docs" / "PROGRAM_EXECUTION_PLAN.md").read_text(encoding="utf-8")
    numbers = [
        int(match.group(1))
        for match in re.finditer(r"^\|\s*(\d+)\s*\|", plan, flags=re.MULTILINE)
    ]
    assert numbers == list(range(1, 46))


def test_remaining_milestones_and_finish_line_are_present() -> None:
    plan = (ROOT / "docs" / "PROGRAM_EXECUTION_PLAN.md").read_text(encoding="utf-8")
    for milestone in range(2, 16):
        assert f"### M{milestone} " in plan
    assert "zero open critical/major findings" in plan
    assert "openfusionlab.com" in plan


def test_dotenv_is_ignored_and_example_contains_no_secret_values() -> None:
    for relative in (".env", ".env.local", ".dev.vars", ".dev.vars.preview", ".wrangler/state"):
        ignored = subprocess.run(
            ["git", "-C", str(ROOT), "check-ignore", "--quiet", relative],
            check=False,
        )
        assert ignored.returncode == 0, relative

    values: dict[str, str] = {}
    for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        key, value = stripped.split("=", 1)
        values[key] = value
    assert values["CLOUDFLARE_API_TOKEN"] == ""
    assert values["CLOUDFLARE_ACCOUNT_ID"] == ""
    assert values["CLOUDFLARE_ZONE"] == "openfusionlab.com"
    assert values["OPENFUSIONLAB_PROTECTED_PASSWORD"] == ""
    assert values["OPENFUSIONLAB_PROTECTED_USERNAME"] == "jxliu"


def test_preview_and_exact_response_are_not_conflated() -> None:
    plan = (ROOT / "docs" / "PROGRAM_EXECUTION_PLAN.md").read_text(encoding="utf-8")
    assert "model=frozen_source_preview" in plan
    assert "is_equilibrium=false" in plan
    assert "model=re_equilibrated" in plan
    assert "bridge-qualified exact free-boundary anchor" in plan
    assert "generally first-order" in plan
    assert "model-form difference to M5" in plan
