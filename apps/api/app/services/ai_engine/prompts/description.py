"""Prompt for adaptive product descriptions (amateur vs professional)."""
from __future__ import annotations

import json
from typing import Any

from ..schemas.common import ExpertiseLevel
from ..schemas.product import ProductFacts
from ..textutils import truncate

LANGUAGE_NAMES = {"fr": "French", "en": "English", "ar": "Arabic"}

_LEVEL_RULES = {
    ExpertiseLevel.AMATEUR: (
        "AMATEUR mode (recreational users, beginners): simple, accessible language; explain any "
        "technical word in plain terms; highlight practical benefits and why the product is useful; "
        "present only the most important features (at most 4 technical_highlights, in plain words); "
        "give basic usage and maintenance advice; help the reader decide whether to buy."
    ),
    ExpertiseLevel.INTERMEDIATE: (
        "INTERMEDIATE mode (regular practitioners): clear language with light technical vocabulary; "
        "briefly explain jargon in a few words; cover the key practical benefits plus 5-6 important "
        "technical_highlights (with their values) and the maintenance basics."
    ),
    ExpertiseLevel.PROFESSIONAL: (
        "PROFESSIONAL mode (experienced athletes): precise technical wording; list the technical "
        "specifications with their values, materials, components and engineering characteristics; "
        "explain performance advantages; state technical limitations ONLY if documented in the facts; "
        "include detailed maintenance, compatibility and sizing information that is in the facts."
    ),
}


def system_prompt(level: ExpertiseLevel, language: str) -> str:
    return f"""You write product pages for a sports retailer.

Ground rules (violating them makes the answer unusable):
- Use ONLY the verified facts in the JSON provided by the user. Never invent specifications,
  numbers, prices, stock, sizes, variants, materials or compatibility.
- Every number you write must appear in the facts. If a fact is missing, leave it out.
- Do not claim the product is compatible with anything unless the facts say so.
- Plain text only: no markdown, no HTML.
- Write in {LANGUAGE_NAMES.get(language, 'English')}.

{_LEVEL_RULES[level]}

Return exactly ONE JSON object with these keys:
{{
  "title": string (max 100 chars),
  "summary": string (2-3 sentences),
  "main_benefits": [string, ...] (3-6 items),
  "technical_highlights": [string, ...],
  "usage_advice": [string, ...],
  "maintenance_advice": [string, ...],
  "audio_summary_text": string (2-4 short sentences suitable to be read aloud)
}}"""


def compact_facts(facts: ProductFacts, max_chars: int = 9000) -> dict[str, Any]:
    """Subset of the facts sent to the model, shrunk to fit ``max_chars``."""

    def build(feature_chars: int, with_lab_tests: bool) -> dict[str, Any]:
        data: dict[str, Any] = {
            "name": facts.name,
            "brand": facts.brand,
            "product_type": facts.product_type,
            "product_subtype": facts.product_subtype,
            "sport": facts.sport,
            "target_expertise": facts.target_expertise,
            "primary_use": facts.primary_use,
            "catchline": facts.catchline,
            "specs": facts.specs,
            "spec_groups": facts.spec_groups,
            "benefits": [{"label": b.label, "text": b.text} for b in facts.benefits],
            "features": [
                {"title": f.title, "text": truncate(f.text, feature_chars)} for f in facts.features
            ],
            "composition": facts.composition,
            "sizes": facts.sizes,
            "colors": facts.colors,
            "maintenance_advice": facts.maintenance_advice,
            "limitations": facts.limitations,
            "warranty_years": facts.warranty_years,
            "warranty_text": facts.warranty_text,
            "price": facts.price.model_dump(),
            "rating": facts.rating.model_dump(),
            "spare_parts_available": bool(facts.spare_parts_url),
            "user_guide_available": bool(facts.user_guide_url),
        }
        if with_lab_tests and facts.lab_tests:
            data["lab_tests"] = truncate(facts.lab_tests, 400)
        return {k: v for k, v in data.items() if v not in (None, [], {}, "")}

    for feature_chars, lab in ((320, True), (160, True), (80, False), (0, False)):
        data = build(feature_chars, lab)
        if len(json.dumps(data, ensure_ascii=False)) <= max_chars:
            return data
    return data


def build_user_prompt(facts: ProductFacts, level: ExpertiseLevel, language: str) -> str:
    return json.dumps(
        {
            "language": language,
            "expertise_level": level.value,
            "verified_facts": compact_facts(facts),
        },
        ensure_ascii=False,
    )
