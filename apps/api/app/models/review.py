from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class ReviewCreate(BaseModel):
    product_id: Annotated[str, Field(min_length=1, max_length=80)]
    user_id: Annotated[str, Field(min_length=1, max_length=80)]
    rating: Annotated[int, Field(ge=1, le=5)]
    title: Annotated[str, Field(min_length=1, max_length=120)]
    body: Annotated[str, Field(min_length=1, max_length=4000)]

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ReviewResponse(BaseModel):
    id: str
    product_id: str
    user_id: str
    author_name: str
    rating: int
    title: str
    body: str
    verified_purchase: bool
    created_at: datetime


class ReviewPage(BaseModel):
    items: list[ReviewResponse]
    total: int
    average_rating: float | None
    skip: int
    limit: int
