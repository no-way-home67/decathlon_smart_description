"""Schemas for natural-language query understanding."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import ExpertiseState, Language, LanguageOrUnknown

Intent = Literal[
    "product_search", "accessory_search", "recommendation", "comparison", "unknown"
]


class QueryContext(BaseModel):
    """Optional hints from the caller."""

    model_config = ConfigDict(extra="ignore")

    language: Language | None = None
    sport_hint: str | None = None
    expertise_hint: ExpertiseState | None = None
    default_currency: str | None = Field(
        default=None, description="Used when the query gives a budget without currency."
    )
    use_llm: bool = True


class Budget(BaseModel):
    min: float | None = Field(default=None, ge=0)
    max: float | None = Field(default=None, ge=0)
    currency: str | None = None
    strict: bool = Field(
        default=False,
        description="True when the user stated a hard cap (e.g. 'under 100 euros').",
    )
    approximate: bool = False


class QueryUnderstanding(BaseModel):
    """Structured version of a search query. Never contains products."""

    original_query: str
    language: LanguageOrUnknown = "unknown"
    intent: Intent = "unknown"
    product_category: str | None = None  # e.g. "bike", "socks", "helmet"
    product_subtype: str | None = None  # e.g. "gravel", "mountain"
    sport: str | None = None  # canonical, e.g. "cycling"
    experience_level: ExpertiseState = ExpertiseState.UNKNOWN  # only what the query states
    implied_level: ExpertiseState = Field(
        default=ExpertiseState.UNKNOWN,
        description="Soft hint inferred from the product type (e.g. VTT / road bike -> professional). "
        "Never overrides experience_level and is not a label on the user.",
    )
    implied_level_reason: str | None = None
    budget: Budget | None = None
    usage: list[str] = Field(default_factory=list)
    terrain: list[str] = Field(default_factory=list)
    technical_requirements: list[str] = Field(default_factory=list)
    preferences: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    confidence: float = Field(
        default=0.0, ge=0, le=1, description="Extraction confidence (not product relevance)."
    )
    source: Literal["rules", "hybrid"] = "rules"
    warnings: list[str] = Field(default_factory=list)
