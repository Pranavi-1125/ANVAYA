import importlib
from abc import ABC, abstractmethod
from typing import Any


class OrchestrationBackend(ABC):
    @abstractmethod
    async def execute(self, workflow: Any, context: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError


class OmegaAdapter(OrchestrationBackend):
    """Optional adapter. Uses an official Omega package only when discoverable."""

    def __init__(self, enabled: bool = False, endpoint: str = "", api_key: str = ""):
        self.enabled = enabled
        self.endpoint = endpoint
        self.api_key = api_key
        self._module = None
        if enabled:
            try:
                self._module = importlib.import_module("omega")
            except ImportError:
                self._module = None

    def available(self) -> bool:
        return self.enabled and self._module is not None

    async def execute(self, workflow: Any, context: dict[str, Any]) -> dict[str, Any]:
        if not self.available():
            raise RuntimeError(
                "Omega orchestration is enabled but no Omega package is installed or no Omega SDK could be identified"
            )
        # No package-specific API is assumed. An environment-specific implementation must
        # replace this boundary after confirming the deployed Omega SDK contract.
        raise RuntimeError("Omega SDK integration requires a confirmed official SDK API")
