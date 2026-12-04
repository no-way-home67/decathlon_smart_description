"""Deterministic classification and compatibility rules.

The LLM never decides compatibility. An accessory is recommended only when
* its compatibility is **verified** by data (the candidate declares tokens that
  match the main product, or the main product lists it), or
* it has no technical dependency (e.g. a helmet) and matches the same sport.
Technical accessories (pumps, bags, racks, spare parts, tires...) without
verifiable data are excluded.
"""
from __future__ import annotations

from dataclasses import dataclass

from ..schemas.common import CompatibilityStatus, RecommendationCategory
from ..schemas.product import ProductFacts
from ..schemas.recommendation import CompatibilityInfo
from ..textutils import normalize
from ..vocab import TECHNICAL_TYPES

A = RecommendationCategory.COMPLEMENTARY_ACCESSORY
B = RecommendationCategory.ALTERNATIVE
C = RecommendationCategory.COMPLETE_EQUIPMENT
D = RecommendationCategory.MAINTENANCE_SECOND_LIFE


@dataclass(frozen=True)
class Rule:
    category: RecommendationCategory
    priority: float  # 0..1, how essential this item is for the host


@dataclass(frozen=True)
class Classification:
    category: RecommendationCategory
    subcategory: str | None
    priority: float


# host group -> candidate type -> rule
RULES: dict[str, dict[str, Rule]] = {
    "bike": {
        "helmet": Rule(A, 1.0),
        "bike_light": Rule(A, 1.0),
        "repair_kit": Rule(A, 0.9),
        "pump": Rule(A, 0.9),
        "bike_bag": Rule(A, 0.7),
        "rack": Rule(A, 0.6),
        "gloves": Rule(C, 0.8),
        "bottle": Rule(C, 0.8),
        "shorts": Rule(C, 0.7),
        "jersey": Rule(C, 0.7),
        "socks": Rule(C, 0.6),
        "shoes": Rule(C, 0.6),
        "bike_tool": Rule(D, 0.8),
        "lubricant": Rule(D, 0.8),
        "spare_part": Rule(D, 0.7),
        "tire": Rule(D, 0.7),
    },
    "racket": {
        "tennis_balls": Rule(A, 1.0),
        "overgrip": Rule(A, 0.9),
        "shoes": Rule(C, 0.8),
        "socks": Rule(C, 0.7),
        "shorts": Rule(C, 0.7),
        "jersey": Rule(C, 0.7),
        "bottle": Rule(C, 0.6),
    },
    # Apparel has no technical accessories: it is completed with sport equipment.
    "apparel": {
        "shoes": Rule(C, 0.8),
        "shorts": Rule(C, 0.7),
        "jersey": Rule(C, 0.7),
        "tennis_racket": Rule(C, 0.8),
        "tennis_balls": Rule(C, 0.7),
        "racket": Rule(C, 0.6),
        "bottle": Rule(C, 0.6),
    },
}
_HOST_GROUPS = {
    "bike": "bike",
    "tennis_racket": "racket",
    "racket": "racket",
    "socks": "apparel",
    "shoes": "apparel",
    "shorts": "apparel",
    "jersey": "apparel",
    "gloves": "apparel",
}
_FAMILY = {"tennis_racket": "racket", "racket": "racket"}
_MAINTENANCE_TYPES = frozenset({"spare_part", "lubricant", "bike_tool", "tire"})
_DEFAULT_PRIORITY = 0.5


def _family(product_type: str) -> str:
    return _FAMILY.get(product_type, product_type)


def host_group(host: ProductFacts) -> str:
    return _HOST_GROUPS.get(host.product_type, "generic")


def is_technical(cand: ProductFacts) -> bool:
    """True when fit depends on technical details that must be verified."""
    if cand.product_type in TECHNICAL_TYPES:
        return True
    return cand.product_type == "shoes" and "cycling" in {cand.sport, *cand.sports}


def host_tokens(host: ProductFacts) -> set[str]:
    """Tokens a candidate can declare compatibility with."""
    tokens = {normalize(host.product_id), normalize(host.product_type)}
    if host.product_subtype:
        sub = normalize(host.product_subtype)
        tokens |= {f"{normalize(host.product_type)}:{sub}", f"{sub}_{normalize(host.product_type)}"}
    if host.sport:
        tokens |= {normalize(host.sport), f"sport:{normalize(host.sport)}"}
    tokens |= {normalize(t) for t in host.compat_tokens}
    return {t for t in tokens if t}


def classify(host: ProductFacts, cand: ProductFacts) -> Classification | None:
    """Which of the four categories (if any) ``cand`` belongs to for ``host``."""
    if cand.is_second_life:
        return Classification(D, "second_life", 0.7)
    ct, ht = cand.product_type, host.product_type
    if ct != "generic" and _family(ct) == _family(ht):
        return Classification(B, None, 1.0)
    if ct == "generic" and ht == "generic":
        shared = {normalize(c) for c in cand.categories} & {normalize(c) for c in host.categories}
        return Classification(B, None, 0.6) if shared else None
    rule = RULES.get(host_group(host), {}).get(ct)
    if rule:
        return Classification(rule.category, ct, rule.priority)
    if ct in _MAINTENANCE_TYPES or cand.is_spare_part:
        return Classification(D, ct, 0.6)
    if ct == "generic":
        return None
    return Classification(C, ct, _DEFAULT_PRIORITY)


def check_compatibility(
    host: ProductFacts, cand: ProductFacts, category: RecommendationCategory, technical: bool
) -> tuple[CompatibilityInfo | None, str]:
    """Compatibility verdict. ``None`` means "do not recommend" (+ reason code)."""
    if category == B:
        return CompatibilityInfo(status=CompatibilityStatus.NOT_APPLICABLE), "ok"
    cand_id = normalize(cand.product_id)
    if cand_id in {normalize(x) for x in host.compatible_with}:
        return (
            CompatibilityInfo(
                status=CompatibilityStatus.VERIFIED,
                basis="listed as compatible by the main product's data",
                matched_tokens=[cand.product_id],
            ),
            "ok",
        )
    declared = {normalize(t) for t in cand.compatible_with if t and t.strip()}
    if declared:
        matched = sorted(declared & host_tokens(host))
        if matched:
            return (
                CompatibilityInfo(
                    status=CompatibilityStatus.VERIFIED,
                    basis="candidate's declared compatibility matches the main product",
                    matched_tokens=matched,
                ),
                "ok",
            )
        return None, "incompatible"
    if technical:
        return None, "compatibility_unverified"
    return (
        CompatibilityInfo(
            status=CompatibilityStatus.SPORT_MATCH,
            basis="same sport; no technical compatibility declared or required",
        ),
        "ok",
    )
