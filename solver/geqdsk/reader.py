"""GEQDSK reader accepting E/D exponents and noncanonical numeric line breaks."""

from __future__ import annotations

from pathlib import Path
import re

import numpy as np

from solver.geqdsk.model import GEQDSKData


NUMBER_PATTERN = re.compile(
    r"[+-]?(?:(?:\d+\.\d*)|(?:\.\d+)|(?:\d+))(?:[EeDd][+-]?\d+)?"
)
INTEGER_PATTERN = re.compile(r"[+-]?\d+")


class GEQDSKParseError(ValueError):
    """Malformed or truncated GEQDSK input."""


def _parse_header(line: str) -> tuple[str, int, int, int]:
    if len(line) >= 60:
        try:
            label = line[:48].rstrip()
            idum = int(line[48:52])
            nw = int(line[52:56])
            nh = int(line[56:60])
        except ValueError:
            pass
        else:
            if line[60:].strip():
                raise GEQDSKParseError("unexpected text after the 6a8,3i4 header")
            return label, idum, nw, nh
    match = re.fullmatch(r"(.*?)([+-]?\d+)\s+([+-]?\d+)\s+([+-]?\d+)\s*", line)
    if match is None:
        raise GEQDSKParseError("cannot parse GEQDSK header as 6a8,3i4")
    label = match.group(1).rstrip()
    return label, int(match.group(2)), int(match.group(3)), int(match.group(4))


def _numeric_tokens(body: str) -> list[str]:
    matches = list(NUMBER_PATTERN.finditer(body))
    previous = 0
    for match in matches:
        if body[previous : match.start()].strip():
            raise GEQDSKParseError(
                f"unexpected nonnumeric content near byte {previous}"
            )
        previous = match.end()
    if body[previous:].strip():
        raise GEQDSKParseError(f"unexpected trailing content near byte {previous}")
    return [match.group(0) for match in matches]


def _as_float(token: str, label: str) -> float:
    try:
        value = float(token.replace("D", "E").replace("d", "e"))
    except ValueError as error:
        raise GEQDSKParseError(f"invalid {label} value {token!r}") from error
    if not np.isfinite(value):
        raise GEQDSKParseError(f"nonfinite {label} value")
    return value


def _check_repeat(actual: float, expected: float, label: str) -> None:
    if not np.isclose(actual, expected, rtol=1e-7, atol=1e-12):
        raise GEQDSKParseError(f"repeated {label} field is inconsistent")


def parse_geqdsk(text: str) -> GEQDSKData:
    if not isinstance(text, str) or not text:
        raise GEQDSKParseError("GEQDSK input is empty")
    first_newline = text.find("\n")
    if first_newline < 0:
        raise GEQDSKParseError("GEQDSK input has no numeric records")
    header_line = text[:first_newline].rstrip("\r")
    case_label, idum, nw, nh = _parse_header(header_line)
    if nw < 3 or nh < 3:
        raise GEQDSKParseError("NW and NH must be at least three")
    tokens = _numeric_tokens(text[first_newline + 1 :])
    float_count_before_counts = 20 + 5 * nw + nw * nh
    if len(tokens) < float_count_before_counts + 2:
        raise GEQDSKParseError(
            "truncated GEQDSK before NBBBS/LIMITR: expected at least "
            f"{float_count_before_counts + 2} numeric fields, found {len(tokens)}"
        )
    values = np.array(
        [
            _as_float(token, f"pre-boundary field {index}")
            for index, token in enumerate(tokens[:float_count_before_counts])
        ],
        dtype=np.float64,
    )
    count_tokens = tokens[float_count_before_counts : float_count_before_counts + 2]
    if not all(INTEGER_PATTERN.fullmatch(token) for token in count_tokens):
        raise GEQDSKParseError("NBBBS and LIMITR must be integer fields")
    nbbbs, limitr = (int(token) for token in count_tokens)
    if nbbbs < 0 or limitr < 0:
        raise GEQDSKParseError("NBBBS and LIMITR cannot be negative")
    trailing = tokens[float_count_before_counts + 2 :]
    expected_trailing = 2 * (nbbbs + limitr)
    if len(trailing) != expected_trailing:
        raise GEQDSKParseError(
            "boundary/limiter field count mismatch: expected "
            f"{expected_trailing}, found {len(trailing)}"
        )
    coordinates = np.array(
        [_as_float(token, "boundary/limiter coordinate") for token in trailing],
        dtype=np.float64,
    )

    scalars = values[:20]
    _check_repeat(scalars[11], scalars[7], "SIMAG")
    _check_repeat(scalars[13], scalars[5], "RMAXIS")
    _check_repeat(scalars[15], scalars[6], "ZMAXIS")
    _check_repeat(scalars[17], scalars[8], "SIBRY")
    offset = 20

    def vector() -> np.ndarray:
        nonlocal offset
        result = values[offset : offset + nw]
        offset += nw
        return result

    fpol = vector()
    pres = vector()
    ffprim = vector()
    pprime = vector()
    psirz = values[offset : offset + nw * nh].reshape((nh, nw), order="C")
    offset += nw * nh
    qpsi = vector()
    if offset != len(values):
        raise AssertionError("internal GEQDSK field accounting error")
    boundary_values = coordinates[: 2 * nbbbs].reshape((nbbbs, 2))
    limiter_values = coordinates[2 * nbbbs :].reshape((limitr, 2))
    try:
        return GEQDSKData(
            case_label=case_label,
            idum=idum,
            nw=nw,
            nh=nh,
            rdim_m=scalars[0],
            zdim_m=scalars[1],
            rcentr_m=scalars[2],
            rleft_m=scalars[3],
            zmid_m=scalars[4],
            rmaxis_m=scalars[5],
            zmaxis_m=scalars[6],
            simag_wb_per_rad=scalars[7],
            sibry_wb_per_rad=scalars[8],
            bcentr_t=scalars[9],
            current_a=scalars[10],
            fpol_m_t=fpol,
            pres_pa=pres,
            ffprim_t=ffprim,
            pprime_pa_per_wb_per_rad=pprime,
            psirz_wb_per_rad=psirz,
            qpsi=qpsi,
            rbbbs_m=boundary_values[:, 0],
            zbbbs_m=boundary_values[:, 1],
            rlim_m=limiter_values[:, 0],
            zlim_m=limiter_values[:, 1],
        )
    except ValueError as error:
        raise GEQDSKParseError(f"invalid GEQDSK physical/model field: {error}") from error


def read_geqdsk(path: str | Path) -> GEQDSKData:
    source = Path(path)
    return parse_geqdsk(source.read_text(encoding="ascii"))
