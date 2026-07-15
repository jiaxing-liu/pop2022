"""Strict service configuration with no implicit dotenv or secret loading."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Mapping
from urllib.parse import urlsplit


GIB = 1024**3
MIB = 1024**2


class ConfigurationError(ValueError):
    """A deployment configuration violates the frozen service boundary."""


def _positive_int(value: str, name: str) -> int:
    try:
        parsed = int(value)
    except ValueError as error:
        raise ConfigurationError(f"{name} must be an integer") from error
    if parsed <= 0:
        raise ConfigurationError(f"{name} must be positive")
    return parsed


def _origins(raw: str) -> tuple[str, ...]:
    values = tuple(item.strip() for item in raw.split(",") if item.strip())
    if not values or len(values) != len(set(values)):
        raise ConfigurationError("allowed origins must be nonempty and unique")
    for value in values:
        parts = urlsplit(value)
        if (
            parts.scheme != "https"
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or parts.path not in {"", "/"}
            or parts.query
            or parts.fragment
        ):
            raise ConfigurationError(
                "allowed origins must be exact HTTPS origins without paths"
            )
    return values


@dataclass(frozen=True)
class Settings:
    """All values needed by API/worker; secrets are referenced by file path."""

    repository_root: Path
    data_root: Path
    allowed_origins: tuple[str, ...]
    protected_username: str
    password_verifier_path: Path
    token_pepper_path: Path
    database_name: str = "openfusionlab.sqlite3"
    session_absolute_seconds: int = 8 * 60 * 60
    session_idle_seconds: int = 30 * 60
    login_challenge_seconds: int = 5 * 60
    worker_stale_seconds: int = 30
    worker_lease_seconds: int = 30
    job_deadline_seconds: int = 15 * 60
    terminate_grace_seconds: int = 10
    max_job_attempts: int = 2
    max_queued_jobs: int = 4
    max_owner_nonterminal_jobs: int = 2
    max_request_bytes: int = MIB
    max_artifact_bytes: int = 512 * MIB
    disk_min_free_bytes: int = 20 * GIB
    disk_min_free_fraction: float = 0.10
    sqlite_busy_timeout_ms: int = 5000
    login_rate_limit: int = 10
    admission_rate_limit: int = 12
    rate_window_seconds: int = 60
    secure_cookies: bool = True

    def __post_init__(self) -> None:
        repository = self.repository_root.resolve()
        data = self.data_root.absolute()
        object.__setattr__(self, "repository_root", repository)
        object.__setattr__(self, "data_root", data)
        object.__setattr__(
            self, "password_verifier_path", self.password_verifier_path.absolute()
        )
        object.__setattr__(self, "token_pepper_path", self.token_pepper_path.absolute())
        if not repository.is_dir():
            raise ConfigurationError("repository root must exist")
        try:
            data.relative_to(repository)
        except ValueError:
            pass
        else:
            raise ConfigurationError("service data root must stay outside the repository")
        for secret_path in (self.password_verifier_path, self.token_pepper_path):
            try:
                secret_path.relative_to(repository)
            except ValueError:
                continue
            raise ConfigurationError("protected secret files must stay outside the repository")
        if not self.protected_username or len(self.protected_username) > 128:
            raise ConfigurationError("protected username is invalid")
        if not self.database_name.endswith(".sqlite3") or "/" in self.database_name:
            raise ConfigurationError("database name must be a simple .sqlite3 filename")
        _origins(",".join(self.allowed_origins))
        positive = (
            "session_absolute_seconds",
            "session_idle_seconds",
            "login_challenge_seconds",
            "worker_stale_seconds",
            "worker_lease_seconds",
            "job_deadline_seconds",
            "terminate_grace_seconds",
            "max_job_attempts",
            "max_queued_jobs",
            "max_owner_nonterminal_jobs",
            "max_request_bytes",
            "max_artifact_bytes",
            "sqlite_busy_timeout_ms",
            "login_rate_limit",
            "admission_rate_limit",
            "rate_window_seconds",
        )
        for name in positive:
            if getattr(self, name) <= 0:
                raise ConfigurationError(f"{name} must be positive")
        if self.session_idle_seconds > self.session_absolute_seconds:
            raise ConfigurationError("idle session lifetime exceeds absolute lifetime")
        if not 0 <= self.disk_min_free_fraction < 1:
            raise ConfigurationError("disk free fraction must be in [0,1)")

    @property
    def db_dir(self) -> Path:
        return self.data_root / "db"

    @property
    def database_path(self) -> Path:
        return self.db_dir / self.database_name

    @property
    def artifact_root(self) -> Path:
        return self.data_root / "artifacts"

    @property
    def work_root(self) -> Path:
        return self.data_root / "work"

    @property
    def locks_root(self) -> Path:
        return self.data_root / "locks"

    def initialize_directories(self) -> None:
        self.data_root.mkdir(parents=True, exist_ok=True, mode=0o750)
        if self.data_root.is_symlink() or self.data_root.resolve() != self.data_root:
            raise ConfigurationError(f"service data path is unsafe: {self.data_root}")
        for path in (self.db_dir, self.artifact_root, self.work_root, self.locks_root):
            path.mkdir(exist_ok=True, mode=0o750)
            if path.is_symlink() or path.resolve() != path:
                raise ConfigurationError(f"service data path is unsafe: {path}")

    def initialize_api_directories(self) -> None:
        """API may create only its writable database directory."""

        self.data_root.mkdir(parents=True, exist_ok=True, mode=0o750)
        self.db_dir.mkdir(exist_ok=True, mode=0o750)
        for path in (self.data_root, self.db_dir):
            if path.is_symlink() or path.resolve() != path:
                raise ConfigurationError(f"service data path is unsafe: {path}")
        if not self.artifact_root.is_dir() or self.artifact_root.is_symlink():
            raise ConfigurationError("read-only artifact root must be pre-created")

    @classmethod
    def from_environment(cls, environ: Mapping[str, str] | None = None) -> "Settings":
        env = os.environ if environ is None else environ

        def required(name: str) -> str:
            value = env.get(name, "").strip()
            if not value:
                raise ConfigurationError(f"missing required environment variable {name}")
            return value

        repository = Path(env.get("OFL_REPOSITORY_ROOT", Path.cwd()))
        data = Path(required("OFL_DATA_ROOT"))
        kwargs: dict[str, object] = {}
        integer_names = {
            "OFL_JOB_DEADLINE_SECONDS": "job_deadline_seconds",
            "OFL_TERMINATE_GRACE_SECONDS": "terminate_grace_seconds",
            "OFL_MAX_REQUEST_BYTES": "max_request_bytes",
            "OFL_MAX_ARTIFACT_BYTES": "max_artifact_bytes",
            "OFL_DISK_MIN_FREE_BYTES": "disk_min_free_bytes",
        }
        for env_name, field in integer_names.items():
            if env_name in env:
                kwargs[field] = _positive_int(env[env_name], env_name)
        return cls(
            repository_root=repository,
            data_root=data,
            allowed_origins=_origins(required("OFL_ALLOWED_ORIGINS")),
            protected_username=required("OFL_PROTECTED_USERNAME"),
            password_verifier_path=Path(required("OFL_PASSWORD_VERIFIER_FILE")),
            token_pepper_path=Path(required("OFL_TOKEN_PEPPER_FILE")),
            **kwargs,
        )

    @classmethod
    def from_worker_environment(
        cls, environ: Mapping[str, str] | None = None
    ) -> "Settings":
        """Load no authentication secret names for worker/backup processes."""

        env = os.environ if environ is None else environ
        data = env.get("OFL_DATA_ROOT", "").strip()
        if not data:
            raise ConfigurationError("missing required environment variable OFL_DATA_ROOT")
        kwargs: dict[str, object] = {}
        for env_name, field in {
            "OFL_JOB_DEADLINE_SECONDS": "job_deadline_seconds",
            "OFL_TERMINATE_GRACE_SECONDS": "terminate_grace_seconds",
            "OFL_MAX_ARTIFACT_BYTES": "max_artifact_bytes",
            "OFL_DISK_MIN_FREE_BYTES": "disk_min_free_bytes",
        }.items():
            if env_name in env:
                kwargs[field] = _positive_int(env[env_name], env_name)
        return cls(
            repository_root=Path(env.get("OFL_REPOSITORY_ROOT", Path.cwd())),
            data_root=Path(data),
            allowed_origins=("https://worker.invalid",),
            protected_username="_worker_no_auth",
            password_verifier_path=Path("/run/openfusionlab/no-auth-verifier"),
            token_pepper_path=Path("/run/openfusionlab/no-auth-pepper"),
            **kwargs,
        )
