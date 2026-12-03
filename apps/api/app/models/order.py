from datetime import datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class CheckoutRequest(BaseModel):
    user_id: Annotated[str, Field(min_length=1, max_length=80)] | None = None

    model_config = ConfigDict(extra="forbid")


class OrderItem(BaseModel):
    product_id: str
    product_name: str
    variant_id: str
    variant_label: str | None = None
    sku_code: str | None = None
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    currency: str
    image_url: str | None = None


class OrderResponse(BaseModel):
    id: str
    order_number: str
    user_id: str | None
    status: Literal["confirmed", "delivered", "cancelled"]
    simulated: bool
    items: list[OrderItem]
    subtotal: Decimal
    total: Decimal
    currency: str
    created_at: datetime


class OrderPage(BaseModel):
    items: list[OrderResponse]
    total: int
    skip: int
    limit: int
