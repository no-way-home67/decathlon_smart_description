"""Deterministic providers for tests, demos and 'LLM disabled' mode."""
from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from ..errors import LLMOutputError, LLMUnavailableError
from .base import LLMProvider
from .json_utils import extract_json_object

Response = dict[str, Any] | str | Exception


class NullProvider(LLMProvider):
    """LLM disabled: always unavailable, so the engine uses its templates."""

    name = "none"

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        raise LLMUnavailableError("LLM disabled (LLM_PROVIDER=none)")


class FakeLLM(LLMProvider):
    """Scripted provider.

    ``responses`` is either a list consumed one call at a time (dict, raw
    string, or an Exception instance to raise) or a callable
    ``(system, user) -> dict``. All calls are recorded in ``calls``.
    """

    name = "fake"

    def __init__(self, responses: Sequence[Response] | Callable[[str, str], dict[str, Any]] = ()) -> None:
        self._callable = responses if callable(responses) else None
        self._queue: list[Response] = [] if callable(responses) else list(responses)
        self.calls: list[tuple[str, str]] = []

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        self.calls.append((system, user))
        if self._callable is not None:
            return self._callable(system, user)
        if not self._queue:
            raise LLMUnavailableError("FakeLLM has no more scripted responses")
        item = self._queue.pop(0)
        if isinstance(item, Exception):
            raise item
        if isinstance(item, str):
            return extract_json_object(item)
        if not isinstance(item, dict):
            raise LLMOutputError("FakeLLM response must be a dict, str or Exception")
        return item
