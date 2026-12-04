"""Prompt that summarizes ONLY the already selected customer reviews."""
from __future__ import annotations

import json
from typing import Any

from .description import LANGUAGE_NAMES


def system_prompt(language: str) -> str:
    return f"""You summarize customer reviews of a sports product.

Rules:
- Use ONLY the reviews provided. Do not add facts, numbers or opinions that are not in them.
- Mention both positive points and criticisms when both exist.
- Every number must come from the reviews or from the given statistics.
- 2-3 sentences, plain text, in {LANGUAGE_NAMES.get(language, 'English')}.
- Return exactly ONE JSON object: {{"summary": "<text>"}}"""


def build_user_prompt(product_name: str, reviews: list[dict[str, Any]], stats: dict[str, Any], interests: list[str]) -> str:
    return json.dumps(
        {
            "product": product_name,
            "reader_interests": interests,
            "statistics": stats,
            "reviews": reviews,
        },
        ensure_ascii=False,
    )
