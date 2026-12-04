"""Sport DNA: lightweight, privacy-aware user profile schemas."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import EventType, ExpertiseLevel, ExpertiseState

Sensitivity = Literal["low", "medium", "high"]
Provenance = Literal["observed", "inferred", "user_set"]


class ProfileEvent(BaseModel):
    """One interaction sent by the backend. Contains no personal data."""

    model_config = ConfigDict(extra="ignore")

    event_type: EventType
    event_id: str | None = Field(default=None, description="Used to ignore duplicates.")
    timestamp: datetime | None = None
    sport: str | None = None
    product_id: str | None = None
    product_type: str | None = None
    product_subtype: str | None = Field(default=None, description="e.g. mountain, road, gravel.")
    product_level: Literal["amateur", "professional", "all"] | None = Field(
        default=None, description="Target level of the viewed/bought product."
    )
    tags: list[str] = Field(default_factory=list, max_length=20)
    query: str | None = Field(default=None, max_length=500)
    expertise_level: ExpertiseLevel | None = Field(
        default=None, description="For EXPERTISE_SELECTED events (explicit user choice)."
    )
    interests: list[str] = Field(default_factory=list, max_length=20)
    budget_max: float | None = Field(default=None, ge=0)
    budget_sensitivity: Sensitivity | None = None


class ConsentState(BaseModel):
    """Privacy choices. The frontend must update these from its consent UI."""

    personalization: bool = Field(
        default=True,
        description="False: behavioral events are ignored (explicit choices still apply).",
    )
    purchase_history: bool = Field(
        default=False, description="Purchases are only used when explicitly authorized."
    )


class ExpertiseEntry(BaseModel):
    level: ExpertiseState = ExpertiseState.UNKNOWN
    confidence: float = Field(default=0.0, ge=0, le=1)
    source: Literal["user_selected", "inferred"] = "inferred"
    provisional: bool = True  # inferred values always stay provisional


class Preferences(BaseModel):
    budget_sensitivity: Sensitivity | None = None
    budget_max: float | None = Field(default=None, ge=0)
    interests: list[str] = Field(default_factory=list)


class ObservedStats(BaseModel):
    event_counts: dict[str, int] = Field(default_factory=dict)
    recent_searches: list[str] = Field(default_factory=list)
    viewed_product_ids: list[str] = Field(default_factory=list)


class UserOverrides(BaseModel):
    """Corrections made by the user; they always win over inference."""

    expertise: dict[str, ExpertiseLevel] = Field(default_factory=dict)
    sport_interests: dict[str, float] = Field(default_factory=dict)
    hidden_sports: list[str] = Field(default_factory=list)
    budget_sensitivity: Sensitivity | None = None
    interests: list[str] | None = None


class ProfileInternals(BaseModel):
    """Accumulators used for incremental updates (do not expose to users)."""

    sport_scores: dict[str, float] = Field(default_factory=dict)
    category_scores: dict[str, float] = Field(default_factory=dict)
    expertise_signals: dict[str, dict[str, float]] = Field(default_factory=dict)
    interest_tokens: dict[str, float] = Field(default_factory=dict)
    searches_total: float = 0.0
    budget_signals: float = 0.0
    explicit_expertise: dict[str, ExpertiseLevel] = Field(default_factory=dict)
    explicit_interests: list[str] = Field(default_factory=list)
    explicit_budget_sensitivity: Sensitivity | None = None
    explicit_budget_max: float | None = None
    seen_event_ids: list[str] = Field(default_factory=list)


class SportProfile(BaseModel):
    """Sport DNA. Values are observations or labelled predictions only."""

    schema_version: int = 1
    visitor_id: str | None = Field(
        default=None, description="Anonymous id chosen by the backend (never a fingerprint)."
    )
    sport_interests: dict[str, float] = Field(default_factory=dict)
    category_interests: dict[str, float] = Field(
        default_factory=dict,
        description='Interest per product category, e.g. {"bike": 0.7, "bike:mountain": 0.6, "socks": 0.2}.',
    )
    expertise: dict[str, ExpertiseEntry] = Field(default_factory=dict)
    preferences: Preferences = Field(default_factory=Preferences)
    observed: ObservedStats = Field(default_factory=ObservedStats)
    consent: ConsentState = Field(default_factory=ConsentState)
    overrides: UserOverrides = Field(default_factory=UserOverrides)
    provenance: dict[str, Provenance] = Field(default_factory=dict)
    internal: ProfileInternals = Field(default_factory=ProfileInternals)
    updated_at: datetime | None = None


class ResolvedExpertise(BaseModel):
    """Expertise to use for one sport (see ``resolve_expertise``)."""

    level: ExpertiseState = ExpertiseState.UNKNOWN
    confidence: float = Field(default=0.0, ge=0, le=1)
    source: Literal["user_selected", "inferred", "default"] = "default"
