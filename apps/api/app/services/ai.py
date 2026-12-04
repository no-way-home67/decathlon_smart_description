"""Glue between the backend JSON store and the AI engine (``app.services.ai_engine``)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.core.errors import EntityNotFoundError
from app.repositories.json_store import JsonFileStore
from app.services.ai_engine import analyze_product
from app.services.ai_engine.llm.base import LLMProvider
from app.services.ai_engine.schemas import ProductFacts
from app.services.ai_engine.adapters import level_from_user
from app.services.ai_engine.cart_advisor import CartAdvice, GearSuggestion, advise_cart, suggest_gear
from app.services.ai_engine.level_advisor import suggest_level
from app.services.ai_engine.schemas.common import ExpertiseLevel
from app.services.ai_engine.store import FileCache, ProductPage, build_page
from app.services.carts import get_cart
from app.services.products import PRODUCT_FILES, read_product_source

CACHE_FILENAME = "ai_cache.json"


def product_facts(store: JsonFileStore, product_id: str) -> ProductFacts:
    """Facts from the untouched catalogue JSON; the backend product id (``socks``/``gravel``) is kept."""
    if product_id not in PRODUCT_FILES:
        raise EntityNotFoundError("Product not found.")
    facts = analyze_product(read_product_source(store.products_dir, product_id))
    return facts.model_copy(update={"product_id": product_id})


def all_product_facts(store: JsonFileStore) -> dict[str, ProductFacts]:
    return {pid: product_facts(store, pid) for pid in PRODUCT_FILES}


def description_cache(store: JsonFileStore) -> FileCache:
    return FileCache(Path(store.data_dir) / CACHE_FILENAME)


def get_product_page(
    store: JsonFileStore,
    product_id: str,
    user_id: str | None = None,
    language: str | None = None,
    *,
    llm: LLMProvider | None = None,
) -> ProductPage:
    facts = product_facts(store, product_id)
    user: dict[str, Any] | None = None
    users = store.read("users")
    if user_id is not None:
        user = next((u for u in users if u.get("id") == user_id), None)
        if user is None:
            raise EntityNotFoundError("User not found.")
    reviews = [
        r for r in store.read("reviews") if r.get("product_id") == product_id and r.get("status", "published") == "published"
    ]
    return build_page(
        facts, user, reviews, {str(u.get("id")): u for u in users}, description_cache(store), language, llm=llm
    )


def _user(store: JsonFileStore, user_id: str | None) -> dict[str, Any] | None:
    if user_id is None:
        return None
    user = next((u for u in store.read("users") if u.get("id") == user_id), None)
    if user is None:
        raise EntityNotFoundError("User not found.")
    return user


def _level(user: dict[str, Any] | None, facts: ProductFacts) -> ExpertiseLevel:
    stated = level_from_user(user)
    return stated if stated is not None else suggest_level(facts, use_llm=False).level


def _interests(user: dict[str, Any] | None) -> list[str]:
    if not user:
        return []
    return [str(x) for x in [*(user.get("goals") or []), *(user.get("interests") or []), user.get("sport")] if x]


def product_suggestions(
    store: JsonFileStore, product_id: str, user_id: str | None = None, language: str = "fr"
) -> list[GearSuggestion]:
    """What to ride / play with this product (categories, grounded on the product facts)."""
    facts = product_facts(store, product_id)
    user = _user(store, user_id)
    return suggest_gear([facts], _level(user, facts), language, _interests(user))


def cart_advice(
    store: JsonFileStore,
    session_id: str,
    user_id: str | None = None,
    language: str = "fr",
    *,
    llm: LLMProvider | None = None,
) -> CartAdvice:
    """Cart totals + AI suggestions for what is in the cart."""
    cart = get_cart(store, session_id)
    lines = [line.model_dump(mode="json") for line in cart.items]
    facts = {pid: product_facts(store, pid) for pid in {line["product_id"] for line in lines} if pid in PRODUCT_FILES}
    user = _user(store, user_id)
    level = _level(user, next(iter(facts.values()))) if facts else ExpertiseLevel.AMATEUR
    return advise_cart(lines, facts, level, language, _interests(user), llm=llm)


def catalogue(store: JsonFileStore) -> list[dict[str, Any]]:
    """Lean product list for the catalogue page (type, colours, price, sources, 3D hints)."""
    items: list[dict[str, Any]] = []
    for pid in PRODUCT_FILES:
        source = read_product_source(store.products_dir, pid)
        facts = product_facts(store, pid)
        colors: list[dict[str, str]] = []
        for model in source.get("models") or []:
            for c in model.get("colors") or []:
                entry = {"label": str(c.get("colorLabel") or ""), "hex": str(c.get("colorHexa") or "")}
                if entry["label"] and entry not in colors:
                    colors.append(entry)
        images = [
            img.get("url")
            for model in source.get("models") or []
            for img in ((model.get("medias") or {}).get("images") or {}).get("product") or []
            if isinstance(img, dict) and img.get("url")
        ]
        x_source = source.get("x_source") if isinstance(source.get("x_source"), dict) else None
        items.append(
            {
                "id": pid,
                "name": facts.name,
                "brand": facts.brand,
                "nature": source.get("natureLabel"),
                "product_type": facts.product_type,
                "product_subtype": facts.product_subtype,
                "price": facts.price.min,
                "currency": facts.price.currency,
                "colors": colors,
                "image": images[0] if images else None,
                "rating": facts.rating.average,
                "rating_count": facts.rating.count,
                "weight_kg": facts.weight_kg,
                "x3d": source.get("x_3d") if isinstance(source.get("x_3d"), dict) else None,
                "sources": (x_source or {}).get("sources", []),
                "caveats": (x_source or {}).get("caveats", []),
                "retrieved": (x_source or {}).get("retrieved"),
                "color_hex_is_approximation": bool((x_source or {}).get("color_hex_is_approximation")),
                "stock_simulated": (x_source or {}).get("stock") == "simulated",
                "challenge_file": x_source is None,
            }
        )
    return items
