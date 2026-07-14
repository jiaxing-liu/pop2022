"""Profile every unique immutable source artifact without modifying it.

The SHA-256 manifest proves byte-complete reads.  This second audit records
whether each unique artifact is text, and, for line-oriented numeric files,
its shape and value range.  The compact CSV is intended for handoff and for
locating regression evidence without repeatedly scanning hundreds of copies.
"""

from __future__ import annotations

import csv
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "reference" / "source_manifest.csv"
OUTPUT = ROOT / "reference" / "source_artifact_profiles.csv"
FLOAT = re.compile(
    r"^[+-]?(?:(?:\d+(?:\.\d*)?)|(?:\.\d+))(?:[eEdD][+-]?\d+)?$"
)


def resolve(display_path: str) -> Path:
    if display_path.startswith("../"):
        return ROOT.parent / display_path[3:]
    return ROOT / display_path


def short(value: str, limit: int = 160) -> str:
    value = " ".join(value.split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def numeric_tokens(line: str) -> list[float] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith(("#", "!", "%")):
        return None
    tokens = stripped.replace(",", " ").split()
    if not tokens or not all(FLOAT.fullmatch(token) for token in tokens):
        return None
    return [float(token.replace("D", "E").replace("d", "e")) for token in tokens]


def profile_text(raw: bytes) -> dict[str, str | int]:
    if b"\x00" in raw[:65536]:
        return {"content_class": "binary"}
    encoding = "utf-8"
    try:
        text = raw.decode(encoding)
    except UnicodeDecodeError:
        encoding = "latin-1"
        text = raw.decode(encoding)

    lines = text.splitlines()
    numeric_rows = 0
    blank_rows = 0
    comment_rows = 0
    nonnumeric_rows = 0
    min_columns: int | None = None
    max_columns = 0
    finite_count = 0
    nan_count = 0
    inf_count = 0
    minimum = math.inf
    maximum = -math.inf
    first_numeric = ""
    last_numeric = ""
    first_text = ""
    column_min = [math.inf] * 6
    column_max = [-math.inf] * 6

    for line in lines:
        stripped = line.strip()
        if not stripped:
            blank_rows += 1
            continue
        if stripped.startswith(("#", "!", "%")):
            comment_rows += 1
            if not first_text:
                first_text = short(stripped)
            continue
        values = numeric_tokens(line)
        if values is None:
            nonnumeric_rows += 1
            if not first_text:
                first_text = short(stripped)
            continue
        numeric_rows += 1
        columns = len(values)
        min_columns = columns if min_columns is None else min(min_columns, columns)
        max_columns = max(max_columns, columns)
        if not first_numeric:
            first_numeric = short(stripped)
        last_numeric = short(stripped)
        for index, value in enumerate(values):
            if math.isnan(value):
                nan_count += 1
            elif math.isinf(value):
                inf_count += 1
            else:
                finite_count += 1
                minimum = min(minimum, value)
                maximum = max(maximum, value)
                if index < 6:
                    column_min[index] = min(column_min[index], value)
                    column_max[index] = max(column_max[index], value)

    def finite_or_empty(value: float) -> str:
        return f"{value:.17g}" if math.isfinite(value) else ""

    per_column = ";".join(
        f"c{i + 1}=[{finite_or_empty(low)},{finite_or_empty(high)}]"
        for i, (low, high) in enumerate(zip(column_min, column_max, strict=True))
        if math.isfinite(low) or math.isfinite(high)
    )
    content_class = "numeric-text" if numeric_rows and not nonnumeric_rows else "text"
    return {
        "content_class": content_class,
        "encoding": encoding,
        "line_count": len(lines),
        "blank_rows": blank_rows,
        "comment_rows": comment_rows,
        "numeric_rows": numeric_rows,
        "nonnumeric_rows": nonnumeric_rows,
        "min_columns": "" if min_columns is None else min_columns,
        "max_columns": max_columns or "",
        "finite_values": finite_count,
        "nan_values": nan_count,
        "inf_values": inf_count,
        "numeric_min": finite_or_empty(minimum),
        "numeric_max": finite_or_empty(maximum),
        "first_numeric_record": first_numeric,
        "last_numeric_record": last_numeric,
        "first_text_record": first_text,
        "first_six_column_ranges": per_column,
    }


def main() -> None:
    with MANIFEST.open(newline="", encoding="utf-8") as stream:
        manifest = list(csv.DictReader(stream))
    unique = [row for row in manifest if row["path"] == row["canonical_path"]]

    fields = [
        "path",
        "bytes",
        "sha256",
        "language_or_type",
        "content_class",
        "encoding",
        "line_count",
        "blank_rows",
        "comment_rows",
        "numeric_rows",
        "nonnumeric_rows",
        "min_columns",
        "max_columns",
        "finite_values",
        "nan_values",
        "inf_values",
        "numeric_min",
        "numeric_max",
        "first_numeric_record",
        "last_numeric_record",
        "first_text_record",
        "first_six_column_ranges",
    ]
    rows: list[dict[str, str | int]] = []
    for index, row in enumerate(unique, start=1):
        path = resolve(row["path"])
        raw = path.read_bytes()
        profile = profile_text(raw)
        rows.append(
            {
                "path": row["path"],
                "bytes": row["bytes"],
                "sha256": row["sha256"],
                "language_or_type": row["language_or_type"],
                **profile,
            }
        )
        if index % 100 == 0:
            print(f"profiled {index}/{len(unique)} unique artifacts")

    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    counts: dict[str, int] = {}
    for row in rows:
        kind = str(row["content_class"])
        counts[kind] = counts.get(kind, 0) + 1
    print(f"wrote {OUTPUT.relative_to(ROOT)} for {len(rows)} unique artifacts: {counts}")


if __name__ == "__main__":
    main()
