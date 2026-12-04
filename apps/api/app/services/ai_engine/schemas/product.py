"""Normalized product schema (output of analyze_product, input of the rest)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TargetExpertise = Literal["amateur", "professional", "all", "unknown"]


class Price(BaseModel):
    min: float | None = Field(default=None, ge=0)
    max: float | None = Field(default=None, ge=0)
    currency: str | None = None


class Rating(BaseModel):
    average: float | None = Field(default=None, ge=0, le=5)
    count: int | None = Field(default=None, ge=0)


class Benefit(BaseModel):
    label: str
    text: str


class Feature(BaseModel):
    title: str
    text: str


class Variant(BaseModel):
    variant_id: str
    label: str | None = None
    colors: list[str] = Field(default_factory=list)
    sizes_all: list[str] = Field(default_factory=list)
    sizes_available: list[str] = Field(default_factory=list)
    available: bool = False
    price: float | None = Field(default=None, ge=0)
    currency: str | None = None


class ProductFacts(BaseModel):
    """Verified facts about one product. This is the source of truth.

    Backend teams can send either the raw Decathlon catalogue JSON (handled by
    ``analyze_product``) or an already normalized record with these fields
    (only ``product_id`` and ``name`` are required).
    """

    model_config = ConfigDict(extra="ignore")

    product_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    brand: str | None = None
    product_type: str = "generic"
    product_subtype: str | None = None
    sport: str | None = None  # primary canonical sport, e.g. "cycling"
    sports: list[str] = Field(default_factory=list)  # canonical sports
    disciplines: list[str] = Field(default_factory=list)  # raw catalogue labels
    primary_use: str | None = None
    target_expertise: TargetExpertise = "unknown"
    categories: list[str] = Field(default_factory=list)

    catchline: str | None = None
    description: str | None = None
    specs: dict[str, str] = Field(default_factory=dict)
    spec_groups: dict[str, list[str]] = Field(default_factory=dict)
    benefits: list[Benefit] = Field(default_factory=list)
    features: list[Feature] = Field(default_factory=list)
    composition: str | None = None
    materials: list[str] = Field(default_factory=list)
    weight_kg: float | None = Field(default=None, ge=0)
    colors: list[str] = Field(default_factory=list)
    sizes: list[str] = Field(default_factory=list)
    variants: list[Variant] = Field(default_factory=list)

    maintenance_advice: list[str] = Field(default_factory=list)
    care_symbols: list[str] = Field(default_factory=list)
    storage_advice: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    warranty_years: int | None = Field(default=None, ge=0)
    warranty_text: str | None = None
    lab_tests: str | None = None
    user_guide_url: str | None = None
    spare_parts_url: str | None = None
    url: str | None = None

    price: Price = Field(default_factory=Price)
    available: bool = False
    rating: Rating = Field(default_factory=Rating)
    co2_kg: float | None = Field(default=None, ge=0)

    compatible_with: list[str] = Field(default_factory=list)  # declared tokens/ids
    compat_tokens: list[str] = Field(default_factory=list)  # tokens derived from specs
    is_second_life: bool = False
    is_spare_part: bool = False
    data_source: str | None = None  # e.g. "decathlon_catalogue", "MOCK"
    missing_fields: list[str] = Field(default_factory=list)
