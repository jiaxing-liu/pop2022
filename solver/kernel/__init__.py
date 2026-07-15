"""Transport-neutral facade for the single OpenFusionLab Python Kernel.

Importing this package is deliberately lightweight.  Scientific modules are
loaded only when a non-capabilities operation is executed.
"""

from solver.kernel.contracts import (
    CONTRACT_VERSION,
    KERNEL_VERSION,
    ArtifactDescriptor,
    ContractError,
    KernelRequest,
    KernelResponse,
    loads_strict,
)
from solver.kernel.facade import KernelFacade

__all__ = [
    "CONTRACT_VERSION",
    "KERNEL_VERSION",
    "ArtifactDescriptor",
    "ContractError",
    "KernelFacade",
    "KernelRequest",
    "KernelResponse",
    "loads_strict",
]
