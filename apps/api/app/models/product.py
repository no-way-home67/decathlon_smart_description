from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict


class ProductSummary(BaseModel):
    id: str
    name: str | None = None
    brand: str | None = None
    category: str | None = None
    description: str | None = None
    catchline: str | None = None
    price: Decimal | None = None
    currency: str | None = None
    images: list[str]
    available_online: bool | None = None
    sellable_online: bool | None = None
    categories: list[Any]
    reviews: dict[str, Any] | None = None
    product_benefits: list[Any]

    model_config = ConfigDict(extra="allow")


class ProductVariant(BaseModel):
    variant_id: str
    model_id: str | None = None
    sku_code: str | None = None
    model_label: str | None = None
    label: str | None = None
    size: Any = None
    colors: list[Any]
    price: Decimal | None = None
    currency: str | None = None
    available_online: bool | None = None
    sellable_online: bool | None = None
    sku_available: bool | None = None
    size_groups: Any = None

    model_config = ConfigDict(extra="allow")


class ProductDetail(ProductSummary):
    variants: list[ProductVariant]
    source: dict[str, Any]
