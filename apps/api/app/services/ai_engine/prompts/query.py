"""Prompt for query understanding (only used when the rules are not confident)."""
from __future__ import annotations

import json

from ..vocab import PREFERENCES, TERRAINS, USAGES

SYSTEM = f"""You convert a short sports-shopping search query (French, English or Arabic) into structured JSON.

Rules:
- Use ONLY information present in the query. If unsure, use null, "unknown" or [].
- Never invent products, prices, budgets or brands. A budget number must appear in the query.
- Return exactly ONE JSON object, no prose, no markdown.

JSON schema:
{{
  "language": "fr" | "en" | "ar" | "unknown",
  "intent": "product_search" | "accessory_search" | "recommendation" | "comparison" | "unknown",
  "product_category": e.g. "bike", "socks", "helmet", "tennis_racket", "shoes", ... or null,
  "product_subtype": "gravel" | "mountain" | "road" | "electric" | null,
  "sport": canonical English sport name such as "cycling", "tennis", "running" or null,
  "experience_level": "amateur" | "professional" | "unknown",
  "budget": {{"min": number|null, "max": number|null, "currency": "EUR"|"TND"|"USD"|null, "strict": boolean}} | null,
  "usage": subset of {sorted(USAGES)},
  "terrain": subset of {sorted(TERRAINS)},
  "technical_requirements": short English strings such as "12 speeds",
  "preferences": subset of {sorted(PREFERENCES)}
}}"""


def build_user_prompt(query: str, rule_hints: dict[str, object]) -> str:
    """User message: the query plus what the deterministic rules already found."""
    return json.dumps(
        {"query": query, "already_extracted_by_rules": rule_hints},
        ensure_ascii=False,
    )
