"""Schemas for recommendations and contextual suggestions."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import CompatibilityStatus, ExpertiseState, Language, RecommendationCategory
from .profile import SportProfile


class RecommendationContext(BaseModel):
    """Optional constraints and preferences for ``recommend_products``."""

    model_config = ConfigDict(extra="ignore")

    budget_max: float | None = Field(default=None, ge=0)
    budget_strict: bool = Field(
        default=False,
        description="True: products above budget_max (or without a comparable price) are excluded.",
    )
    currency: str | None = Field(default=None, description="Currency of budget_max, e.g. EUR.")
    sport: str | None = None
    expertise: ExpertiseState | None = Field(
        default=None, description="Overrides the profile's expertise for this call."
    )
    language: Language = "en"
    per_category_limit: int = Field(default=3, ge=1, le=10)
    max_results: int = Field(default=12, ge=1, le=50)
    use_llm: bool = True


class CompatibilityInfo(BaseModel):
    status: CompatibilityStatus
    basis: str | None = None
    matched_tokens: list[str] = Field(default_factory=list)


class Recommendation(BaseModel):
    product_id: str
    name: str
    category: RecommendationCategory
    subcategory: str | None = None
    score: float = Field(ge=0, le=1, description="Explainable relevance score.")
    confidence: float = Field(
        ge=0, le=1, description="How much verified data backs the score (separate from score)."
    )
    reasons: list[str] = Field(default_factory=list)
    explanation: str
    explanation_source: Literal["template", "llm"] = "template"
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    compatibility: CompatibilityInfo
    price: float | None = None
    currency: str | None = None
    available: bool = True


class ExcludedCandidate(BaseModel):
    product_id: str
    reason: str


class MaintenanceInfo(BaseModel):
    """Maintenance / repairability facts taken from the main product's data."""

    spare_parts_url: str | None = None
    user_guide_url: str | None = None
    warranty_years: int | None = None
    warranty_text: str | None = None
    maintenance_tips: list[str] = Field(default_factory=list)
    durability_notes: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class RecommendationResult(BaseModel):
    product_id: str
    recommendations: list[Recommendation] = Field(default_factory=list)
    maintenance_info: MaintenanceInfo | None = None
    excluded: list[ExcludedCandidate] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    fallback_used: bool = Field(
        default=False, description="True when LLM personalization was skipped or rejected."
    )


__all__ = [
    "CompatibilityInfo",
    "ExcludedCandidate",
    "MaintenanceInfo",
    "Recommendation",
    "RecommendationContext",
    "RecommendationResult",
    "SportProfile",
]
