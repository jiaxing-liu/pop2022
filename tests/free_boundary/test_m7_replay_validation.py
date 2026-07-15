from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from scripts.run_m7_exact_response_qualification import validate_existing_replay


def _document(first: list[list[float]], second: list[list[float]]) -> dict:
    return {
        "git_commit": "a" * 40,
        "domain_certificate_id": "b" * 64,
        "exact_anchor_id": "c" * 64,
        "group_ids": ["PF1_pair"],
        "endpoint_state_ids": {
            "PF1_pair": ["1" * 64, "2" * 64, "3" * 64, "4" * 64]
        },
        "derivative_h_hat_per_current": first,
        "derivative_h2_hat_per_current": second,
    }


def test_full_replay_validation_rejects_self_consistent_tampered_derivatives() -> None:
    first = np.asarray([[1.0], [2.0]])
    second = np.asarray([[1.1], [2.1]])
    expected = _document(first.tolist(), second.tolist())
    source = json.dumps(expected, sort_keys=True).encode("utf-8")
    result = validate_existing_replay(
        existing_bytes=source,
        source_path=Path("prior.json"),
        expected_document=expected,
        derivative_h=first,
        derivative_h2=second,
    )
    assert result["success"] is True
    assert result["endpoint_states_recomputed"] is True

    tampered = _document((0.5 * first).tolist(), (0.5 * second).tolist())
    with pytest.raises(RuntimeError, match="full replay disagrees"):
        validate_existing_replay(
            existing_bytes=json.dumps(tampered, sort_keys=True).encode("utf-8"),
            source_path=Path("tampered.json"),
            expected_document=expected,
            derivative_h=first,
            derivative_h2=second,
        )
