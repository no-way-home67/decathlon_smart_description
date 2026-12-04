"""Deterministic description builders (used without an LLM and as the safe fallback).

Everything written here comes from the verified product facts. Catalogue values
(spec values, benefits...) are quoted as they are in the catalogue.
"""
from __future__ import annotations

from ..schemas.common import ExpertiseLevel
from ..schemas.product import ProductFacts
from ..textutils import clean_line, dedupe, first_sentences, truncate
from ..vocab import sport_label, type_label

_MAX_HIGHLIGHTS = {ExpertiseLevel.AMATEUR: 4, ExpertiseLevel.INTERMEDIATE: 6, ExpertiseLevel.PROFESSIONAL: 10}
_MAX_BENEFITS = {ExpertiseLevel.AMATEUR: 4, ExpertiseLevel.INTERMEDIATE: 5, ExpertiseLevel.PROFESSIONAL: 6}
_ROUNDS = {ExpertiseLevel.AMATEUR: 1, ExpertiseLevel.INTERMEDIATE: 2, ExpertiseLevel.PROFESSIONAL: 50}
_MAX_CARE = {ExpertiseLevel.AMATEUR: 2, ExpertiseLevel.INTERMEDIATE: 3, ExpertiseLevel.PROFESSIONAL: 4}
_ITEM_CHARS = 300

# Which spec groups matter most, per product type.
_GROUP_PRIORITY: dict[str, tuple[str, ...]] = {
    "bike": ("drivetrain", "brakes", "frame_geometry", "tires_wheels", "terrain", "maintenance", "other"),
    "socks": ("material", "comfort", "resistance", "size", "pack_quantity", "sporting_usage"),
}

_FR_LABELS = {"Weight": "Poids", "Sizes": "Tailles", "Composition": "Composition", "Colors": "Coloris"}

_TEXT = {
    "fr": {
        "for_sport": "{type} pour {sport}",
        "warranty": "Garantie : {n} an(s).",
        "spare_parts": "Pièces détachées disponibles via le lien du fabricant.",
        "user_guide": "Un guide d'utilisation est disponible.",
        "limits": "Limite indiquée : {text}",
        "sizes": "Tailles disponibles : {sizes}.",
        "colors": "Coloris : {colors}.",
        "audio_intro": "{name}.",
    },
    "en": {
        "for_sport": "{type} for {sport}",
        "warranty": "Warranty: {n} year(s).",
        "spare_parts": "Spare parts are available through the manufacturer's link.",
        "user_guide": "A user guide is available.",
        "limits": "Stated limit: {text}",
        "sizes": "Sizes: {sizes}.",
        "colors": "Colours: {colors}.",
        "audio_intro": "{name}.",
    },
}


def _t(language: str) -> dict[str, str]:
    return _TEXT["fr" if language == "fr" else "en"]


def _lines(facts: ProductFacts) -> list[tuple[str, str]]:
    """(group, 'Label: value') pairs ordered by relevance for the product type."""
    if not facts.spec_groups and facts.specs:  # thin product data: fall back to the flat specs
        return [("specs", clean_line(f"{k}: {v}")) for k, v in facts.specs.items()]
    order = _GROUP_PRIORITY.get(facts.product_type)
    groups = list(facts.spec_groups)
    if order:
        groups = [g for g in order if g in facts.spec_groups] + [g for g in groups if g not in order]
    return [(g, clean_line(line)) for g in groups for line in facts.spec_groups[g] if clean_line(line)]


def _pick_balanced(lines: list[tuple[str, str]], limit: int, rounds: int) -> list[str]:
    """Round-robin over groups so highlights cover several aspects of the product."""
    by_group: dict[str, list[str]] = {}
    for group, line in lines:
        by_group.setdefault(group, []).append(line)
    picked: list[str] = []
    for _ in range(rounds):
        for group in list(by_group):
            if by_group[group] and len(picked) < limit:
                picked.append(by_group[group].pop(0))
    return dedupe(truncate(p, _ITEM_CHARS) for p in picked)[:limit]


def build_description_payload(facts: ProductFacts, level: ExpertiseLevel, language: str) -> dict[str, object]:
    """Return the description fields (without ids/flags) for ``level``."""
    t = _t(language)
    amateur = level == ExpertiseLevel.AMATEUR
    pro = level == ExpertiseLevel.PROFESSIONAL
    kind = t["for_sport"].format(type=type_label(facts.product_type, language), sport=sport_label(facts.sport, language))
    base_text = first_sentences(facts.catchline or facts.primary_use or facts.description, 3 if pro else 2, 400)
    brand = f" ({facts.brand})" if facts.brand else ""
    if not pro:
        summary = f"{facts.name}{brand}. {base_text}".strip() if base_text else f"{facts.name}{brand}. {kind}."
    else:
        summary = f"{facts.name}{brand} - {kind}. {base_text}".strip()

    benefits = dedupe(
        truncate(clean_line(f"{b.text}"), _ITEM_CHARS) for b in facts.benefits if clean_line(b.text)
    )[: _MAX_BENEFITS[level]]
    if not benefits:
        benefits = dedupe(
            truncate(first_sentences(f.text, 1, 250), _ITEM_CHARS) for f in facts.features if f.text
        )[: _MAX_BENEFITS[level]]

    benefit_blob = " ".join(benefits).lower()
    lines = [
        (g, line)
        for g, line in _lines(facts)
        if g != "maintenance"
        and (pro or line.split(":", 1)[-1].strip().lower() not in benefit_blob)
    ]
    if language == "fr":
        lines = [(g, _FR_LABELS.get(line.split(":", 1)[0], line.split(":", 1)[0]) + ":" + line.split(":", 1)[1]) if ":" in line else (g, line) for g, line in lines]
    highlights = _pick_balanced(
        lines, _MAX_HIGHLIGHTS[level], rounds=_ROUNDS[level]
    )

    usage: list[str] = []
    if facts.primary_use:
        usage.append(truncate(first_sentences(facts.primary_use, 1, 300), _ITEM_CHARS))
    if pro:
        usage += [truncate(f"{t['limits'].format(text=x)}", _ITEM_CHARS) for x in facts.limitations[:3]]
    if facts.sizes:
        usage.append(t["sizes"].format(sizes=", ".join(facts.sizes[:12])))
    if pro and facts.colors:
        usage.append(t["colors"].format(colors=", ".join(facts.colors[:8])))

    care = [truncate(clean_line(x), _ITEM_CHARS) for x in facts.maintenance_advice]
    care = dedupe(c for c in care if c)[: _MAX_CARE[level]]
    if not amateur:
        if facts.warranty_years:
            care.append(t["warranty"].format(n=facts.warranty_years))
    if pro:
        if facts.spare_parts_url:
            care.append(t["spare_parts"])
        if facts.user_guide_url:
            care.append(t["user_guide"])

    audio_parts = [facts.name]
    if base_text:
        audio_parts.append(first_sentences(base_text, 1, 220))
    audio_parts += [truncate(b, 140) for b in benefits[:2]]
    audio = truncate(" ".join(_end(x) for x in audio_parts), 600)

    return {
        "title": truncate(facts.name, 140),
        "summary": truncate(summary, 700),
        "main_benefits": benefits,
        "technical_highlights": highlights,
        "usage_advice": dedupe(usage)[:6],
        "maintenance_advice": care,
        "audio_summary_text": audio,
    }


def _end(text: str) -> str:
    text = text.strip()
    return text if text.endswith((".", "!", "?")) else text + "."


def suggested_sections(facts: ProductFacts, level: ExpertiseLevel) -> list[str]:
    """Deterministic UI sections to show, in order, for the given level."""
    if level == ExpertiseLevel.AMATEUR:
        sections = ["summary", "main_benefits", "key_points", "usage_advice"]
        if facts.maintenance_advice:
            sections.append("maintenance_advice")
        return sections
    if level == ExpertiseLevel.INTERMEDIATE:
        sections = ["summary", "main_benefits", "technical_highlights", "usage_advice"]
        if facts.maintenance_advice or facts.warranty_years:
            sections.append("maintenance_advice")
        return sections
    sections = ["summary", "technical_highlights", "main_benefits"]
    if facts.sizes or facts.compat_tokens:
        sections.append("sizing_and_compatibility")
    sections.append("usage_advice")
    if facts.maintenance_advice or facts.spare_parts_url or facts.warranty_years:
        sections.append("maintenance_and_spare_parts")
    return sections
