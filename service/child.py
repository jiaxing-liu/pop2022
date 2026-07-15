"""Disposable scientific child process; it has no database or publication access."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from solver.kernel import KernelFacade, loads_strict


def execute_child(request_path: Path, private_root: Path, repository: Path) -> int:
    root = private_root.resolve(strict=True)
    if root != private_root or not root.is_dir() or root.is_symlink():
        raise ValueError("private child root is unsafe")
    request = loads_strict(request_path.read_bytes())
    if request.get("operation") not in {"exact", "exact_geqdsk"}:
        raise ValueError("child accepts only exact operations")
    bundle = root / "bundle"
    response = KernelFacade(repository=repository).execute(
        request, artifact_directory=bundle
    )
    encoded = (
        json.dumps(
            response.to_mapping(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
        + "\n"
    ).encode("utf-8")
    temporary = root / ".response.json.tmp"
    with temporary.open("xb") as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, root / "response.json")
    descriptor = os.open(root, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    return 0 if response.success else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--private-root", required=True, type=Path)
    parser.add_argument("--repository", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return execute_child(args.request, args.private_root, args.repository)
    except Exception as error:
        print(f"child failed ({type(error).__name__})", file=sys.stderr)
        return 70


if __name__ == "__main__":
    raise SystemExit(main())
