"""Argon2 authentication and one-way token handling."""

from __future__ import annotations

from dataclasses import dataclass
from getpass import getpass
import hashlib
import hmac
import os
from pathlib import Path
import secrets
import stat
import sys

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from argon2.profiles import RFC_9106_LOW_MEMORY


class SecretError(ValueError):
    """A protected file is absent, weak, or too broadly accessible."""


MAX_PASSWORD_BYTES = 1024
MAX_PROTECTED_FILE_BYTES = 16 * 1024


def _canonical_parent(path: Path) -> Path:
    """Return a real lexical parent or fail closed on any symlink component."""

    absolute = path.absolute()
    try:
        resolved = absolute.parent.resolve(strict=True)
    except OSError as error:
        raise SecretError(f"protected file parent is missing: {absolute.name}") from error
    if resolved != absolute.parent:
        raise SecretError(f"protected file parent is unsafe: {absolute.name}")
    return absolute


def _open_parent(path: Path, flags: int) -> tuple[Path, int]:
    absolute = _canonical_parent(path)
    nofollow = getattr(os, "O_NOFOLLOW", None)
    if nofollow is None:
        raise SecretError("protected-file no-follow support is unavailable")
    try:
        descriptor = os.open(
            absolute.parent,
            flags | getattr(os, "O_DIRECTORY", 0) | nofollow,
        )
    except OSError as error:
        raise SecretError(f"protected file parent is unsafe: {absolute.name}") from error
    return absolute, descriptor


def _read_protected(path: Path, *, binary: bool) -> bytes | str:
    """Validate and read through one descriptor without following links."""

    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    nofollow = getattr(os, "O_NOFOLLOW", None)
    if nofollow is None:
        raise SecretError("protected-file no-follow support is unavailable")
    absolute, parent_fd = _open_parent(path, flags)
    try:
        try:
            descriptor = os.open(absolute.name, flags | nofollow, dir_fd=parent_fd)
        except OSError as error:
            raise SecretError(
                f"protected file is missing or unsafe: {absolute.name}"
            ) from error
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode):
                raise SecretError(f"protected file is not regular: {absolute.name}")
            if metadata.st_uid != os.geteuid():
                raise SecretError(f"protected file owner is unsafe: {absolute.name}")
            if stat.S_IMODE(metadata.st_mode) & 0o077:
                raise SecretError(
                    f"protected file permissions are too broad: {absolute.name}"
                )
            chunks: list[bytes] = []
            size = 0
            while True:
                chunk = os.read(descriptor, min(4096, MAX_PROTECTED_FILE_BYTES + 1 - size))
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
                if size > MAX_PROTECTED_FILE_BYTES:
                    raise SecretError(f"protected file is too large: {absolute.name}")
            value = b"".join(chunks)
        finally:
            os.close(descriptor)
    finally:
        os.close(parent_fd)
    if binary:
        return value
    try:
        return value.decode("utf-8", errors="strict").strip()
    except UnicodeDecodeError as error:
        raise SecretError(f"protected file is not UTF-8: {absolute.name}") from error


@dataclass(frozen=True)
class Secrets:
    password_verifier: str
    token_pepper: bytes

    @classmethod
    def from_files(cls, verifier_path: Path, pepper_path: Path) -> "Secrets":
        verifier = _read_protected(verifier_path, binary=False)
        pepper = _read_protected(pepper_path, binary=True)
        assert isinstance(verifier, str) and isinstance(pepper, bytes)
        if not verifier.startswith("$argon2id$"):
            raise SecretError("password verifier is not Argon2id")
        if len(pepper) < 32:
            raise SecretError("token pepper must contain at least 32 random bytes")
        return cls(password_verifier=verifier, token_pepper=pepper)


class SecurityManager:
    def __init__(self, secrets_: Secrets) -> None:
        self._secrets = secrets_
        self._hasher = PasswordHasher.from_parameters(RFC_9106_LOW_MEMORY)

    @property
    def verifier_fingerprint(self) -> str:
        return hashlib.sha256(self._secrets.password_verifier.encode()).hexdigest()

    def verify_password(self, password: str) -> bool:
        if not isinstance(password, str) or len(password.encode("utf-8")) > 1024:
            return False
        try:
            return bool(self._hasher.verify(self._secrets.password_verifier, password))
        except VerificationError:
            return False

    @staticmethod
    def token() -> str:
        return secrets.token_urlsafe(32)

    def digest(self, token: str) -> str:
        if not isinstance(token, str) or not token:
            return ""
        return hmac.new(
            self._secrets.token_pepper,
            token.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def matches_digest(self, token: str, expected: str) -> bool:
        return hmac.compare_digest(self.digest(token), expected)


def provision_secret_files(
    verifier_path: Path,
    pepper_path: Path,
    *,
    password: str | None = None,
    confirm: str | None = None,
    allow_short_password: bool = False,
) -> None:
    """Create fresh secret files without ever printing raw secret material."""

    paths = [verifier_path.absolute(), pepper_path.absolute()]
    if paths[0] == paths[1]:
        raise SecretError("protected verifier and pepper paths must differ")
    for path in paths:
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"refusing to overwrite protected file: {path.name}")
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        _canonical_parent(path)
    if password is None:
        password = getpass("Protected-surface password: ")
        confirm = getpass("Confirm password: ")
    if confirm is not None and not hmac.compare_digest(password, confirm):
        raise SecretError("password confirmation does not match")
    encoded_password = password.encode("utf-8")
    if not encoded_password or len(encoded_password) > MAX_PASSWORD_BYTES:
        raise SecretError("password must contain between 1 and 1024 UTF-8 bytes")
    if len(password) < 12 and not allow_short_password:
        raise SecretError("password must contain at least 12 characters")
    hasher = PasswordHasher.from_parameters(RFC_9106_LOW_MEMORY)
    verifier = hasher.hash(password)
    parents: list[int] = []
    created: list[tuple[int, str]] = []
    try:
        verifier_path, pepper_path = paths
        create_flags = (
            os.O_WRONLY
            | os.O_CREAT
            | os.O_EXCL
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        for path, value in (
            (verifier_path, (verifier + "\n").encode("utf-8")),
            (pepper_path, secrets.token_bytes(32)),
        ):
            absolute, parent_fd = _open_parent(
                path, os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
            )
            parents.append(parent_fd)
            descriptor = os.open(
                absolute.name,
                create_flags,
                0o600,
                dir_fd=parent_fd,
            )
            created.append((parent_fd, absolute.name))
            try:
                view = memoryview(value)
                while view:
                    written = os.write(descriptor, view)
                    view = view[written:]
                os.fsync(descriptor)
            finally:
                os.close(descriptor)
    except Exception:
        for parent_fd, name in reversed(created):
            try:
                os.unlink(name, dir_fd=parent_fd)
            except FileNotFoundError:
                pass
        raise
    finally:
        for parent_fd in parents:
            os.close(parent_fd)
    print("Protected verifier and token pepper created.", file=sys.stderr)
