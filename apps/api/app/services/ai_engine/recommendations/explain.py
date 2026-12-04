"""Template explanations (fr / en) and optional LLM personalization.

Template text is built from verified data only. The LLM may rephrase it, but
its output is rejected if it adds numbers or claims compatibility that is not
verified, so the deterministic text is always a safe fallback.
"""
from __future__ import annotations

import logging
from typing import Any

from ..errors import LLMError
from ..llm.base import LLMProvider
from ..prompts import explanations as explanations_prompt
from ..schemas.common import CompatibilityStatus, RecommendationCategory as Cat
from ..schemas.product import ProductFacts
from ..schemas.recommendation import Recommendation
from ..validators.grounding import claims_compatibility, ungrounded_numbers
from ..textutils import number_tokens
from ..vocab import sport_label, type_label

logger = logging.getLogger(__name__)

MAX_EXPLANATION_CHARS = 220


def _lang(language: str) -> str:
    return "fr" if language == "fr" else "en"


def _money(value: float | None, currency: str | None) -> str:
    if value is None:
        return ""
    amount = f"{value:.2f}".rstrip("0").rstrip(".") if value != int(value) else str(int(value))
    return f"{amount} {currency}".strip()


def build_explanation(
    *,
    language: str,
    host: ProductFacts,
    cand: ProductFacts,
    category: Cat,
    subcategory: str | None,
    compat_status: CompatibilityStatus,
    matched_tokens: list[str],
    alt_kind: str | None,
    within_budget: bool,
    interest_match: bool,
) -> str:
    lg = _lang(language)
    sport = sport_label(host.sport or cand.sport, lg)
    host_type = type_label(host.product_type, lg)
    ctype = type_label(cand.product_type, lg)
    price = _money(cand.price.min, cand.price.currency)
    host_price = _money(host.price.min, host.price.currency)
    parts: list[str] = []

    if category == Cat.COMPLEMENTARY_ACCESSORY:
        parts.append(
            f"Complements your {host_type}: {ctype} for {sport}."
            if lg == "en"
            else f"Complète votre {host_type} : {ctype} pour {sport}."
        )
    elif category == Cat.ALTERNATIVE:
        parts.append(_alternative_sentence(lg, alt_kind, price, host_price))
        if cand.target_expertise == "professional" and host.target_expertise in ("amateur", "all"):
            parts.append("More advanced level." if lg == "en" else "Niveau plus avancé.")
        elif cand.target_expertise == "amateur" and host.target_expertise in ("professional", "all"):
            parts.append("More accessible level." if lg == "en" else "Niveau plus accessible.")
    elif category == Cat.COMPLETE_EQUIPMENT:
        parts.append(
            f"Helps complete your {sport} equipment: {ctype}."
            if lg == "en"
            else f"Aide à compléter votre équipement pour {sport} : {ctype}."
        )
    else:
        if subcategory == "second_life":
            parts.append(
                f"Second-life option: {cand.name}." if lg == "en" else f"Option seconde vie : {cand.name}."
            )
        else:
            parts.append(
                f"Maintenance and repair: {ctype}." if lg == "en" else f"Entretien et réparation : {ctype}."
            )

    if compat_status == CompatibilityStatus.VERIFIED:
        tokens = ", ".join(matched_tokens)
        parts.append(
            f"Compatibility confirmed by catalogue data ({tokens})."
            if lg == "en"
            else f"Compatibilité confirmée par les données du catalogue ({tokens})."
        )
    elif compat_status == CompatibilityStatus.SPORT_MATCH:
        parts.append(f"Suitable for {sport}." if lg == "en" else f"Convient pour {sport}.")

    if within_budget:
        parts.append("Within your budget." if lg == "en" else "Dans votre budget.")
    if interest_match:
        parts.append(
            f"Matches your interest in {sport}." if lg == "en" else f"Correspond à votre intérêt pour {sport}."
        )
    if (cand.rating.average or 0) >= 4.5 and (cand.rating.count or 0) >= 50:
        parts.append(
            f"Rated {cand.rating.average:g}/5 by {cand.rating.count} customers."
            if lg == "en"
            else f"Noté {cand.rating.average:g}/5 par {cand.rating.count} clients."
        )
    return " ".join(parts)


def _alternative_sentence(lg: str, kind: str | None, price: str, host_price: str) -> str:
    if kind == "lower_budget" and price and host_price:
        return f"A more affordable alternative ({price} vs {host_price})." if lg == "en" else f"Une alternative plus abordable ({price} contre {host_price})."
    if kind == "higher_budget" and price and host_price:
        return f"A higher-budget alternative ({price} vs {host_price})." if lg == "en" else f"Une alternative plus haut de gamme ({price} contre {host_price})."
    if kind == "similar_price" and price:
        return f"An alternative at a similar price ({price})." if lg == "en" else f"Une alternative à prix similaire ({price})."
    return "An alternative of the same type." if lg == "en" else "Une alternative du même type."


def personalize(
    llm: LLMProvider,
    host: ProductFacts,
    recs: list[Recommendation],
    interests: list[str],
    language: str,
    host_numbers: set[str],
    candidate_numbers: dict[str, set[str]],
) -> bool:
    """Rewrite explanations in place with the LLM. True if at least one was accepted.

    A rewritten text is accepted only if it is short, adds no number that is
    absent from the template/facts and does not claim compatibility that is
    not verified.
    """
    if not recs:
        return False
    items: list[dict[str, Any]] = [
        {
            "product_id": r.product_id,
            "name": r.name,
            "category": r.category.value,
            "template_explanation": r.explanation,
            "compatibility_status": r.compatibility.status.value,
            "price": r.price,
            "currency": r.currency,
        }
        for r in recs
    ]
    try:
        raw = llm.complete_json(
            explanations_prompt.system_prompt(language),
            explanations_prompt.build_user_prompt(host.name, items, interests, language),
        )
    except LLMError as exc:
        logger.info("explanation personalization skipped: %s", exc)
        return False
    texts = raw.get("explanations") if isinstance(raw, dict) else None
    if not isinstance(texts, dict):
        return False
    accepted = False
    for rec in recs:
        text = texts.get(rec.product_id)
        if not isinstance(text, str):
            continue
        text = text.strip()
        if not text or len(text) > MAX_EXPLANATION_CHARS:
            continue
        allowed = number_tokens(rec.explanation) | host_numbers | candidate_numbers.get(rec.product_id, set())
        if ungrounded_numbers([text], allowed):
            continue
        if rec.compatibility.status != CompatibilityStatus.VERIFIED and claims_compatibility(text):
            continue
        rec.explanation = text
        rec.explanation_source = "llm"
        accepted = True
    return accepted
