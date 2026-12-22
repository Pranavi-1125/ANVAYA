import importlib
from abc import ABC, abstractmethod
import os
import threading
from typing import Any


class OrchestrationBackend(ABC):
    @abstractmethod
    async def execute(self, workflow: Any, context: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError


class OmegaAdapter(OrchestrationBackend):
    """Adapter for the official omega-client Python package."""

    def __init__(self, enabled: bool = False, endpoint: str = "", api_key: str = ""):
        self.enabled = enabled
        self.endpoint = endpoint
        self.api_key = api_key
        self._module = None
        self.entry_id = os.getenv("ANVAYA_OMEGA_ENTRY_ID", "")
        if enabled:
            try:
                self._module = importlib.import_module("omega_client")
            except (ImportError, ModuleNotFoundError):
                self._module = None

    def available(self) -> bool:
        return self.enabled and self._module is not None and bool(self.endpoint)

    async def execute(self, workflow: Any, context: dict[str, Any]) -> dict[str, Any]:
        if not self.available():
            raise RuntimeError("Omega is unavailable: install omega-client and configure ANVAYA_OMEGA_ENDPOINT")
        client = self._module.connect(self.endpoint, self.api_key, timeout=45)
        entries = client.entries()
        entry_id = self.entry_id or next(
            (entry.get("id") for entry in entries if entry.get("runnable")),
            None,
        )
        if not entry_id:
            raise RuntimeError("Omega deployment did not expose a runnable entry")
        result = client.runs.wait({
            "entry": entry_id,
            "input": {
                "workflow": getattr(workflow, "task_names", lambda: [])(),
                "context": context,
            },
        })
        return {
            "status": "success",
            "backend": "omega",
            "entry_id": entry_id,
            "trace": result,
        }
