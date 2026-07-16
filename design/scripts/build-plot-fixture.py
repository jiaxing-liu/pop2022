"""Build deterministic display-only plot coordinates from accepted artifacts.

This script does not solve an equilibrium.  It copies accepted LCFS/matching
coordinates and samples already-computed flux contours for the disposable M10
composition.  Browser code performs only a linear coordinate-to-SVG mapping.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "design/fixtures/plot-geometry.json"
GRID = ROOT / "output/free_boundary_anchor/equilibrium_grid.npz"
LCFS = ROOT / "output/free_boundary_anchor/lcfs.csv"
MATCHING = ROOT / "output/symmetric_baseline/matching_surface.csv"
CASE = ROOT / "reference/inputs/symmetric_baseline.json"

AXIS = (0.9999734936776318, 5.089741038749283e-12)
PSI_AXIS = 6.201898017559541e-08
PSI_BOUNDARY = 0.00010296912907478009
LCFS_INDICES = sorted(set(range(0, 258, 8)) | {93, 165, 257})
MATCHING_INDICES = [*range(0, 720, 24), 719]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _csv_points(path: Path, indices: list[int]) -> list[list[float]]:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    return [[float(rows[index]["R_hat"]), float(rows[index]["Z_hat"])] for index in indices]


def _flux_contours() -> list[dict[str, object]]:
    with np.load(GRID) as data:
        r_hat = data["R_hat"]
        z_hat = data["Z_hat"]
        psi_hat = data["psi_total_presentation_hat"]

    fractions = (0.2, 0.4, 0.6, 0.8)
    levels = [PSI_AXIS + (PSI_BOUNDARY - PSI_AXIS) * fraction for fraction in fractions]
    contour_set = plt.contour(r_hat, z_hat, psi_hat, levels=levels)
    result: list[dict[str, object]] = []
    try:
        for fraction, level, segments in zip(fractions, levels, contour_set.allsegs, strict=True):
            segment = min(
                segments,
                key=lambda vertices: float(
                    np.min((vertices[:, 0] - AXIS[0]) ** 2 + (vertices[:, 1] - AXIS[1]) ** 2)
                ),
            )
            step = max(1, len(segment) // 28)
            selected = np.unique(np.r_[np.arange(0, len(segment), step), len(segment) - 1])
            result.append(
                {
                    "fraction": fraction,
                    "psi_hat": level,
                    "points_hat": [[float(r), float(z)] for r, z in segment[selected]],
                }
            )
    finally:
        plt.close(contour_set.figure)
    return result


def _document() -> dict[str, object]:
    return {
        "schema_version": "1.0.0",
        "generator_version": "1.0.0",
        "source": {
            "equilibrium_grid": {
                "path": str(GRID.relative_to(ROOT)),
                "sha256": _sha256(GRID),
            },
            "lcfs": {"path": str(LCFS.relative_to(ROOT)), "sha256": _sha256(LCFS)},
            "matching_surface": {
                "path": str(MATCHING.relative_to(ROOT)),
                "sha256": _sha256(MATCHING),
            },
            "case": {"path": str(CASE.relative_to(ROOT)), "sha256": _sha256(CASE)},
            "note": (
                "Display-only coordinate copies from accepted artifacts; browser code only "
                "performs linear presentation mapping."
            ),
        },
        "plot": {
            "R_hat": [0.82, 1.18],
            "Z_hat": [-0.18, 0.18],
            "svg": {"x": [78, 542], "y": [544, 54]},
        },
        "flux_contours": _flux_contours(),
        "lcfs": {
            "source_indices": LCFS_INDICES,
            "points_hat": _csv_points(LCFS, LCFS_INDICES),
        },
        "matching_surface": {
            "eta": 1e-6,
            "source_indices": MATCHING_INDICES,
            "points_hat": _csv_points(MATCHING, MATCHING_INDICES),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = f"{json.dumps(_document(), indent=2)}\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != rendered:
            raise SystemExit("plot geometry fixture is stale")
        print("plot fixture: PASS")
        return 0
    OUTPUT.write_text(rendered, encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
