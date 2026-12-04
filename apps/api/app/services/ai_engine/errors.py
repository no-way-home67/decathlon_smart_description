"""Exceptions raised by the AI engine.

Only :class:`AIEngineInputError` is meant to reach the backend: it signals
that the *caller* passed invalid data (map it to HTTP 422). LLM problems are
handled internally with deterministic fallbacks and never raised to callers.
"""
from __future__ import annotations


class AIEngineError(Exception):
    """Base class for all engine errors."""


class AIEngineInputError(AIEngineError, ValueError):
    """The input passed to a public function is invalid."""


class LLMError(AIEngineError):
    """Base class for LLM-provider problems (handled internally)."""


class LLMUnavailableError(LLMError):
    """The provider is disabled, unreachable, rate limited or failing."""


class LLMOutputError(LLMError):
    """The provider answered, but the answer is not usable JSON."""
