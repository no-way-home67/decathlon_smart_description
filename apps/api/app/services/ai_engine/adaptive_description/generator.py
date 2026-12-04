"""``generate_adaptive_description``: amateur vs professional product pages."""
from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from ..errors import AIEngineInputError, LLMError
from ..llm.base import LLMProvider
from ..llm.factory import get_default_provider
from ..product_intelligence import analyze_product
from ..prompts import description as prompt
from ..schemas.common import ExpertiseLevel, parse_level
from ..schemas.description import AdaptiveDescription, DescriptionContext
from ..schemas.product import ProductFacts
from ..level_advisor import suggest_level
from ..validators.description import validate_description_payload
from ..validators.grounding import claims_compatibility
from . import templates

logger = logging.getLogger(__name__)

_FIELDS = ("title", "summary", "main_benefits", "technical_highlights", "usage_advice", "maintenance_advice", "audio_summary_text")


def generate_adaptive_description(
    product: ProductFacts | Mapping[str, Any],
    expertise_level: ExpertiseLevel | str | None = None,
    context: DescriptionContext | Mapping[str, Any] | None = None,
    *,
    llm: LLMProvider | None = None,
) -> AdaptiveDescription:
    """Describe ``product`` for an amateur or a professional reader.

    ``expertise_level`` wins; otherwise the profile in ``context`` is used; if
    the level is still unknown the accessible (amateur) text is used and
    ``expertise_level_assumed`` is True.

    Raises:
        AIEngineInputError: invalid product, context or expertise level.
    """
    facts = analyze_product(product)
    ctx = _coerce_context(context)
    level, assumed = _resolve_level(expertise_level, ctx, facts, llm)

    warnings: list[str] = []
    if not facts.benefits and not facts.features:
        warnings.append("limited product data: description is short")
    if level == ExpertiseLevel.PROFESSIONAL and not (facts.spec_groups or facts.specs):
        warnings.append("no technical specifications available in the product data")

    payload: dict[str, Any] | None = None
    generated_by = "template"
    if ctx.use_llm:
        provider = llm if llm is not None else get_default_provider()
        if provider.name != "none":
            payload, problems = _from_llm(provider, facts, level, ctx.language)
            if payload is not None:
                generated_by = "llm"
            else:
                warnings.append("LLM output rejected, template used: " + "; ".join(problems)[:300])
    if payload is None:
        payload = templates.build_description_payload(facts, level, ctx.language)

    return AdaptiveDescription(
        product_id=facts.product_id,
        expertise_level=level,
        expertise_level_assumed=assumed,
        language=ctx.language,
        suggested_sections=templates.suggested_sections(facts, level),
        generated_by=generated_by,  # type: ignore[arg-type]
        warnings=warnings,
        **{k: payload[k] for k in _FIELDS},
    )


def _from_llm(
    provider: LLMProvider, facts: ProductFacts, level: ExpertiseLevel, language: str
) -> tuple[dict[str, Any] | None, list[str]]:
    system = prompt.system_prompt(level, language)
    user = prompt.build_user_prompt(facts, level, language)
    facts_blob = json.dumps(facts.model_dump(mode="json"), ensure_ascii=False)
    problems: list[str] = []
    for attempt in range(2):
        message = user
        if attempt == 1:
            message += "\n\nYour previous answer was rejected: " + "; ".join(problems) + ". Return a corrected JSON object."
        try:
            raw = provider.complete_json(system, message)
        except LLMError as exc:
            return None, [f"LLM unavailable: {exc}"]
        clean, problems = validate_description_payload(raw, level, facts)
        if clean is not None and not claims_compatibility(facts_blob):
            texts = [clean[k] for k in ("title", "summary", "audio_summary_text")]
            texts += [x for k in ("main_benefits", "technical_highlights", "usage_advice", "maintenance_advice") for x in clean[k]]
            if any(claims_compatibility(x) for x in texts):
                clean, problems = None, ["claims compatibility that is not in the product data"]
        if clean is not None:
            return clean, []
    return None, problems


def _resolve_level(
    explicit: ExpertiseLevel | str | None, ctx: DescriptionContext, facts: ProductFacts, llm: LLMProvider | None = None
) -> tuple[ExpertiseLevel, bool]:
    try:
        parsed = parse_level(explicit)
    except ValueError as exc:
        raise AIEngineInputError(f"invalid expertise_level: {explicit!r}") from exc
    if parsed is not None:
        return parsed, False
    sug = suggest_level(facts, ctx.profile, ctx.sport, use_llm=ctx.use_llm, llm=llm)
    return sug.level, sug.assumed


def _coerce_context(context: DescriptionContext | Mapping[str, Any] | None) -> DescriptionContext:
    if context is None:
        return DescriptionContext()
    if isinstance(context, DescriptionContext):
        return context
    try:
        return DescriptionContext.model_validate(context)
    except ValidationError as exc:
        raise AIEngineInputError(f"invalid description context: {exc.error_count()} error(s)") from exc
