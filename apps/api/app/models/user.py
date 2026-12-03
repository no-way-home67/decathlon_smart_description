from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.user_context import AccessibilityPreferences

ExperienceLevel = Literal["beginner", "intermediate", "expert"]


class UserCreate(BaseModel):
    first_name: Annotated[str, Field(min_length=1, max_length=80)]
    last_name: Annotated[str, Field(min_length=1, max_length=80)]
    email: EmailStr
    preferred_language: Annotated[str, Field(min_length=2, max_length=12)] = "fr"
    experience_level: ExperienceLevel | None = None
    sport: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    goals: list[Annotated[str, Field(min_length=1, max_length=80)]] = Field(
        default_factory=list,
        max_length=10,
    )
    interests: list[Annotated[str, Field(min_length=1, max_length=64)]] = Field(
        default_factory=list,
        max_length=20,
    )
    accessibility: AccessibilityPreferences = Field(
        default_factory=AccessibilityPreferences,
    )

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).lower()


class UserUpdate(BaseModel):
    first_name: Annotated[str, Field(min_length=1, max_length=80)] | None = None
    last_name: Annotated[str, Field(min_length=1, max_length=80)] | None = None
    email: EmailStr | None = None
    preferred_language: Annotated[str, Field(min_length=2, max_length=12)] | None = None
    experience_level: ExperienceLevel | None = None
    sport: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    goals: list[Annotated[str, Field(min_length=1, max_length=80)]] | None = Field(
        default=None,
        max_length=10,
    )
    interests: list[Annotated[str, Field(min_length=1, max_length=64)]] | None = Field(
        default=None,
        max_length=20,
    )
    accessibility: AccessibilityPreferences | None = None

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        if value is None:
            return None
        return str(value).lower()


class UserProfile(BaseModel):
    id: str
    display_name: str
    preferred_language: str
    experience_level: ExperienceLevel | None = None
    sport: str | None = None
    goals: list[str]
    interests: list[str]
    accessibility: AccessibilityPreferences
    created_at: datetime
    updated_at: datetime
