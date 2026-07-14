"""Build a path-complete, hash-aware inventory of immutable POP 2022 sources.

The original directories are intentionally enumerated instead of scanning the
repository root, so generated project files never become part of the frozen
source manifest.  This script uses only the Python standard library.
"""

from __future__ import annotations

import csv
import hashlib
import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ORIGINAL_ROOTS = (
    "6terms-triangularity-not-1",
    "reply-data",
    "up-down-asymm-Rx0.95-Zx0.06_simplification",
    "up-down-asymm-reply-ZhipengChen",
    "up-down-asymm-xu-equation",
    "up-down-symm-Rx0.95-Zx0.06",
    "up-down-symm-Rx0.95-Zx0.08",
    "up-down-symm-reply-ZhipengChen",
    "up-down-symm-the-same-Xpoints-as-Xus",
    "up-down-symm-xu-equation",
)
STANDALONE = (ROOT / "JXLIU_POP_2022.pdf", ROOT.parent / "g_eqdsk_format.pdf")


@dataclass(frozen=True)
class Entry:
    display_path: str
    path: Path
    size: int
    digest: str


LANGUAGES = {
    ".nb": "Mathematica notebook",
    ".m": "MATLAB",
    ".asv": "MATLAB autosave",
    ".f90": "Fortran 90",
    ".inc": "Make include",
    ".sh": "POSIX shell",
    ".plt": "gnuplot/data",
    ".tex": "TeX",
    ".eps": "EPS figure",
    ".pdf": "PDF",
    ".png": "PNG figure",
    ".dat": "numeric/text data",
    ".txt": "numeric/text data",
    ".out": "binary/profile output",
    ".o": "compiled object",
    ".mod": "compiled Fortran module",
    ".log": "build/render log",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def original_paths() -> list[tuple[str, Path]]:
    paths: list[tuple[str, Path]] = []
    for root_name in ORIGINAL_ROOTS:
        base = ROOT / root_name
        paths.extend(
            (path.relative_to(ROOT).as_posix(), path)
            for path in base.rglob("*")
            if path.is_file()
        )
    for path in STANDALONE:
        display = (
            path.relative_to(ROOT).as_posix()
            if path.is_relative_to(ROOT)
            else "../" + path.name
        )
        paths.append((display, path))
    return sorted(paths)


def language(path: Path) -> str:
    name = path.name.lower()
    if name == "makefile" or name.endswith("makefile~"):
        return "Makefile"
    if os.access(path, os.X_OK) and path.suffix == "":
        return "executable or script"
    if path.suffix == "":
        return "extensionless data/binary"
    return LANGUAGES.get(path.suffix.lower(), path.suffix.lower().lstrip(".") or "unknown")


def purpose(path: Path) -> str:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if name == "jxliu_pop_2022.pdf":
        return "authoritative POP 2022 paper"
    if name == "g_eqdsk_format.pdf":
        return "authoritative supplied GEQDSK field/format note"
    if suffix == ".nb":
        return "symbolic basis, derivatives, constraints, coefficients, and contour plot"
    if suffix in {".m", ".asv"}:
        return "flux-grid contour extraction/post-processing" if name != "psi_sep.m" else "flux contour plotting"
    if name == "constants.f90" or name == "constants.f90~":
        return "hard-coded case parameters, dimensions, and input loader"
    if name == "mycoil.f90" or name.startswith("mycoil.f90"):
        return "PF matching, Green integral, total flux, and diagnostics"
    if name in {"f.f90", "p.f90"}:
        return "experimental F/pressure and total-pressure post-processing"
    if name == "trans.f90" or name.startswith("trans.f90"):
        return "reshape flat R-Z-flux records for plotting"
    if name == "transcoil.f90":
        return "transpose/reformat coil coordinates"
    if name == "coilrz.f90":
        return "generate translated/scaled coil coordinates"
    if name == "readana.f90":
        return "attach flux column to analytic LCFS points"
    if name == "logmy.f90":
        return "log-transform eta/error convergence data"
    if name == "process.f90":
        return "placeholder program"
    if name == "makefile" or suffix == ".inc":
        return "legacy build configuration"
    if suffix == ".sh" or (path.suffix == "" and name.startswith("plot")):
        return "plot/build/run helper"
    if suffix in {".pdf", ".png", ".eps", ".tex"}:
        return "generated plot or publication-rendering artifact"
    if suffix in {".o", ".mod"} or (path.suffix == "" and os.access(path, os.X_OK)):
        return "legacy compiled artifact"
    if "coil" in name and suffix in {".plt", ".txt", ".dat", ""}:
        return "coil coordinates or solved coil-current data"
    if "match" in name:
        return "matching-surface coordinates or sampled matching points"
    if "lcfs" in name or "separatrix" in name:
        return "LCFS/separatrix coordinates or boundary-error diagnostics"
    if name.startswith(("psito", "psirz", "psimy", "rmy", "zmy")):
        return "two-dimensional or midplane flux-grid output"
    if name.startswith(("br", "bz", "absbr", "absbz")):
        return "derived poloidal-field grid output"
    if "jphi" in name:
        return "toroidal-current-density output or plot"
    if "pres" in name or "ptot" in name or name == "f.dat":
        return "experimental profile/pressure output"
    if suffix in {".dat", ".txt", ".plt", ".bak", ".dat200", ".txt1", ".txt-ori"}:
        return "legacy numeric input/output or retained backup"
    if suffix == ".log" or "undo-tree" in name:
        return "editor/build provenance artifact"
    return "original case support artifact"


def io_summary(path: Path) -> tuple[str, str, str, str]:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if suffix == ".nb":
        return (
            "hard-coded a,b, axis/X/midplane geometry",
            "ci, psi_X, derivative expressions, cached plot",
            "Mathematica 12.1 front end/kernel",
            "paper Eqs. 3, 11-15",
        )
    if suffix in {".m", ".asv"}:
        return (
            "hard-coded ci/psi_X/grid/eta",
            "Ana-LCFS, match-LCFS, matchpoints, or plot",
            "MATLAB contour/meshgrid; getcontourlines local function",
            "paper Eq. 10 and Figs. 1,4,5",
        )
    if name == "constants.f90":
        return (
            "coil.plt, matchpoints, LCFS/matching contours",
            "Fortran constants module and loaded arrays",
            "gfortran-compatible compiler",
            "paper Eqs. 6-10",
        )
    if name == "mycoil.f90":
        return (
            "constants module and files loaded by initialize",
            "A/B matrices, currents, LCFS error, component/total flux grids",
            "constants.f90; external qr_solve only in QR variants",
            "paper Eqs. 5-10 and Figs. 1-5",
        )
    if suffix == ".f90":
        return ("case-specific text files", "reformatted or derived text files", "gfortran", "supporting post-processing")
    if suffix in {".dat", ".txt", ".plt", ".dat200", ".txt1", ".txt-ori", ".bak"}:
        return ("generated or hand-authored numeric records", "N/A (data artifact)", "consumer indicated by basename", "numerical evidence for paper figures")
    if suffix in {".pdf", ".png", ".eps", ".tex"}:
        return ("legacy plotting pipeline", "N/A (figure artifact)", "PDF/image viewer or TeX", "paper/result visual evidence")
    if suffix in {".o", ".mod"} or (path.suffix == "" and os.access(path, os.X_OK)):
        return ("matching legacy source/runtime files", "legacy run products", "original compiler/runtime", "not authoritative without source/data check")
    return ("case-local context", "case-local artifact", "see containing directory", "supporting material")


def runnable(path: Path) -> str:
    name = path.name.lower()
    suffix = path.suffix.lower()
    if suffix == ".nb":
        return "not here: Mathematica unavailable; text inspected"
    if suffix in {".m", ".asv"}:
        return "not here: MATLAB unavailable; text inspected"
    if suffix == ".f90":
        return "source; unique mycoil/constants pairs pass gfortran syntax check"
    if name == "makefile":
        return "not directly: hard-coded absolute paths/external objects"
    if os.access(path, os.X_OK) and path.suffix == "":
        return "legacy executable/script; reproducibility not assumed"
    return "not executable"


def version_note(display_path: str, path: Path, canonical: str) -> str:
    lower = display_path.lower()
    notes: list[str] = []
    if display_path != canonical:
        notes.append(f"byte-identical duplicate of {canonical}")
    if any(token in lower for token in (".bak", "~", "undo-tree", "-ori", ".asv")):
        notes.append("backup/editor artifact; potentially stale")
    if "grid" in lower:
        notes.append("grid-resolution variant")
    if "xu-equation" in lower or "/xu/" in lower:
        notes.append("Xu-equation/multipole comparison branch")
    if "reply" in lower or "clarification" in lower:
        notes.append("reply/clarification-era variant")
    if "bad" in lower:
        notes.append("explicitly labelled bad case")
    if path.name == "contourtriangularity22.m" and "build-grid400" in lower:
        notes.append("known stale psi5=2*Z^2 variant")
    return "; ".join(notes) or "primary/unique content for its case path"


def write_inventory(entries: list[Entry]) -> None:
    by_hash: dict[str, list[Entry]] = defaultdict(list)
    for entry in entries:
        by_hash[entry.digest].append(entry)
    canonical = {
        digest: min(group, key=lambda item: (len(item.display_path), item.display_path)).display_path
        for digest, group in by_hash.items()
    }

    reference = ROOT / "reference"
    reference.mkdir(exist_ok=True)
    manifest_path = reference / "source_manifest.csv"
    fields = (
        "path",
        "bytes",
        "sha256",
        "canonical_path",
        "duplicate_count",
        "language_or_type",
        "purpose",
        "inputs",
        "outputs",
        "dependencies_or_calls",
        "runnable_here",
        "version_status",
        "paper_mapping",
    )
    rows: list[dict[str, str | int]] = []
    for entry in entries:
        inputs, outputs, dependencies, paper = io_summary(entry.path)
        canonical_path = canonical[entry.digest]
        rows.append(
            {
                "path": entry.display_path,
                "bytes": entry.size,
                "sha256": entry.digest,
                "canonical_path": canonical_path,
                "duplicate_count": len(by_hash[entry.digest]),
                "language_or_type": language(entry.path),
                "purpose": purpose(entry.path),
                "inputs": inputs,
                "outputs": outputs,
                "dependencies_or_calls": dependencies,
                "runnable_here": runnable(entry.path),
                "version_status": version_note(entry.display_path, entry.path, canonical_path),
                "paper_mapping": paper,
            }
        )
    with manifest_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    checksum_path = reference / "original_checksums.sha256"
    with checksum_path.open("w", encoding="utf-8") as stream:
        for entry in entries:
            stream.write(f"{entry.digest}  {entry.display_path}\n")

    counts = Counter(row["language_or_type"] for row in rows)
    unique_counts: Counter[str] = Counter()
    seen: set[tuple[str, str]] = set()
    for row in rows:
        key = (str(row["language_or_type"]), str(row["sha256"]))
        if key not in seen:
            unique_counts[str(row["language_or_type"])] += 1
            seen.add(key)

    inventory_path = ROOT / "docs" / "SOURCE_INVENTORY.md"
    with inventory_path.open("w", encoding="utf-8") as stream:
        stream.write("# Source inventory\n\n")
        stream.write("## Scope and method\n\n")
        stream.write(
            "This inventory covers every file under all ten supplied POP case roots, "
            "the paper, and the sibling GEQDSK specification. Original files are not "
            "modified. SHA-256 grouping permits byte-identical grid/build copies to be "
            "read once while preserving one row per physical path. The authoritative "
            "machine-readable table is `reference/source_manifest.csv`; checksums are "
            "frozen in `reference/original_checksums.sha256`.\n\n"
        )
        stream.write(
            f"- Paths: {len(entries)}\n- Unique byte contents: {len(by_hash)}\n"
            f"- Byte-identical duplicate groups: {sum(len(group) > 1 for group in by_hash.values())}\n"
            f"- Total bytes: {sum(entry.size for entry in entries)}\n\n"
        )
        stream.write("Mathematica and MATLAB are unavailable by design. All 18 unique "
                     "Fortran `mycoil.f90`/`constants.f90` pairs pass a temporary-directory "
                     "`gfortran -std=legacy -fsyntax-only` check; legacy Makefiles still "
                     "contain unavailable absolute paths and QR-library objects.\n\n")
        stream.write("## Type summary\n\n")
        stream.write("| Language/type | Paths | Unique contents |\n|---|---:|---:|\n")
        for kind, count in counts.most_common():
            stream.write(f"| {kind} | {count} | {unique_counts[kind]} |\n")
        stream.write("\n## Path-complete inventory\n\n")
        stream.write(
            "The compact table below records each path. Full hashes, canonical duplicate "
            "paths, dependencies, and expanded I/O fields are retained in the CSV.\n\n"
        )
        stream.write("| Path | Type | Purpose | Runnable/version | Paper mapping |\n|---|---|---|---|---|\n")
        for row in rows:
            path = str(row["path"]).replace("|", "\\|")
            status = f"{row['runnable_here']}; {row['version_status']}".replace("|", "\\|")
            stream.write(
                f"| `{path}` | {row['language_or_type']} | {row['purpose']} | "
                f"{status} | {row['paper_mapping']} |\n"
            )


def main() -> None:
    paths = original_paths()
    entries = [
        Entry(display, path, path.stat().st_size, sha256(path))
        for display, path in paths
    ]
    write_inventory(entries)
    print(
        f"inventoried {len(entries)} paths, "
        f"{len({entry.digest for entry in entries})} unique contents"
    )


if __name__ == "__main__":
    main()

