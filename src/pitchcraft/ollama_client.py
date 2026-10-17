"""The only inference integration: official Ollama client, pinned local endpoint."""

from typing import Any

import httpx
from ollama import Client, ResponseError
from pydantic import ValidationError

from .config import Inference
from .errors import ModelError


class OllamaAdapter:
    def __init__(self, settings: Inference):
        self.settings = settings
        self.client = Client(
            host=settings.endpoint,
            timeout=httpx.Timeout(settings.timeout_seconds, connect=5),
            trust_env=False,
            follow_redirects=False,
            headers={"Authorization": "Local-only"},
        )

    def close(self) -> None:
        self.client.close()

    def _error(self, error: Exception) -> ModelError:
        if isinstance(error, (ValidationError, ValueError)):
            return ModelError("Invalid local API response. Check the installed Ollama runtime")
        if isinstance(error, httpx.TimeoutException):
            return ModelError(
                "Local inference timed out. Shorten the brief or increase timeout_seconds (max 600)"
            )
        if isinstance(error, ResponseError):
            if error.status_code == 404:
                return ModelError(
                    "Configured model is missing. Check 'ollama list'; no download was attempted"
                )
            return ModelError(
                "Ollama rejected the request. Check runtime support for JSON Schema output"
            )
        return ModelError(
            "Cannot reach local Ollama. Start 'ollama serve' or check the loopback endpoint"
        )

    def check_ready(self) -> list[str]:
        try:
            names = [item.model for item in self.client.list().models if item.model]
        except (ConnectionError, OSError, httpx.HTTPError, ResponseError, ValueError) as error:
            raise self._error(error) from None
        target = self.settings.model
        if target not in names and f"{target}:latest" not in names:
            raise ModelError(
                "Configured model is not installed locally. Check 'ollama list' and inference.model"
            )
        return names

    def complete(self, messages: list[dict[str, str]], schema: dict[str, Any]) -> str:
        try:
            response = self.client.chat(
                model=self.settings.model,
                messages=messages,
                format=schema,
                stream=False,
                keep_alive=0,
                options={
                    "temperature": self.settings.temperature,
                    "num_predict": self.settings.num_predict,
                    "num_ctx": self.settings.num_ctx,
                    "num_thread": self.settings.num_thread,
                    "num_gpu": 0,
                },
            )
            return response.message.content or ""
        except (ConnectionError, OSError, httpx.HTTPError, ResponseError, ValueError) as error:
            raise self._error(error) from None
