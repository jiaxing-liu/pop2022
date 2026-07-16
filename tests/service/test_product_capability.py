from __future__ import annotations

import json
from pathlib import Path
import shutil

import pytest

from _service_helpers import ORIGIN, login

from service.product import (
    EXPECTED_GROUP_IDS,
    ProductCapabilityError,
    load_interactive_capability,
)


ROOT = Path(__file__).resolve().parents[2]


def _isolated_repository(tmp_path: Path) -> Path:
    repository = tmp_path / "repository"
    for relative in (
        "reference/expected_outputs/supported_current_domain.json",
        "reference/inputs/kernel_v1/preview-zero.request.json",
    ):
        target = repository / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative, target)
    return repository


def test_interactive_capability_matches_accepted_records() -> None:
    capability = load_interactive_capability(ROOT)

    assert capability.group_ids == EXPECTED_GROUP_IDS
    assert capability.case_id == "symmetric_baseline"
    assert capability.clipping_allowed is False
    assert capability.exact_geqdsk_qualified is True
    assert capability.normalized_radius == 0.02
    mapping = capability.to_mapping()
    assert mapping["contract_version"] == "1.0.0"
    assert len(mapping["baseline_currents_hat"]) == 7
    assert len(mapping["per_group_scale_hat"]) == 7


@pytest.mark.anyio
async def test_interactive_capability_is_published_by_authenticated_api(client) -> None:
    await login(client)
    response = await client.get("/v1/capabilities", headers={"Origin": ORIGIN})

    assert response.status_code == 200
    interactive = response.json()["interactive"]
    assert interactive["contract_version"] == "1.0.0"
    assert interactive["group_ids"] == list(EXPECTED_GROUP_IDS)
    assert interactive["normalized_radius"] == 0.02
    assert interactive["clipping_allowed"] is False
    assert interactive["exact_geqdsk_qualified"] is True


@pytest.mark.parametrize(
    ("relative_path", "mutate", "message"),
    [
        (
            "reference/expected_outputs/supported_current_domain.json",
            lambda value: value.update(certificate_id="0" * 64),
            "certificate",
        ),
        (
            "reference/expected_outputs/supported_current_domain.json",
            lambda value: value.update(group_ids=list(reversed(value["group_ids"]))),
            "group order",
        ),
        (
            "reference/expected_outputs/supported_current_domain.json",
            lambda value: value.update(normalized_radius=0.2),
            "radius",
        ),
        (
            "reference/expected_outputs/supported_current_domain.json",
            lambda value: value["baseline_currents_hat"].__setitem__(
                0, value["baseline_currents_hat"][0] + 1.0
            ),
            "certificate content",
        ),
        (
            "reference/inputs/kernel_v1/preview-zero.request.json",
            lambda value: value["payload"]["delta_currents_hat"].update(PF1_pair=1e-9),
            "zero-delta",
        ),
    ],
)
def test_interactive_capability_fails_closed_on_drift(
    tmp_path: Path, relative_path: str, mutate, message: str
) -> None:
    repository = _isolated_repository(tmp_path)
    path = repository / relative_path
    value = json.loads(path.read_text(encoding="utf-8"))
    mutate(value)
    path.write_text(json.dumps(value), encoding="utf-8")

    with pytest.raises(ProductCapabilityError, match=message):
        load_interactive_capability(repository)
