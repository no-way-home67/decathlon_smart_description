"""``select_relevant_reviews``: show the customer reviews that matter to *this* user.

Selection is deterministic. The LLM (optional) only writes a short summary of
the reviews that were already selected, and its text is checked against them.
"""
from __future__ import annotations

import json
import logging
import math
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from typing import Any

from pydantic import ValidationError

from ..errors import AIEngineInputError, LLMError
from ..llm.base import LLMProvider
from ..llm.factory import get_default_provider
from ..product_intelligence import analyze_product
from ..prompts import reviews as prompt
from ..schemas.common import ExpertiseState
from ..schemas.product import ProductFacts
from ..schemas.profile import SportProfile
from ..schemas.reviews import PartReviewStat, ReviewContext, ReviewItem, ReviewSelection, SelectedReview
from ..sport_dna import resolve_expertise
from ..textutils import normalize, number_tokens
from ..validators.grounding import contains_markup, ungrounded_numbers
from ..vocab import canonical_sport

logger = logging.getLogger(__name__)

WEIGHTS = {"keywords": 0.40, "peer": 0.20, "helpful": 0.15, "verified": 0.10, "recency": 0.10, "length": 0.05}
_WORD_RE = re.compile(r"[a-z0-9؀-ۿ]{3,}")
_MAX_SUMMARY_CHARS = 450

# Topic detection (normalized substrings, FR/EN). Used for filter chips and interest matching.
THEMES: dict[str, tuple[str, ...]] = {
    "comfort": ("confort", "comfort", "souple", "ergonom", "agreable", "doux", "mou"),
    "brakes": ("frein", "brake", "freinage"),
    "size_fit": ("taille", "pointure", "size", "fit", "grand", "petit", "serre", "ajuste"),
    "durability": ("solide", "durable", "resist", "usure", "trou", "tient", "robust", "lavage", "lavages"),
    "value": ("prix", "rapport qualite", "value", "cher", "budget", "promo"),
    "weight": ("lourd", "leger", "poids", "light", "heavy"),
    "gears": ("vitesse", "transmission", "gear", "derailleur", "cassette"),
    "tires_grip": ("pneu", "tyre", "tire", "adherence", "grip", "crevaison"),
    "assembly": ("montage", "assemblage", "livraison", "assembly", "delivery"),
    "adventure": ("aventure", "adventure", "bikepacking", "voyage", "longue distance", "long distance", "chemin"),
}
# Bike part detection (ids match the front-end PARTS). Only parts explicitly named in the text count.
PART_TERMS: dict[str, tuple[str, ...]] = {
    "frame": ("cadre", "frame"),
    "saddle": ("selle", "saddle"),
    "tires": ("pneu", "tyre", "tire", "crevaison"),
    "wheels": ("roue", "wheel", "jante"),
    "brakes": ("frein", "brake", "freinage", "etrier"),
    "rotors": ("disque", "rotor"),
    "cassette": ("cassette", "pignon"),
    "derailleur": ("derailleur", "transmission", "vitesse", "gear"),
    "chain": ("chaine", "chain"),
    "crankset": ("pedalier", "crankset"),
    "fork": ("fourche", "fork"),
    "suspension": ("suspension", "amortisseur"),
    "cockpit": ("guidon", "potence", "handlebar", "poignee"),
    "levers": ("levier", "manette", "shifter"),
}
_PART_EXACT = frozenset({"tire", "gear"})
_MAX_PART_REVIEWS = 3

# Words from the user's profile (goals/interests) that should match review wording.
_SYNONYMS: dict[str, tuple[str, ...]] = {
    "adventure": ("aventure", "adventure", "bikepacking", "voyage", "chemin"),
    "fitness": ("forme", "fitness", "entrainement", "training", "sortie"),
    "commute": ("travail", "ville", "commute", "quotidien"),
    "comfort": ("confort", "comfort"),
    "confort": ("confort", "comfort"),
}
_MAX_INPUT_REVIEWS = 2000


def select_relevant_reviews(
    product: ProductFacts | Mapping[str, Any],
    reviews: Sequence[ReviewItem | Mapping[str, Any]],
    profile: SportProfile | Mapping[str, Any] | None = None,
    context: ReviewContext | Mapping[str, Any] | None = None,
    *,
    llm: LLMProvider | None = None,
    now: datetime | None = None,
) -> ReviewSelection:
    """Pick up to ``context.max_reviews`` reviews most relevant to the user.

    Raises:
        AIEngineInputError: invalid product, profile or context.
    """
    facts = analyze_product(product)
    ctx = _coerce(ReviewContext, context, "review context")
    prof = _coerce(SportProfile, profile, "sport profile") if profile is not None else None
    now = now or datetime.now(UTC)

    warnings: list[str] = []
    items = _parse(reviews, facts.product_id, warnings)
    sel = ReviewSelection(
        product_id=facts.product_id,
        considered=len(items),
        product_rating_average=facts.rating.average,
        product_rating_count=facts.rating.count,
        warnings=warnings,
    )
    if not items:
        sel.warnings.append("no reviews available for this product")
        return sel

    keywords = _keywords(prof, ctx)
    sport = facts.sport
    user_level = resolve_expertise(prof, sport).level if prof else ExpertiseState.UNKNOWN
    sel.personalized = bool(keywords) or user_level != ExpertiseState.UNKNOWN
    sel.average_rating_considered = round(sum(r.rating for r in items) / len(items), 2)
    for item in items:
        for theme in _themes(item):
            sel.theme_counts[theme] = sel.theme_counts.get(theme, 0) + 1
    sel.theme_counts = dict(sorted(sel.theme_counts.items(), key=lambda kv: (-kv[1], kv[0])))

    ranked: list[SelectedReview] = []
    for item in items:
        score, matched = _score(item, keywords, user_level, sport, now)
        ranked.append(
            SelectedReview(
                review=item, relevance=round(score, 3), matched_on=matched, themes=_themes(item),
                stance=_stance(item.rating), parts=_parts(item),
            )
        )
    ranked.sort(key=lambda s: (-s.relevance, s.review.review_id))
    sel.part_stats = _part_stats(ranked)

    chosen = _balanced(ranked, ctx.max_reviews)
    sel.selected = chosen
    if any(s.review.source == "MOCK" for s in chosen):
        sel.warnings.append("some selected reviews are MOCK data, not real customer reviews")

    sel.summary, sel.summary_source = _summary(facts, sel, keywords, ctx, llm)
    return sel


def _parse(reviews: Sequence[ReviewItem | Mapping[str, Any]], product_id: str, warnings: list[str]) -> list[ReviewItem]:
    items: list[ReviewItem] = []
    seen: set[str] = set()
    invalid = 0
    for raw in list(reviews)[:_MAX_INPUT_REVIEWS]:
        try:
            item = raw if isinstance(raw, ReviewItem) else ReviewItem.model_validate(raw)
        except ValidationError:
            invalid += 1
            continue
        if item.product_id and item.product_id != product_id:
            continue
        if item.review_id in seen:
            continue
        seen.add(item.review_id)
        items.append(item)
    if invalid:
        warnings.append(f"{invalid} invalid review(s) ignored")
    return items


def _keywords(profile: SportProfile | None, ctx: ReviewContext) -> list[str]:
    words: list[str] = list(ctx.keywords)
    if profile is not None:
        words += profile.preferences.interests
        if profile.consent.personalization:
            words += profile.observed.recent_searches[:3]
    out: list[str] = []
    for word in words:
        out += _WORD_RE.findall(normalize(word))
    for word in list(out):
        out += list(_SYNONYMS.get(word, ()))
    return list(dict.fromkeys(out))[:40]


def _themes(item: ReviewItem) -> list[str]:
    haystack = normalize(" ".join([item.title or "", item.text]))
    tokens = _WORD_RE.findall(haystack)
    return [name for name, stems in THEMES.items() if any(_stem_hit(stem, haystack, tokens) for stem in stems)]


def _parts(item: ReviewItem) -> list[str]:
    haystack = normalize(" ".join([item.title or "", item.text]))
    tokens = _WORD_RE.findall(haystack)
    return [
        name for name, stems in PART_TERMS.items()
        if any((stem in tokens) if stem in _PART_EXACT else any(t.startswith(stem) for t in tokens) for stem in stems)
    ]


def _part_stats(ranked: list[SelectedReview]) -> dict[str, PartReviewStat]:
    stats: dict[str, PartReviewStat] = {}
    for entry in sorted(ranked, key=lambda s: (-s.review.helpful_count, s.review.review_id)):
        for part in entry.parts:
            st = stats.setdefault(part, PartReviewStat())
            st.count += 1
            setattr(st, entry.stance, getattr(st, entry.stance) + 1)
            if len(st.reviews) < _MAX_PART_REVIEWS:
                st.reviews.append(entry)
    return dict(sorted(stats.items(), key=lambda kv: (-kv[1].count, kv[0])))


_EXACT_STEMS = frozenset({"fit", "size", "trou", "tient", "mou", "tire", "doux", "light", "grand", "petit", "prix"})


def _stem_hit(stem: str, haystack: str, tokens: list[str]) -> bool:
    if " " in stem:
        return stem in haystack
    if stem in _EXACT_STEMS:
        return stem in tokens
    return any(t.startswith(stem) for t in tokens)


def _score(item: ReviewItem, keywords: list[str], user_level: ExpertiseState, sport: str | None, now: datetime) -> tuple[float, list[str]]:
    haystack = normalize(" ".join([item.title or "", item.text, " ".join(item.tags)]))
    tokens = set(_WORD_RE.findall(haystack))
    matched = [k for k in keywords if k in tokens or (len(k) >= 5 and k in haystack)]
    kw = min(1.0, len(matched) / 3) if keywords else 0.0

    peer = 0.0
    if user_level != ExpertiseState.UNKNOWN and item.reviewer_level not in (None, ExpertiseState.UNKNOWN):
        if item.reviewer_level == user_level:
            peer += 0.5
        elif ExpertiseState.INTERMEDIATE in (user_level, item.reviewer_level):
            peer += 0.25
    if sport and item.reviewer_sport and canonical_sport(item.reviewer_sport) == sport:
        peer += 0.5

    helpful = min(1.0, math.log1p(item.helpful_count) / math.log1p(20))
    verified = 1.0 if item.verified_purchase else 0.0
    if item.date is None:
        recency = 0.3
    else:
        date = item.date if item.date.tzinfo else item.date.replace(tzinfo=UTC)
        recency = math.exp(-max(0.0, (now - date).days) / 365)
    length = min(1.0, len(item.text) / 200)

    parts = {"keywords": kw, "peer": peer, "helpful": helpful, "verified": verified, "recency": recency, "length": length}
    return sum(WEIGHTS[k] * v for k, v in parts.items()), matched


def _stance(rating: float) -> str:
    return "positive" if rating >= 4 else "neutral" if rating >= 3 else "critical"


def _balanced(ranked: list[SelectedReview], limit: int) -> list[SelectedReview]:
    """Top ``limit`` by relevance, keeping one non-positive review when one exists (honest picture)."""
    chosen = ranked[:limit]
    if limit >= 3 and chosen and all(s.stance == "positive" for s in chosen):
        rest = [s for s in ranked[limit:] if s.stance != "positive"]
        if rest:
            chosen = chosen[:-1] + [rest[0]]
    return chosen


def _summary(
    facts: ProductFacts, sel: ReviewSelection, keywords: list[str], ctx: ReviewContext, llm: LLMProvider | None
) -> tuple[str, str]:
    template = _template_summary(sel, ctx.language)
    if not ctx.use_llm:
        return template, "template"
    provider = llm if llm is not None else get_default_provider()
    if provider.name == "none":
        return template, "template"
    stats = {
        "selected_count": len(sel.selected),
        "average_rating_selected": round(sum(s.review.rating for s in sel.selected) / len(sel.selected), 2),
        "product_rating_average": sel.product_rating_average,
        "product_rating_count": sel.product_rating_count,
    }
    reviews = [{"rating": s.review.rating, "title": s.review.title, "text": s.review.text} for s in sel.selected]
    try:
        raw = provider.complete_json(prompt.system_prompt(ctx.language), prompt.build_user_prompt(facts.name, reviews, stats, keywords[:8]))
    except LLMError as exc:
        logger.info("review summary skipped: %s", exc)
        return template, "template"
    text = raw.get("summary") if isinstance(raw, dict) else None
    if not isinstance(text, str) or not text.strip() or len(text.strip()) > _MAX_SUMMARY_CHARS or contains_markup(text):
        return template, "template"
    allowed = number_tokens(json.dumps(stats) + " " + " ".join(f"{r['title']} {r['text']}" for r in reviews)) | number_tokens(template)
    if ungrounded_numbers([text], allowed):
        return template, "template"
    return text.strip(), "llm"


def _template_summary(sel: ReviewSelection, language: str) -> str:
    fr = language == "fr"
    n = len(sel.selected)
    pos = sum(1 for s in sel.selected if s.stance == "positive")
    crit = sum(1 for s in sel.selected if s.stance != "positive")
    avg = round(sum(s.review.rating for s in sel.selected) / n, 1)
    topics = list(dict.fromkeys(m for s in sel.selected for m in s.matched_on))[:4]
    if fr:
        text = f"{n} avis sélectionnés (note moyenne {avg:g}/5) : {pos} positif(s), {crit} nuancé(s) ou critique(s)."
        if topics:
            text += f" Sujets qui vous intéressent : {', '.join(topics)}."
    else:
        text = f"{n} selected reviews (average {avg:g}/5): {pos} positive, {crit} mixed or critical."
        if topics:
            text += f" Topics matching your interests: {', '.join(topics)}."
    return text


def _coerce(model: Any, value: Any, label: str) -> Any:
    if value is None:
        return model()
    if isinstance(value, model):
        return value
    try:
        return model.model_validate(value)
    except ValidationError as exc:
        raise AIEngineInputError(f"invalid {label}: {exc.error_count()} error(s)") from exc
