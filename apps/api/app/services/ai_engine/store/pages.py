"""Build one product page (description + reviews). Works from plain dicts, so the same
code serves the seed files, the team's JSON store, or a database."""
from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Protocol

from pydantic import BaseModel

from ..adapters import language_from_user, level_from_user, profile_from_user, reviews_from_docs
from ..adapters.backend import product_from_doc
from ..adaptive_description import generate_adaptive_description
from ..errors import AIEngineInputError
from ..level_advisor import LevelSuggestion, suggest_level
from ..llm.base import LLMProvider
from ..reviews import select_relevant_reviews
from ..schemas import AdaptiveDescription, ProductFacts, ReviewSelection
from ..schemas.common import ExpertiseLevel
from .cache import FileCache
from .json_store import JsonStore

_LEVELS = (ExpertiseLevel.AMATEUR, ExpertiseLevel.INTERMEDIATE, ExpertiseLevel.PROFESSIONAL)


class ProductPage(BaseModel):
    product_id: str
    level: LevelSuggestion
    description: AdaptiveDescription
    reviews: ReviewSelection
    from_cache: bool = False


class _Cache(Protocol):
    def get(self, key: str) -> Any | None: ...
    def put(self, key: str, value: Any) -> None: ...


def cache_key(product_id: str, level: ExpertiseLevel, language: str) -> str:
    return f"description:{product_id}:{level.value}:{language}"


def build_page(
    facts: ProductFacts,
    user: Mapping[str, Any] | None,
    review_docs: Sequence[Mapping[str, Any]],
    users_by_id: Mapping[str, Mapping[str, Any]],
    cache: _Cache | None,
    language: str | None = None,
    *,
    llm: LLMProvider | None = None,
) -> ProductPage:
    """Page for one product and one optional user. Anonymous users get the beginner level.

    Only LLM-written descriptions are cached: a template fallback (rate limit, bad output) is
    never stored, so it cannot hide a good description later.
    """
    lang = language or language_from_user(user)
    profile = profile_from_user(user)
    stated = level_from_user(user)
    if stated is not None:
        sug = LevelSuggestion(level=stated, confidence=1.0, source="user_selected", reasons=["level in the user account"])
    else:
        sug = suggest_level(facts, profile, facts.sport, llm=llm)

    key = cache_key(facts.product_id, sug.level, lang)
    cached = cache.get(key) if cache else None
    description = AdaptiveDescription.model_validate(cached) if cached else None
    if description is None:
        description = generate_adaptive_description(facts, sug.level, {"language": lang, "profile": profile}, llm=llm)
        if cache is not None and description.generated_by == "llm":
            cache.put(key, description.model_dump(mode="json"))
    description = description.model_copy(update={"expertise_level_assumed": sug.assumed})

    reviews = select_relevant_reviews(
        facts, reviews_from_docs(review_docs, users_by_id), profile, {"language": lang, "use_llm": False}, llm=llm
    )
    return ProductPage(product_id=facts.product_id, level=sug, description=description, reviews=reviews, from_cache=bool(cached))


def build_product_page(
    store: JsonStore, product_id: str, user_id: str | None = None, language: str | None = None, *, llm: LLMProvider | None = None
) -> ProductPage:
    doc = store.product(product_id)
    if doc is None:
        raise AIEngineInputError(f"unknown product: {product_id}")
    return build_page(
        product_from_doc(doc), store.user(user_id), store.reviews(product_id), store.users_by_id(), store.cache, language, llm=llm
    )


def pregenerate(
    products: Mapping[str, ProductFacts] | JsonStore,
    cache: FileCache | None = None,
    languages: tuple[str, ...] = ("fr",),
    *,
    llm: LLMProvider | None = None,
    pause: float = 8.0,
    force: bool = False,
    log: Callable[[str], None] = print,
) -> int:
    """Generate every (product, level, language) description once and cache the LLM ones.

    ``products`` is ``{product_id: ProductFacts}`` (or a ``JsonStore``). Pauses between calls to
    stay under the free-tier rate limit. Returns the number of new descriptions cached.
    """
    if isinstance(products, JsonStore):
        cache = cache or products.cache
        products = {str(d.get("_id")): product_from_doc(d) for d in products.products()}
    if cache is None:
        raise AIEngineInputError("pregenerate needs a cache")
    done = 0
    for pid, facts in products.items():
        facts = facts.model_copy(update={"product_id": pid})
        for lang in languages:
            for level in _LEVELS:
                key = cache_key(pid, level, lang)
                if cache.get(key) and not force:
                    log(f"cached   {key}")
                    continue
                d = generate_adaptive_description(facts, level, {"language": lang}, llm=llm)
                if d.generated_by == "llm":
                    cache.put(key, d.model_dump(mode="json"))
                    done += 1
                    log(f"llm ok   {key}")
                else:
                    log(f"fallback {key}: {'; '.join(d.warnings)[:120]}")
                time.sleep(pause)
    return done
