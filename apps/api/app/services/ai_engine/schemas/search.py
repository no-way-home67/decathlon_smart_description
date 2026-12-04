"""Schemas for catalogue search driven by a understood query."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import ExpertiseState, Language
from .profile import SportProfile


class SearchContext(BaseModel):
    model_config = ConfigDict(extra="ignore")

    language: Language = "en"
    max_results: int = Field(default=10, ge=1, le=50)
    profile: SportProfile | None = None
    use_llm: bool = True


LevelSource = Literal["query", "implied_by_product", "profile", "default"]


class SearchHit(BaseModel):
    product_id: str
    name: str
    product_type: str
    product_subtype: str | None = None
    target_expertise: str = "unknown"
    score: float = Field(ge=0, le=1)
    level_match: Literal["exact", "near", "all_levels", "unknown", "mismatch"]
    reasons: list[str] = Field(default_factory=list)
    price: float | None = None
    currency: str | None = None


class SearchResult(BaseModel):
    query: str
    level_used: ExpertiseState
    level_source: LevelSource
    level_assumed: bool = Field(
        default=False, description="True when no signal existed and the accessible default was used."
    )
    preferred_category: str | None = Field(
        default=None,
        description="Sub-category the user keeps exploring (e.g. bike:mountain), taken from their profile.",
    )
    hits: list[SearchHit] = Field(default_factory=list)
    excluded_count: int = 0
    warnings: list[str] = Field(default_factory=list)
