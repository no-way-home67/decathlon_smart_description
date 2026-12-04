"""understand_query: natural-language query -> structured JSON (no products)."""
from __future__ import annotations

import logging
import re
from decimal import Decimal
from typing import Any, Mapping

from ..errors import AIEngineInputError, LLMError
from ..llm.base import LLMProvider
from ..llm.factory import get_default_provider
from ..llm.fake import NullProvider
from ..prompts import query as query_prompt
from ..schemas.common import ExpertiseState
from ..schemas.query import Budget, QueryContext, QueryUnderstanding
from ..textutils import normalize, number_tokens, parse_number
from ..vocab import (
    KNOWN_PRODUCT_TYPES,
    KNOWN_SPORTS,
    PREFERENCES,
    TERRAINS,
    USAGES,
    canonical_sport,
)
from .rules import QuerySignals, extract_signals

logger = logging.getLogger(__name__)

MAX_QUERY_CHARS = 500
LLM_CONFIDENCE_THRESHOLD = 0.65
_INTENTS = {"product_search", "accessory_search", "recommendation", "comparison"}
_SUBTYPES = {"gravel", "mountain", "road", "electric"}
_CURRENCIES = {"EUR", "TND", "USD"}


def understand_query(
    query: str,
    context: QueryContext | Mapping[str, Any] | None = None,
    *,
    llm: LLMProvider | None = None,
) -> QueryUnderstanding:
    """Extract intent, category, sport, level, budget, usage, terrain, ... from ``query``.

    Deterministic rules always run first (FR/EN/AR). The LLM is only consulted
    when the rules are not confident (confidence < 0.65, unknown language or
    unknown intent) and its answer is sanitized: it can only *fill gaps*, never
    override a rule result, and every budget number must appear in the query.
    If the LLM is disabled or fails, the rule result is returned.

    Raises:
        AIEngineInputError: ``query`` is not a non-empty string or ``context`` is invalid.
    """
    if not isinstance(query, str) or not query.strip():
        raise AIEngineInputError("query must be a non-empty string")
    ctx = _coerce_context(context)
    warnings: list[str] = []
    text = query.strip()
    if len(text) > MAX_QUERY_CHARS:
        text = text[:MAX_QUERY_CHARS]
        warnings.append(f"query truncated to {MAX_QUERY_CHARS} characters")

    signals = extract_signals(
        text,
        default_currency=ctx.default_currency,
        sport_hint=ctx.sport_hint,
        expertise_hint=ctx.expertise_hint,
        language_hint=ctx.language,
    )
    result = _to_model(text, signals, warnings)
    _apply_implied_level(result)

    if ctx.use_llm and _needs_llm(result):
        provider = llm if llm is not None else get_default_provider()
        if not isinstance(provider, NullProvider):
            try:
                raw = provider.complete_json(
                    query_prompt.SYSTEM,
                    query_prompt.build_user_prompt(text, _rule_hints(result)),
                )
            except LLMError as exc:
                logger.info("understand_query: LLM unavailable (%s); using rules only", exc)
                result.warnings.append("llm_unavailable: rule-based result returned")
            else:
                clean = _sanitize_llm(raw, text)
                if _merge(result, clean):
                    result.source = "hybrid"
                    result.confidence = min(0.85, _confidence(result))
    return result


# ------------------------------------------------------------------ helpers
def _coerce_context(context: QueryContext | Mapping[str, Any] | None) -> QueryContext:
    if context is None:
        return QueryContext()
    if isinstance(context, QueryContext):
        return context
    try:
        return QueryContext.model_validate(dict(context))
    except Exception as exc:  # pydantic ValidationError / bad mapping
        raise AIEngineInputError(f"invalid query context: {exc}") from exc


def _to_model(query: str, sig: QuerySignals, warnings: list[str]) -> QueryUnderstanding:
    return QueryUnderstanding(
        original_query=query,
        language=sig.language,  # type: ignore[arg-type]
        intent=sig.intent,  # type: ignore[arg-type]
        product_category=sig.product_category,
        product_subtype=sig.product_subtype,
        sport=sig.sport,
        experience_level=sig.level,
        budget=sig.budget,
        usage=sig.usage,
        terrain=sig.terrain,
        technical_requirements=sig.technical,
        preferences=sig.preferences,
        keywords=sig.keywords,
        confidence=sig.confidence(),
        source="rules",
        warnings=list(warnings),
    )


# Product types whose very choice suggests an experienced user (soft hint only).
_IMPLIES_PROFESSIONAL = {("bike", "road"), ("bike", "mountain")}


def _apply_implied_level(m: QueryUnderstanding) -> None:
    if m.experience_level != ExpertiseState.UNKNOWN:
        return
    if (m.product_category, m.product_subtype) in _IMPLIES_PROFESSIONAL:
        m.implied_level = ExpertiseState.PROFESSIONAL
        m.implied_level_reason = f"{m.product_category}:{m.product_subtype}"


def _confidence(m: QueryUnderstanding) -> float:
    n = sum(
        bool(x)
        for x in (
            m.product_category,
            m.sport,
            m.experience_level != ExpertiseState.UNKNOWN,
            m.budget,
            m.usage,
            m.terrain,
            m.technical_requirements,
            m.preferences,
        )
    )
    return 0.0 if n == 0 else round(min(0.95, 0.25 + 0.15 * n), 2)


def _needs_llm(m: QueryUnderstanding) -> bool:
    return m.confidence < LLM_CONFIDENCE_THRESHOLD or m.language == "unknown" or m.intent == "unknown"


def _rule_hints(m: QueryUnderstanding) -> dict[str, object]:
    return {
        "language": m.language,
        "intent": m.intent,
        "product_category": m.product_category,
        "sport": m.sport,
        "experience_level": m.experience_level.value,
    }


def _fmt(value: float) -> str:
    return format(Decimal(str(value)).normalize(), "f")


def _query_numbers(query: str) -> set[str]:
    numbers = set(number_tokens(query))
    for m in re.finditer(r"\d[\d .,]*\d|\d", query):
        parsed = parse_number(m.group())
        if parsed is not None:
            numbers.add(_fmt(parsed))
    return numbers


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return parse_number(value)
    return None


def _vocab_list(value: Any, allowed: frozenset[str]) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        if isinstance(item, str):
            key = normalize(item).replace(" ", "_")
            if key in allowed and key not in out:
                out.append(key)
    return out


def _sanitize_llm(raw: Any, query: str) -> dict[str, Any]:
    """Keep only LLM values that are valid and grounded in the query text."""
    if not isinstance(raw, dict):
        return {}
    q_norm = normalize(query)
    q_numbers = _query_numbers(query)
    out: dict[str, Any] = {}

    if raw.get("language") in {"fr", "en", "ar"}:
        out["language"] = raw["language"]
    if raw.get("intent") in _INTENTS:
        out["intent"] = raw["intent"]

    category = raw.get("product_category")
    if isinstance(category, str) and normalize(category).replace(" ", "_") in KNOWN_PRODUCT_TYPES:
        out["product_category"] = normalize(category).replace(" ", "_")
    subtype = raw.get("product_subtype")
    if isinstance(subtype, str) and normalize(subtype) in _SUBTYPES:
        out["product_subtype"] = normalize(subtype)

    sport = raw.get("sport")
    if isinstance(sport, str):
        canon = canonical_sport(sport)
        if canon and (canon in KNOWN_SPORTS or canon in q_norm):
            out["sport"] = canon

    if raw.get("experience_level") in {"amateur", "professional"}:
        out["experience_level"] = ExpertiseState(raw["experience_level"])

    budget = raw.get("budget")
    if isinstance(budget, dict):
        values: dict[str, float] = {}
        for key in ("min", "max"):
            number = _as_float(budget.get(key))
            if number is not None and number > 0 and _fmt(number) in q_numbers:
                values[key] = number
        if values:
            currency = budget.get("currency")
            out["budget"] = Budget(
                min=values.get("min"),
                max=values.get("max"),
                currency=currency.upper() if isinstance(currency, str) and currency.upper() in _CURRENCIES else None,
                strict=bool(budget.get("strict")) and "max" in values,
            )

    out["usage"] = _vocab_list(raw.get("usage"), USAGES)
    out["terrain"] = _vocab_list(raw.get("terrain"), TERRAINS)
    out["preferences"] = _vocab_list(raw.get("preferences"), PREFERENCES)

    tech: list[str] = []
    if isinstance(raw.get("technical_requirements"), list):
        for item in raw["technical_requirements"]:
            if not isinstance(item, str) or not item.strip() or len(item) > 40:
                continue
            if number_tokens(item) <= q_numbers:  # every number must come from the query
                tech.append(item.strip().lower())
    out["technical_requirements"] = list(dict.fromkeys(tech))
    return out


def _merge(m: QueryUnderstanding, llm: dict[str, Any]) -> bool:
    """Fill gaps of the rule result with sanitized LLM values. True if changed."""
    changed = False
    if m.language == "unknown" and "language" in llm:
        m.language, changed = llm["language"], True
    if m.intent == "unknown" and "intent" in llm:
        m.intent, changed = llm["intent"], True
    if m.product_category is None and "product_category" in llm:
        m.product_category, changed = llm["product_category"], True
        if m.product_subtype is None and "product_subtype" in llm:
            m.product_subtype = llm["product_subtype"]
    if m.sport is None and "sport" in llm:
        m.sport, changed = llm["sport"], True
    if m.experience_level == ExpertiseState.UNKNOWN and "experience_level" in llm:
        m.experience_level, changed = llm["experience_level"], True
    if m.budget is None and "budget" in llm:
        m.budget, changed = llm["budget"], True
    for attr, key in (
        ("usage", "usage"),
        ("terrain", "terrain"),
        ("preferences", "preferences"),
        ("technical_requirements", "technical_requirements"),
    ):
        current: list[str] = getattr(m, attr)
        for item in llm.get(key, []):
            if item not in current:
                current.append(item)
                changed = True
    return changed
