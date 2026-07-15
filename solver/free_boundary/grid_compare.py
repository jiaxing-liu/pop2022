"""Grid-transfer diagnostics for exact free-boundary convergence scans.

The nonlinear topology and separatrix calculations represent every nodal flux
field with ``RectBivariateSpline``.  Comparing non-nested convergence grids
through a different, piecewise-linear interpolant can therefore measure the
transfer representation rather than the two equilibria.  This module makes the
continuous comparison representation explicit and keeps its axis order fixed as
``(Z, R)``.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from numpy.typing import ArrayLike
from scipy.interpolate import RectBivariateSpline


def bicubic_common_core_field_difference(
    reference_R_hat: ArrayLike,
    reference_Z_hat: ArrayLike,
    reference_psi_hat: ArrayLike,
    candidate_R_hat: ArrayLike,
    candidate_Z_hat: ArrayLike,
    candidate_psi_hat: ArrayLike,
    *,
    reference_axis_psi_hat: float,
    reference_flux_span_hat: float,
    core_fraction: float = 0.9,
) -> dict[str, Any]:
    """Gauge-align a candidate field on a reference-grid common core.

    Both fields are ordered ``(NZ, NR)``.  Candidate values are evaluated by
    the same bicubic ``(Z, R)`` representation used by topology extraction.
    Points outside the candidate box are excluded, never extrapolated.
    """

    reference_R = np.asarray(reference_R_hat, dtype=np.float64)
    reference_Z = np.asarray(reference_Z_hat, dtype=np.float64)
    reference_psi = np.asarray(reference_psi_hat, dtype=np.float64)
    candidate_R = np.asarray(candidate_R_hat, dtype=np.float64)
    candidate_Z = np.asarray(candidate_Z_hat, dtype=np.float64)
    candidate_psi = np.asarray(candidate_psi_hat, dtype=np.float64)
    if (
        reference_R.ndim != 1
        or reference_Z.ndim != 1
        or candidate_R.ndim != 1
        or candidate_Z.ndim != 1
        or reference_psi.shape != (len(reference_Z), len(reference_R))
        or candidate_psi.shape != (len(candidate_Z), len(candidate_R))
        or len(candidate_R) < 4
        or len(candidate_Z) < 4
        or np.any(np.diff(reference_R) <= 0.0)
        or np.any(np.diff(reference_Z) <= 0.0)
        or np.any(np.diff(candidate_R) <= 0.0)
        or np.any(np.diff(candidate_Z) <= 0.0)
        or not np.all(np.isfinite(reference_psi))
        or not np.all(np.isfinite(candidate_psi))
        or not np.isfinite(reference_axis_psi_hat)
        or not np.isfinite(reference_flux_span_hat)
        or reference_flux_span_hat <= 0.0
        or not 0.0 < core_fraction < 1.0
    ):
        raise ValueError("invalid grid-comparison inputs")

    RR, ZZ = np.meshgrid(reference_R, reference_Z, indexing="xy")
    in_candidate_box = (
        (RR >= candidate_R[0])
        & (RR <= candidate_R[-1])
        & (ZZ >= candidate_Z[0])
        & (ZZ <= candidate_Z[-1])
    )
    normalized_reference = (
        reference_psi - reference_axis_psi_hat
    ) / reference_flux_span_hat
    core = in_candidate_box & (normalized_reference <= core_fraction)
    if np.count_nonzero(core) < 16:
        raise ValueError("insufficient common-core grid points")
    spline = RectBivariateSpline(
        candidate_Z,
        candidate_R,
        candidate_psi,
        kx=3,
        ky=3,
        s=0.0,
    )
    mapped = np.full(reference_psi.shape, np.nan, dtype=np.float64)
    mapped[core] = spline.ev(ZZ[core], RR[core])
    difference = mapped[core] - reference_psi[core]
    gauge = float(np.median(difference))
    centered = difference - gauge
    return {
        "field_interpolation": "bicubic_spline_ZR",
        "gauge_offset_hat": gauge,
        "common_core_point_count": int(np.count_nonzero(core)),
        "field_over_reference_span": float(
            np.max(np.abs(centered)) / reference_flux_span_hat
        ),
        "field_rms_over_reference_span": float(
            np.sqrt(np.mean(centered**2)) / reference_flux_span_hat
        ),
    }
