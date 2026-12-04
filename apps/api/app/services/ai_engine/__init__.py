"""Decathlon SportMate AI engine.

Python decides (filters, compatibility, ranking, validation); the LLM only
parses queries and phrases text, and every LLM path has a deterministic fallback.

Public functions:
    understand_query, analyze_product, build_sport_profile,
    recommend_products, generate_adaptive_description, select_relevant_reviews
"""
from .adaptive_description import generate_adaptive_description
from .errors import AIEngineError, AIEngineInputError
from .product_intelligence import analyze_product
from .query_understanding import understand_query
from .level_advisor import LevelSuggestion, suggest_level
from .recommendations import recommend_products
from .reviews import select_relevant_reviews
from .search import search_products
from .service import AIEngine
from .sport_dna import apply_user_overrides, build_sport_profile, forget_user, resolve_expertise

__all__ = [
    "AIEngine",
    "AIEngineError",
    "AIEngineInputError",
    "LevelSuggestion",
    "analyze_product",
    "apply_user_overrides",
    "build_sport_profile",
    "forget_user",
    "generate_adaptive_description",
    "recommend_products",
    "resolve_expertise",
    "search_products",
    "suggest_level",
    "select_relevant_reviews",
    "understand_query",
]
