from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from solver.reference.coil_response import unit_response_matrix


def test_anchor_is_content_addressed_read_only_and_rectangular(symmetric_anchor):
    assert len(symmetric_anchor.R_hat) != len(symmetric_anchor.Z_hat)
    for array in (
        symmetric_anchor.R_hat,
        symmetric_anchor.Z_hat,
        symmetric_anchor.psi_plasma_hat,
        symmetric_anchor.psi_coils_hat,
        symmetric_anchor.psi_total_hat,
        symmetric_anchor.baseline_currents_hat,
        symmetric_anchor.source_lcfs_points_hat,
    ):
        assert not array.flags.writeable
    tampered_plasma = symmetric_anchor.psi_plasma_hat.copy()
    tampered_total = symmetric_anchor.psi_total_hat.copy()
    tampered_plasma[3, 7] += 1.0e-8
    tampered_total[3, 7] += 1.0e-8
    tampered_plasma.setflags(write=False)
    tampered_total.setflags(write=False)
    with pytest.raises(ValueError, match="content SHA-256"):
        replace(
            symmetric_anchor,
            psi_plasma_hat=tampered_plasma,
            psi_total_hat=tampered_total,
        )
    mutable = symmetric_anchor.R_hat.copy()
    with pytest.raises(ValueError, match="immutable"):
        replace(symmetric_anchor, R_hat=mutable)
    tampered_curve = symmetric_anchor.source_lcfs_points_hat.copy()
    tampered_curve[10, 0] += 0.02
    tampered_curve.setflags(write=False)
    with pytest.raises(ValueError, match="content SHA-256"):
        replace(symmetric_anchor, source_lcfs_points_hat=tampered_curve)
    changed_filaments = (
        replace(
            symmetric_anchor.filaments[0],
            R_hat=symmetric_anchor.filaments[0].R_hat + 0.01,
        ),
        *symmetric_anchor.filaments[1:],
    )
    with pytest.raises(ValueError, match="content SHA-256"):
        replace(symmetric_anchor, filaments=changed_filaments)


def test_zero_delta_is_array_identical_and_truth_flags_are_immutable(symmetric_engine):
    result = symmetric_engine.anchor_preview
    assert result.success
    assert result.model == "frozen_source_preview"
    assert result.is_equilibrium is False
    assert result.geqdsk_export_allowed is False
    assert np.array_equal(result.psi_anchor_hat, result.psi_preview_hat)
    assert np.count_nonzero(result.psi_delta_coils_hat) == 0
    assert result.diagnostics.plasma_unchanged is True
    assert result.psi_preview_hat.shape == (
        len(result.Z_hat),
        len(result.R_hat),
    )


def test_every_group_matches_direct_green_at_asymmetric_heldout_points(
    symmetric_engine,
):
    fractions = np.array(
        [0.031, 0.097, 0.173, 0.269, 0.347, 0.443, 0.557, 0.641, 0.733, 0.811, 0.887, 0.953]
    )
    anchor = symmetric_engine.anchor
    R = anchor.R_hat[0] + fractions * (anchor.R_hat[-1] - anchor.R_hat[0])
    Z = anchor.Z_hat[0] + np.roll(fractions, 5) * (
        anchor.Z_hat[-1] - anchor.Z_hat[0]
    )
    direct = unit_response_matrix(
        R, Z, anchor.filaments, anchor.current_groups
    )
    interpolated = symmetric_engine.group_response_at(R, Z)
    assert interpolated.shape == direct.shape == (12, len(anchor.current_groups))
    assert np.max(np.abs(interpolated - direct)) < 1.0e-9


def test_exact_superposition_linearity_and_sign_reversal(symmetric_engine):
    radii = symmetric_engine.per_group_trust_radii_hat
    first = np.zeros(len(radii))
    second = np.zeros(len(radii))
    first[0] = 0.15 * radii[0]
    second[3] = -0.12 * radii[3]
    plus = symmetric_engine.evaluate(first)
    minus = symmetric_engine.evaluate(-first)
    combined = symmetric_engine.evaluate(first + second)
    separate = symmetric_engine.evaluate(second)
    assert all(value.success for value in (plus, minus, combined, separate))
    assert np.array_equal(plus.psi_preview_hat, plus.psi_anchor_hat + plus.psi_delta_coils_hat)
    assert np.allclose(plus.psi_delta_coils_hat, -minus.psi_delta_coils_hat, atol=1e-18)
    assert np.allclose(
        combined.psi_delta_coils_hat,
        plus.psi_delta_coils_hat + separate.psi_delta_coils_hat,
        rtol=2e-15,
        atol=2e-18,
    )
    assert plus.diagnostics.field_superposition_maximum_error_hat == 0.0


def test_group_response_rejects_nonfinite_and_out_of_domain_coordinates(
    symmetric_engine,
):
    with pytest.raises(ValueError, match="finite"):
        symmetric_engine.group_response_at(np.nan, 0.0)
    with pytest.raises(ValueError, match="outside"):
        symmetric_engine.group_response_at(
            symmetric_engine.anchor.R_hat[-1] + 0.1, 0.0
        )
