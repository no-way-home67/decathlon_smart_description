"""Check that the LLM is configured and really used.

Usage (from apps/api, with LLM_* env vars set):
    python -m app.services.ai_engine.examples.check_llm
Prints which provider is active, then generates one description and tells you
whether it came from the LLM or from the template (and why).
"""
from __future__ import annotations

import json
from pathlib import Path

from app.services.ai_engine import generate_adaptive_description
from app.services.ai_engine.config import Settings
from app.services.ai_engine.llm import get_default_provider

DATA = Path(__file__).parent / "input"


def main() -> None:
    s = Settings.from_env()
    print(f"provider={s.provider} model={s.model} llm_enabled={s.llm_enabled} key_set={bool(s.api_key)}")
    print(f"active client: {get_default_provider().name}")
    bike = json.loads((DATA / "velo.json").read_text(encoding="utf-8"))
    for level in ("amateur", "professional"):
        d = generate_adaptive_description(bike, level, {"language": "fr"})
        print(f"\n[{level}] generated_by={d.generated_by}")
        print("summary:", d.summary[:160])
        for w in d.warnings:
            print("warning:", w)


if __name__ == "__main__":
    main()
