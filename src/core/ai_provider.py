"""Configurable integration with OpenAI-compatible AI providers."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Protocol

from dotenv import load_dotenv


class AIProvider(Protocol):
    def complete(self, prompt: str) -> str:
        """Return an AI completion or raise a provider-specific error."""


class OpenAICompatibleProvider:
    """Calls an OpenAI-compatible chat completions endpoint."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int = 60,
    ) -> None:
        load_dotenv()
        self.api_key = api_key if api_key is not None else os.getenv("ANVAYA_AI_API_KEY")
        self.base_url = (base_url or os.getenv("ANVAYA_AI_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.model = model or os.getenv("ANVAYA_AI_MODEL", "gpt-4o-mini")
        self.timeout_seconds = timeout_seconds

    def complete(self, prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError(
                "ANVAYA_AI_API_KEY is required; configure it in the environment or .env file."
            )
        payload = json.dumps({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=payload,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError("AI provider request failed") from exc
        try:
            return body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError("AI provider returned an invalid chat completion response") from exc
