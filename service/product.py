"""Validated non-scientific metadata for the first interactive product case.

This module does not calculate a field, geometry, response, or equilibrium. It
checks that the service is exposing the accepted, content-addressed request
domain rather than asking a browser to duplicate repository knowledge.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any, Mapping

from solver.free_boundary.domain import domain_from_mapping


INTERACTIVE_CONTRACT_VERSION = "1.0.0"
EXPECTED_CASE_ID = "symmetric_baseline"
EXPECTED_DOMAIN_CERTIFICATE_ID = (
    "de2dfd472824307b7a08618049a3d847386ca4957df525b605f69a6c4117761e"
)
EXPECTED_EXACT_ANCHOR_ID = (
    "e3eb11a4ca79d798349194cb33ee8b8cbdc3ea1aea12d9c417f38bcbd5a91d83"
)
EXPECTED_GROUP_IDS = (
    "PF1_pair",
    "PF2_pair",
    "PF3_pair",
    "PF4_pair",
    "PF5_pair",
    "PF6_pair",
    "PF7_pair",
)
EXPECTED_NORMALIZED_RADIUS = 0.02


class ProductCapabilityError(RuntimeError):
    """The repository no longer contains the accepted interactive capability."""


def _read_object(path: Path) -> Mapping[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ProductCapabilityError(f"cannot read accepted product metadata: {path}") from error
    if not isinstance(value, Mapping):
        raise ProductCapabilityError(f"accepted product metadata must be an object: {path}")
    return value


def _finite_vector(value: Any, *, name: str, positive: bool = False) -> tuple[float, ...]:
    if not isinstance(value, list) or len(value) != len(EXPECTED_GROUP_IDS):
        raise ProductCapabilityError(f"{name} must have one value per accepted PF group")
    result: list[float] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise ProductCapabilityError(f"{name} must contain only numbers")
        number = float(item)
        if not math.isfinite(number) or (positive and number <= 0.0):
            raise ProductCapabilityError(f"{name} contains an invalid value")
        result.append(number)
    return tuple(result)


@dataclass(frozen=True)
class InteractiveCapability:
    case_id: str
    domain_certificate_id: str
    exact_anchor_id: str
    group_ids: tuple[str, ...]
    baseline_currents_hat: tuple[float, ...]
    per_group_scale_hat: tuple[float, ...]
    normalized_radius: float
    definition: str
    clipping_allowed: bool
    exact_geqdsk_qualified: bool

    def to_mapping(self) -> dict[str, Any]:
        return {
            "contract_version": INTERACTIVE_CONTRACT_VERSION,
            "case_id": self.case_id,
            "domain_certificate_id": self.domain_certificate_id,
            "exact_anchor_id": self.exact_anchor_id,
            "group_ids": list(self.group_ids),
            "baseline_currents_hat": list(self.baseline_currents_hat),
            "per_group_scale_hat": list(self.per_group_scale_hat),
            "normalized_radius": self.normalized_radius,
            "definition": self.definition,
            "clipping_allowed": self.clipping_allowed,
            "exact_geqdsk_qualified": self.exact_geqdsk_qualified,
        }


def load_interactive_capability(repository_root: Path) -> InteractiveCapability:
    domain_path = repository_root / "reference/expected_outputs/supported_current_domain.json"
    preview_path = repository_root / "reference/inputs/kernel_v1/preview-zero.request.json"
    domain = _read_object(domain_path)
    preview = _read_object(preview_path)

    group_ids = domain.get("group_ids")
    if group_ids != list(EXPECTED_GROUP_IDS):
        raise ProductCapabilityError("accepted PF group order has drifted")
    if domain.get("case_id") != EXPECTED_CASE_ID:
        raise ProductCapabilityError("accepted interactive case has drifted")
    if domain.get("certificate_id") != EXPECTED_DOMAIN_CERTIFICATE_ID:
        raise ProductCapabilityError("accepted current-domain certificate has drifted")
    if domain.get("exact_anchor_id") != EXPECTED_EXACT_ANCHOR_ID:
        raise ProductCapabilityError("accepted exact anchor has drifted")
    if domain.get("format_version") != INTERACTIVE_CONTRACT_VERSION:
        raise ProductCapabilityError("accepted current-domain format is unsupported")
    if domain.get("production_ready") is not True or domain.get("status") != "qualified_local_v1":
        raise ProductCapabilityError("interactive current domain is not production-qualified")
    if domain.get("clipping_allowed") is not False:
        raise ProductCapabilityError("interactive current clipping must remain disabled")
    if domain.get("exact_geqdsk_qualified") is not True:
        raise ProductCapabilityError("accepted exact GEQDSK qualification has drifted")
    radius = domain.get("normalized_radius")
    if (
        isinstance(radius, bool)
        or not isinstance(radius, (int, float))
        or not math.isfinite(float(radius))
        or float(radius) != EXPECTED_NORMALIZED_RADIUS
    ):
        raise ProductCapabilityError("accepted normalized current radius has drifted")
    definition = domain.get("definition")
    if definition != "sum(((I-I0)/per_group_scale)^2) <= normalized_radius^2":
        raise ProductCapabilityError("accepted current-domain definition has drifted")
    try:
        # Recompute the certificate from all identity fields. Checking only the
        # stored certificate string would allow baseline/scale drift to pass.
        domain_from_mapping(domain)
    except ValueError as error:
        raise ProductCapabilityError(
            "accepted current-domain certificate content is invalid"
        ) from error

    payload = preview.get("payload")
    if (
        preview.get("contract_version") != INTERACTIVE_CONTRACT_VERSION
        or preview.get("operation") != "preview"
        or not isinstance(payload, Mapping)
        or payload.get("domain_certificate_id") != EXPECTED_DOMAIN_CERTIFICATE_ID
        or payload.get("exact_anchor_id") != EXPECTED_EXACT_ANCHOR_ID
        or payload.get("include_response_jacobian") is not False
    ):
        raise ProductCapabilityError("trusted zero-preview request identity has drifted")
    deltas = payload.get("delta_currents_hat")
    if not isinstance(deltas, Mapping) or list(deltas) != list(EXPECTED_GROUP_IDS):
        raise ProductCapabilityError("trusted zero-preview PF group order has drifted")
    if any(isinstance(value, bool) or value != 0 for value in deltas.values()):
        raise ProductCapabilityError("trusted preview preparation request is not zero-delta")

    return InteractiveCapability(
        case_id=EXPECTED_CASE_ID,
        domain_certificate_id=EXPECTED_DOMAIN_CERTIFICATE_ID,
        exact_anchor_id=EXPECTED_EXACT_ANCHOR_ID,
        group_ids=EXPECTED_GROUP_IDS,
        baseline_currents_hat=_finite_vector(
            domain.get("baseline_currents_hat"), name="baseline_currents_hat"
        ),
        per_group_scale_hat=_finite_vector(
            domain.get("per_group_scale_hat"), name="per_group_scale_hat", positive=True
        ),
        normalized_radius=EXPECTED_NORMALIZED_RADIUS,
        definition=definition,
        clipping_allowed=False,
        exact_geqdsk_qualified=True,
    )
