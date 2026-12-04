"""Explainable scoring. Each component is in [0, 1]; weights sum to 1."""
from __future__ import annotations

from statistics import mean

from ..schemas.common import CompatibilityStatus, ExpertiseState
from ..schemas.product import ProductFacts, Rating
from ..schemas.profile import SportProfile

WEIGHTS: dict[str, float] = {
    "sport_fit": 0.25,
    "category_fit": 0.20,
    "expertise_fit": 0.15,
    "budget_fit": 0.15,
    "affinity": 0.10,
    "rating": 0.10,
    "compatibility": 0.05,
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9

_PRIOR_RATING = 4.0
_PRIOR_WEIGHT = 10.0
_DEFAULT_COUNT = 5


def sport_fit(cand: ProductFacts, primary: str | None, host_sports: set[str]) -> float:
    if primary and (cand.sport == primary or primary in cand.sports):
        return 1.0
    if set(cand.sports) & host_sports:
        return 0.7
    return 0.4  # only reachable for candidates verified by explicit declaration


def expertise_fit(target: str, user_level: ExpertiseState) -> float:
    if user_level == ExpertiseState.UNKNOWN or target == "unknown":
        return 0.5
    if target == "all":
        return 0.9
    if target == user_level.value:
        return 1.0
    if user_level == ExpertiseState.INTERMEDIATE:
        return 0.9 if target == "all" else 0.6
    return 0.2 if user_level == ExpertiseState.AMATEUR else 0.4


def budget_fit(
    price: float | None,
    comparable: bool,
    budget: float | None,
    sensitivity: str | None,
    host_price: float | None,
) -> float:
    if price is None:
        return 0.4
    if budget is not None and comparable and budget > 0:
        return 1.0 if price <= budget else max(0.0, 1.0 - (price - budget) / budget)
    if sensitivity == "high" and host_price and host_price > 0:
        return round(0.5 + 0.5 * (1.0 - min(1.0, price / host_price)), 4)
    return 0.5


def affinity(profile: SportProfile | None, sport: str | None) -> float:
    if profile is None or not profile.sport_interests:
        return 0.5
    return profile.sport_interests.get(sport or "", 0.0)


def rating_score(rating: Rating) -> float:
    if rating.average is None:
        return 0.5
    count = rating.count if rating.count is not None else _DEFAULT_COUNT
    shrunk = (rating.average * count + _PRIOR_RATING * _PRIOR_WEIGHT) / (count + _PRIOR_WEIGHT)
    return max(0.0, min(1.0, (shrunk - 1.0) / 4.0))


def compatibility_score(status: CompatibilityStatus) -> float:
    return 1.0 if status == CompatibilityStatus.VERIFIED else 0.6


def combine(components: dict[str, float]) -> float:
    return round(sum(WEIGHTS[k] * max(0.0, min(1.0, v)) for k, v in components.items()), 3)


def confidence(
    cand: ProductFacts,
    status: CompatibilityStatus,
    profile_confidence: float,
) -> float:
    """How much verified data backs the score. Independent from the score."""
    compat_certainty = {
        CompatibilityStatus.VERIFIED: 1.0,
        CompatibilityStatus.SPORT_MATCH: 0.7,
        CompatibilityStatus.NOT_APPLICABLE: 0.8,
    }[status]
    rating_certainty = (
        1.0 if (cand.rating.count or 0) >= 10 else 0.5 if cand.rating.average is not None else 0.3
    )
    parts = [
        1.0 if cand.price.min is not None else 0.3,
        rating_certainty,
        compat_certainty,
        profile_confidence if profile_confidence > 0 else 0.3,
        1.0 - min(1.0, len(cand.missing_fields) / 6),
    ]
    return round(mean(parts), 2)
