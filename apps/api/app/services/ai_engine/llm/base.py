"""LLM provider abstraction: the rest of the engine only talks to this."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..errors import LLMError, LLMOutputError, LLMUnavailableError

__all__ = ["LLMProvider", "LLMError", "LLMOutputError", "LLMUnavailableError"]


class LLMProvider(ABC):
    """Minimal interface: send a system+user prompt, get one JSON object back."""

    name: str = "base"

    @abstractmethod
    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        """Return a parsed JSON object.

        Raises:
            LLMUnavailableError: provider disabled/unreachable/rate limited.
            LLMOutputError: the answer was not a usable JSON object.
        """
