from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ContextText = Annotated[str, Field(min_length=1, max_length=80)]


class AccessibilityPreferences(BaseModel):
    simplified_reading: bool = False
    audio_descriptions: bool = False
    text_scale: Literal["default", "large", "extra_large"] = "default"

    model_config = ConfigDict(extra="forbid")


class UserContext(BaseModel):
    experience_level: Literal["beginner", "intermediate", "expert"] | None = None
    sport: Annotated[str, Field(min_length=1, max_length=64)] | None = None
    goals: list[ContextText] = Field(default_factory=list, max_length=10)
    accessibility: AccessibilityPreferences = Field(
        default_factory=AccessibilityPreferences,
    )

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class PersistedUserContext(UserContext):
    user_id: str
