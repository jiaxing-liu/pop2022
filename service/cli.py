"""Operator entry points for the local OpenFusionLab service."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from service.api import ServiceStartupError, create_app
from service.artifacts import ArtifactIntegrityError, audit_artifact_store
from service.backup import create_backup, restore_backup, verify_backup
from service.backup import BackupError
from service.config import ConfigurationError, Settings
from service.database import Database, DatabaseError
from service.security import SecretError, provision_secret_files
from service.worker import Worker


def operator_failure_message(error: Exception) -> str:
    """Return actionable text only for errors whose messages are allowlisted."""

    safe_errors = (
        ArtifactIntegrityError,
        BackupError,
        ConfigurationError,
        DatabaseError,
        SecretError,
        ServiceStartupError,
    )
    if isinstance(error, safe_errors):
        return f"operation failed [{type(error).__name__}]: {error}"
    if isinstance(error, FileExistsError):
        return "operation failed [destination_exists]: destination already exists"
    return f"operation failed ({type(error).__name__})"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init-data")
    commands.add_parser("integrity")
    api = commands.add_parser("run-api")
    api.add_argument("--host", default="0.0.0.0")
    api.add_argument("--port", type=int, default=8000)
    commands.add_parser("run-worker")
    provision = commands.add_parser("provision-secrets")
    provision.add_argument("--verifier", required=True, type=Path)
    provision.add_argument("--pepper", required=True, type=Path)
    provision.add_argument(
        "--acknowledge-short-owner-password",
        action="store_true",
        help="explicitly accept an owner-directed password shorter than 12 characters",
    )
    backup = commands.add_parser("backup")
    backup.add_argument("destination", type=Path)
    verify = commands.add_parser("verify-backup")
    verify.add_argument("backup", type=Path)
    restore = commands.add_parser("restore")
    restore.add_argument("backup", type=Path)
    restore.add_argument("destination", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "provision-secrets":
            provision_secret_files(
                args.verifier,
                args.pepper,
                allow_short_password=args.acknowledge_short_owner_password,
            )
            return 0
        if args.command == "verify-backup":
            result = verify_backup(args.backup)
            print(f"verified backup with {result['file_count']} files")
            return 0

        if args.command == "run-api":
            import uvicorn

            settings = Settings.from_environment()
            uvicorn.run(
                create_app(settings),
                host=args.host,
                port=args.port,
                workers=1,
                proxy_headers=False,
                server_header=False,
            )
            return 0

        settings = Settings.from_worker_environment()
        if args.command == "init-data":
            settings.initialize_directories()
            Database(settings).migrate()
            print("data root initialized")
            return 0
        if args.command == "integrity":
            database = Database(settings)
            database_result = database.integrity()
            artifact_result = audit_artifact_store(database, settings=settings)
            success = database_result["success"] and artifact_result["success"]
            print("integrity passed" if success else "integrity failed")
            return 0 if success else 1
        if args.command == "run-worker":
            Worker(settings).run_forever()
            return 0
        if args.command == "backup":
            create_backup(settings, args.destination)
            print("backup completed")
            return 0
        if args.command == "restore":
            restore_backup(args.backup, args.destination, settings)
            print("restore completed")
            return 0
        raise AssertionError("unhandled command")
    except Exception as error:
        print(operator_failure_message(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
