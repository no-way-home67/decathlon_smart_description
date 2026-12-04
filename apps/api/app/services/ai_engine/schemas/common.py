"""Enums and aliases shared by all schemas."""
from __future__ import annotations

from enum import StrEnum
from typing import Literal

Language = Literal["fr", "en", "ar"]
LanguageOrUnknown = Literal["fr", "en", "ar", "unknown"]


class ExpertiseLevel(StrEnum):
    """Presentation level of a description (the two supported modes)."""

    AMATEUR = "amateur"
    INTERMEDIATE = "intermediate"
    PROFESSIONAL = "professional"


class ExpertiseState(StrEnum):
    """Expertise of a user for one sport, which may be unknown."""

    AMATEUR = "amateur"
    INTERMEDIATE = "intermediate"
    PROFESSIONAL = "professional"
    UNKNOWN = "unknown"


class RecommendationCategory(StrEnum):
    COMPLEMENTARY_ACCESSORY = "complementary_accessory"
    ALTERNATIVE = "alternative"
    COMPLETE_EQUIPMENT = "complete_equipment"
    MAINTENANCE_SECOND_LIFE = "maintenance_second_life"


class CompatibilityStatus(StrEnum):
    VERIFIED = "verified"  # backed by explicit compatibility data
    SPORT_MATCH = "sport_match"  # no technical dependency; suited to the same sport
    NOT_APPLICABLE = "not_applicable"  # e.g. alternatives of the same product type


class EventType(StrEnum):
    PRODUCT_VIEW = "product_view"
    SEARCH = "search"
    COMPARE = "compare"
    CART_ADD = "cart_add"
    PURCHASE = "purchase"
    EXPERTISE_SELECTED = "expertise_selected"
    PREFERENCE_SET = "preference_set"


_LEVEL_ALIASES = {
    "amateur": ExpertiseLevel.AMATEUR, "beginner": ExpertiseLevel.AMATEUR, "debutant": ExpertiseLevel.AMATEUR,
    "novice": ExpertiseLevel.AMATEUR, "intermediate": ExpertiseLevel.INTERMEDIATE,
    "intermediaire": ExpertiseLevel.INTERMEDIATE, "professional": ExpertiseLevel.PROFESSIONAL,
    "pro": ExpertiseLevel.PROFESSIONAL, "expert": ExpertiseLevel.PROFESSIONAL,
    "advanced": ExpertiseLevel.PROFESSIONAL, "confirme": ExpertiseLevel.PROFESSIONAL,
}


def parse_level(value: object) -> ExpertiseLevel | None:
    """Map backend/user wording (beginner, intermediate, expert, débutant...) to a level.

    Returns ``None`` for unknown/empty values; raises ``ValueError`` for unrecognised words.
    """
    if value is None:
        return None
    if isinstance(value, ExpertiseLevel):
        return value
    text = str(value).strip().lower().replace("é", "e").replace("è", "e")
    if text in ("", "unknown", "none", "null"):
        return None
    try:
        return _LEVEL_ALIASES[text]
    except KeyError as exc:
        raise ValueError(f"unrecognised expertise level: {value!r}") from exc
