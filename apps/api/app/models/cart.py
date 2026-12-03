from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class CartItemCreate(BaseModel):
    product_id: Annotated[str, Field(min_length=1, max_length=80)]
    variant_id: Annotated[str, Field(min_length=1, max_length=100)]
    quantity: Annotated[int, Field(ge=1, le=99)] = 1

    model_config = ConfigDict(extra="forbid")


class CartItemUpdate(BaseModel):
    quantity: Annotated[int, Field(ge=1, le=99)]

    model_config = ConfigDict(extra="forbid")


class CartLine(BaseModel):
    item_id: str
    product_id: str
    product_name: str
    variant_id: str
    variant_label: str | None = None
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    currency: str


class CartResponse(BaseModel):
    session_id: str
    status: Literal["active", "checked_out"]
    items: list[CartLine]
    subtotal: Decimal
    currency: str | None
    created_at: datetime | None
    updated_at: datetime | None
