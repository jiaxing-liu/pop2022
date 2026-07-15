from __future__ import annotations

import json
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
DOMAIN = json.loads(
    (ROOT / "reference/expected_outputs/supported_current_domain.json").read_text(
        encoding="utf-8"
    )
)
ARTIFACTS = {
    "PF1_pair": ROOT / "reference/expected_outputs/m7_exact_response_PF1_pair.json",
    "PF2_pair": ROOT / "reference/expected_outputs/m7_exact_response_PF2_pair.json",
    "PF4_pair": ROOT / "reference/expected_outputs/m7_exact_response_PF4_pair.json",
}


def test_m7_exact_response_artifacts_are_complete_and_consistent() -> None:
    names: tuple[str, ...] | None = None
    for group, path in ARTIFACTS.items():
        document = json.loads(path.read_text(encoding="utf-8"))
        assert document["success"] is True
        assert document["status"] == "qualified_exact_response"
        assert document["qualification_status"] == "qualified_local_v1"
        assert document["domain_certificate_id"] == DOMAIN["certificate_id"]
        assert document["exact_anchor_id"] == DOMAIN["exact_anchor_id"]
        assert document["group_ids"] == [group]
        assert document["normalized_radius_h"] == 0.01
        assert document["normalized_radius_h2"] == 0.005
        assert document["response_effect_significance_fraction"] == 1.0e-10
        current_names = tuple(document["observable_names"])
        assert current_names
        if names is None:
            names = current_names
        else:
            assert current_names == names

        first = np.asarray(document["derivative_h_hat_per_current"], dtype=float)
        second = np.asarray(document["derivative_h2_hat_per_current"], dtype=float)
        absolute = np.asarray(document["h_h2_absolute_difference"], dtype=float)
        scaled = np.asarray(document["h_h2_scaled_difference"], dtype=float)
        significant = np.asarray(document["significant_response_mask"], dtype=bool)
        shape = (len(current_names), 1)
        assert first.shape == second.shape == absolute.shape == scaled.shape == shape
        assert significant.shape == shape
        assert np.all(np.isfinite(first))
        assert np.all(np.isfinite(second))
        assert np.all(np.isfinite(scaled))
        np.testing.assert_allclose(absolute, np.abs(first - second), rtol=0.0, atol=0.0)
        assert significant.any()
        assert (~significant).any()
        assert not significant[current_names.index("axis_Z_hat"), 0]
        assert document["maximum_h_h2_scaled_difference"] == float(np.max(scaled))
        assert document["maximum_significant_h_h2_relative_difference"] == float(
            np.max(scaled[significant], initial=0.0)
        )
        assert document["maximum_insignificant_effect_floor_fraction"] == float(
            np.max(scaled[~significant], initial=0.0)
        )
        # This is a frozen regression ceiling above the observed 4.44% worst
        # h/h2 diagnostic, not a claimed convergence order proof.
        assert document["maximum_h_h2_scaled_difference"] < 0.05
        endpoint_ids = document["endpoint_state_ids"][group]
        assert len(endpoint_ids) == len(set(endpoint_ids)) == 4
        assert all(len(identifier) == 64 for identifier in endpoint_ids)
        reclassification = document["diagnostic_reclassification"]
        assert reclassification["endpoint_states_recomputed"] is False
        assert len(reclassification["source_sha256"]) == 64
