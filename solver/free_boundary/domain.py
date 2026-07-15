"""Machine-verifiable local PF-current domain for accepted exact equilibria."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

import numpy as np
from numpy.typing import ArrayLike, NDArray

from solver.free_boundary.model import MODEL_ID, FreeBoundaryState, readonly


FloatArray = NDArray[np.float64]
DOMAIN_FORMAT_VERSION = "1.0.0"
DOMAIN_STATUS = frozenset({"candidate_unqualified", "qualified_local_v1"})


def _sha256_document(document: Mapping[str, Any]) -> str:
    payload = json.dumps(
        dict(document), sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _valid_sha(value: str) -> bool:
    return len(value) == 64 and all(character in "0123456789abcdef" for character in value)


def _valid_commit(value: str) -> bool:
    """Accept full SHA-1 and SHA-256 Git object identifiers."""

    return len(value) in {40, 64} and all(
        character in "0123456789abcdef" for character in value
    )


@dataclass(frozen=True)
class SupportedCurrentDomain:
    """Closed ellipsoid in accepted M4 per-group-radius coordinates."""

    format_version: str
    model: str
    status: str
    exact_anchor_id: str
    forward_anchor_id: str
    case_id: str
    group_ids: tuple[str, ...]
    baseline_currents_hat: ArrayLike
    per_group_scale_hat: ArrayLike
    normalized_radius: float
    qualification_report_sha256: str | None
    qualification_commit: str | None
    exact_geqdsk_qualified: bool
    production_ready: bool
    certificate_id: str = ""

    def __post_init__(self) -> None:
        baseline = readonly(self.baseline_currents_hat)
        scales = readonly(self.per_group_scale_hat)
        object.__setattr__(self, "baseline_currents_hat", baseline)
        object.__setattr__(self, "per_group_scale_hat", scales)
        if self.format_version != DOMAIN_FORMAT_VERSION or self.model != MODEL_ID:
            raise ValueError("supported current domain model/version mismatch")
        if self.status not in DOMAIN_STATUS:
            raise ValueError("unsupported current-domain status")
        if not _valid_sha(self.exact_anchor_id) or not _valid_sha(self.forward_anchor_id):
            raise ValueError("current-domain anchor identifiers are invalid")
        if not self.case_id or not self.group_ids or len(set(self.group_ids)) != len(self.group_ids):
            raise ValueError("current-domain case/group identity is invalid")
        if baseline.shape != (len(self.group_ids),) or scales.shape != baseline.shape:
            raise ValueError("current-domain vector shape mismatch")
        if not np.all(np.isfinite(baseline)) or not np.all(np.isfinite(scales)):
            raise ValueError("current-domain vectors must be finite")
        if np.any(scales <= 0.0):
            raise ValueError("current-domain group scales must be positive")
        if not np.isfinite(self.normalized_radius) or not 0.0 < self.normalized_radius <= 0.02:
            raise ValueError("qualified normalized radius must lie in (0,0.02]")
        if self.status == "candidate_unqualified":
            if self.qualification_report_sha256 is not None or self.qualification_commit is not None:
                raise ValueError("candidate domain cannot carry qualification provenance")
            if self.exact_geqdsk_qualified or self.production_ready:
                raise ValueError("candidate domain cannot grant exact-export permission")
        else:
            if not _valid_sha(self.qualification_report_sha256 or ""):
                raise ValueError("qualified domain requires a report SHA-256")
            if not _valid_commit(self.qualification_commit or ""):
                raise ValueError("qualified domain requires a full commit identifier")
            if self.production_ready != self.exact_geqdsk_qualified:
                raise ValueError("production readiness and exact GEQDSK permission must agree")
        expected = self.compute_certificate_id()
        if self.certificate_id and self.certificate_id != expected:
            raise ValueError("current-domain certificate content identifier mismatch")
        object.__setattr__(self, "certificate_id", expected)

    def _identity_mapping(self) -> dict[str, Any]:
        return {
            "format_version": self.format_version,
            "model": self.model,
            "status": self.status,
            "exact_anchor_id": self.exact_anchor_id,
            "forward_anchor_id": self.forward_anchor_id,
            "case_id": self.case_id,
            "group_ids": list(self.group_ids),
            "baseline_currents_hat": self.baseline_currents_hat.tolist(),
            "per_group_scale_hat": self.per_group_scale_hat.tolist(),
            "normalized_radius": self.normalized_radius,
            "qualification_report_sha256": self.qualification_report_sha256,
            "qualification_commit": self.qualification_commit,
            "exact_geqdsk_qualified": self.exact_geqdsk_qualified,
            "production_ready": self.production_ready,
        }

    def compute_certificate_id(self) -> str:
        return _sha256_document(self._identity_mapping())

    def normalized_coordinates(self, currents_hat: ArrayLike) -> FloatArray:
        currents = np.asarray(currents_hat, dtype=np.float64)
        if currents.shape != self.baseline_currents_hat.shape or not np.all(np.isfinite(currents)):
            raise ValueError("requested current vector has invalid shape or values")
        return readonly((currents - self.baseline_currents_hat) / self.per_group_scale_hat)

    def norm(self, currents_hat: ArrayLike) -> float:
        return float(np.linalg.norm(self.normalized_coordinates(currents_hat)))

    def membership_roundoff_bound(self, currents_hat: ArrayLike) -> float:
        """Forward-error allowance for subtracting large absolute currents.

        The qualified perturbations are roughly ``1e-7`` while some absolute
        group currents are ``1e2``.  A domain boundary reconstructed as
        ``I0 + rho*scale`` therefore cannot satisfy an epsilon-only comparison
        in normalized coordinates.  This bound covers floating subtraction and
        input rounding; it does not alter the mathematical radius.
        """

        currents = np.asarray(currents_hat, dtype=np.float64)
        if currents.shape != self.baseline_currents_hat.shape or not np.all(
            np.isfinite(currents)
        ):
            raise ValueError("requested current vector has invalid shape or values")
        coordinate_bounds = (
            8.0
            * np.finfo(float).eps
            * np.maximum.reduce(
                (
                    np.ones_like(currents),
                    np.abs(currents),
                    np.abs(self.baseline_currents_hat),
                )
            )
            / self.per_group_scale_hat
        )
        return float(np.linalg.norm(coordinate_bounds))

    def contains(self, currents_hat: ArrayLike, *, tolerance: float = 256.0 * np.finfo(float).eps) -> bool:
        if not np.isfinite(tolerance) or tolerance < 0.0:
            raise ValueError("domain membership tolerance must be finite and nonnegative")
        limit = (
            self.normalized_radius * (1.0 + tolerance)
            + self.membership_roundoff_bound(currents_hat)
        )
        return self.norm(currents_hat) <= limit

    def require(self, currents_hat: ArrayLike) -> None:
        value = self.norm(currents_hat)
        roundoff = self.membership_roundoff_bound(currents_hat)
        if value > self.normalized_radius * (
            1.0 + 256.0 * np.finfo(float).eps
        ) + roundoff:
            raise ValueError(
                "outside_qualified_current_domain: normalized current norm "
                f"{value:.17g} exceeds {self.normalized_radius:.17g} "
                f"plus representation bound {roundoff:.17g}"
            )

    def require_state(self, state: FreeBoundaryState) -> None:
        if (
            state.model != self.model
            or state.exact_anchor_id != self.exact_anchor_id
            or state.forward_anchor_id != self.forward_anchor_id
            or state.case_id != self.case_id
            or state.group_ids != self.group_ids
        ):
            raise ValueError("qualified current-domain state identity mismatch")
        self.require(state.currents_hat)

    def to_mapping(self) -> dict[str, Any]:
        return self._identity_mapping() | {
            "certificate_id": self.certificate_id,
            "definition": "sum(((I-I0)/per_group_scale)^2) <= normalized_radius^2",
            "clipping_allowed": False,
        }


def candidate_domain(
    anchor: FreeBoundaryState,
    per_group_scale_hat: ArrayLike,
    *,
    normalized_radius: float = 0.02,
) -> SupportedCurrentDomain:
    if anchor.anchor_kind != "free_boundary_anchor" or anchor.state_id != anchor.exact_anchor_id:
        raise ValueError("candidate domain requires the exact free-boundary anchor")
    return SupportedCurrentDomain(
        format_version=DOMAIN_FORMAT_VERSION,
        model=MODEL_ID,
        status="candidate_unqualified",
        exact_anchor_id=anchor.exact_anchor_id,
        forward_anchor_id=anchor.forward_anchor_id,
        case_id=anchor.case_id,
        group_ids=anchor.group_ids,
        baseline_currents_hat=anchor.currents_hat,
        per_group_scale_hat=per_group_scale_hat,
        normalized_radius=normalized_radius,
        qualification_report_sha256=None,
        qualification_commit=None,
        exact_geqdsk_qualified=False,
        production_ready=False,
    )


def domain_from_mapping(value: Mapping[str, Any]) -> SupportedCurrentDomain:
    allowed = {
        "format_version", "model", "status", "exact_anchor_id",
        "forward_anchor_id", "case_id", "group_ids", "baseline_currents_hat",
        "per_group_scale_hat", "normalized_radius", "qualification_report_sha256",
        "qualification_commit", "exact_geqdsk_qualified", "production_ready",
        "certificate_id", "definition", "clipping_allowed",
    }
    unknown = set(value) - allowed
    if unknown:
        raise ValueError(f"unknown current-domain fields: {sorted(unknown)}")
    if value.get("clipping_allowed") not in (None, False):
        raise ValueError("current-domain clipping must remain false")
    return SupportedCurrentDomain(
        format_version=str(value.get("format_version")),
        model=str(value.get("model")),
        status=str(value.get("status")),
        exact_anchor_id=str(value.get("exact_anchor_id")),
        forward_anchor_id=str(value.get("forward_anchor_id")),
        case_id=str(value.get("case_id")),
        group_ids=tuple(value.get("group_ids", ())),
        baseline_currents_hat=value.get("baseline_currents_hat", ()),
        per_group_scale_hat=value.get("per_group_scale_hat", ()),
        normalized_radius=float(value.get("normalized_radius")),
        qualification_report_sha256=value.get("qualification_report_sha256"),
        qualification_commit=value.get("qualification_commit"),
        exact_geqdsk_qualified=bool(value.get("exact_geqdsk_qualified")),
        production_ready=bool(value.get("production_ready")),
        certificate_id=str(value.get("certificate_id", "")),
    )


def load_supported_domain(path: str | Path) -> SupportedCurrentDomain:
    source = Path(path)
    try:
        document = json.loads(
            source.read_text(encoding="utf-8"),
            parse_constant=lambda token: (_ for _ in ()).throw(
                ValueError(f"nonstandard JSON constant {token}")
            ),
        )
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read current-domain certificate {source}: {error}") from error
    if not isinstance(document, Mapping):
        raise ValueError("current-domain certificate must be a JSON object")
    return domain_from_mapping(document)
