from __future__ import annotations

from dataclasses import replace

import numpy as np
import pytest

from solver.free_boundary.continuation import continue_currents
from solver.free_boundary.domain import candidate_domain, domain_from_mapping


def test_candidate_domain_is_an_exact_nonclipping_ellipsoid(
    exact_free_boundary_anchor,
):
    scales = np.linspace(0.1, 0.7, len(exact_free_boundary_anchor.currents_hat))
    domain = candidate_domain(exact_free_boundary_anchor, scales)
    assert domain.contains(exact_free_boundary_anchor.currents_hat)
    endpoint = np.array(exact_free_boundary_anchor.currents_hat, copy=True)
    endpoint[2] += 0.02 * scales[2]
    assert domain.contains(endpoint)
    domain.require(endpoint)
    outside = np.array(endpoint, copy=True)
    outside[2] += 1.0e-6 * scales[2]
    untouched = np.array(outside, copy=True)
    assert not domain.contains(outside)
    with pytest.raises(ValueError, match="outside_qualified_current_domain"):
        domain.require(outside)
    assert np.array_equal(outside, untouched)


def test_domain_boundary_allows_only_derived_absolute_current_roundoff(
    exact_free_boundary_anchor,
):
    scales = np.linspace(4.0e-6, 1.3e-5, len(exact_free_boundary_anchor.currents_hat))
    domain = candidate_domain(exact_free_boundary_anchor, scales)
    endpoint = np.array(exact_free_boundary_anchor.currents_hat, copy=True)
    endpoint[-1] += domain.normalized_radius * scales[-1]
    assert domain.contains(endpoint)
    assert abs(domain.norm(endpoint) - domain.normalized_radius) <= (
        domain.membership_roundoff_bound(endpoint)
    )
    clearly_outside = np.array(endpoint, copy=True)
    clearly_outside[-1] += 1.0e-6 * scales[-1]
    assert not domain.contains(clearly_outside)


def test_domain_identity_and_state_binding_reject_mutations(
    exact_free_boundary_anchor,
):
    scales = np.ones(len(exact_free_boundary_anchor.currents_hat))
    domain = candidate_domain(exact_free_boundary_anchor, scales)
    round_trip = domain_from_mapping(domain.to_mapping())
    assert round_trip.certificate_id == domain.certificate_id
    domain.require_state(exact_free_boundary_anchor)
    with pytest.raises(ValueError, match="certificate content"):
        replace(domain, normalized_radius=0.01)
    foreign_domain = replace(domain, exact_anchor_id="0" * 64, certificate_id="")
    with pytest.raises(ValueError, match="state identity"):
        foreign_domain.require_state(exact_free_boundary_anchor)


def test_qualified_domain_accepts_a_full_sha1_or_sha256_commit_identifier(
    exact_free_boundary_anchor,
):
    candidate = candidate_domain(
        exact_free_boundary_anchor,
        np.ones(len(exact_free_boundary_anchor.currents_hat)),
    )
    sha1 = replace(
        candidate,
        status="qualified_local_v1",
        qualification_report_sha256="a" * 64,
        qualification_commit="b" * 40,
        certificate_id="",
    )
    assert sha1.qualification_commit == "b" * 40
    sha256 = replace(sha1, qualification_commit="c" * 64, certificate_id="")
    assert sha256.qualification_commit == "c" * 64
    with pytest.raises(ValueError, match="full commit"):
        replace(sha1, qualification_commit="d" * 39, certificate_id="")


@pytest.mark.parametrize(
    "mutation",
    [
        lambda value: value | {"clipping_allowed": True},
        lambda value: value | {"hidden": 1},
        lambda value: value | {"normalized_radius": 0.0200001},
        lambda value: value | {"per_group_scale_hat": [1.0] * 6, "certificate_id": ""},
    ],
)
def test_domain_schema_rejects_expansion_clipping_and_unknowns(
    exact_free_boundary_anchor, mutation
):
    domain = candidate_domain(
        exact_free_boundary_anchor,
        np.linspace(0.1, 0.7, len(exact_free_boundary_anchor.currents_hat)),
    )
    with pytest.raises(ValueError):
        domain_from_mapping(mutation(domain.to_mapping()))


def test_outside_domain_is_rejected_before_solver_call(
    monkeypatch,
    free_boundary_solver,
    exact_free_boundary_anchor,
):
    radii = np.ones(len(exact_free_boundary_anchor.group_ids)) * 1.0e-4
    domain = candidate_domain(exact_free_boundary_anchor, radii)
    requested = np.array(exact_free_boundary_anchor.currents_hat, copy=True)
    requested[0] += 0.0201 * radii[0]
    calls = 0

    def forbidden(*args, **kwargs):
        nonlocal calls
        calls += 1
        raise AssertionError("outside-domain request reached nonlinear solver")

    monkeypatch.setattr(free_boundary_solver, "solve", forbidden)
    result = continue_currents(
        free_boundary_solver,
        exact_free_boundary_anchor,
        requested,
        supported_domain=domain,
    )
    assert not result.success
    assert result.status == "outside_qualified_current_domain"
    assert result.attempts == ()
    assert calls == 0
