"""Provider construction from settings, plus a process-wide default."""
from __future__ import annotations

import threading

from ..config import Settings
from .base import LLMProvider
from .fake import NullProvider
from .openai_compat import OpenAICompatibleProvider

_lock = threading.Lock()
_default_provider: LLMProvider | None = None


def build_provider(settings: Settings | None = None) -> LLMProvider:
    """Create the provider described by ``settings`` (env by default).

    Returns a :class:`NullProvider` when the LLM is disabled or incompletely
    configured, so callers never have to special-case a missing key.
    """
    s = settings or Settings.from_env()
    if not s.llm_enabled:
        return NullProvider()
    return OpenAICompatibleProvider(
        base_url=s.base_url,
        model=s.model,
        api_key=s.api_key,
        timeout=s.timeout_seconds,
        max_retries=s.max_retries,
        temperature=s.temperature,
    )


def get_default_provider() -> LLMProvider:
    """Lazily built, cached provider used when a function gets ``llm=None``."""
    global _default_provider
    with _lock:
        if _default_provider is None:
            _default_provider = build_provider()
        return _default_provider


def set_default_provider(provider: LLMProvider | None) -> None:
    """Override (or reset with ``None``) the default provider."""
    global _default_provider
    with _lock:
        _default_provider = provider
