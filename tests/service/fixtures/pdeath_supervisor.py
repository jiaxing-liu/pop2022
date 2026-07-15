"""Abrupt-supervisor fixture for the Linux parent-death regression."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from service.child import install_parent_death_guard


def child(ready: Path) -> None:
    install_parent_death_guard()
    ready.write_text(str(os.getpid()), encoding="ascii")
    while True:
        time.sleep(60)


def supervisor(ready: Path) -> None:
    subprocess.Popen(
        [sys.executable, __file__, "child", str(ready)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        close_fds=True,
    )
    deadline = time.monotonic() + 10
    while not ready.is_file():
        if time.monotonic() >= deadline:
            os._exit(71)
        time.sleep(0.01)
    os._exit(0)


if __name__ == "__main__":
    target = Path(sys.argv[2])
    if sys.argv[1] == "child":
        child(target)
    elif sys.argv[1] == "supervisor":
        supervisor(target)
    else:
        raise SystemExit(64)
