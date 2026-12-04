"""Engine settings, read from environment variables (never hard-coded)."""
from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

# provider -> (default base URL, default model)
_PROVIDER_DEFAULTS: dict[str, tuple[str, str]] = {
    "groq": ("https://api.groq.com/openai/v1", "openai/gpt-oss-120b"),
    "ollama": ("http://localhost:11434/v1", "qwen2.5:7b"),
    "openai": ("https://api.openai.com/v1", "gpt-4o-mini"),
    "openrouter": ("https://openrouter.ai/api/v1", ""),
    "openai_compatible": ("", ""),
}


@dataclass(frozen=True)
class Settings:
    """LLM settings. ``provider="none"`` disables the LLM (template mode)."""

    provider: str = "none"
    base_url: str = ""
    model: str = ""
    api_key: str = field(default="", repr=False)  # never printed
    timeout_seconds: float = 20.0
    max_retries: int = 1
    temperature: float = 0.2

    @property
    def llm_enabled(self) -> bool:
        """True only when everything needed to call a model is configured."""
        if self.provider == "none" or not self.base_url or not self.model:
            return False
        if self.provider != "ollama" and not self.api_key:
            return False
        return True

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Settings":
        """Build settings from ``LLM_*`` variables.

        Variables: LLM_PROVIDER, LLM_BASE_URL, LLM_MODEL, LLM_API_KEY,
        LLM_TIMEOUT_SECONDS, LLM_MAX_RETRIES, LLM_TEMPERATURE.
        """
        if env is None:
            _maybe_load_dotenv()
            env = os.environ
        provider = (env.get("LLM_PROVIDER") or "none").strip().lower() or "none"
        default_base, default_model = _PROVIDER_DEFAULTS.get(provider, ("", ""))
        api_key = (env.get("LLM_API_KEY") or "").strip()
        if provider == "ollama" and not api_key:
            api_key = "ollama"
        settings = cls(
            provider=provider,
            base_url=(env.get("LLM_BASE_URL") or default_base).strip(),
            model=(env.get("LLM_MODEL") or default_model).strip(),
            api_key=api_key,
            timeout_seconds=_to_float(env.get("LLM_TIMEOUT_SECONDS"), 20.0),
            max_retries=max(0, int(_to_float(env.get("LLM_MAX_RETRIES"), 1))),
            temperature=_to_float(env.get("LLM_TEMPERATURE"), 0.2),
        )
        if provider != "none" and not settings.llm_enabled:
            logger.warning(
                "LLM_PROVIDER=%s is set but the configuration is incomplete "
                "(base URL / model / API key); running in template mode.",
                provider,
            )
        return settings


def _to_float(value: str | None, default: float) -> float:
    try:
        return float(value) if value not in (None, "") else default
    except (TypeError, ValueError):
        return default


def _maybe_load_dotenv() -> None:
    """Load a ``.env`` file if python-dotenv is installed (optional)."""
    try:
        from dotenv import load_dotenv  # type: ignore[import-not-found]
    except ImportError:
        return
    load_dotenv(override=False)
