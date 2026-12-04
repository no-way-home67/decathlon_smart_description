"""``suggest_level``: the engine picks the reading level by itself.

Rules gather the evidence (explicit choice, inferred profile, product
complexity, hints). The LLM, when available, weighs that evidence and picks the
level with short reasons. Its answer is validated: the level must be one of the
three known levels and may not contradict a strong explicit signal, otherwise
the rules' level is used. The user is never labelled: the UI only adapts.
"""
from __future__ import annotations

import json
import logging
import re
from collections.abc import Mapping
from typing import Any, Literal

from pydantic import BaseModel, Field

from ..errors import LLMError
from ..llm.base import LLMProvider
from ..llm.factory import get_default_provider
from ..schemas.common import ExpertiseLevel, ExpertiseState, parse_level
from ..schemas.product import ProductFacts
from ..schemas.profile import SportProfile
from ..sport_dna import resolve_expertise

logger = logging.getLogger(__name__)

_ORDER = [ExpertiseLevel.AMATEUR, ExpertiseLevel.INTERMEDIATE, ExpertiseLevel.PROFESSIONAL]
_STRONG = 0.7


class LevelSuggestion(BaseModel):
    level: ExpertiseLevel
    confidence: float = Field(ge=0, le=1)
    source: Literal["user_selected", "rules", "llm", "default"]
    assumed: bool = Field(default=False, description="True when nothing was known (default amateur).")
    reasons: list[str] = Field(default_factory=list)


def suggest_level(
    product: ProductFacts,
    profile: SportProfile | None = None,
    sport: str | None = None,
    hints: Mapping[str, Any] | None = None,
    *,
    use_llm: bool = True,
    llm: LLMProvider | None = None,
) -> LevelSuggestion:
    """Suggest amateur / intermediate / professional for this user and product.

    ``hints`` may contain ``query_level`` (level implied by a search query) and
    ``goals`` (list of strings such as "competition").
    """
    hints = dict(hints or {})
    rules = _rules(product, profile, sport or product.sport, hints)
    if rules.source == "user_selected" or rules.confidence >= _STRONG or not use_llm:
        return rules
    provider = llm if llm is not None else get_default_provider()
    if provider.name == "none":
        return rules
    try:
        raw = provider.complete_json(_SYSTEM, _user_prompt(product, rules, hints))
    except LLMError as exc:
        logger.info("level LLM unavailable: %s", exc)
        return rules
    return _validate(raw, rules)


def _rules(product: ProductFacts, profile: SportProfile | None, sport: str | None, hints: dict) -> LevelSuggestion:
    resolved = resolve_expertise(profile, sport)
    if resolved.level != ExpertiseState.UNKNOWN:
        lvl = ExpertiseLevel(resolved.level.value)
        src = "user_selected" if resolved.source == "user_selected" else "rules"
        why = "level chosen by the user" if src == "user_selected" else "level inferred from past activity"
        return LevelSuggestion(level=lvl, confidence=max(resolved.confidence, 0.5), source=src, reasons=[why])
    try:
        q = parse_level(hints.get("query_level"))
    except ValueError:
        q = None
    if q is not None:
        return LevelSuggestion(level=q, confidence=0.6, source="rules", reasons=["implied by the search"])
    goals = " ".join(str(g).lower() for g in hints.get("goals") or [])
    if re.search(r"compet|course|race|perform", goals):
        return LevelSuggestion(
            level=ExpertiseLevel.INTERMEDIATE, confidence=0.4, source="rules", reasons=["goals suggest regular practice"]
        )
    return LevelSuggestion(
        level=ExpertiseLevel.AMATEUR, confidence=0.0, source="default", assumed=True,
        reasons=["nothing known about the user: accessible default"],
    )


def _validate(raw: dict[str, Any], rules: LevelSuggestion) -> LevelSuggestion:
    try:
        level = parse_level(raw.get("level"))
    except (ValueError, AttributeError):
        level = None
    if level is None:
        return rules
    # A strong signal cannot be overruled by more than one step.
    if rules.confidence >= _STRONG and abs(_ORDER.index(level) - _ORDER.index(rules.level)) > 1:
        return rules
    reasons = [
        re.sub(r"<[^>]*>", "", str(r)).strip()[:160] for r in (raw.get("reasons") or []) if str(r).strip()
    ][:3]
    try:
        conf = float(raw.get("confidence", 0.5))
    except (TypeError, ValueError):
        conf = 0.5
    return LevelSuggestion(
        level=level, confidence=max(0.0, min(1.0, conf)), source="llm",
        assumed=level == rules.level and rules.assumed, reasons=reasons or rules.reasons,
    )


_SYSTEM = """You choose the reading level of a sports product page for a shopper.
Levels: "amateur" (simple words), "intermediate" (some technical detail), "professional" (full specs).
Use ONLY the evidence given. If evidence is weak or missing, choose "amateur".
Never mention the level to the shopper; reasons are for logs.
Return ONE JSON object: {"level": "amateur"|"intermediate"|"professional", "confidence": 0..1, "reasons": [max 3 short strings]}"""


def _user_prompt(product: ProductFacts, rules: LevelSuggestion, hints: dict) -> str:
    evidence = {
        "product": {"name": product.name, "sport": product.sport, "n_specs": len(product.specs)},
        "rules_level": rules.level.value,
        "rules_confidence": rules.confidence,
        "rules_reasons": rules.reasons,
        "hints": {k: v for k, v in hints.items() if k in ("query_level", "goals")},
    }
    return json.dumps(evidence, ensure_ascii=False)
