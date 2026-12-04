"""``suggest_gear`` / ``advise_cart``: what to add next, and why.

Python decides (rules on the verified product facts + the reader's level); the LLM may only
write a short advice paragraph, which is validated (no HTML, no number absent from the facts or
the totals, no compatibility claim). Suggestions are *categories* (helmet, lights...), never
invented products or prices; the only priced items come from the real catalogue.
"""
from __future__ import annotations

import json
import logging
import re
from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

from pydantic import BaseModel, Field

from ..errors import LLMError
from ..llm.base import LLMProvider
from ..llm.factory import get_default_provider
from ..schemas.common import ExpertiseLevel
from ..schemas.product import ProductFacts
from ..textutils import number_tokens
from ..validators.grounding import claims_compatibility, contains_markup, ungrounded_numbers

logger = logging.getLogger(__name__)

Priority = Literal["essential", "recommended", "optional"]
_ORDER = {"essential": 0, "recommended": 1, "optional": 2}
_MAX_ADVICE = 600


class GearSuggestion(BaseModel):
    id: str
    title: str
    reason: str
    priority: Priority
    for_product: str
    grounded_on: list[str] = Field(default_factory=list, description="Fact lines that justify the suggestion.")


class CartAdvice(BaseModel):
    items_count: int = 0
    subtotal: str = "0"
    currency: str | None = None
    products: list[str] = Field(default_factory=list)
    suggestions: list[GearSuggestion] = Field(default_factory=list)
    advice: str = ""
    advice_source: Literal["template", "llm"] = "template"
    warnings: list[str] = Field(default_factory=list)


# --------------------------------------------------------------- rules
_T = {
    "helmet": ("Casque", "Helmet",
               "La protection la plus importante à vélo. Choisissez-le à votre tour de tête.",
               "The most important protection on a bike. Choose it by your head size."),
    "lights": ("Éclairage avant et arrière", "Front and rear lights",
               "Pour voir et être vu, surtout sur route et en fin de journée.",
               "To see and be seen, especially on roads and at dusk."),
    "lock": ("Antivol", "Lock",
             "Pour garer le vélo en ville ou lors d'une pause.",
             "To park the bike in town or during a stop."),
    "repair": ("Pompe et kit de réparation", "Pump and repair kit",
               "Indispensables pour une crevaison loin de chez soi sur les chemins.",
               "Essential for a puncture far from home on trails."),
    "tubeless": ("Kit tubeless", "Tubeless kit",
                 "Les pneus sont « tubeless ready » : avec un kit adapté, on roule sans chambre à air.",
                 "The tyres are tubeless ready: with the right kit you can ride without inner tubes."),
    "pads": ("Plaquettes de frein de rechange", "Spare brake pads",
             "Pièce d'usure des freins à disque : à choisir selon le modèle de frein indiqué dans la fiche.",
             "Wear part of disc brakes: choose them for the brake model given in the sheet."),
    "bottle": ("Bidon et porte-bidon", "Bottle and cage",
               "Pour s'hydrater pendant les sorties longues.",
               "To drink during long rides."),
    "bags": ("Sacoches de bikepacking", "Bikepacking bags",
             "Pour partir plusieurs jours, en restant sous la charge maximale du vélo.",
             "For multi-day trips, staying under the bike's maximum load."),
    "gloves": ("Gants de vélo", "Cycling gloves",
               "Plus de confort sur les vibrations des chemins et une protection en cas de chute.",
               "More comfort on trail vibrations and protection in a fall."),
    "court_shoes": ("Chaussures de sport de raquette", "Racket-sport shoes",
                    "Des chaussures adaptées aux appuis latéraux complètent ces chaussettes.",
                    "Shoes made for lateral moves go well with these socks."),
    "sportswear": ("Vêtements de sport", "Sportswear",
                   "Une tenue adaptée complète l'équipement pour les disciplines indiquées dans la fiche.",
                   "Suitable sportswear complements the equipment for the disciplines listed in the product sheet."),
    "racket_accessories": ("Accessoires de sports de raquette", "Racket-sport accessories",
                           "Des accessoires de raquette complètent l'équipement pour les disciplines indiquées dans la fiche.",
                           "Racket accessories complement the equipment for the disciplines listed in the product sheet."),
}


def _lines(facts: ProductFacts) -> list[str]:
    out: list[str] = []
    for group, values in (facts.spec_groups or {}).items():
        if group != "maintenance":
            out += [str(v) for v in values]
    out += [f"{b.label}: {b.text}" if b.label else b.text for b in facts.benefits]
    return out


def _find(lines: list[str], pattern: str) -> list[str]:
    rx = re.compile(pattern, re.I)
    out: list[str] = []
    for x in lines:
        if rx.search(x) and x.lower() not in {o.lower() for o in out}:
            out.append(x)
    return out[:2]


def _is_bike(f: ProductFacts) -> bool:
    return f.product_type == "bike" or bool(re.search(r"v[ée]lo|bike", f"{f.name} {f.product_type}", re.I))


def suggest_gear(
    products: Sequence[ProductFacts],
    level: ExpertiseLevel | str | None = None,
    language: str = "fr",
    interests: Sequence[str] = (),
) -> list[GearSuggestion]:
    """Category suggestions for the given products, most important first (deduplicated)."""
    en = language == "en"
    lvl = str(getattr(level, "value", level) or "amateur")
    wants_trip = any(re.search(r"aventur|adventure|bikepack|voyage|travel|long", str(i), re.I) for i in interests)
    seen: dict[str, GearSuggestion] = {}

    def add(key: str, priority: Priority, product: ProductFacts, grounded: list[str] | None = None) -> None:
        fr_t, en_t, fr_r, en_r = _T[key]
        if key in seen:
            return
        seen[key] = GearSuggestion(
            id=key,
            title=en_t if en else fr_t,
            reason=en_r if en else fr_r,
            priority=priority,
            for_product=product.product_id,
            grounded_on=grounded or [],
        )

    for f in products:
        lines = _lines(f)
        if _is_bike(f):
            add("helmet", "essential", f)
            if not _find(lines, r"eclairage|éclairage|dynamo|lights?\b"):  # already fitted: no need to sell it
                add("lights", "essential", f)
            trails = _find(lines, r"gravel|vtt|chemin|mountain|trail")
            add("repair", "recommended" if trails else "optional", f, trails)
            tubeless = _find(lines, r"tubeless")
            if tubeless:
                add("tubeless", "recommended" if lvl != "amateur" else "optional", f, tubeless)
            add("lock", "recommended", f)
            disc = _find(lines, r"frein.*disque|disc brake")
            if disc:
                add("pads", "optional" if lvl == "amateur" else "recommended", f, disc)
            add("bottle", "optional", f, _find(lines, r"cyclotourisme|gravel|touring"))
            add("gloves", "optional", f, trails)
            load = _find(lines, r"charge maximale|capacité de chargement|max(imum)? load")
            if load and (wants_trip or lvl == "professional"):
                add("bags", "optional", f, load)
        elif re.search(r"chaussette|sock", f"{f.name} {f.product_type}", re.I):
            racket = _find(lines, r"tennis|badminton|padel|squash|raquette|racket")
            if racket:
                add("court_shoes", "optional", f, racket)
                add("sportswear", "optional", f, racket)
                add("racket_accessories", "optional", f, racket)
    result = sorted(seen.values(), key=lambda s: _ORDER[s.priority])
    if lvl == "amateur":
        result = [s for s in result if s.priority != "optional"] or result[:3]
    return result


# ---------------------------------------------------------------- cart
def _dec(value: Any) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal(0)


def advise_cart(
    cart_lines: Sequence[Mapping[str, Any]],
    facts_by_id: Mapping[str, ProductFacts],
    level: ExpertiseLevel | str | None = None,
    language: str = "fr",
    interests: Sequence[str] = (),
    *,
    use_llm: bool = True,
    llm: LLMProvider | None = None,
) -> CartAdvice:
    """Totals of the cart + what to add next. Unknown products in the cart are reported, not guessed."""
    warnings: list[str] = []
    total = Decimal(0)
    count = 0
    currency = None
    in_cart: list[ProductFacts] = []
    for line in cart_lines:
        qty = int(line.get("quantity") or 0)
        count += qty
        total += _dec(line.get("line_total", _dec(line.get("unit_price")) * qty))
        currency = currency or line.get("currency")
        f = facts_by_id.get(str(line.get("product_id")))
        if f is None:
            warnings.append(f"unknown product in cart: {line.get('product_id')}")
        elif f not in in_cart:
            in_cart.append(f)
    suggestions = suggest_gear(in_cart, level, language, interests)
    advice = CartAdvice(
        items_count=count,
        subtotal=str(total.quantize(Decimal("0.01"))),
        currency=currency,
        products=[f.product_id for f in in_cart],
        suggestions=suggestions,
        warnings=warnings,
    )
    advice.advice = _template(advice, in_cart, language)
    if use_llm and suggestions:
        text = _llm_advice(advice, in_cart, language, llm)
        if text:
            advice.advice, advice.advice_source = text, "llm"
    return advice


def _template(advice: CartAdvice, products: list[ProductFacts], language: str) -> str:
    if not products:
        return "Votre panier est vide." if language != "en" else "Your cart is empty."
    names = ", ".join(p.name for p in products)
    essentials = [s.title.lower() for s in advice.suggestions if s.priority == "essential"]
    if language == "en":
        base = f"Your cart: {names}."
        return base + (f" Before your first ride, think about: {', '.join(essentials)}." if essentials else "")
    base = f"Votre panier : {names}."
    return base + (f" Avant la première sortie, pensez à : {', '.join(essentials)}." if essentials else "")


_SYSTEM = """You are a sports-shop assistant. Write a short advice paragraph (2-3 sentences) for the shopper's cart.
Rules: use ONLY the products, facts and suggestions given; do not invent products, brands, prices or numbers;
never say an item is compatible with another; plain text, no markup; language: {lang}.
Return exactly ONE JSON object: {{"advice": "<text>"}}"""


def _llm_advice(advice: CartAdvice, products: list[ProductFacts], language: str, llm: LLMProvider | None) -> str | None:
    provider = llm if llm is not None else get_default_provider()
    if provider.name == "none":
        return None
    payload = {
        "cart": [{"name": p.name, "facts": _lines(p)[:12]} for p in products],
        "items_count": advice.items_count,
        "subtotal": advice.subtotal,
        "currency": advice.currency,
        "suggestions": [{"title": s.title, "priority": s.priority, "reason": s.reason} for s in advice.suggestions],
    }
    blob = json.dumps(payload, ensure_ascii=False)
    try:
        raw = provider.complete_json(_SYSTEM.format(lang={"fr": "French", "en": "English", "ar": "Arabic"}.get(language, "French")), blob)
    except LLMError as exc:
        logger.info("cart advice LLM unavailable: %s", exc)
        return None
    text = raw.get("advice") if isinstance(raw, dict) else None
    if not isinstance(text, str):
        return None
    text = text.strip()
    if not text or len(text) > _MAX_ADVICE or contains_markup(text) or claims_compatibility(text):
        return None
    if ungrounded_numbers([text], number_tokens(blob)):
        return None
    return text
