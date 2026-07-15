"""Same-current comparison between an exact equilibrium and frozen-source preview."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

import numpy as np
from numpy.typing import NDArray

from solver.free_boundary.qualified_response import QualifiedEquilibriumResult
from solver.response.model import FrozenSourcePreview


FloatArray = NDArray[np.float64]
FORMAT_VERSION = "1.0.0"


def _valid_sha256(value: str) -> bool:
    return len(value) == 64 and all(
        character in "0123456789abcdef" for character in value
    )


@dataclass(frozen=True)
class ExactPreviewComparison:
    """Immutable nonzero model-form comparison at identical PF currents."""

    format_version: str
    comparison_kind: str
    domain_certificate_id: str
    exact_preview_anchor_id: str
    exact_state_id: str
    group_ids: tuple[str, ...]
    baseline_currents_hat: FloatArray
    delta_currents_hat: FloatArray
    currents_hat: FloatArray
    observable_names: tuple[str, ...]
    exact_observables: Mapping[str, float]
    preview_observables: Mapping[str, float]
    model_form_difference: Mapping[str, float]
    preview_model: str
    preview_is_equilibrium: bool
    preview_geqdsk_export_allowed: bool
    success: bool
    status: str
    warnings: tuple[str, ...]
    errors: tuple[str, ...]

    def __post_init__(self) -> None:
        if (
            self.format_version != FORMAT_VERSION
            or self.comparison_kind != "same_current_preview_minus_exact"
            or not _valid_sha256(self.domain_certificate_id)
            or not _valid_sha256(self.exact_preview_anchor_id)
            or not _valid_sha256(self.exact_state_id)
            or not self.group_ids
            or len(set(self.group_ids)) != len(self.group_ids)
            or not self.observable_names
            or len(set(self.observable_names)) != len(self.observable_names)
        ):
            raise ValueError("exact/preview comparison identity is invalid")
        vectors = (
            self.baseline_currents_hat,
            self.delta_currents_hat,
            self.currents_hat,
        )
        if any(
            value.shape != (len(self.group_ids),)
            or value.flags.writeable
            or not np.all(np.isfinite(value))
            for value in vectors
        ):
            raise ValueError("exact/preview comparison current vector is invalid")
        if not np.array_equal(
            self.baseline_currents_hat + self.delta_currents_hat,
            self.currents_hat,
        ):
            raise ValueError("exact/preview comparison currents do not decompose")
        expected_names = set(self.observable_names)
        if any(
            set(mapping) != expected_names
            or not all(np.isfinite(value) for value in mapping.values())
            for mapping in (
                self.exact_observables,
                self.preview_observables,
                self.model_form_difference,
            )
        ):
            raise ValueError("exact/preview comparison observable mapping is invalid")
        for name in self.observable_names:
            expected = self.preview_observables[name] - self.exact_observables[name]
            if self.model_form_difference[name] != expected:
                raise ValueError("exact/preview model-form difference is inconsistent")
        if (
            not self.success
            or self.status != "qualified_same_current_comparison"
            or self.preview_model != "frozen_source_preview"
            or self.preview_is_equilibrium
            or self.preview_geqdsk_export_allowed
            or self.errors
        ):
            raise ValueError("exact/preview comparison truth flags are invalid")


def compare_exact_and_preview(
    exact: QualifiedEquilibriumResult,
    preview: FrozenSourcePreview,
) -> ExactPreviewComparison:
    """Compare two independently evaluated models at exactly the same currents."""

    if (
        not exact.success
        or exact.state is None
        or exact.requested_currents_hat is None
        or not preview.success
    ):
        raise ValueError("failed_validation:comparison_requires_successful_results")
    if exact.state.group_ids != preview.group_ids:
        raise ValueError("failed_validation:comparison_group_order")
    if preview.anchor_kind != "free_boundary_exact_anchor":
        raise ValueError("failed_validation:comparison_requires_exact_preview_anchor")
    if not np.array_equal(exact.requested_currents_hat, preview.currents_hat):
        raise ValueError("failed_validation:comparison_current_mismatch")
    names = tuple(exact.observables)
    if tuple(preview.observables) != names:
        raise ValueError("failed_validation:comparison_observable_order")
    exact_values = MappingProxyType(
        {name: float(exact.observables[name]) for name in names}
    )
    preview_values = MappingProxyType(
        {name: float(preview.observables[name]) for name in names}
    )
    difference = MappingProxyType(
        {name: preview_values[name] - exact_values[name] for name in names}
    )
    baseline = np.array(preview.baseline_currents_hat, copy=True, dtype=np.float64)
    delta = np.array(preview.delta_currents_hat, copy=True, dtype=np.float64)
    currents = np.array(preview.currents_hat, copy=True, dtype=np.float64)
    for value in (baseline, delta, currents):
        value.setflags(write=False)
    return ExactPreviewComparison(
        format_version=FORMAT_VERSION,
        comparison_kind="same_current_preview_minus_exact",
        domain_certificate_id=exact.domain_certificate_id,
        exact_preview_anchor_id=preview.anchor_id,
        exact_state_id=exact.state.state_id,
        group_ids=preview.group_ids,
        baseline_currents_hat=baseline,
        delta_currents_hat=delta,
        currents_hat=currents,
        observable_names=names,
        exact_observables=exact_values,
        preview_observables=preview_values,
        model_form_difference=difference,
        preview_model=preview.model,
        preview_is_equilibrium=preview.is_equilibrium,
        preview_geqdsk_export_allowed=preview.geqdsk_export_allowed,
        success=True,
        status="qualified_same_current_comparison",
        warnings=(
            "model_form_difference is preview minus exact at identical PF currents",
        ),
        errors=(),
    )
