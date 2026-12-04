"""Schemas for adaptive product descriptions."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .common import ExpertiseLevel, Language
from .profile import SportProfile


class DescriptionContext(BaseModel):
    model_config = ConfigDict(extra="ignore")

    language: Language = "en"
    sport: str | None = Field(
        default=None, description="Sport used to look up the user's expertise in the profile."
    )
    profile: SportProfile | None = None
    use_llm: bool = True


class AdaptiveDescription(BaseModel):
    product_id: str
    expertise_level: ExpertiseLevel
    expertise_level_assumed: bool = Field(
        default=False,
        description="True when the level was unknown and the accessible default was used. "
        "The UI must not label the user with it.",
    )
    language: Language = "en"
    title: str
    summary: str
    main_benefits: list[str] = Field(default_factory=list)
    technical_highlights: list[str] = Field(default_factory=list)
    usage_advice: list[str] = Field(default_factory=list)
    maintenance_advice: list[str] = Field(default_factory=list)
    audio_summary_text: str = ""
    suggested_sections: list[str] = Field(default_factory=list)
    generated_by: Literal["llm", "template"] = "template"
    warnings: list[str] = Field(default_factory=list)
