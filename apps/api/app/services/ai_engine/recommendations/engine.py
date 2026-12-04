"""``recommend_products``: deterministic filtering, ranking and categorization.

Pipeline: analyze -> hard filters -> classify -> compatibility -> score ->
per-category selection -> template explanations -> optional LLM wording.
The LLM can only rephrase explanations; it never selects, ranks or verifies.
"""
from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import ValidationError

from ..errors import AIEngineInputError
from ..llm.base import LLMProvider
from ..llm.factory import get_default_provider
from ..product_intelligence import analyze_product
from ..schemas.common import CompatibilityStatus, RecommendationCategory as Cat
from ..schemas.product import ProductFacts
from ..schemas.profile import SportProfile
from ..schemas.recommendation import (
    ExcludedCandidate,
    MaintenanceInfo,
    Recommendation,
    RecommendationContext,
    RecommendationResult,
)
from ..sport_dna import resolve_expertise
from ..textutils import number_tokens
from ..validators.grounding import facts_numbers
from ..vocab import canonical_sport
from . import compatibility as compat
from . import explain, scoring

logger = logging.getLogger(__name__)

CATEGORY_ORDER = [Cat.COMPLEMENTARY_ACCESSORY, Cat.ALTERNATIVE, Cat.COMPLETE_EQUIPMENT, Cat.MAINTENANCE_SECOND_LIFE]
_KIND_ORDER = ("lower_budget", "similar_price", "higher_budget")
_INTEREST_THRESHOLD = 0.3
_MAX_INPUT_CANDIDATES = 500


def recommend_products(
    product: ProductFacts | Mapping[str, Any],
    candidates: Sequence[ProductFacts | Mapping[str, Any]],
    profile: SportProfile | Mapping[str, Any] | None = None,
    context: RecommendationContext | Mapping[str, Any] | None = None,
    *,
    llm: LLMProvider | None = None,
) -> RecommendationResult:
    """Recommend products related to ``product`` from ``candidates``.

    Raises:
        AIEngineInputError: invalid ``product`` or ``context``.
    """
    host = analyze_product(product)
    ctx = _coerce_context(context)
    prof = _coerce_profile(profile)
    result = RecommendationResult(product_id=host.product_id, maintenance_info=_maintenance(host))

    sport = canonical_sport(ctx.sport) if ctx.sport else host.sport
    host_sports = {s for s in [host.sport, *host.sports] if s}
    if sport:
        host_sports.add(sport)
    expertise = ctx.expertise or resolve_expertise(prof, sport).level
    budget = ctx.budget_max if ctx.budget_max is not None else (prof.preferences.budget_max if prof else None)
    sensitivity = prof.preferences.budget_sensitivity if prof else None
    profile_conf = _profile_confidence(prof, sport)
    interests = _interests(prof)

    if len(candidates) > _MAX_INPUT_CANDIDATES:
        result.warnings.append(f"only the first {_MAX_INPUT_CANDIDATES} candidates were considered")
        candidates = candidates[:_MAX_INPUT_CANDIDATES]

    scored: list[tuple[Recommendation, str | None, ProductFacts]] = []
    seen: set[str] = set()
    for raw in candidates:
        try:
            cand = analyze_product(raw)
        except AIEngineInputError:
            result.excluded.append(ExcludedCandidate(product_id=_raw_id(raw), reason="invalid_candidate"))
            continue
        reason = _hard_filter(host, cand, ctx, seen)
        if reason:
            result.excluded.append(ExcludedCandidate(product_id=cand.product_id, reason=reason))
            continue
        seen.add(cand.product_id)
        cls = compat.classify(host, cand)
        if cls is None:
            result.excluded.append(ExcludedCandidate(product_id=cand.product_id, reason="not_relevant"))
            continue
        info, why = compat.check_compatibility(host, cand, cls.category, compat.is_technical(cand))
        if info is None:
            result.excluded.append(ExcludedCandidate(product_id=cand.product_id, reason=why))
            continue
        sport_reason = _sport_filter(cls.category, cand, sport, host_sports, info.status)
        if sport_reason:
            result.excluded.append(ExcludedCandidate(product_id=cand.product_id, reason=sport_reason))
            continue

        comparable = ctx.currency is None or not cand.price.currency or ctx.currency == cand.price.currency
        host_price = host.price.min
        parts = {
            "sport_fit": scoring.sport_fit(cand, sport, host_sports),
            "category_fit": cls.priority,
            "expertise_fit": scoring.expertise_fit(cand.target_expertise, expertise),
            "budget_fit": scoring.budget_fit(cand.price.min, comparable, budget, sensitivity, host_price),
            "affinity": scoring.affinity(prof, cand.sport or sport),
            "rating": scoring.rating_score(cand.rating),
            "compatibility": scoring.compatibility_score(info.status),
        }
        within = budget is not None and comparable and cand.price.min is not None and cand.price.min <= budget
        interest = (prof.sport_interests.get(cand.sport or "", 0.0) if prof else 0.0) >= _INTEREST_THRESHOLD
        kind = _alt_kind(host_price, cand.price.min) if cls.category == Cat.ALTERNATIVE else None
        reasons = _reasons(cls.category, info.status, within, interest, parts)
        rec = Recommendation(
            product_id=cand.product_id,
            name=cand.name,
            category=cls.category,
            subcategory=cls.subcategory,
            score=scoring.combine(parts),
            confidence=scoring.confidence(cand, info.status, profile_conf),
            reasons=reasons,
            explanation=explain.build_explanation(
                language=ctx.language,
                host=host,
                cand=cand,
                category=cls.category,
                subcategory=cls.subcategory,
                compat_status=info.status,
                matched_tokens=info.matched_tokens,
                alt_kind=kind,
                within_budget=within,
                interest_match=interest,
            ),
            score_breakdown={k: round(v, 3) for k, v in parts.items()},
            compatibility=info,
            price=cand.price.min,
            currency=cand.price.currency,
            available=cand.available,
        )
        scored.append((rec, kind, cand))

    selected = _select(scored, ctx.per_category_limit)
    selected.sort(key=lambda t: (-t[0].score, t[0].product_id))
    selected = selected[: ctx.max_results]
    recs = [r for r, _, _ in selected]
    result.recommendations = recs

    if not recs:
        result.warnings.append("no suitable recommendation found for the given candidates and constraints")
    if prof is None or not prof.sport_interests:
        result.warnings.append("no usable Sport DNA profile: ranking is based on product data only")

    if ctx.use_llm and recs:
        provider = llm if llm is not None else get_default_provider()
        if provider.name != "none":
            cand_numbers = {c.product_id: facts_numbers(c) | number_tokens(str(c.price.min)) for _, _, c in selected}
            accepted = explain.personalize(provider, host, recs, interests, ctx.language, facts_numbers(host), cand_numbers)
            result.fallback_used = not accepted
    return result


def _select(
    scored: list[tuple[Recommendation, str | None, ProductFacts]], limit: int
) -> list[tuple[Recommendation, str | None, ProductFacts]]:
    out: list[tuple[Recommendation, str | None, ProductFacts]] = []
    for cat in CATEGORY_ORDER:
        group = sorted((t for t in scored if t[0].category == cat), key=lambda t: (-t[0].score, t[0].product_id))
        if cat != Cat.ALTERNATIVE:
            out.extend(group[:limit])
            continue
        buckets = {k: [t for t in group if t[1] == k] for k in _KIND_ORDER}
        buckets["other"] = [t for t in group if t[1] not in _KIND_ORDER]
        picked: list[tuple[Recommendation, str | None, ProductFacts]] = []
        while len(picked) < limit and any(buckets.values()):
            for key in (*_KIND_ORDER, "other"):
                if buckets[key] and len(picked) < limit:
                    picked.append(buckets[key].pop(0))
        out.extend(picked)
    return out


def _hard_filter(host: ProductFacts, cand: ProductFacts, ctx: RecommendationContext, seen: set[str]) -> str | None:
    if cand.product_id == host.product_id:
        return "same_product"
    if cand.product_id in seen:
        return "duplicate"
    if not cand.available:
        return "unavailable"
    if ctx.budget_strict and ctx.budget_max is not None:
        price = cand.price.min
        if price is None:
            return "price_unknown_with_strict_budget"
        if ctx.currency and cand.price.currency and ctx.currency != cand.price.currency:
            return "currency_mismatch_with_strict_budget"
        if price > ctx.budget_max:
            return "over_budget"
    return None


def _sport_filter(cat: Cat, cand: ProductFacts, sport: str | None, host_sports: set[str], status: CompatibilityStatus) -> str | None:
    if status == CompatibilityStatus.VERIFIED or not host_sports:
        return None
    cand_sports = {s for s in [cand.sport, *cand.sports] if s}
    if cand_sports:
        return None if cand_sports & host_sports else "different_sport"
    return None if cat == Cat.ALTERNATIVE else "sport_unknown"


def _alt_kind(host_price: float | None, price: float | None) -> str | None:
    if host_price is None or price is None or host_price <= 0:
        return None
    if price < host_price * 0.85:
        return "lower_budget"
    if price > host_price * 1.15:
        return "higher_budget"
    return "similar_price"


def _reasons(cat: Cat, status: CompatibilityStatus, within: bool, interest: bool, parts: dict[str, float]) -> list[str]:
    reasons = [cat.value]
    if status == CompatibilityStatus.VERIFIED:
        reasons.append("compatibility_verified")
    elif status == CompatibilityStatus.SPORT_MATCH:
        reasons.append("same_sport")
    if within:
        reasons.append("within_budget")
    if interest:
        reasons.append("matches_user_interest")
    if parts["expertise_fit"] >= 0.9:
        reasons.append("matches_expertise")
    if parts["rating"] >= 0.8:
        reasons.append("highly_rated")
    return reasons


def _maintenance(host: ProductFacts) -> MaintenanceInfo:
    missing = [
        name
        for name, present in (
            ("spare_parts_url", host.spare_parts_url),
            ("user_guide_url", host.user_guide_url),
            ("warranty", host.warranty_years or host.warranty_text),
            ("maintenance_advice", host.maintenance_advice),
        )
        if not present
    ]
    return MaintenanceInfo(
        spare_parts_url=host.spare_parts_url,
        user_guide_url=host.user_guide_url,
        warranty_years=host.warranty_years,
        warranty_text=host.warranty_text,
        maintenance_tips=host.maintenance_advice[:5],
        durability_notes=[host.lab_tests] if host.lab_tests else [],
        missing=missing,
    )


def _profile_confidence(profile: SportProfile | None, sport: str | None) -> float:
    if profile is None or not profile.sport_interests:
        return 0.0
    return resolve_expertise(profile, sport).confidence or 0.5


def _interests(profile: SportProfile | None) -> list[str]:
    if profile is None:
        return []
    return list(profile.preferences.interests)[:5]


def _raw_id(raw: Any) -> str:
    if isinstance(raw, Mapping):
        return str(raw.get("product_id") or raw.get("supermodelId") or "unknown")
    return str(getattr(raw, "product_id", "unknown"))


def _coerce_context(context: RecommendationContext | Mapping[str, Any] | None) -> RecommendationContext:
    if context is None:
        return RecommendationContext()
    if isinstance(context, RecommendationContext):
        return context
    try:
        return RecommendationContext.model_validate(context)
    except ValidationError as exc:
        raise AIEngineInputError(f"invalid recommendation context: {exc.error_count()} error(s)") from exc


def _coerce_profile(profile: SportProfile | Mapping[str, Any] | None) -> SportProfile | None:
    if profile is None or isinstance(profile, SportProfile):
        return profile
    try:
        return SportProfile.model_validate(profile)
    except ValidationError as exc:
        raise AIEngineInputError(f"invalid sport profile: {exc.error_count()} error(s)") from exc
