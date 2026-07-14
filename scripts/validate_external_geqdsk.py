#!/usr/bin/env python3
"""Run reproducible third-party GEQDSK compatibility validation.

This script is deliberately outside the solver package.  FreeQDSK and eqdsk
are validation-only dependencies and are never imported by the equilibrium
solver or its GEQDSK runtime reader/writer.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import tempfile
from typing import Any, Mapping
import warnings

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eqdsk import EQDSKInterface
from eqdsk.cocos import identify_eqdsk, transform_cocos
from freeqdsk import geqdsk as freeqdsk_geqdsk

from solver.geqdsk.model import GEQDSKData
from solver.geqdsk.reader import read_geqdsk
from solver.geqdsk.writer import write_geqdsk


FIELD_ORDER = (
    "NW",
    "NH",
    "RDIM",
    "ZDIM",
    "RCENTR",
    "RLEFT",
    "ZMID",
    "RMAXIS",
    "ZMAXIS",
    "SIMAG",
    "SIBRY",
    "BCENTR",
    "CURRENT",
    "FPOL",
    "PRES",
    "FFPRIM",
    "PPRIME",
    "PSIRZ",
    "QPSI",
    "NBBBS",
    "LIMITR",
    "RBBBS",
    "ZBBBS",
    "RLIM",
    "ZLIM",
)
INTEGER_FIELDS = {"NW", "NH", "NBBBS", "LIMITR"}
PSIRZ_SAMPLE_INDICES = (
    (0, 0),
    (0, 64),
    (1, 3),
    (5, 47),
    (11, 7),
    (19, 52),
    (27, 16),
    (38, 43),
    (49, 9),
    (57, 60),
    (64, 4),
    (66, 64),
)
SYNTHETIC_SAMPLE_INDICES = (
    (0, 0),
    (0, 10),
    (6, 0),
    (6, 10),
    (1, 2),
    (2, 1),
    (2, 8),
    (3, 7),
    (4, 9),
    (5, 4),
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def numeric_body_sha256(path: Path) -> str:
    """Hash all bytes after the non-semantic, tool-specific header line."""

    raw = path.read_bytes()
    newline = raw.find(b"\n")
    if newline < 0:
        raise ValueError(f"GEQDSK file {path} has no numeric body")
    return hashlib.sha256(raw[newline + 1 :]).hexdigest()


def _empty_if_none(value: Any) -> np.ndarray:
    if value is None:
        return np.array([], dtype=np.float64)
    return np.asarray(value, dtype=np.float64)


def internal_fields(data: GEQDSKData) -> dict[str, Any]:
    return {
        "NW": data.nw,
        "NH": data.nh,
        "RDIM": data.rdim_m,
        "ZDIM": data.zdim_m,
        "RCENTR": data.rcentr_m,
        "RLEFT": data.rleft_m,
        "ZMID": data.zmid_m,
        "RMAXIS": data.rmaxis_m,
        "ZMAXIS": data.zmaxis_m,
        "SIMAG": data.simag_wb_per_rad,
        "SIBRY": data.sibry_wb_per_rad,
        "BCENTR": data.bcentr_t,
        "CURRENT": data.current_a,
        "FPOL": data.fpol_m_t,
        "PRES": data.pres_pa,
        "FFPRIM": data.ffprim_t,
        "PPRIME": data.pprime_pa_per_wb_per_rad,
        "PSIRZ": data.psirz_wb_per_rad,
        "QPSI": data.qpsi,
        "NBBBS": data.nbbbs,
        "LIMITR": data.limitr,
        "RBBBS": data.rbbbs_m,
        "ZBBBS": data.zbbbs_m,
        "RLIM": data.rlim_m,
        "ZLIM": data.zlim_m,
    }


def freeqdsk_fields(path: Path, *, cocos: int = 3) -> dict[str, Any]:
    with path.open("r", encoding="ascii") as stream:
        data = freeqdsk_geqdsk.read(stream, cocos=cocos)
    # FreeQDSK exposes its two-dimensional grid as (R,Z).  The project uses
    # (Z,R), so the adapter transposes once at the API boundary.
    return {
        "NW": data.nx,
        "NH": data.ny,
        "RDIM": data.rdim,
        "ZDIM": data.zdim,
        "RCENTR": data.rcentr,
        "RLEFT": data.rleft,
        "ZMID": data.zmid,
        "RMAXIS": data.rmagx,
        "ZMAXIS": data.zmagx,
        "SIMAG": data.simagx,
        "SIBRY": data.sibdry,
        "BCENTR": data.bcentr,
        "CURRENT": data.cpasma,
        "FPOL": data.fpol,
        "PRES": data.pres,
        "FFPRIM": data.ffprime,
        "PPRIME": data.pprime,
        "PSIRZ": np.asarray(data.psi).T,
        "QPSI": data.qpsi,
        "NBBBS": data.nbdry,
        "LIMITR": data.nlim,
        "RBBBS": _empty_if_none(data.rbdry),
        "ZBBBS": _empty_if_none(data.zbdry),
        "RLIM": _empty_if_none(data.rlim),
        "ZLIM": _empty_if_none(data.zlim),
    }


def eqdsk_fields(path: Path) -> dict[str, Any]:
    if path.suffix:
        data = EQDSKInterface.from_file(path, no_cocos=True)
    else:
        # eqdsk 0.8.0 dispatches by suffix, whereas canonical EFIT-style files
        # are commonly named simply ``gfile``.  Copy bytes unchanged to a
        # temporary name with the package's recognised suffix.
        with tempfile.TemporaryDirectory(prefix="ofl-eqdsk-suffix-") as directory:
            suffixed = Path(directory) / "input.geqdsk"
            suffixed.write_bytes(path.read_bytes())
            data = EQDSKInterface.from_file(suffixed, no_cocos=True)
    if data.qpsi is None:
        raise ValueError("eqdsk interpreted QPSI as absent")
    # eqdsk likewise exposes psi as (R,Z), independently of FreeQDSK.
    return {
        "NW": data.nx,
        "NH": data.nz,
        "RDIM": data.xdim,
        "ZDIM": data.zdim,
        "RCENTR": data.xcentre,
        "RLEFT": data.xgrid1,
        "ZMID": data.zmid,
        "RMAXIS": data.xmag,
        "ZMAXIS": data.zmag,
        "SIMAG": data.psimag,
        "SIBRY": data.psibdry,
        "BCENTR": data.bcentre,
        "CURRENT": data.cplasma,
        "FPOL": data.fpol,
        "PRES": data.pressure,
        "FFPRIM": data.ffprime,
        "PPRIME": data.pprime,
        "PSIRZ": np.asarray(data.psi).T,
        "QPSI": data.qpsi,
        "NBBBS": data.nbdry,
        "LIMITR": data.nlim,
        "RBBBS": _empty_if_none(data.xbdry),
        "ZBBBS": _empty_if_none(data.zbdry),
        "RLIM": _empty_if_none(data.xlim),
        "ZLIM": _empty_if_none(data.zlim),
    }


def fortran_e16_9_absolute_tolerance(values: Any) -> np.ndarray:
    """Half an output unit for a literal Fortran ``E16.9`` value.

    The default Fortran scale factor writes ``0.dddddddddE+ee``.  It therefore
    retains nine significant decimal digits, not the ten digits produced by
    Python's ``1.dddddddddE+ee`` spelling.  For a nonzero value with decimal
    exponent ``floor(log10(abs(x)))``, half an output unit is
    ``0.5*10**(exponent-8)``.  One binary64 spacing is included solely for the
    decimal-to-binary parse step.
    """

    array = np.asarray(values, dtype=np.float64)
    absolute = np.abs(array)
    result = np.zeros_like(absolute)
    nonzero = absolute > 0.0
    result[nonzero] = 0.5 * np.power(
        10.0, np.floor(np.log10(absolute[nonzero])) - 8.0
    )
    result += np.spacing(absolute)
    return result


def compare_field(reference: Any, candidate: Any, name: str) -> dict[str, Any]:
    reference_array = np.asarray(reference)
    candidate_array = np.asarray(candidate)
    shape_matches = reference_array.shape == candidate_array.shape
    record: dict[str, Any] = {
        "reference_shape": list(reference_array.shape),
        "candidate_shape": list(candidate_array.shape),
        "shape_matches": shape_matches,
    }
    if not shape_matches:
        record.update(
            {
                "maximum_absolute_difference": None,
                "maximum_relative_difference": None,
                "maximum_absolute_tolerance": 0.0,
                "relative_tolerance_bound": 0.0,
                "passed": False,
            }
        )
        return record

    if name in INTEGER_FIELDS:
        passed = bool(np.array_equal(reference_array, candidate_array))
        difference = np.abs(
            reference_array.astype(np.int64) - candidate_array.astype(np.int64)
        )
        record.update(
            {
                "maximum_absolute_difference": int(np.max(difference, initial=0)),
                "maximum_relative_difference": 0.0 if passed else None,
                "maximum_absolute_tolerance": 0,
                "relative_tolerance_bound": 0.0,
                "passed": passed,
            }
        )
        return record

    reference_float = reference_array.astype(np.float64)
    candidate_float = candidate_array.astype(np.float64)
    difference = np.abs(candidate_float - reference_float)
    tolerance = fortran_e16_9_absolute_tolerance(reference_float)
    nonzero = np.abs(reference_float) > 0.0
    relative = np.divide(
        difference,
        np.abs(reference_float),
        out=np.zeros_like(difference),
        where=nonzero,
    )
    passed = bool(np.all(np.isfinite(candidate_float)) and np.all(difference <= tolerance))
    record.update(
        {
            "maximum_absolute_difference": float(np.max(difference, initial=0.0)),
            "maximum_relative_difference": float(np.max(relative, initial=0.0)),
            "maximum_absolute_tolerance": float(np.max(tolerance, initial=0.0)),
            "relative_tolerance_bound": 5.0e-9,
            "passed": passed,
        }
    )
    return record


def compare_payloads(
    reference: Mapping[str, Any], candidate: Mapping[str, Any]
) -> dict[str, Any]:
    fields = {
        name: compare_field(reference[name], candidate[name], name)
        for name in FIELD_ORDER
    }
    return {
        "passed": all(record["passed"] for record in fields.values()),
        "fields": fields,
    }


def _boundary_has_duplicate_endpoint(fields: Mapping[str, Any]) -> bool:
    r = np.asarray(fields["RBBBS"])
    z = np.asarray(fields["ZBBBS"])
    return bool(len(r) > 1 and r[0] == r[-1] and z[0] == z[-1])


def _sample_psirz(
    reference: Mapping[str, Any],
    freeqdsk: Mapping[str, Any],
    eqdsk: Mapping[str, Any],
    indices: tuple[tuple[int, int], ...],
) -> list[dict[str, Any]]:
    return [
        {
            "z_index": j,
            "r_index": i,
            "internal": float(reference["PSIRZ"][j, i]),
            "freeqdsk": float(freeqdsk["PSIRZ"][j, i]),
            "eqdsk": float(eqdsk["PSIRZ"][j, i]),
        }
        for j, i in indices
    ]


def _synthetic_order_payload() -> GEQDSKData:
    nw, nh = 11, 7
    r = np.linspace(0.5, 2.1, nw)
    z = np.linspace(-0.7, 0.9, nh)
    psirz = r[np.newaxis, :] + 10.0 * z[:, np.newaxis]
    theta = np.linspace(0.0, 2.0 * np.pi, 16, endpoint=False)
    return GEQDSKData(
        case_label="OFL EXTERNAL R PLUS TEN Z ORDER TEST",
        nw=nw,
        nh=nh,
        rdim_m=float(r[-1] - r[0]),
        zdim_m=float(z[-1] - z[0]),
        rcentr_m=1.3,
        rleft_m=float(r[0]),
        zmid_m=float(0.5 * (z[0] + z[-1])),
        rmaxis_m=1.3,
        zmaxis_m=0.1,
        simag_wb_per_rad=-0.25,
        sibry_wb_per_rad=0.75,
        bcentr_t=2.0,
        current_a=-12345.6789,
        fpol_m_t=np.linspace(2.6, 2.7, nw),
        pres_pa=np.linspace(1.0e4, 0.0, nw),
        ffprim_t=np.full(nw, 0.2),
        pprime_pa_per_wb_per_rad=np.full(nw, -1.0e4),
        psirz_wb_per_rad=psirz,
        qpsi=np.linspace(1.0, 2.0, nw),
        rbbbs_m=1.3 + 0.4 * np.cos(theta),
        zbbbs_m=0.1 + 0.5 * np.sin(theta),
        rlim_m=np.array([], dtype=np.float64),
        zlim_m=np.array([], dtype=np.float64),
    )


def _round_trip_report(gfile: Path, reference: Mapping[str, Any]) -> dict[str, Any]:
    with tempfile.TemporaryDirectory(prefix="ofl-geqdsk-roundtrip-") as directory:
        root = Path(directory)

        with gfile.open("r", encoding="ascii") as stream:
            free_data = freeqdsk_geqdsk.read(stream, cocos=3)
        free_path = root / "freeqdsk-roundtrip.geqdsk"
        with free_path.open("w", encoding="ascii") as stream:
            freeqdsk_geqdsk.write(free_data, stream)
        free_back = internal_fields(read_geqdsk(free_path))

        eqdsk_input = root / "eqdsk-input.geqdsk"
        eqdsk_input.write_bytes(gfile.read_bytes())
        eqdsk_data = EQDSKInterface.from_file(
            eqdsk_input, from_cocos=3, to_cocos=None
        )
        eqdsk_path = root / "eqdsk-roundtrip.geqdsk"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            eqdsk_data.write(eqdsk_path, file_format="geqdsk", strict_spec=True)
        eqdsk_back = internal_fields(read_geqdsk(eqdsk_path))

        input_header = gfile.read_text(encoding="ascii").splitlines()[0]
        free_header = free_path.read_text(encoding="ascii").splitlines()[0]
        eqdsk_header = eqdsk_path.read_text(encoding="ascii").splitlines()[0]
        return {
            "freeqdsk": {
                "comparison": compare_payloads(reference, free_back),
                "numeric_body_sha256": numeric_body_sha256(free_path),
                "header_changed": input_header != free_header,
                "boundary_duplicate_endpoint": _boundary_has_duplicate_endpoint(
                    free_back
                ),
                "limitr": int(free_back["LIMITR"]),
                "cocos_conversion": "none; read(cocos=3) preserves raw COCOS-3 values",
            },
            "eqdsk": {
                "comparison": compare_payloads(reference, eqdsk_back),
                "numeric_body_sha256": numeric_body_sha256(eqdsk_path),
                "header_changed": input_header != eqdsk_header,
                "boundary_duplicate_endpoint": _boundary_has_duplicate_endpoint(
                    eqdsk_back
                ),
                "limitr": int(eqdsk_back["LIMITR"]),
                "identified_cocos": eqdsk_data.cocos.index,
                "cocos_conversion": "none; from_cocos=3 and to_cocos=None",
            },
        }


def _external_fixture_report(fixture: Path) -> dict[str, Any]:
    internal_data = read_geqdsk(fixture)
    reference = internal_fields(internal_data)
    free = freeqdsk_fields(fixture, cocos=3)
    second = eqdsk_fields(fixture)
    with tempfile.TemporaryDirectory(prefix="ofl-external-fixture-") as directory:
        project_roundtrip = Path(directory) / "project-roundtrip.geqdsk"
        write_geqdsk(internal_data, project_roundtrip)
        project_free = freeqdsk_fields(project_roundtrip, cocos=3)
        project_second = eqdsk_fields(project_roundtrip)
        return {
            "path": fixture.as_posix(),
            "sha256": sha256(fixture),
            "warning": "randomised parser fixture; not valid for physics",
            "grid": {"NW": internal_data.nw, "NH": internal_data.nh},
            "direct_read": {
                "freeqdsk": compare_payloads(reference, free),
                "eqdsk": compare_payloads(reference, second),
            },
            "project_writer_round_trip": {
                "freeqdsk": compare_payloads(reference, project_free),
                "eqdsk": compare_payloads(reference, project_second),
                "gfile_sha256": sha256(project_roundtrip),
            },
            "psirz_shapes": {
                "project_Z_R": list(reference["PSIRZ"].shape),
                "freeqdsk_native_R_Z": [internal_data.nw, internal_data.nh],
                "eqdsk_native_R_Z": [internal_data.nw, internal_data.nh],
            },
        }


def _synthetic_order_report() -> dict[str, Any]:
    data = _synthetic_order_payload()
    reference = internal_fields(data)
    with tempfile.TemporaryDirectory(prefix="ofl-order-test-") as directory:
        path = Path(directory) / "r-plus-ten-z.geqdsk"
        write_geqdsk(data, path)
        free = freeqdsk_fields(path, cocos=3)
        second = eqdsk_fields(path)
        return {
            "formula": "psi_test(R,Z) = R + 10 Z",
            "grid": {"NW": data.nw, "NH": data.nh},
            "internal_shape_Z_R": list(data.psirz_wb_per_rad.shape),
            "freeqdsk_native_shape_R_Z": [data.nw, data.nh],
            "eqdsk_native_shape_R_Z": [data.nw, data.nh],
            "freeqdsk": compare_payloads(reference, free),
            "eqdsk": compare_payloads(reference, second),
            "samples": _sample_psirz(
                reference, free, second, SYNTHETIC_SAMPLE_INDICES
            ),
        }


def _transform_record(source: int, target: int) -> dict[str, Any]:
    transform = transform_cocos(source, target)
    return {
        "CURRENT": transform.plasma_current,
        "BCENTR": transform.b_toroidal,
        "FPOL": transform.poloidal_current,
        "PSI": transform.psi,
        "PPRIME_and_FFPRIM": transform.prime,
        "QPSI": transform.q,
    }


def _cocos_report(gfile_with_suffix: Path, fields: Mapping[str, Any]) -> dict[str, Any]:
    raw = EQDSKInterface.from_file(gfile_with_suffix, no_cocos=True)
    possible = [convention.index for convention in identify_eqdsk(raw)]
    selected = identify_eqdsk(
        raw, clockwise_phi=False, volt_seconds_per_radian=True
    )
    raw.identify(
        as_cocos=3,
        clockwise_phi=False,
        volt_seconds_per_radian=True,
    )
    if [convention.index for convention in selected] != [3]:
        raise RuntimeError("eqdsk did not uniquely identify the frozen convention as COCOS 3")
    return {
        "possible_without_external_orientation_or_units": possible,
        "selected_with_frozen_inputs": selected[0].index,
        "eqdsk_identified": raw.cocos.index,
        "frozen_inputs": {
            "phi_clockwise_from_top": False,
            "R_phi_Z_handedness": 1,
            "volt_seconds_per_radian": True,
            "psi_boundary_minus_axis_sign": int(
                np.sign(fields["SIBRY"] - fields["SIMAG"])
            ),
            "CURRENT_sign": int(np.sign(fields["CURRENT"])),
            "BCENTR_sign": int(np.sign(fields["BCENTR"])),
            "FPOL_sign": int(np.sign(np.asarray(fields["FPOL"])[0])),
            "QPSI_sign": int(np.sign(np.asarray(fields["QPSI"])[0])),
            "PPRIME_sign": int(np.sign(np.asarray(fields["PPRIME"])[0])),
            "FFPRIM_sign": int(np.sign(np.asarray(fields["FFPRIM"])[0])),
        },
        "cocos_parameters": {
            "exp_Bp": raw.cocos.exp_Bp.value,
            "sign_Bp": raw.cocos.sign_Bp.value,
            "sign_R_phi_Z": raw.cocos.sign_R_phi_Z.value,
            "sign_rho_theta_phi": raw.cocos.sign_rho_theta_phi.value,
        },
        "eqdsk_default_target_cocos_if_not_disabled": EQDSKInterface.DEFAULT_COCOS,
        "freeqdsk_cocos_handling": (
            "partial: cocos=3 preserves Wb/rad values; the package does not "
            "identify or transform signs"
        ),
        "selected_transforms": {
            "3_to_13_same_signs_total_Wb": _transform_record(3, 13),
            "3_to_1_sign_Bp_and_q_reversal": _transform_record(3, 1),
            "3_to_11_sign_reversal_and_total_Wb": _transform_record(3, 11),
            "3_to_4_clockwise_phi": _transform_record(3, 4),
        },
    }


def run_validation(gfile: Path, fixture: Path) -> dict[str, Any]:
    internal_data = read_geqdsk(gfile)
    reference = internal_fields(internal_data)
    free = freeqdsk_fields(gfile, cocos=3)
    second = eqdsk_fields(gfile)

    with tempfile.TemporaryDirectory(prefix="ofl-cocos-input-") as directory:
        suffixed_gfile = Path(directory) / "symmetric-baseline.geqdsk"
        suffixed_gfile.write_bytes(gfile.read_bytes())
        cocos = _cocos_report(suffixed_gfile, reference)

    direct = {
        "freeqdsk": compare_payloads(reference, free),
        "eqdsk": compare_payloads(reference, second),
    }
    round_trip = _round_trip_report(gfile, reference)
    external_fixture = _external_fixture_report(fixture)
    synthetic = _synthetic_order_report()
    all_compatibility_checks = all(
        (
            direct["freeqdsk"]["passed"],
            direct["eqdsk"]["passed"],
            round_trip["freeqdsk"]["comparison"]["passed"],
            round_trip["eqdsk"]["comparison"]["passed"],
            external_fixture["direct_read"]["freeqdsk"]["passed"],
            external_fixture["direct_read"]["eqdsk"]["passed"],
            external_fixture["project_writer_round_trip"]["freeqdsk"]["passed"],
            external_fixture["project_writer_round_trip"]["eqdsk"]["passed"],
            synthetic["freeqdsk"]["passed"],
            synthetic["eqdsk"]["passed"],
            cocos["selected_with_frozen_inputs"] == 3,
        )
    )
    if not all_compatibility_checks:
        grade = "FAIL"
        limitations: list[str] = []
    else:
        grade = "PASS_WITH_LIMITATIONS"
        limitations = [
            "QPSI is parsed consistently by both third-party tools, but its exact "
            "X-point boundary value remains the documented last-interior hold, not "
            "a direct separatrix integral.",
            "FreeQDSK 0.5.2 has only partial COCOS support; eqdsk 0.8.0 provides "
            "the independent sign/COCOS identification and conversion audit.",
        ]

    return {
        "status": grade,
        "production_ready": False,
        "compatibility_checks_passed": all_compatibility_checks,
        "python": sys.version.split()[0],
        "tools": {
            "freeqdsk": importlib.metadata.version("freeqdsk"),
            "eqdsk": importlib.metadata.version("eqdsk"),
            "fortranformat": importlib.metadata.version("fortranformat"),
            "numpy": np.__version__,
        },
        "installation_source": "PyPI",
        "gfile": {
            "path": gfile.as_posix(),
            "sha256": sha256(gfile),
            "grid": {"NW": internal_data.nw, "NH": internal_data.nh},
            "project_psirz_shape_Z_R": list(internal_data.psirz_wb_per_rad.shape),
            "freeqdsk_native_psirz_shape_R_Z": [free["NW"], free["NH"]],
            "eqdsk_native_psirz_shape_R_Z": [second["NW"], second["NH"]],
        },
        "tolerance": {
            "format": "Fortran E16.9",
            "absolute_formula": (
                "0.5*10**(floor(log10(abs(x)))-8) plus one binary64 spacing"
            ),
            "maximum_relative_bound": 5.0e-9,
            "integer_fields": "exact",
        },
        "direct_read": direct,
        "psirz_samples": _sample_psirz(
            reference, free, second, PSIRZ_SAMPLE_INDICES
        ),
        "synthetic_psirz_order": synthetic,
        "cocos": cocos,
        "third_party_round_trip": round_trip,
        "external_fixture": external_fixture,
        "limitations": limitations,
    }


def _write_json_atomic(data: Mapping[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
            stream.write("\n")
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gfile", required=True, type=Path)
    parser.add_argument("--external-fixture", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args()
    result = run_validation(arguments.gfile, arguments.external_fixture)
    _write_json_atomic(result, arguments.output)
    print(
        json.dumps(
            {
                "status": result["status"],
                "compatibility_checks_passed": result[
                    "compatibility_checks_passed"
                ],
                "gfile_sha256": result["gfile"]["sha256"],
                "cocos": result["cocos"]["selected_with_frozen_inputs"],
                "output": str(arguments.output),
            },
            indent=2,
        )
    )
    return 0 if result["status"] != "FAIL" else 2


if __name__ == "__main__":
    raise SystemExit(main())
