"""One-job supervisor with hard process, lease, timeout, and publication boundaries."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time
from typing import Callable
import uuid

from service import SERVICE_VERSION
from service.artifacts import (
    ArtifactIntegrityError,
    install_verified_bundle,
    load_and_validate_response,
)
from service.config import Settings
from service.database import Database, StateConflict
from solver.kernel import KERNEL_VERSION
from solver.kernel.contracts import canonical_json_bytes


class Worker:
    def __init__(
        self,
        settings: Settings,
        *,
        worker_id: str | None = None,
        monotonic: Callable[[], float] = time.monotonic,
        poll_seconds: float = 0.25,
        child_command_factory: Callable[[Path, Path, Path], list[str]] | None = None,
    ) -> None:
        self.settings = settings
        self.database = Database(settings)
        self.worker_id = worker_id or f"worker-{uuid.uuid4()}"
        self.monotonic = monotonic
        self.poll_seconds = poll_seconds
        self.child_command_factory = child_command_factory or self._default_child_command
        self._stop = threading.Event()

    @staticmethod
    def _default_child_command(
        request_path: Path, private: Path, repository: Path
    ) -> list[str]:
        return [
            sys.executable,
            "-m",
            "service.child",
            "--request",
            str(request_path),
            "--private-root",
            str(private),
            "--repository",
            str(repository),
        ]

    def initialize(self) -> None:
        self.settings.initialize_directories()
        self.database.migrate()
        self._reap_expired_children()
        self.database.recover_expired_leases()
        self.database.heartbeat(
            self.worker_id, SERVICE_VERSION, KERNEL_VERSION, None
        )

    def run_once(self) -> bool:
        self.database.heartbeat(
            self.worker_id, SERVICE_VERSION, KERNEL_VERSION, None
        )
        job = self.database.claim_job(self.worker_id)
        if job is None:
            return False
        self._execute(job)
        self.database.heartbeat(
            self.worker_id, SERVICE_VERSION, KERNEL_VERSION, None
        )
        return True

    def run_forever(self, *, idle_seconds: float = 1.0) -> None:
        self.initialize()
        if threading.current_thread() is threading.main_thread():
            signal.signal(signal.SIGTERM, lambda *_: self.request_stop())
            signal.signal(signal.SIGINT, lambda *_: self.request_stop())
        while not self._stop.is_set():
            if not self.run_once():
                self._stop.wait(idle_seconds)

    def request_stop(self) -> None:
        self._stop.set()

    def _private_root(self, job: dict) -> Path:
        job_root = self.settings.work_root / job["id"]
        job_root.mkdir(mode=0o750, exist_ok=True)
        if job_root.is_symlink() or job_root.resolve() != job_root:
            raise ArtifactIntegrityError("job work root is unsafe")
        attempt = job_root / f"attempt-{job['attempt_count']}"
        attempt.mkdir(mode=0o700)
        return attempt

    def _write_request(self, private: Path, request: dict) -> Path:
        path = private / "request.json"
        with path.open("xb") as stream:
            stream.write(canonical_json_bytes(request))
            stream.flush()
            os.fsync(stream.fileno())
        return path

    @staticmethod
    def _terminate(process: subprocess.Popen[bytes], grace: float) -> None:
        if process.poll() is not None:
            process.wait()
            return
        try:
            os.killpg(process.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=grace)
            return
        except subprocess.TimeoutExpired:
            pass
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()

    @staticmethod
    def _process_identity(pid: int) -> tuple[str, int] | None:
        """Return Linux process state/start ticks, or ``None`` once PID is gone."""

        try:
            raw = Path(f"/proc/{pid}/stat").read_text(encoding="ascii")
        except FileNotFoundError:
            return None
        except OSError as error:
            raise ArtifactIntegrityError("cannot inspect recorded child process") from error
        close = raw.rfind(")")
        fields = raw[close + 2 :].split() if close >= 0 else []
        if len(fields) <= 19:
            raise ArtifactIntegrityError("recorded child process identity is malformed")
        try:
            return fields[0], int(fields[19])
        except ValueError as error:
            raise ArtifactIntegrityError(
                "recorded child process identity is malformed"
            ) from error

    @classmethod
    def _terminate_recorded_group(
        cls, pid: int, start_ticks: int, grace: float
    ) -> None:
        """Terminate only the exact expired process identity and its session group."""

        def alive() -> bool:
            identity = cls._process_identity(pid)
            return (
                identity is not None
                and identity[0] != "Z"
                and identity[1] == start_ticks
            )

        if not alive():
            return
        try:
            process_group = os.getpgid(pid)
        except ProcessLookupError:
            return
        if process_group != pid:
            raise ArtifactIntegrityError(
                "recorded child is not leader of its isolated process group"
            )
        if not alive():
            return
        try:
            os.killpg(process_group, signal.SIGTERM)
        except ProcessLookupError:
            return
        deadline = time.monotonic() + grace
        while alive() and time.monotonic() < deadline:
            time.sleep(0.05)
        if not alive():
            return
        try:
            os.killpg(process_group, signal.SIGKILL)
        except ProcessLookupError:
            return
        kill_deadline = time.monotonic() + max(1.0, grace)
        while alive() and time.monotonic() < kill_deadline:
            time.sleep(0.05)
        if alive():
            raise ArtifactIntegrityError("expired child process group could not be reaped")

    def _reap_expired_children(self) -> None:
        """Reap proven orphan groups before a lease can be requeued."""

        for record in self.database.expired_child_processes():
            pid = int(record["child_pid"])
            start_ticks = int(record["child_start_ticks"])
            self._terminate_recorded_group(
                pid, start_ticks, self.settings.terminate_grace_seconds
            )
            self.database.clear_child_process(
                record["id"], pid=pid, start_ticks=start_ticks
            )

    def _execute(self, job: dict) -> None:
        private: Path | None = None
        process: subprocess.Popen[bytes] | None = None
        try:
            private = self._private_root(job)
            request_path = self._write_request(private, job["request"])
            process = subprocess.Popen(
                self.child_command_factory(
                    request_path, private, self.settings.repository_root
                ),
                cwd=self.settings.repository_root,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
                close_fds=True,
            )
            identity = self._process_identity(process.pid)
            if identity is None or identity[0] == "Z":
                if process.poll() is None:
                    raise ArtifactIntegrityError("child process identity disappeared")
            else:
                if identity[1] <= 0 or os.getpgid(process.pid) != process.pid:
                    raise ArtifactIntegrityError(
                        "child process did not enter an isolated process group"
                    )
                self.database.record_child_process(
                    job["id"],
                    self.worker_id,
                    pid=process.pid,
                    start_ticks=identity[1],
                )
            started = self.monotonic()
            reason: str | None = None
            while process.poll() is None:
                self.database.heartbeat(
                    self.worker_id, SERVICE_VERSION, KERNEL_VERSION, job["id"]
                )
                state = self.database.state(job["id"])
                if state == "cancel_requested":
                    reason = "cancelled"
                    break
                if self._stop.is_set():
                    reason = "shutdown"
                    break
                if self.monotonic() - started >= self.settings.job_deadline_seconds:
                    reason = "timed_out"
                    break
                time.sleep(self.poll_seconds)
            if reason is not None:
                self._terminate(process, self.settings.terminate_grace_seconds)
                if reason == "shutdown":
                    self.database.interrupt_or_requeue(
                        job["id"],
                        self.worker_id,
                        error_message="worker received graceful shutdown",
                    )
                else:
                    self.database.finish_failure(
                        job["id"],
                        self.worker_id,
                        target=reason,
                        error_code=reason,
                        error_message=(
                            "job cancelled by authenticated request"
                            if reason == "cancelled"
                            else "job exceeded hard monotonic deadline"
                        ),
                    )
                return
            return_code = process.wait()
            response_path = private / "response.json"
            if not response_path.exists():
                self.database.interrupt_or_requeue(
                    job["id"],
                    self.worker_id,
                    error_message=f"child exited {return_code} without a response",
                )
                return
            response, result_sha = load_and_validate_response(
                response_path,
                settings=self.settings,
                expected_operation=job["kind"],
                expected_request_sha256=job["kernel_request_sha256"],
                expected_case=(
                    job["request"]["payload"]["case"]
                    if job["kind"] in {"forward", "experimental_exact"}
                    else None
                ),
                expected_forward_physical_config_sha256=(
                    hashlib.sha256(
                        canonical_json_bytes(job["request"]["payload"]["physical_config"])
                    ).hexdigest()
                    if job["kind"] == "forward"
                    and "physical_config" in job["request"]["payload"]
                    else None
                ),
                expected_forward_physical_export_request_sha256=(
                    hashlib.sha256(
                        canonical_json_bytes(job["request"]["payload"]["physical_export"])
                    ).hexdigest()
                    if job["kind"] == "forward"
                    and "physical_export" in job["request"]["payload"]
                    else None
                ),
            )
            if not response["success"]:
                self.database.finish_failure(
                    job["id"],
                    self.worker_id,
                    target="failed",
                    error_code="scientific_failure",
                    error_message="; ".join(response["errors"])[:1000],
                    kernel_status=response["status"],
                )
                return
            if return_code != 0:
                raise ArtifactIntegrityError("successful response has nonzero child exit")
            storage_relpath, descriptors = install_verified_bundle(
                private / "bundle",
                response=response,
                settings=self.settings,
                operation=job["kind"],
                request_sha256=job["kernel_request_sha256"],
            )
            self.database.finish_success(
                job["id"],
                self.worker_id,
                result=response,
                result_sha256=result_sha,
                manifest_sha256=response["artifact_manifest_sha256"],
                operation=job["kind"],
                storage_relpath=storage_relpath,
                artifacts=descriptors,
            )
        except StateConflict:
            if process is not None and process.poll() is None:
                self._terminate(process, self.settings.terminate_grace_seconds)
            if self.database.state(job["id"]) == "cancel_requested":
                self.database.finish_failure(
                    job["id"],
                    self.worker_id,
                    target="cancelled",
                    error_code="cancelled",
                    error_message="job cancellation won the publication race",
                )
                return
            raise
        except Exception as error:
            try:
                if process is not None and process.poll() is None:
                    self._terminate(process, self.settings.terminate_grace_seconds)
                if self.database.state(job["id"]) in {"running", "cancel_requested"}:
                    self.database.finish_failure(
                        job["id"],
                        self.worker_id,
                        target="failed",
                        error_code="worker_validation_failed",
                        error_message=f"worker validation failed ({type(error).__name__})",
                    )
            except StateConflict:
                pass
        finally:
            if private is not None:
                shutil.rmtree(private, ignore_errors=True)
                try:
                    private.parent.rmdir()
                except OSError:
                    pass
