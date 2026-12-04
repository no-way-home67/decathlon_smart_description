"""``AIEngine``: one object bundling the public functions with a chosen LLM provider.

Convenient for FastAPI dependency injection; the plain functions in the package
root do the same with the default provider built from the environment.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .adaptive_description import generate_adaptive_description
from .llm.base import LLMProvider
from .llm.factory import get_default_provider
from .product_intelligence import analyze_product
from .query_understanding import understand_query
from .recommendations import recommend_products
from .reviews import select_relevant_reviews
from .schemas import (
    AdaptiveDescription,
    ProductFacts,
    QueryUnderstanding,
    RecommendationResult,
    ReviewSelection,
    SportProfile,
)
from .sport_dna import build_sport_profile


class AIEngine:
    """Facade. Pass ``llm`` to override the provider (tests use ``FakeLLM``)."""

    def __init__(self, llm: LLMProvider | None = None) -> None:
        self.llm = llm if llm is not None else get_default_provider()

    def understand_query(self, query: str, context: Mapping[str, Any] | None = None) -> QueryUnderstanding:
        return understand_query(query, context, llm=self.llm)

    def analyze_product(self, product_data: Mapping[str, Any] | ProductFacts) -> ProductFacts:
        return analyze_product(product_data)

    def build_sport_profile(
        self, events: Sequence[Mapping[str, Any]], existing_profile: SportProfile | Mapping[str, Any] | None = None, **kw: Any
    ) -> SportProfile:
        return build_sport_profile(events, existing_profile, **kw)

    def recommend_products(
        self,
        product: Mapping[str, Any] | ProductFacts,
        candidates: Sequence[Mapping[str, Any] | ProductFacts],
        profile: SportProfile | Mapping[str, Any] | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> RecommendationResult:
        return recommend_products(product, candidates, profile, context, llm=self.llm)

    def generate_adaptive_description(
        self,
        product: Mapping[str, Any] | ProductFacts,
        expertise_level: str | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> AdaptiveDescription:
        return generate_adaptive_description(product, expertise_level, context, llm=self.llm)

    def select_relevant_reviews(
        self,
        product: Mapping[str, Any] | ProductFacts,
        reviews: Sequence[Mapping[str, Any]],
        profile: SportProfile | Mapping[str, Any] | None = None,
        context: Mapping[str, Any] | None = None,
    ) -> ReviewSelection:
        return select_relevant_reviews(product, reviews, profile, context, llm=self.llm)
