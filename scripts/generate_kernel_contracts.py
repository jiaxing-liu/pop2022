#!/usr/bin/env python3
"""Generate or check the v1 Kernel JSON Schema and transport declarations."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solver.kernel.schema import write_contract_artifacts


DEFAULT_OUTPUT = ROOT / "reference/contracts/kernel/v1"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args()
    write_contract_artifacts(arguments.output, check=arguments.check)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
