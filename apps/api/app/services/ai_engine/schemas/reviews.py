"""Customer reviews ("avis") schemas.

The Decathlon catalogue JSON only carries the *aggregate* rating, so review
texts must come from the backend/database. Until it exists, the examples use
clearly labelled MOCK reviews.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import ExpertiseState, Language
from .profile import SportProfile


class ReviewItem(BaseModel):
    model_config = ConfigDict(extra="ignore")

    review_id: str = Field(min_length=1)
    product_id: str | None = None
    rating: float = Field(ge=1, le=5)
    text: str = Field(min_length=1, max_length=4000)
    title: str | None = None
    language: str | None = None
    date: datetime | None = None
    helpful_count: int = Field(default=0, ge=0)
    verified_purchase: bool = False
    reviewer_sport: str | None = None
    reviewer_level: ExpertiseState | None = Field(
        default=None, description="Level declared by the reviewer (not inferred)."
    )
    tags: list[str] = Field(default_factory=list)
    source: str | None = None  # e.g. "MOCK"


class ReviewContext(BaseModel):
    model_config = ConfigDict(extra="ignore")

    language: Language = "en"
    max_reviews: int = Field(default=5, ge=1, le=20)
    keywords: list[str] = Field(default_factory=list, description="Extra interest words.")
    use_llm: bool = True


class SelectedReview(BaseModel):
    review: ReviewItem
    relevance: float = Field(ge=0, le=1)
    matched_on: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list, description="Topics detected in the text (comfort, brakes...).")
    stance: Literal["positive", "neutral", "critical"]
    parts: list[str] = Field(default_factory=list, description="Bike parts named in the text (frame, brakes...).")


class PartReviewStat(BaseModel):
    """Reviews that explicitly mention one bike part (detected from the review text only)."""

    count: int = 0
    positive: int = 0
    neutral: int = 0
    critical: int = 0
    reviews: list[SelectedReview] = Field(default_factory=list, description="Up to 3 reviews, most helpful first.")


class ReviewSelection(BaseModel):
    product_id: str
    selected: list[SelectedReview] = Field(default_factory=list)
    considered: int = 0
    theme_counts: dict[str, int] = Field(
        default_factory=dict, description="Topic -> number of considered reviews mentioning it (filter chips)."
    )
    part_stats: dict[str, PartReviewStat] = Field(
        default_factory=dict, description="Bike part id -> reviews naming that part (all considered reviews)."
    )
    average_rating_considered: float | None = None
    product_rating_average: float | None = None
    product_rating_count: int | None = None
    summary: str | None = None
    summary_source: Literal["template", "llm"] | None = None
    personalized: bool = Field(
        default=False, description="True when a profile or keywords influenced the selection."
    )
    warnings: list[str] = Field(default_factory=list)


__all__ = [
    "PartReviewStat",
    "ReviewContext",
    "ReviewItem",
    "ReviewSelection",
    "SelectedReview",
    "SportProfile",
]
