"""Capture a secret-free, fail-closed production-container release precondition.

The Cloudflare promotion command consumes this evidence immediately before it
creates public DNS.  Docker's full inspect payload is intentionally never
written because it contains container environment and host paths.  Only the
small allow-listed projection below may leave process memory.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any, Mapping, Sequence
from urllib.parse import urlsplit


DEFAULT_PROJECT = "openfusionlab-equilibrium"
DEFAULT_APP_IMAGE = "openfusionlab-equilibrium-service:1.0.0-m14"
DEFAULT_APP_IMAGE_ID = (
    "sha256:27fd25d70a23920ec474735266105720f3310351e4636cc34f16e9950178adc1"
)
DEFAULT_BUILD_COMMIT = "229befae44150f01668f43e4d1d165a958fdd514"
DEFAULT_CONNECTOR_IMAGE = (
    "cloudflare/cloudflared:2026.7.2@"
    "sha256:4f6655284ab3d252b7f28fedb19fe6c8fc82ee5b1295c20ac74d475e5398a52d"
)
DEFAULT_CONNECTOR_IMAGE_ID = (
    "sha256:4f6655284ab3d252b7f28fedb19fe6c8fc82ee5b1295c20ac74d475e5398a52d"
)


class ContainerEvidenceError(RuntimeError):
    """The live container set is not the approved production topology."""


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")


def evidence_digest(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _compose_service(container: Mapping[str, Any]) -> str:
    labels = _mapping(_mapping(container.get("Config")).get("Labels"))
    return str(labels.get("com.docker.compose.service") or "")


def _one_service(
    containers: Sequence[Mapping[str, Any]], service: str
) -> Mapping[str, Any]:
    matching = [item for item in containers if _compose_service(item) == service]
    if len(matching) != 1:
        raise ContainerEvidenceError(
            f"expected exactly one running Compose service {service!r}"
        )
    return matching[0]


def _running(container: Mapping[str, Any]) -> bool:
    state = _mapping(container.get("State"))
    return state.get("Running") is True and state.get("Restarting") is not True


def _no_bound_ports(container: Mapping[str, Any]) -> bool:
    port_bindings = _mapping(container.get("HostConfig")).get("PortBindings")
    ports = _mapping(_mapping(container.get("NetworkSettings")).get("Ports"))
    return port_bindings in (None, {}) and all(value in (None, []) for value in ports.values())


def _network_suffixes(container: Mapping[str, Any]) -> set[str]:
    networks = _mapping(_mapping(container.get("NetworkSettings")).get("Networks"))
    result: set[str] = set()
    for name in networks:
        if name.endswith("_origin_net"):
            result.add("origin_net")
        elif name.endswith("_edge_net"):
            result.add("edge_net")
        else:
            result.add(name)
    return result


def _security_ok(container: Mapping[str, Any], *, user: str) -> bool:
    config = _mapping(container.get("Config"))
    host = _mapping(container.get("HostConfig"))
    cap_drop = {str(value).upper() for value in host.get("CapDrop") or []}
    options = {str(value) for value in host.get("SecurityOpt") or []}
    return (
        config.get("User") == user
        and host.get("ReadonlyRootfs") is True
        and "ALL" in cap_drop
        and any("no-new-privileges" in value for value in options)
    )


def _image_ok(container: Mapping[str, Any], *, reference: str, image_id: str) -> bool:
    return (
        _mapping(container.get("Config")).get("Image") == reference
        and container.get("Image") == image_id
    )


def _build_commit(container: Mapping[str, Any]) -> str | None:
    values = _mapping(container.get("Config")).get("Env") or []
    for value in values:
        if isinstance(value, str) and value.startswith("OFL_BUILD_GIT_COMMIT="):
            return value.split("=", 1)[1]
    return None


def _environment_value(container: Mapping[str, Any], name: str) -> str | None:
    values = _mapping(container.get("Config")).get("Env") or []
    prefix = name + "="
    for value in values:
        if isinstance(value, str) and value.startswith(prefix):
            return value[len(prefix) :]
    return None


def _allowed_origins(container: Mapping[str, Any]) -> list[str]:
    raw = _environment_value(container, "OFL_ALLOWED_ORIGINS")
    values = [item.strip().rstrip("/") for item in (raw or "").split(",") if item.strip()]
    if not values or len(values) != len(set(values)):
        raise ContainerEvidenceError("API allowed-origin list is missing or ambiguous")
    for value in values:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.path
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
            or parsed.port not in (None, 443)
        ):
            raise ContainerEvidenceError("API allowed-origin list contains a non-exact HTTPS origin")
    return sorted(values)


def _connector_mount_ok(container: Mapping[str, Any]) -> bool:
    mounts = container.get("Mounts")
    if not isinstance(mounts, list) or len(mounts) != 1:
        return False
    mount = _mapping(mounts[0])
    return mount.get("Destination") == "/run/secrets/tunnel.token" and mount.get("RW") is False


def evaluate_containers(
    containers: Sequence[Mapping[str, Any]],
    *,
    project: str,
    app_image: str,
    app_image_id: str,
    build_commit: str,
    connector_image: str,
    connector_image_id: str,
) -> dict[str, Any]:
    """Validate the topology and return an allow-listed public projection."""

    if len(containers) != 3:
        raise ContainerEvidenceError("production project must contain exactly api, worker and cloudflared")
    for item in containers:
        labels = _mapping(_mapping(item.get("Config")).get("Labels"))
        if labels.get("com.docker.compose.project") != project:
            raise ContainerEvidenceError("container Compose project label differs")
    api = _one_service(containers, "api")
    worker = _one_service(containers, "worker")
    connector = _one_service(containers, "cloudflared")

    api_health = _mapping(_mapping(api.get("State")).get("Health")).get("Status")
    checks = {
        "api_running": _running(api),
        "api_healthy": api_health == "healthy",
        "api_no_public_ports": _no_bound_ports(api),
        "api_network_exact": _network_suffixes(api) == {"origin_net"},
        "api_security": _security_ok(api, user="10001:10001"),
        "api_image": _image_ok(api, reference=app_image, image_id=app_image_id),
        "api_build_commit": _build_commit(api) == build_commit,
        "worker_running": _running(worker),
        "worker_no_public_ports": _no_bound_ports(worker),
        "worker_network_none": _mapping(worker.get("HostConfig")).get("NetworkMode") == "none"
        and not _network_suffixes(worker),
        "worker_security": _security_ok(worker, user="10001:10001"),
        "worker_image": _image_ok(worker, reference=app_image, image_id=app_image_id),
        "worker_build_commit": _build_commit(worker) == build_commit,
        "connector_running": _running(connector),
        "connector_no_public_ports": _no_bound_ports(connector),
        "connector_network_exact": _network_suffixes(connector)
        == {"origin_net", "edge_net"},
        "connector_security": _security_ok(connector, user="65532:65532"),
        "connector_image": _image_ok(
            connector, reference=connector_image, image_id=connector_image_id
        ),
        "connector_token_only_mount": _connector_mount_ok(connector),
    }
    failed = sorted(name for name, passed in checks.items() if not passed)
    if failed:
        raise ContainerEvidenceError(
            "production container precondition failed: " + ", ".join(failed)
        )
    evidence = {
        "schema_version": "1.0",
        "captured_at": datetime.now(UTC).isoformat(),
        "compose_project": project,
        "success": True,
        "app_image": app_image,
        "app_image_id": app_image_id,
        "build_commit": build_commit,
        "connector_image": connector_image,
        "connector_image_id": connector_image_id,
        "allowed_origins": _allowed_origins(api),
        "checks": checks,
    }
    evidence["evidence_sha256"] = evidence_digest(evidence)
    return evidence


def inspect_project(project: str, *, docker: str = "docker") -> list[Mapping[str, Any]]:
    try:
        listed = subprocess.run(
            [
                docker,
                "ps",
                "--filter",
                f"label=com.docker.compose.project={project}",
                "--format",
                "{{.ID}}",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        identifiers = [line.strip() for line in listed.stdout.splitlines() if line.strip()]
        if not identifiers:
            raise ContainerEvidenceError("no running production containers were found")
        inspected = subprocess.run(
            [docker, "inspect", *identifiers],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        values = json.loads(inspected.stdout)
    except ContainerEvidenceError:
        raise
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise ContainerEvidenceError("Docker inspection failed") from error
    except json.JSONDecodeError as error:
        raise ContainerEvidenceError("Docker inspection returned invalid JSON") from error
    if not isinstance(values, list) or not all(isinstance(item, Mapping) for item in values):
        raise ContainerEvidenceError("Docker inspection returned an invalid container list")
    return values


def write_evidence(path: Path, evidence: Mapping[str, Any]) -> None:
    path = path.expanduser().resolve()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path.parent, 0o700)
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    payload = json.dumps(evidence, indent=2, sort_keys=True) + "\n"
    try:
        with temporary.open("x", encoding="utf-8") as handle:
            os.chmod(temporary, 0o600)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=DEFAULT_PROJECT)
    parser.add_argument("--docker", default="docker")
    parser.add_argument("--app-image", default=DEFAULT_APP_IMAGE)
    parser.add_argument("--app-image-id", default=DEFAULT_APP_IMAGE_ID)
    parser.add_argument("--build-commit", default=DEFAULT_BUILD_COMMIT)
    parser.add_argument("--connector-image", default=DEFAULT_CONNECTOR_IMAGE)
    parser.add_argument("--connector-image-id", default=DEFAULT_CONNECTOR_IMAGE_ID)
    parser.add_argument("--evidence", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        evidence = evaluate_containers(
            inspect_project(args.project, docker=args.docker),
            project=args.project,
            app_image=args.app_image,
            app_image_id=args.app_image_id,
            build_commit=args.build_commit,
            connector_image=args.connector_image,
            connector_image_id=args.connector_image_id,
        )
        write_evidence(args.evidence, evidence)
    except ContainerEvidenceError as error:
        print(f"container evidence failed: {error}", file=sys.stderr)
        return 1
    print(f"container evidence passed: checks={len(evidence['checks'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
