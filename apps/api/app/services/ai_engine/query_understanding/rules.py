"""Deterministic query extraction (French / English / Arabic).

This is the reliable baseline of ``understand_query``. It never invents
anything: every extracted value comes from words present in the query.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..schemas.common import ExpertiseState
from ..schemas.query import Budget
from ..textutils import normalize, parse_number
from ..vocab import (
    PREFERENCE_ALIASES,
    TERRAIN_ALIASES,
    TYPE_DEFAULT_SPORT,
    USAGE_ALIASES,
    compile_aliases,
    detect_level,
    detect_product_type,
    detect_sports,
)

# ---------------------------------------------------------------- vocab
_TERRAIN_RES = {k: compile_aliases(v) for k, v in TERRAIN_ALIASES.items()}
_USAGE_RES = {k: compile_aliases(v) for k, v in USAGE_ALIASES.items()}
_PREF_RES = {k: compile_aliases(v) for k, v in PREFERENCE_ALIASES.items()}

# Things bought to go *with* another product (apparel such as socks is not one).
INTENT_ACCESSORY_TYPES = frozenset({
    "helmet", "bike_light", "repair_kit", "pump", "rack", "bike_bag", "bottle", "tennis_balls",
    "overgrip", "spare_part", "lubricant", "bike_tool", "tire",
})

_COMPARE_RE = re.compile(
    r"\b(?:compare|comparer|comparaison|versus|difference (?:between|entre))\b|(?<![a-z])vs\.?(?![a-z])|قارن"
)
_RECOMMEND_RE = re.compile(
    r"\b(?:recommend\w*|recommande\w*|suggest\w*|suggere\w*|conseill\w*|propose\w*|what should i|"
    r"que me conseilles)\b|اقترح|انصح"
)
_ACCESSORY_RE = re.compile(r"\baccessoires?\b|\baccessor(?:y|ies)\b|اكسسوار")

_FR_WORDS = frozenset(
    "je j veux besoin cherche pour des un une le la les et avec moins pas cher tres est mon ma mes "
    "du au aux sur dans qui que quel quelle recherche voudrais adapte".split()
)
_EN_WORDS = frozenset(
    "i need want for the an and with under show looking suitable beginners cheap affordable my is "
    "are to of me that this please".split()
)
_STOPWORDS = _FR_WORDS | _EN_WORDS | frozenset("a de en d l s ai ca il elle on ou si se ne".split())

# ----------------------------------------------------------------- budget
_NUM = r"(?<![\d.,])(\d{1,3}(?:[ .,]\d{3})+(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?)(?!\d)"
_CUR = (
    r"(?:€|\$|eur(?:os?)?|dt|tnd|dinars?|دينار|يورو|usd|dollars?)(?![a-z])"
)
_UNITS = (
    r"kg|km|mm|cm|vitesse|speed|gear|ans?\b|years?|jours?|days?|h\b|heures?|hours?|%|litres?|l\b|"
    r"watts?|w\b|wh\b|mah|pouces|inch|g\b|m\b"
)
_NOT_UNIT = rf"(?!\s*(?:{_UNITS}))"
_CURRENCY_CODES = {
    "€": "EUR", "eur": "EUR", "euro": "EUR", "euros": "EUR", "يورو": "EUR",
    "dt": "TND", "tnd": "TND", "dinar": "TND", "dinars": "TND", "دينار": "TND",
    "$": "USD", "usd": "USD", "dollar": "USD", "dollars": "USD",
}
_RANGE_KW = re.compile(
    rf"(?:entre|between|from|بين)\s*{_NUM}\s*(?:et|and|to|a|-|و)\s*(?P<b>{_NUM})\s*(?P<cur>{_CUR})?{_NOT_UNIT}"
)
_RANGE_CUR = re.compile(rf"{_NUM}\s*(?:-|a|to)\s*(?P<b>{_NUM})\s*(?P<cur>{_CUR})")
_MAX_KW = (
    r"moins de|moins que|pas plus de|pas plus que|au plus|au maximum|maximum|max|jusqu a|jusqu'a|"
    r"inferieur a|under|below|less than|up to|at most|no more than|not more than|within|"
    r"cheaper than|اقل من|اقصى|حتى|<=|<"
)
_MAX_STRICT = re.compile(rf"(?:{_MAX_KW})\s*{_NUM}\s*(?P<cur>{_CUR})?{_NOT_UNIT}")
_BUDGET_KW = re.compile(
    rf"(?:budget|ميزانية|ميزانيتي)\s*(?:de|of|is|max|maximum|:|=)?\s*{_NUM}\s*(?P<cur>{_CUR})?{_NOT_UNIT}"
)
_APPROX = re.compile(
    rf"(?:environ|autour de|around|about|approximately|approx|~|تقريبا)\s*{_NUM}\s*(?P<cur>{_CUR})?{_NOT_UNIT}"
)
_MIN = re.compile(
    rf"(?:au moins|at least|minimum|min|a partir de|starting at|over|above|plus de|اكثر من)\s*{_NUM}\s*(?P<cur>{_CUR})?{_NOT_UNIT}"
)
_CUR_ONLY = re.compile(rf"{_NUM}\s*(?P<cur>{_CUR})")


def _blank(text: str, match: re.Match[str]) -> str:
    return text[: match.start()] + " " * (match.end() - match.start()) + text[match.end() :]


def _code(token: str | None) -> str | None:
    return _CURRENCY_CODES.get(token.lower()) if token else None


def extract_budget(text_norm: str, default_currency: str | None = None) -> Budget | None:
    """Budget from normalized text, or None if the query states no amount."""
    work = text_norm
    lo = hi = None
    strict = approximate = False
    currency: str | None = None

    for rx in (_RANGE_KW, _RANGE_CUR):
        m = rx.search(work)
        if m:
            a, b = parse_number(m.group(1)), parse_number(m.group("b"))
            if a is not None and b is not None:
                lo, hi = sorted((a, b))
                strict = True
                currency = _code(m.group("cur"))
                work = _blank(work, m)
                break

    if hi is None:
        for rx, is_strict, is_approx in ((_MAX_STRICT, True, False), (_BUDGET_KW, True, False), (_APPROX, False, True)):
            m = rx.search(work)
            if m:
                value = parse_number(m.group(1))
                if value is not None:
                    hi, strict, approximate = value, is_strict, is_approx
                    currency = _code(m.group("cur"))
                    work = _blank(work, m)
                    break

    if lo is None:
        m = _MIN.search(work)
        if m:
            value = parse_number(m.group(1))
            if value is not None:
                lo = value
                currency = currency or _code(m.group("cur"))
                work = _blank(work, m)

    if hi is None and lo is None:
        m = _CUR_ONLY.search(work)
        if m:
            value = parse_number(m.group(1))
            if value is not None:
                hi = value
                currency = _code(m.group("cur"))

    if (hi is None and lo is None) or any(v is not None and not (0 < v < 10_000_000) for v in (lo, hi)):
        return None
    return Budget(
        min=lo,
        max=hi,
        currency=currency or default_currency,
        strict=strict,
        approximate=approximate,
    )


# ------------------------------------------------------------- language
def detect_language(raw: str, text_norm: str) -> str:
    """'ar' | 'fr' | 'en' | 'unknown'."""
    letters = [c for c in raw if c.isalpha()]
    if letters:
        arabic = sum(1 for c in letters if "؀" <= c <= "ۿ")
        if arabic / len(letters) > 0.3:
            return "ar"
    tokens = re.findall(r"[a-z]+", text_norm)
    fr = sum(1 for t in tokens if t in _FR_WORDS)
    en = sum(1 for t in tokens if t in _EN_WORDS)
    if fr > en:
        return "fr"
    if en > fr:
        return "en"
    return "unknown"


# ----------------------------------------------------------- tech reqs
def extract_technical(text_norm: str) -> list[str]:
    out: list[str] = []
    for m in re.finditer(r"(?<![\d.,])(\d{1,2})\s*(?:vitesses?|speeds?|gears?)(?![a-z])", text_norm):
        out.append(f"{m.group(1)} speeds")
    hydraulic = bool(re.search(r"hydrauliques?|hydraulic", text_norm))
    disc = bool(re.search(r"disques?(?![a-z])|\bdiscs?\b|\bdisk\b", text_norm))
    if hydraulic and disc:
        out.append("hydraulic disc brakes")
    elif disc:
        out.append("disc brakes")
    if re.search(r"carbone|carbon", text_norm):
        out.append("carbon")
    if re.search(r"aluminium|aluminum", text_norm):
        out.append("aluminium")
    if re.search(r"tubeless", text_norm):
        out.append("tubeless")
    if re.search(r"electriques?|electric|assistance electrique|e bike|ebike|\bvae\b", text_norm):
        out.append("electric assist")
    return list(dict.fromkeys(out))


# ------------------------------------------------------------ signals
@dataclass
class QuerySignals:
    language: str = "unknown"
    intent: str = "unknown"
    product_category: str | None = None
    product_subtype: str | None = None
    sport: str | None = None
    level: ExpertiseState = ExpertiseState.UNKNOWN
    budget: Budget | None = None
    usage: list[str] = field(default_factory=list)
    terrain: list[str] = field(default_factory=list)
    technical: list[str] = field(default_factory=list)
    preferences: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)

    def field_count(self) -> int:
        return sum(
            bool(x)
            for x in (
                self.product_category,
                self.sport,
                self.level != ExpertiseState.UNKNOWN,
                self.budget,
                self.usage,
                self.terrain,
                self.technical,
                self.preferences,
            )
        )

    def confidence(self) -> float:
        n = self.field_count()
        return 0.0 if n == 0 else round(min(0.95, 0.25 + 0.15 * n), 2)


def _matches(table: dict[str, re.Pattern[str]], text_norm: str) -> list[str]:
    return [key for key, rx in table.items() if rx.search(text_norm)]


def extract_signals(
    query: str,
    *,
    default_currency: str | None = None,
    sport_hint: str | None = None,
    expertise_hint: ExpertiseState | None = None,
    language_hint: str | None = None,
) -> QuerySignals:
    """Run all deterministic extractors on ``query``."""
    norm = normalize(query)
    sig = QuerySignals()
    sig.language = language_hint or detect_language(query, norm)

    found_type = detect_product_type(norm)
    if found_type:
        sig.product_category, sig.product_subtype = found_type

    sports = detect_sports(norm)
    if sports:
        sig.sport = sports[0]
    elif sig.product_category in TYPE_DEFAULT_SPORT:
        sig.sport = TYPE_DEFAULT_SPORT[sig.product_category]
    elif sport_hint:
        sig.sport = normalize(sport_hint) or None

    level = detect_level(norm)
    sig.level = ExpertiseState(level)
    if sig.level == ExpertiseState.UNKNOWN and expertise_hint:
        sig.level = expertise_hint

    sig.budget = extract_budget(norm, default_currency)
    sig.terrain = _matches(_TERRAIN_RES, norm)
    sig.usage = _matches(_USAGE_RES, norm)
    sig.preferences = _matches(_PREF_RES, norm)
    sig.technical = extract_technical(norm)

    if _COMPARE_RE.search(norm):
        sig.intent = "comparison"
    elif _RECOMMEND_RE.search(norm):
        sig.intent = "recommendation"
    elif sig.product_category in INTENT_ACCESSORY_TYPES or _ACCESSORY_RE.search(norm):
        sig.intent = "accessory_search"
    elif sig.product_category or sig.sport:
        sig.intent = "product_search"

    tokens = re.findall(r"[a-z؀-ۿ0-9]{3,}", norm)
    sig.keywords = list(dict.fromkeys(t for t in tokens if t not in _STOPWORDS))[:12]
    return sig
