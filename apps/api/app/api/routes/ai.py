from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, Query

from app.core.dependencies import get_store
from app.repositories.json_store import JsonFileStore

from app.services.ai import cart_advice, catalogue, get_product_page, product_facts, product_suggestions
from app.services.ai_engine.cart_advisor import CartAdvice, GearSuggestion
from app.services.ai_engine.schemas import ProductFacts
from app.services.ai_engine.store import ProductPage

router = APIRouter()


@router.get("/products/{product_id}/page", response_model=ProductPage)
def get_ai_product_page(
    product_id: str,
    user_id: str | None = Query(default=None, min_length=1, max_length=80),
    language: Literal["fr", "en", "ar"] | None = Query(default=None),
    store: JsonFileStore = Depends(get_store),
) -> ProductPage:
    """Adaptive description + personalised reviews.

    Without ``user_id`` the visitor is anonymous: the accessible (amateur) level is used and
    ``description.expertise_level_assumed`` is true (the UI must not label the visitor).
    """
    return get_product_page(store, product_id, user_id, language)


@router.get("/products/{product_id}/facts", response_model=ProductFacts)
def get_ai_product_facts(product_id: str, store: JsonFileStore = Depends(get_store)) -> ProductFacts:
    """Structured facts extracted from the catalogue JSON (specs by group, benefits, care...).

    Only information present in the source file; missing data is listed in ``missing_fields``.
    """
    return product_facts(store, product_id)


Language = Literal["fr", "en", "ar"]


@router.get("/products/{product_id}/suggestions", response_model=list[GearSuggestion])
def get_ai_product_suggestions(
    product_id: str,
    user_id: str | None = Query(default=None, min_length=1, max_length=80),
    language: Language = Query(default="fr"),
    store: JsonFileStore = Depends(get_store),
) -> list[GearSuggestion]:
    """Gear to go with the product (helmet, lights...): categories only, never invented products."""
    return product_suggestions(store, product_id, user_id, language)


@router.get("/cart/suggestions", response_model=CartAdvice)
def get_ai_cart_suggestions(
    session_id: Annotated[str, Header(alias="X-Session-ID", min_length=8, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")],
    user_id: str | None = Query(default=None, min_length=1, max_length=80),
    language: Language = Query(default="fr"),
    store: JsonFileStore = Depends(get_store),
) -> CartAdvice:
    """Cart subtotal + what to add next, with a short advice written by the LLM (validated) or a template."""
    return cart_advice(store, session_id, user_id, language)


@router.get("/catalogue")
def get_ai_catalogue(store: JsonFileStore = Depends(get_store)) -> list[dict[str, Any]]:
    """Every product with type, colours (name + hex), price and, for extra files, their web sources."""
    return catalogue(store)
