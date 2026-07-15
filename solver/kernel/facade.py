"""Public, synchronous, transport-neutral OpenFusionLab Kernel facade."""

from __future__ import annotations

import importlib
from pathlib import Path
import time
from typing import Any, Mapping

from solver.kernel.artifacts import publish_artifacts
from solver.kernel.contracts import (
    CONTRACT_VERSION,
    KERNEL_MODEL,
    KERNEL_VERSION,
    CONVENTIONS,
    ContractError,
    KernelRequest,
    KernelResponse,
    OperationOutcome,
    failure_response,
)


class KernelFacade:
    """One stable facade; HTTP/job/process concerns remain outside this class."""

    def __init__(self, backend: Any | None = None, *, repository: str | Path | None = None) -> None:
        self._backend = backend
        self._repository = None if repository is None else Path(repository).resolve()

    def _scientific_backend(self):
        if self._backend is None:
            module = importlib.import_module("solver.kernel.backend")
            resources = module.KernelResources.defaults(self._repository)
            self._backend = module.ScientificBackend(resources)
        return self._backend

    @staticmethod
    def _capability_outcome() -> OperationOutcome:
        return OperationOutcome(
            model=KERNEL_MODEL,
            success=True,
            status="success",
            is_equilibrium=False,
            geqdsk_export_allowed=False,
            qualification_status="not_applicable",
            provenance={"contract_source": "solver.kernel.contracts"},
            data={
                "supported_contract_versions": [CONTRACT_VERSION],
                "operations": {
                    "capabilities": {"execution": "synchronous", "artifacts": False},
                    "forward": {"execution": "synchronous_kernel_call", "artifacts": True},
                    "preview": {
                        "execution": "prepared_synchronous_kernel_call",
                        "artifacts": True,
                        "is_equilibrium": False,
                    },
                    "exact": {
                        "execution": "synchronous_kernel_call_async_at_service_boundary",
                        "artifacts": True,
                    },
                    "exact_geqdsk": {
                        "execution": "synchronous_kernel_call_async_at_service_boundary",
                        "artifacts": True,
                        "artifact_output_required": True,
                    },
                },
                "models": {
                    "forward": "solovev_fixed_boundary_green_pf",
                    "preview": "frozen_source_preview",
                    "exact": "solovev_free_boundary_fixed_ip_paxis",
                },
                "scientific_kernel_count": 1,
                "browser_scientific_implementation": False,
            },
        )

    def capabilities(self, *, request_id: str = "capabilities") -> KernelResponse:
        return self.execute(
            {
                "contract_version": CONTRACT_VERSION,
                "request_id": request_id,
                "operation": "capabilities",
                "payload": {},
            }
        )

    def execute(
        self,
        document: Mapping[str, Any],
        *,
        artifact_directory: str | Path | None = None,
    ) -> KernelResponse:
        started = time.perf_counter()
        request: KernelRequest | None = None
        try:
            request = KernelRequest.from_mapping(document)
            if request.operation == "capabilities":
                if artifact_directory is not None:
                    raise ContractError(
                        "invalid_request", "capabilities does not produce artifacts"
                    )
                outcome = self._capability_outcome()
            else:
                if request.operation == "exact_geqdsk" and artifact_directory is None:
                    raise ContractError(
                        "artifact_output_required",
                        "exact_geqdsk requires a fresh out-of-band artifact directory",
                    )
                outcome = self._scientific_backend().execute(
                    request.operation, request.payload
                )
            elapsed = time.perf_counter() - started
            if not outcome.success:
                return self._from_outcome(request, outcome, elapsed_time_s=elapsed)
            artifacts = ()
            manifest_sha256 = None
            if artifact_directory is not None:
                if outcome.artifact_writer is None:
                    raise ContractError(
                        "artifact_not_supported",
                        f"operation {request.operation} has no artifact producer",
                    )
                try:
                    artifacts, manifest_sha256 = publish_artifacts(
                        artifact_directory,
                        request_sha256=request.request_sha256,
                        operation=request.operation,
                        producer=outcome.artifact_writer,
                    )
                except (FileExistsError, OSError, ValueError) as error:
                    raise ContractError(
                        "artifact_io_failed",
                        f"artifact publication failed ({type(error).__name__})",
                    ) from error
            elapsed = time.perf_counter() - started
            return self._from_outcome(
                request,
                outcome,
                elapsed_time_s=elapsed,
                artifacts=artifacts,
                manifest_sha256=manifest_sha256,
            )
        except ContractError as error:
            return failure_response(
                code=error.code,
                message=error.message,
                elapsed_time_s=time.perf_counter() - started,
                request=request,
            )
        except (FileExistsError, OSError) as error:
            return failure_response(
                code="artifact_io_failed",
                message=f"artifact publication failed ({type(error).__name__})",
                elapsed_time_s=time.perf_counter() - started,
                request=request,
            )
        except ValueError as error:
            prefix = str(error).split(":", 1)[0]
            stable = {
                "invalid_input",
                "outside_qualified_current_domain",
                "kernel_unavailable",
                "failed_validation",
                "nonfinite_response",
                "critical_root_failed",
                "critical_class_changed",
                "ambiguous_critical_assignment",
                "limiting_branch_changed",
                "no_closed_core",
                "no_separatrix_proxy",
                "unsupported_flux_orientation",
                "domain_contact",
                "conditioning_failure",
            }
            return failure_response(
                code=prefix if prefix in stable else "invalid_request",
                message=str(error),
                elapsed_time_s=time.perf_counter() - started,
                request=request,
            )
        except Exception as error:  # pragma: no cover - exercised by injected backend
            return failure_response(
                code="internal_error",
                message=f"unexpected Kernel failure ({type(error).__name__})",
                elapsed_time_s=time.perf_counter() - started,
                request=request,
            )

    @staticmethod
    def _from_outcome(
        request: KernelRequest,
        outcome: OperationOutcome,
        *,
        elapsed_time_s: float,
        artifacts=(),
        manifest_sha256: str | None = None,
    ) -> KernelResponse:
        return KernelResponse(
            contract_version=CONTRACT_VERSION,
            kernel_version=KERNEL_VERSION,
            request_id=request.request_id,
            request_sha256=request.request_sha256,
            operation=request.operation,
            model=outcome.model,
            success=outcome.success,
            status=outcome.status,
            truth={
                "is_equilibrium": outcome.is_equilibrium,
                "geqdsk_export_allowed": outcome.geqdsk_export_allowed,
                "qualification_status": outcome.qualification_status,
            },
            conventions=CONVENTIONS,
            provenance=outcome.provenance,
            data=outcome.data,
            artifacts=tuple(artifacts),
            artifact_manifest_sha256=manifest_sha256,
            elapsed_time_s=elapsed_time_s,
            warnings=outcome.warnings,
            errors=outcome.errors,
        )
