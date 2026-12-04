"""Provider for any OpenAI-compatible chat API (Groq, Ollama, OpenRouter...)."""
from __future__ import annotations

import logging
import time
from typing import Any

import httpx

from ..errors import LLMOutputError, LLMUnavailableError
from .base import LLMProvider
from .json_utils import extract_json_object

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS = {408, 409, 425, 429}


class OpenAICompatibleProvider(LLMProvider):
    """Calls ``POST {base_url}/chat/completions`` and returns a JSON object.

    * Requests JSON mode first; if the server rejects it (HTTP 400) the call
      is repeated once without it (the prompt still demands JSON).
    * Retries timeouts, HTTP 429/5xx and unparsable answers up to
      ``max_retries`` times.
    * The API key is never logged.
    """

    name = "openai_compatible"

    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "",
        *,
        timeout: float = 20.0,
        max_retries: int = 1,
        temperature: float = 0.2,
        backoff_seconds: float = 0.5,
        client: httpx.Client | None = None,
    ) -> None:
        if not base_url or not model:
            raise ValueError("base_url and model are required")
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._model = model
        self._api_key = api_key
        self._timeout = timeout
        self._max_retries = max(0, max_retries)
        self._temperature = temperature
        self._backoff = max(0.0, backoff_seconds)
        self._client = client or httpx.Client(timeout=timeout)

    def _payload(self, system: str, user: str, json_mode: bool) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self._model,
            "temperature": self._temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        return payload

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        json_mode = True
        attempt = 0
        last_error: Exception | None = None
        while attempt <= self._max_retries:
            try:
                response = self._client.post(
                    self._url,
                    json=self._payload(system, user, json_mode),
                    headers=self._headers(),
                    timeout=self._timeout,
                )
            except httpx.HTTPError as exc:
                last_error = LLMUnavailableError(f"network error: {type(exc).__name__}")
                attempt += 1
                self._sleep(attempt)
                continue

            status = response.status_code
            if status == 400 and json_mode:
                json_mode = False  # server does not support JSON mode: retry plain
                last_error = LLMUnavailableError("HTTP 400 (JSON mode rejected)")
                continue
            if status in _RETRYABLE_STATUS or status >= 500:
                last_error = LLMUnavailableError(f"HTTP {status}")
                attempt += 1
                self._sleep(attempt)
                continue
            if status >= 400:
                raise LLMUnavailableError(f"HTTP {status}")

            try:
                content = response.json()["choices"][0]["message"]["content"]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                last_error = LLMOutputError(f"unexpected response shape: {type(exc).__name__}")
                attempt += 1
                continue
            try:
                return extract_json_object(content)
            except LLMOutputError as exc:
                last_error = exc
                attempt += 1
                continue

        logger.warning("LLM call failed after retries: %s", last_error)
        if isinstance(last_error, (LLMUnavailableError, LLMOutputError)):
            raise last_error
        raise LLMUnavailableError("LLM call failed")

    def _sleep(self, attempt: int) -> None:
        if self._backoff and attempt <= self._max_retries:
            time.sleep(self._backoff * attempt)
