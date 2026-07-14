#!/usr/bin/env python3
"""Generate the durable standard convergence JSON report."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from solver.reference.convergence import run_standard_convergence
from solver.reference.io import load_case


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    arguments = parser.parse_args()
    case = load_case(arguments.case)
    report = run_standard_convergence(case)
    output = arguments.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{output.name}.", suffix=".tmp", dir=output.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(report, stream, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    print(
        json.dumps(
            {
                "case_id": case.case_id,
                "output": str(output),
                "success": report["success"],
                "elapsed_time_s": report["elapsed_time_s"],
            },
            indent=2,
        )
    )
    return 0 if report["success"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
