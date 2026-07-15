"""Explicit Kernel request migration registry.

V1 has no predecessor.  Unsupported versions fail; this module is the only
place a future reviewed, deterministic migration may be registered.
"""

from __future__ import annotations

from typing import Any, Mapping

from solver.kernel.contracts import CONTRACT_VERSION, ContractError, KernelRequest


MIGRATIONS: Mapping[tuple[str, str], Any] = {}


def migrate_request(
    document: Mapping[str, Any], *, target_version: str = CONTRACT_VERSION
) -> dict[str, Any]:
    source_version = document.get("contract_version")
    if target_version != CONTRACT_VERSION:
        raise ContractError(
            "unsupported_contract_version",
            f"target contract version {target_version!r} is unsupported",
        )
    if source_version == target_version:
        return KernelRequest.from_mapping(document).to_mapping()
    migration = MIGRATIONS.get((str(source_version), target_version))
    if migration is None:
        raise ContractError(
            "unsupported_contract_version",
            f"no reviewed migration from {source_version!r} to {target_version!r}",
        )
    migrated = migration(document)
    return KernelRequest.from_mapping(migrated).to_mapping()
