from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from solver.free_boundary.qualified_response import MAX_H_H2_SCALED_DIFFERENCE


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
        assert document["maximum_h_h2_scaled_difference"] < MAX_H_H2_SCALED_DIFFERENCE
        endpoint_ids = document["endpoint_state_ids"][group]
        assert len(endpoint_ids) == len(set(endpoint_ids)) == 4
        assert all(len(identifier) == 64 for identifier in endpoint_ids)
        records = document["endpoint_comparisons"][group]
        labels = ("plus_h", "minus_h", "plus_h2", "minus_h2")
        assert set(records) == set(labels)
        for label, state_id in zip(labels, endpoint_ids, strict=True):
            record = records[label]
            assert record["exact_state_id"] == state_id
            assert record["comparison_kind"] == "same_current_preview_minus_exact"
            assert record["comparison_status"] == "qualified_same_current_comparison"
            assert record["preview_truth"] == {
                "model": "frozen_source_preview",
                "is_equilibrium": False,
                "geqdsk_export_allowed": False,
            }
            delta = np.asarray(record["delta_currents_hat"], dtype=float)
            currents = np.asarray(record["currents_hat"], dtype=float)
            np.testing.assert_array_equal(
                currents, np.asarray(DOMAIN["baseline_currents_hat"]) + delta
            )
            assert set(record["exact_observables"]) == set(current_names)
            assert set(record["preview_observables"]) == set(current_names)
            assert set(record["model_form_difference"]) == set(current_names)
            for name in current_names:
                assert record["model_form_difference"][name] == (
                    record["preview_observables"][name]
                    - record["exact_observables"][name]
                )

        step_h = (
            document["normalized_radius_h"]
            * DOMAIN["per_group_scale_hat"][DOMAIN["group_ids"].index(group)]
        )
        replay_h = (
            np.asarray(
                [records["plus_h"]["exact_observables"][name] for name in current_names]
            )
            - np.asarray(
                [records["minus_h"]["exact_observables"][name] for name in current_names]
            )
        ) / (2.0 * step_h)
        replay_h2 = (
            np.asarray(
                [records["plus_h2"]["exact_observables"][name] for name in current_names]
            )
            - np.asarray(
                [records["minus_h2"]["exact_observables"][name] for name in current_names]
            )
        ) / step_h
        np.testing.assert_array_equal(replay_h[:, None], first)
        np.testing.assert_array_equal(replay_h2[:, None], second)
        assert document["maximum_absolute_model_form_difference"] > 0.0
        assert document["endpoint_replay"] == {
            "endpoint_states_recomputed": True,
            "derivative_h_reconstructed_from_endpoint_observables": True,
            "derivative_h2_reconstructed_from_endpoint_observables": True,
            "preview_and_exact_used_identical_currents": True,
        }
        replay = document["replay_validation"]
        assert replay["success"] is True
        assert replay["endpoint_states_recomputed"] is True
        assert replay["endpoint_state_ids_match"] is True
        assert replay["identity_match"] is True
        assert replay["derivative_h_exact_match"] is True
        assert replay["derivative_h2_exact_match"] is True
        assert len(replay["source_sha256"]) == 64
