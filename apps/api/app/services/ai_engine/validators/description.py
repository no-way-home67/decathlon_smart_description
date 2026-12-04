"""Validation of the LLM payload for adaptive descriptions."""
from __future__ import annotations

from typing import Any

from ..schemas.common import ExpertiseLevel
from ..schemas.product import ProductFacts
from .grounding import contains_markup, facts_numbers, ungrounded_numbers

_STR_FIELDS = {"title": 140, "summary": 700, "audio_summary_text": 900}
_LIST_FIELDS = ("main_benefits", "technical_highlights", "usage_advice", "maintenance_advice")
_MAX_ITEMS = 10
_MAX_ITEM_CHARS = 350
_AMATEUR_MAX_HIGHLIGHTS = 5
_INTERMEDIATE_MAX_HIGHLIGHTS = 7


def validate_description_payload(
    payload: Any, level: ExpertiseLevel, facts: ProductFacts
) -> tuple[dict[str, Any] | None, list[str]]:
    """Return ``(clean_payload, [])`` if valid, else ``(None, problems)``."""
    problems: list[str] = []
    if not isinstance(payload, dict):
        return None, ["payload is not a JSON object"]

    clean: dict[str, Any] = {}
    for name, limit in _STR_FIELDS.items():
        value = payload.get(name)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"'{name}' must be a non-empty string")
            continue
        value = value.strip()
        if len(value) > limit:
            problems.append(f"'{name}' is longer than {limit} characters")
        clean[name] = value

    for name in _LIST_FIELDS:
        value = payload.get(name, [])
        if not isinstance(value, list) or not all(isinstance(x, str) for x in value):
            problems.append(f"'{name}' must be a list of strings")
            continue
        items = [x.strip() for x in value if x.strip()]
        if len(items) > _MAX_ITEMS:
            problems.append(f"'{name}' has more than {_MAX_ITEMS} items")
        if any(len(x) > _MAX_ITEM_CHARS for x in items):
            problems.append(f"'{name}' has an item longer than {_MAX_ITEM_CHARS} characters")
        clean[name] = items

    if problems:
        return None, problems

    if not clean["main_benefits"]:
        problems.append("'main_benefits' is empty")
    available_specs = sum(len(v) for v in facts.spec_groups.values())
    highlights = clean["technical_highlights"]
    if level == ExpertiseLevel.AMATEUR and len(highlights) > _AMATEUR_MAX_HIGHLIGHTS:
        problems.append("amateur description has too many technical highlights")
    if level == ExpertiseLevel.INTERMEDIATE:
        if len(highlights) > _INTERMEDIATE_MAX_HIGHLIGHTS:
            problems.append("intermediate description has too many technical highlights")
        if len(highlights) < min(3, available_specs):
            problems.append("intermediate description lacks technical highlights")
    if level == ExpertiseLevel.PROFESSIONAL and len(highlights) < min(4, available_specs):
        problems.append("professional description lacks technical highlights")

    texts = [clean[k] for k in _STR_FIELDS] + [x for k in _LIST_FIELDS for x in clean[k]]
    if any(contains_markup(t) for t in texts):
        problems.append("contains HTML markup")
    bad_numbers = ungrounded_numbers(texts, facts_numbers(facts))
    if bad_numbers:
        problems.append(f"numbers not found in the verified facts: {', '.join(bad_numbers)}")

    return (None, problems) if problems else (clean, [])
