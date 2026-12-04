"""``search_products``: filter the catalogue with a understood query, rank by level fit.

Level used for ranking, in priority order:
  1. level stated in the query ("debutant", "pro")      -> ``query``
  2. level implied by the product type (VTT, road bike) -> ``implied_by_product``
  3. the user's Sport DNA expertise (if confident)      -> ``profile``
  4. accessible default (amateur), flagged as assumed   -> ``default``
Ranking only *orders* results; it never hides products of the requested type.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import ValidationError

from ..errors import AIEngineInputError
from ..product_intelligence import analyze_product
from ..schemas.common import ExpertiseState
from ..schemas.product import ProductFacts
from ..schemas.profile import SportProfile
from ..schemas.query import QueryUnderstanding
from ..schemas.search import LevelSource, SearchContext, SearchHit, SearchResult
from ..sport_dna import preferred_categories, resolve_expertise
from ..textutils import normalize
from ..recommendations import scoring

WEIGHTS = {"level": 0.30, "text": 0.20, "rating": 0.10, "budget": 0.15, "affinity": 0.10, "category": 0.15}
_LEVEL_FIT = {"exact": 1.0, "all_levels": 0.8, "near": 0.6, "unknown": 0.5, "mismatch": 0.1}


def search_products(
    query: QueryUnderstanding | Mapping[str, Any],
    catalogue: Sequence[ProductFacts | Mapping[str, Any]],
    profile: SportProfile | Mapping[str, Any] | None = None,
    context: SearchContext | Mapping[str, Any] | None = None,
) -> SearchResult:
    """Return catalogue products matching ``query`` (from ``understand_query``).

    Raises:
        AIEngineInputError: invalid query, profile or context.
    """
    q = _coerce(QueryUnderstanding, query, "query")
    ctx = _coerce(SearchContext, context, "search context")
    prof = _coerce(SportProfile, profile, "sport profile") if profile is not None else ctx.profile

    level, source = _resolve_level(q, prof)
    result = SearchResult(
        query=q.original_query, level_used=level, level_source=source, level_assumed=source == "default"
    )

    liked = preferred_categories(prof, q.product_category) if q.product_category and not q.product_subtype else []
    if liked:
        result.preferred_category = liked[0][0]

    for raw in catalogue:
        try:
            p = analyze_product(raw)
        except AIEngineInputError:
            result.excluded_count += 1
            continue
        if not _passes(q, p):
            result.excluded_count += 1
            continue
        result.hits.append(_hit(q, p, level, prof, result.preferred_category))

    result.hits.sort(key=lambda h: (-h.score, h.product_id))
    result.hits = result.hits[: ctx.max_results]
    if not result.hits:
        result.warnings.append("no product matches the query")
    if q.product_category is None:
        result.warnings.append("query has no product type: results are filtered by sport/budget only")
    return result


def _resolve_level(q: QueryUnderstanding, profile: SportProfile | None) -> tuple[ExpertiseState, LevelSource]:
    if q.experience_level != ExpertiseState.UNKNOWN:
        return q.experience_level, "query"
    if q.implied_level != ExpertiseState.UNKNOWN:
        return q.implied_level, "implied_by_product"
    resolved = resolve_expertise(profile, q.sport)
    if resolved.level != ExpertiseState.UNKNOWN:
        return resolved.level, "profile"
    return ExpertiseState.AMATEUR, "default"


def _passes(q: QueryUnderstanding, p: ProductFacts) -> bool:
    if not p.available:
        return False
    if q.product_category and p.product_type != q.product_category:
        return False
    if q.product_subtype and p.product_subtype != q.product_subtype:
        return False
    if q.sport and p.sport != q.sport and q.sport not in p.sports:
        return False
    b = q.budget
    if b and b.strict and b.max is not None:
        if p.price.min is None or p.price.min > b.max:
            return False
        if b.currency and p.price.currency and b.currency != p.price.currency:
            return False
    return True


def _level_match(target: str, level: ExpertiseState) -> str:
    if target == "all":
        return "all_levels"
    if target == "unknown":
        return "unknown"
    if target == level.value:
        return "exact"
    return "near" if level == ExpertiseState.INTERMEDIATE else "mismatch"


def _hit(
    q: QueryUnderstanding, p: ProductFacts, level: ExpertiseState, profile: SportProfile | None, preferred: str | None
) -> SearchHit:
    match = _level_match(p.target_expertise, level)
    haystack = normalize(" ".join([p.name, p.product_subtype or "", *p.disciplines]))
    kws = [k for k in q.keywords if len(k) >= 3 and k in haystack]
    text = min(1.0, len(kws) / 3) if q.keywords else 0.5
    b = q.budget
    comparable = not (b and b.currency and p.price.currency and b.currency != p.price.currency)
    parts = {
        "level": _LEVEL_FIT[match],
        "text": text,
        "rating": scoring.rating_score(p.rating),
        "budget": scoring.budget_fit(p.price.min, comparable, b.max if b else None, None, None),
        "affinity": scoring.affinity(profile, p.sport),
        "category": _category_fit(profile, p, preferred),
    }
    score = round(sum(WEIGHTS[k] * v for k, v in parts.items()), 3)
    reasons = [f"level_{match}"]
    if kws:
        reasons.append("matches_query_words")
    if parts["category"] >= 0.3:
        reasons.append("matches_your_usual_category")
    return SearchHit(
        product_id=p.product_id,
        name=p.name,
        product_type=p.product_type,
        product_subtype=p.product_subtype,
        target_expertise=p.target_expertise,
        score=score,
        level_match=match,  # type: ignore[arg-type]
        reasons=reasons,
        price=p.price.min,
        currency=p.price.currency,
    )


def _category_fit(profile: SportProfile | None, p: ProductFacts, preferred: str | None) -> float:
    """How much this product's category matches what the user keeps exploring."""
    if profile is None or not profile.category_interests:
        return 0.0
    sub_key = f"{p.product_type}:{p.product_subtype}" if p.product_subtype else None
    if sub_key and sub_key in profile.category_interests:
        return profile.category_interests[sub_key]
    return 0.0


def _coerce(model: Any, value: Any, label: str) -> Any:
    if value is None:
        return model()
    if isinstance(value, model):
        return value
    try:
        return model.model_validate(value)
    except ValidationError as exc:
        raise AIEngineInputError(f"invalid {label}: {exc.error_count()} error(s)") from exc
