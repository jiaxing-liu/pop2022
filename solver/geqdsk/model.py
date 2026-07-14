"""In-memory representation of the fields defined by the supplied GEQDSK note."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike, NDArray


FloatArray = NDArray[np.float64]


def _finite_scalar(value: float, label: str) -> float:
    result = float(value)
    if not np.isfinite(result):
        raise ValueError(f"{label} must be finite")
    return result


def _readonly_vector(value: ArrayLike, length: int, label: str) -> FloatArray:
    array = np.array(value, dtype=np.float64, copy=True)
    if array.shape != (length,):
        raise ValueError(f"{label} must have shape ({length},), got {array.shape}")
    if not np.all(np.isfinite(array)):
        raise ValueError(f"{label} contains NaN or Inf")
    array.setflags(write=False)
    return array


def _readonly_grid(value: ArrayLike, nh: int, nw: int) -> FloatArray:
    array = np.array(value, dtype=np.float64, copy=True, order="C")
    if array.shape != (nh, nw):
        raise ValueError(
            f"psirz_wb_per_rad must have project order (NH,NW)=({nh},{nw}), "
            f"got {array.shape}"
        )
    if not np.all(np.isfinite(array)):
        raise ValueError("psirz_wb_per_rad contains NaN or Inf")
    array.setflags(write=False)
    return array


@dataclass(frozen=True)
class GEQDSKData:
    """Strict GEQDSK payload; project arrays use ``(Z,R) == (NH,NW)`` order."""

    case_label: str
    nw: int
    nh: int
    rdim_m: float
    zdim_m: float
    rcentr_m: float
    rleft_m: float
    zmid_m: float
    rmaxis_m: float
    zmaxis_m: float
    simag_wb_per_rad: float
    sibry_wb_per_rad: float
    bcentr_t: float
    current_a: float
    fpol_m_t: ArrayLike
    pres_pa: ArrayLike
    ffprim_t: ArrayLike
    pprime_pa_per_wb_per_rad: ArrayLike
    psirz_wb_per_rad: ArrayLike
    qpsi: ArrayLike
    rbbbs_m: ArrayLike
    zbbbs_m: ArrayLike
    rlim_m: ArrayLike
    zlim_m: ArrayLike
    idum: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.case_label, str) or not self.case_label:
            raise ValueError("case_label must be a nonempty string")
        try:
            encoded = self.case_label.encode("ascii")
        except UnicodeEncodeError as error:
            raise ValueError("case_label must be ASCII for the 6a8 header") from error
        if len(encoded) > 48 or any(byte < 32 or byte > 126 for byte in encoded):
            raise ValueError("case_label must contain at most 48 printable ASCII bytes")
        if not isinstance(self.nw, int) or isinstance(self.nw, bool) or self.nw < 3:
            raise ValueError("NW must be an integer of at least three")
        if not isinstance(self.nh, int) or isinstance(self.nh, bool) or self.nh < 3:
            raise ValueError("NH must be an integer of at least three")
        if not isinstance(self.idum, int) or isinstance(self.idum, bool):
            raise ValueError("IDUM must be an integer")
        if any(abs(value) > 9999 for value in (self.idum, self.nw, self.nh)):
            raise ValueError("IDUM, NW, and NH must fit i4 fields")

        scalar_names = (
            "rdim_m",
            "zdim_m",
            "rcentr_m",
            "rleft_m",
            "zmid_m",
            "rmaxis_m",
            "zmaxis_m",
            "simag_wb_per_rad",
            "sibry_wb_per_rad",
            "bcentr_t",
            "current_a",
        )
        for name in scalar_names:
            object.__setattr__(self, name, _finite_scalar(getattr(self, name), name))
        if self.rdim_m <= 0.0 or self.zdim_m <= 0.0:
            raise ValueError("RDIM and ZDIM must be positive")
        if self.rcentr_m <= 0.0 or self.rleft_m <= 0.0:
            raise ValueError("RCENTR and RLEFT must be positive")
        if self.simag_wb_per_rad == self.sibry_wb_per_rad:
            raise ValueError("SIMAG and SIBRY must be distinct")
        if not self.rleft_m <= self.rmaxis_m <= self.rleft_m + self.rdim_m:
            raise ValueError("RMAXIS lies outside the rectangular grid")
        zlower = self.zmid_m - 0.5 * self.zdim_m
        zupper = self.zmid_m + 0.5 * self.zdim_m
        if not zlower <= self.zmaxis_m <= zupper:
            raise ValueError("ZMAXIS lies outside the rectangular grid")

        for name in (
            "fpol_m_t",
            "pres_pa",
            "ffprim_t",
            "pprime_pa_per_wb_per_rad",
            "qpsi",
        ):
            object.__setattr__(self, name, _readonly_vector(getattr(self, name), self.nw, name))
        object.__setattr__(
            self,
            "psirz_wb_per_rad",
            _readonly_grid(self.psirz_wb_per_rad, self.nh, self.nw),
        )

        rbbbs = np.asarray(self.rbbbs_m, dtype=np.float64)
        zbbbs = np.asarray(self.zbbbs_m, dtype=np.float64)
        rlim = np.asarray(self.rlim_m, dtype=np.float64)
        zlim = np.asarray(self.zlim_m, dtype=np.float64)
        if rbbbs.ndim != 1 or zbbbs.ndim != 1 or len(rbbbs) != len(zbbbs):
            raise ValueError("RBBBS and ZBBBS must be equal-length vectors")
        if rlim.ndim != 1 or zlim.ndim != 1 or len(rlim) != len(zlim):
            raise ValueError("RLIM and ZLIM must be equal-length vectors")
        if len(rbbbs) > 99999 or len(rlim) > 99999:
            raise ValueError("NBBBS and LIMITR must fit i5 fields")
        object.__setattr__(self, "rbbbs_m", _readonly_vector(rbbbs, len(rbbbs), "rbbbs_m"))
        object.__setattr__(self, "zbbbs_m", _readonly_vector(zbbbs, len(zbbbs), "zbbbs_m"))
        object.__setattr__(self, "rlim_m", _readonly_vector(rlim, len(rlim), "rlim_m"))
        object.__setattr__(self, "zlim_m", _readonly_vector(zlim, len(zlim), "zlim_m"))
        if np.any(self.rbbbs_m <= 0.0) or np.any(self.rlim_m <= 0.0):
            raise ValueError("boundary and limiter radii must be positive")

    @property
    def nbbbs(self) -> int:
        return len(self.rbbbs_m)

    @property
    def limitr(self) -> int:
        return len(self.rlim_m)

    @property
    def r_grid_m(self) -> FloatArray:
        result = np.linspace(self.rleft_m, self.rleft_m + self.rdim_m, self.nw)
        result.setflags(write=False)
        return result

    @property
    def z_grid_m(self) -> FloatArray:
        result = np.linspace(
            self.zmid_m - 0.5 * self.zdim_m,
            self.zmid_m + 0.5 * self.zdim_m,
            self.nh,
        )
        result.setflags(write=False)
        return result
