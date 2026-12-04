"""Prompt that personalizes the *wording* of recommendation explanations.

The model never chooses, ranks or verifies anything: it only rewrites the
deterministic explanations in a friendlier way.
"""
from __future__ import annotations

import json
from typing import Any

from .description import LANGUAGE_NAMES


def system_prompt(language: str) -> str:
    return f"""You rewrite short product-recommendation explanations for a sports retailer.

Rules:
- Keep every fact of the provided explanation; do not add facts, numbers or claims.
- Never say or imply that a product is compatible/fits unless its compatibility_status is "verified".
- Keep each explanation under 220 characters, in {LANGUAGE_NAMES.get(language, 'English')}, plain text.
- Return exactly ONE JSON object: {{"explanations": {{"<product_id>": "<text>", ...}}}}
  with one entry for every product_id you were given."""


def build_user_prompt(
    host_name: str, items: list[dict[str, Any]], interests: list[str], language: str
) -> str:
    return json.dumps(
        {
            "language": language,
            "main_product": host_name,
            "user_interests": interests,
            "items": items,
        },
        ensure_ascii=False,
    )
