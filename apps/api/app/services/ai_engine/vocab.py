"""Controlled vocabularies (sports, product types, levels) in FR / EN / AR.

Pure data + tiny matching helpers: no business logic and no schema imports,
so every module can use it without circular dependencies.
"""
from __future__ import annotations

import re
from collections.abc import Iterable

from .textutils import normalize

_ARABIC_RE = re.compile(r"[؀-ۿ]")


def compile_aliases(aliases: Iterable[str]) -> re.Pattern[str]:
    """Compile aliases into one regex matching whole words (with plurals)."""
    parts: list[str] = []
    for alias in aliases:
        n = normalize(alias)
        if not n:
            continue
        esc = re.escape(n).replace(r"\ ", r"[ ]+")
        if _ARABIC_RE.search(n):
            parts.append(
                rf"(?<![؀-ۿ])(?:ال|لل|ب|ل|و)?{esc}"
                rf"(?:ات|ين|ون|يه|ي|ه)?(?![؀-ۿ])"
            )
        else:
            parts.append(rf"(?<![a-z0-9]){esc}(?:s|x|es)?(?![a-z0-9])")
    return re.compile("|".join(parts)) if parts else re.compile(r"(?!x)x")


# ----------------------------------------------------------------- sports
SPORT_ALIASES: dict[str, list[str]] = {
    "cycling": [
        "velo", "cyclisme", "cyclotourisme", "gravel", "vtt", "mtb", "bike", "bicycle",
        "cycling", "mountain bike", "bikepacking", "road bike", "velo de route",
        "دراجة", "دراجات",
        "ركوب الدراجات",
    ],
    "tennis": ["tennis", "تنس"],
    "padel": ["padel", "بادل"],
    "badminton": ["badminton", "بادمنتون"],
    "squash": ["squash", "سكواش"],
    "running": ["course a pied", "running", "jogging", "courir", "ركض", "جري"],
    "football": ["football", "soccer", "كرة القدم"],
    "basketball": ["basketball", "basket ball", "كرة السلة"],
    "swimming": ["natation", "nage", "swimming", "swim", "سباحة"],
    "hiking": ["randonnee", "rando", "hiking", "trekking"],
    "fitness": ["fitness", "musculation", "gym", "crossfit"],
    "yoga": ["yoga", "يوغا"],
    "skiing": ["ski", "skiing", "سكي"],
}
_SPORT_RES = {sport: compile_aliases(a) for sport, a in SPORT_ALIASES.items()}
KNOWN_SPORTS = frozenset(SPORT_ALIASES)


def detect_sports(text_norm: str) -> list[str]:
    """Canonical sports mentioned in already-normalized text, in text order."""
    hits: list[tuple[int, str]] = []
    for sport, rx in _SPORT_RES.items():
        m = rx.search(text_norm)
        if m:
            hits.append((m.start(), sport))
    return [sport for _, sport in sorted(hits)]


def canonical_sport(label: str | None) -> str | None:
    """Map any sport label to a canonical sport (or its normalized form)."""
    n = normalize(label)
    if not n:
        return None
    found = detect_sports(n)
    return found[0] if found else n


# ---------------------------------------------------------- product types
# (type, subtype, aliases). Order matters: first matching rule wins, so
# accessories come before bikes ("casque velo" -> helmet, not bike).
PRODUCT_TYPE_RULES: list[tuple[str, str | None, list[str]]] = [
    ("helmet", None, ["casque", "helmet", "خوذة"]),
    ("bike_light", None, [
        "eclairage", "lumiere", "feu avant", "feu arriere", "lampe velo", "phare velo",
        "bike light", "bicycle light", "front light", "rear light", "headlight", "tail light",
        "اضاءة",
    ]),
    ("repair_kit", None, [
        "kit de reparation", "kit reparation", "kit crevaison", "rustine",
        "repair kit", "puncture kit", "tire repair", "tyre repair",
    ]),
    ("pump", None, ["pompe", "pump", "مضخة"]),
    ("rack", None, ["porte bagage", "porte bagages", "rack", "luggage rack"]),
    ("bike_bag", None, [
        "sacoche", "bike bag", "saddle bag", "frame bag", "handlebar bag",
        "bikepacking bag", "pannier",
    ]),
    ("gloves", None, ["gant", "glove", "قفاز"]),
    ("bottle", None, ["gourde", "bidon", "water bottle", "bottle", "hydratation", "hydration"]),
    ("socks", None, ["chaussette", "sock", "جوارب"]),
    ("shoes", None, ["chaussure", "shoe", "sneaker", "حذاء"]),
    ("shorts", None, ["cuissard", "shorts", "short de"]),
    ("jersey", None, ["maillot", "jersey"]),
    ("tennis_balls", None, ["balle de tennis", "balles de tennis", "tennis ball"]),
    ("tennis_racket", None, ["raquette de tennis", "tennis racket", "tennis racquet"]),
    ("overgrip", None, ["surgrip", "overgrip"]),
    ("racket", None, ["raquette", "racket", "racquet", "مضرب"]),
    ("spare_part", None, ["piece detachee", "pieces detachees", "spare part", "derailleur hanger"]),
    ("lubricant", None, ["lubrifiant", "huile de chaine", "chain lube", "lubricant"]),
    ("bike_tool", None, ["outil velo", "bike tool", "multi outil", "multitool", "multi tool"]),
    ("tire", None, ["pneu", "tire", "tyre"]),
    ("bike", "electric", ["velo electrique", "e bike", "ebike", "vae", "electric bike"]),
    ("bike", "mountain", [
        "vtt", "mtb", "mountain bike", "mountainbike", "velo de montagne",
        "دراجة جبلية",
    ]),
    ("bike", "road", [
        "velo de route", "velo route", "road bike", "velo de course", "velo course",
        "velo de competition", "racing bike",
    ]),
    ("bike", "gravel", ["gravel"]),
    ("bike", "city", ["velo de ville", "velo ville", "velo urbain", "city bike", "velo hollandais"]),
    ("bike", "trekking", ["vtc", "velo tout chemin", "trekking bike", "hybrid bike"]),
    ("bike", None, ["velo", "bike", "bicycle", "دراجة", "دراجات"]),
]
_TYPE_RES = [(t, s, compile_aliases(a)) for t, s, a in PRODUCT_TYPE_RULES]
KNOWN_PRODUCT_TYPES = frozenset(t for t, _, _ in PRODUCT_TYPE_RULES)

# Accessories/parts whose fit depends on technical details: they are only
# recommended when compatibility is backed by data.
TECHNICAL_TYPES = frozenset({"pump", "bike_bag", "rack", "spare_part", "tire"})

ACCESSORY_TYPES = frozenset({
    "helmet", "bike_light", "repair_kit", "pump", "rack", "bike_bag", "gloves", "bottle",
    "socks", "shoes", "shorts", "jersey", "tennis_balls", "overgrip", "spare_part",
    "lubricant", "bike_tool", "tire",
})

TYPE_DEFAULT_SPORT: dict[str, str] = {
    "bike": "cycling", "bike_light": "cycling", "bike_bag": "cycling", "rack": "cycling",
    "bike_tool": "cycling", "tennis_racket": "tennis", "tennis_balls": "tennis",
    "overgrip": "tennis",
}

TYPE_LABELS: dict[str, dict[str, str]] = {
    "bike": {"fr": "vélo", "en": "bike"},
    "socks": {"fr": "chaussettes", "en": "socks"},
    "helmet": {"fr": "casque", "en": "helmet"},
    "bike_light": {"fr": "éclairage vélo", "en": "bike light"},
    "repair_kit": {"fr": "kit de réparation", "en": "repair kit"},
    "pump": {"fr": "pompe", "en": "pump"},
    "rack": {"fr": "porte-bagages", "en": "luggage rack"},
    "bike_bag": {"fr": "sacoche", "en": "bike bag"},
    "gloves": {"fr": "gants", "en": "gloves"},
    "bottle": {"fr": "gourde", "en": "water bottle"},
    "shoes": {"fr": "chaussures", "en": "shoes"},
    "shorts": {"fr": "short", "en": "shorts"},
    "jersey": {"fr": "maillot", "en": "jersey"},
    "tennis_racket": {"fr": "raquette de tennis", "en": "tennis racket"},
    "tennis_balls": {"fr": "balles de tennis", "en": "tennis balls"},
    "overgrip": {"fr": "surgrip", "en": "overgrip"},
    "racket": {"fr": "raquette", "en": "racket"},
    "spare_part": {"fr": "pièce détachée", "en": "spare part"},
    "lubricant": {"fr": "lubrifiant", "en": "lubricant"},
    "bike_tool": {"fr": "outil vélo", "en": "bike tool"},
    "tire": {"fr": "pneu", "en": "tire"},
    "generic": {"fr": "produit", "en": "product"},
}

SPORT_LABELS: dict[str, dict[str, str]] = {
    "cycling": {"fr": "le cyclisme", "en": "cycling"},
    "tennis": {"fr": "le tennis", "en": "tennis"},
    "padel": {"fr": "le padel", "en": "padel"},
    "badminton": {"fr": "le badminton", "en": "badminton"},
    "squash": {"fr": "le squash", "en": "squash"},
    "running": {"fr": "la course à pied", "en": "running"},
    "football": {"fr": "le football", "en": "football"},
    "basketball": {"fr": "le basketball", "en": "basketball"},
    "swimming": {"fr": "la natation", "en": "swimming"},
    "hiking": {"fr": "la randonnée", "en": "hiking"},
    "fitness": {"fr": "le fitness", "en": "fitness"},
    "yoga": {"fr": "le yoga", "en": "yoga"},
    "skiing": {"fr": "le ski", "en": "skiing"},
}


def detect_product_type(text_norm: str) -> tuple[str, str | None] | None:
    """(type, subtype) for already-normalized text, or None if unknown."""
    for ptype, subtype, rx in _TYPE_RES:
        if rx.search(text_norm):
            return ptype, subtype
    return None


def type_label(ptype: str, language: str = "en") -> str:
    labels = TYPE_LABELS.get(ptype) or TYPE_LABELS["generic"]
    return labels.get("fr" if language == "fr" else "en", labels["en"])


def sport_label(sport: str | None, language: str = "en") -> str:
    if not sport:
        return "le sport" if language == "fr" else "your sport"
    labels = SPORT_LABELS.get(sport)
    if labels:
        return labels["fr" if language == "fr" else "en"]
    return sport


# ------------------------------------------------------------ expertise
_BEGINNER_RE = compile_aliases([
    "debutant", "beginner", "novice", "commencer", "je commence", "just starting",
    "starting out", "premier velo", "first bike", "first time", "amateur", "loisir",
    "recreational", "casual", "occasional", "occasionnel",
    "مبتدئ", "هاوي",
])
_ADVANCED_RE = compile_aliases([
    "confirme", "expert", "advanced", "professionnel", "professional", "pro",
    "competition", "experienced", "experimente", "racing", "racer", "high performance",
    "haute performance", "محترف", "متقدم",
])


def detect_level(text_norm: str) -> str:
    """'amateur' | 'professional' | 'unknown' from normalized text."""
    beginner = bool(_BEGINNER_RE.search(text_norm))
    advanced = bool(_ADVANCED_RE.search(text_norm))
    if beginner and not advanced:
        return "amateur"
    if advanced and not beginner:
        return "professional"
    return "unknown"


# ------------------------------------------------- query vocabularies
TERRAIN_ALIASES: dict[str, list[str]] = {
    "road": ["route", "road", "asphalt", "bitume", "طريق", "طرق"],
    "gravel": ["gravel", "gravier"],
    "mountain": ["montagne", "mountain", "vtt", "mtb", "جبل"],
    "trail": ["trail", "sentier", "singletrack"],
    "city": ["ville", "urbain", "city", "urban", "مدينة"],
    "off_road": ["off road", "offroad", "tout terrain", "chemin", "dirt"],
    "indoor": ["indoor", "en salle", "interieur"],
}
USAGE_ALIASES: dict[str, list[str]] = {
    "long_distance": [
        "longue distance", "longues distances", "long distance", "long distances",
        "endurance", "multi day", "مسافات طويلة",
    ],
    "commuting": [
        "commute", "commuting", "trajet quotidien", "trajets quotidiens", "aller au travail",
        "to work", "daily commute", "domicile travail",
    ],
    "competition": ["competition", "race", "racing", "compet", "مسابقة"],
    "recreation": ["loisir", "recreational", "balade", "promenade", "leisure", "casual ride"],
    "training": ["entrainement", "training"],
    "bikepacking": ["bikepacking", "voyage a velo", "touring", "cyclotourisme"],
}
PREFERENCE_ALIASES: dict[str, list[str]] = {
    "affordable": [
        "pas cher", "cheap", "cheaper", "affordable", "economique", "bon marche", "abordable",
        "petit prix", "low cost", "budget friendly", "رخيص",
    ],
    "comfortable": ["confortable", "comfortable", "confort", "comfort", "مريح"],
    "lightweight": ["leger", "legere", "lightweight", "light weight", "ultra leger"],
    "durable": ["durable", "solide", "resistant", "robuste", "sturdy", "durability"],
    "breathable": ["respirant", "breathable"],
    "waterproof": ["impermeable", "waterproof", "etanche"],
    "warm": ["chaud", "warm", "thermique"],
}
TERRAINS = frozenset(TERRAIN_ALIASES)
USAGES = frozenset(USAGE_ALIASES)
PREFERENCES = frozenset(PREFERENCE_ALIASES)

