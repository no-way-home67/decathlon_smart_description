"""Sport DNA: build / update a lightweight, privacy-aware user profile.

Design rules
------------
* Only sport-related signals are used. No fingerprinting, no sensitive traits.
* Observed data, inferred data and user-set data are labelled in ``provenance``.
* Inferred expertise is always ``provisional`` and capped at 0.8 confidence.
* Explicit user choices and ``overrides`` always beat inference.
* Without consent, behavioral events are ignored (explicit choices still apply).
* Anonymous visitors are supported: ``visitor_id`` is optional and opaque.
"""
from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from typing import Any

from pydantic import ValidationError

from ..errors import AIEngineInputError
from ..query_understanding.rules import extract_signals
from ..schemas.common import EventType, ExpertiseState
from ..schemas.profile import (
    ExpertiseEntry,
    Preferences,
    ProfileEvent,
    ResolvedExpertise,
    SportProfile,
    UserOverrides,
)
from ..textutils import normalize
from ..vocab import TYPE_DEFAULT_SPORT, canonical_sport, detect_sports

logger = logging.getLogger(__name__)

HALF_LIFE_DAYS = 30.0
INTEREST_K = 3.0  # interest = score / (score + K)
MAX_EVENTS = 500
MAX_SEEN_IDS = 500
MIN_EXPERTISE_SIGNAL = 2.0
MAX_INFERRED_CONFIDENCE = 0.8
MIN_USABLE_CONFIDENCE = 0.5
GENERAL = "general"

_INTEREST_WEIGHTS = {
    EventType.PRODUCT_VIEW: 1.0,
    EventType.SEARCH: 2.0,
    EventType.COMPARE: 3.0,
    EventType.CART_ADD: 4.0,
    EventType.PURCHASE: 5.0,
}
_EXPERTISE_WEIGHTS = {
    EventType.PRODUCT_VIEW: 0.5,
    EventType.COMPARE: 1.0,
    EventType.CART_ADD: 1.0,
    EventType.PURCHASE: 1.5,
}
_SEARCH_LEVEL_WEIGHT = 1.5
_BEHAVIORAL = set(_INTEREST_WEIGHTS)


def build_sport_profile(
    events: Sequence[ProfileEvent | Mapping[str, Any]],
    existing_profile: SportProfile | Mapping[str, Any] | None = None,
    *,
    visitor_id: str | None = None,
    now: datetime | None = None,
) -> SportProfile:
    """Return a new profile from ``existing_profile`` plus ``events``.

    Events are recency-weighted (half-life 30 days) and de-duplicated by
    ``event_id``. The input profile is never mutated.

    Raises:
        AIEngineInputError: ``events`` is not a list or an event/profile is invalid.
    """
    if isinstance(events, (str, bytes)) or not isinstance(events, Sequence):
        raise AIEngineInputError("events must be a list of events")
    now = _aware(now) or datetime.now(timezone.utc)
    parsed = _parse_events(events)
    profile = _coerce_profile(existing_profile)
    if visitor_id and not profile.visitor_id:
        profile.visitor_id = visitor_id
    internal = profile.internal

    if profile.updated_at is not None:
        elapsed = max(0.0, (now - _aware(profile.updated_at)).total_seconds() / 86400)  # type: ignore[operator]
        factor = 0.5 ** (elapsed / HALF_LIFE_DAYS)
        if factor < 1.0:
            _decay(profile, factor)

    seen = set(internal.seen_event_ids)
    parsed.sort(key=lambda e: _aware(e.timestamp) or now)
    for event in parsed[-MAX_EVENTS:]:
        if event.event_id:
            if event.event_id in seen:
                continue
            seen.add(event.event_id)
            internal.seen_event_ids.append(event.event_id)
        _apply_event(profile, event, now)
    internal.seen_event_ids = internal.seen_event_ids[-MAX_SEEN_IDS:]

    _recompute_outputs(profile)
    profile.updated_at = now
    return profile


def preferred_categories(
    profile: SportProfile | None, product_type: str | None = None, min_score: float = 0.3
) -> list[tuple[str, float]]:
    """Categories the user keeps coming back to, best first.

    ``product_type="bike"`` returns only that type's sub-categories
    (``bike:mountain``...). Without it, the whole-type keys (``bike``, ``socks``).
    """
    if profile is None:
        return []
    out: list[tuple[str, float]] = []
    for key, score in profile.category_interests.items():
        if score < min_score:
            continue
        if product_type is None and ":" not in key:
            out.append((key, score))
        elif product_type is not None and key.startswith(product_type + ":"):
            out.append((key, score))
    return out


def resolve_expertise(profile: SportProfile | None, sport: str | None) -> ResolvedExpertise:
    """Expertise to apply for ``sport``.

    Order: user override / explicit choice -> inferred (only if confidence >= 0.5)
    -> unknown. ``unknown`` must be shown with an accessible default and never
    as a label on the user.
    """
    if profile is None:
        return ResolvedExpertise()
    key = canonical_sport(sport) if sport else None
    for candidate in (key, GENERAL):
        if not candidate:
            continue
        entry = profile.expertise.get(candidate)
        if entry is None or entry.level == ExpertiseState.UNKNOWN:
            continue
        if entry.source == "user_selected" or entry.confidence >= MIN_USABLE_CONFIDENCE:
            return ResolvedExpertise(level=entry.level, confidence=entry.confidence, source=entry.source)
    return ResolvedExpertise()


def apply_user_overrides(
    profile: SportProfile | Mapping[str, Any], overrides: UserOverrides | Mapping[str, Any]
) -> SportProfile:
    """Let the user correct their profile (expertise, sports, interests)."""
    base = _coerce_profile(profile)
    try:
        ov = overrides if isinstance(overrides, UserOverrides) else UserOverrides.model_validate(dict(overrides))
    except (ValidationError, TypeError, ValueError) as exc:
        raise AIEngineInputError(f"invalid overrides: {exc}") from exc
    merged = base.overrides.model_copy(deep=True)
    merged.expertise.update({_sport_key(k): v for k, v in ov.expertise.items() if _sport_key(k)})
    merged.sport_interests.update(
        {_sport_key(k): max(0.0, min(1.0, v)) for k, v in ov.sport_interests.items() if _sport_key(k)}
    )
    for sport in ov.hidden_sports:
        key = _sport_key(sport)
        if key and key not in merged.hidden_sports:
            merged.hidden_sports.append(key)
    if ov.budget_sensitivity is not None:
        merged.budget_sensitivity = ov.budget_sensitivity
    if ov.interests is not None:
        merged.interests = list(dict.fromkeys(i.strip().lower() for i in ov.interests if i.strip()))
    base.overrides = merged
    return build_sport_profile([], base)


def forget_user(visitor_id: str | None = None) -> SportProfile:
    """Empty profile to store after a deletion request (drop the old data)."""
    return SportProfile(visitor_id=visitor_id)


# ------------------------------------------------------------------ internals
def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _sport_key(value: str | None) -> str:
    return (canonical_sport(value) or "") if value else ""


def _parse_events(events: Sequence[ProfileEvent | Mapping[str, Any]]) -> list[ProfileEvent]:
    parsed: list[ProfileEvent] = []
    for index, item in enumerate(events):
        if isinstance(item, ProfileEvent):
            parsed.append(item)
            continue
        try:
            parsed.append(ProfileEvent.model_validate(dict(item)))
        except (ValidationError, TypeError, ValueError) as exc:
            raise AIEngineInputError(f"invalid event at index {index}: {exc}") from exc
    return parsed


def _coerce_profile(profile: SportProfile | Mapping[str, Any] | None) -> SportProfile:
    if profile is None:
        return SportProfile()
    if isinstance(profile, SportProfile):
        return profile.model_copy(deep=True)
    try:
        return SportProfile.model_validate(dict(profile))
    except (ValidationError, TypeError, ValueError) as exc:
        raise AIEngineInputError(f"invalid existing_profile: {exc}") from exc


def _decay(profile: SportProfile, factor: float) -> None:
    i = profile.internal
    i.sport_scores = {k: v * factor for k, v in i.sport_scores.items()}
    i.category_scores = {k: v * factor for k, v in i.category_scores.items()}
    i.expertise_signals = {k: {lv: s * factor for lv, s in d.items()} for k, d in i.expertise_signals.items()}
    i.interest_tokens = {k: v * factor for k, v in i.interest_tokens.items()}
    i.searches_total *= factor
    i.budget_signals *= factor


def _add(mapping: dict[str, float], key: str, value: float) -> None:
    mapping[key] = mapping.get(key, 0.0) + value


def _category_keys(event: ProfileEvent, signals: Any) -> list[str]:
    """Category keys an event contributes to: ``bike`` and, when known, ``bike:mountain``."""
    ptype = sub = None
    if event.product_type:
        ptype = normalize(event.product_type).replace(" ", "_") or None
        sub = normalize(event.product_subtype).replace(" ", "_") if event.product_subtype else None
    elif signals is not None and signals.product_category:
        ptype, sub = signals.product_category, signals.product_subtype
    if not ptype:
        return []
    return [ptype, f"{ptype}:{sub}"] if sub else [ptype]


def _event_sport(event: ProfileEvent, query_sport: str | None) -> str | None:
    if event.sport:
        return _sport_key(event.sport) or None
    if query_sport:
        return query_sport
    if event.product_type:
        return TYPE_DEFAULT_SPORT.get(normalize(event.product_type).replace(" ", "_"))
    return None


def _apply_event(profile: SportProfile, event: ProfileEvent, now: datetime) -> None:
    internal = profile.internal
    etype = event.event_type

    # Explicit user choices are always honoured.
    if etype == EventType.EXPERTISE_SELECTED:
        if event.expertise_level is not None:
            key = _sport_key(event.sport) or GENERAL
            internal.explicit_expertise[key] = event.expertise_level
        return
    if etype == EventType.PREFERENCE_SET:
        for interest in event.interests:
            token = normalize(interest)
            if token and token not in internal.explicit_interests:
                internal.explicit_interests.append(token)
        if event.budget_sensitivity:
            internal.explicit_budget_sensitivity = event.budget_sensitivity
        if event.budget_max is not None:
            internal.explicit_budget_max = event.budget_max
        return

    # Behavioral events need consent (and purchases need explicit authorization).
    if not profile.consent.personalization:
        return
    if etype == EventType.PURCHASE and not profile.consent.purchase_history:
        return
    if etype not in _BEHAVIORAL:
        return

    ts = _aware(event.timestamp) or now
    decay = 0.5 ** (max(0.0, (now - ts).total_seconds() / 86400) / HALF_LIFE_DAYS)

    counts = profile.observed.event_counts
    counts[etype.value] = counts.get(etype.value, 0) + 1

    query_sport: str | None = None
    signals = None
    if etype == EventType.SEARCH and event.query:
        signals = extract_signals(event.query)
        found = detect_sports(normalize(event.query))
        query_sport = found[0] if found else signals.sport
        recent = profile.observed.recent_searches
        text = event.query.strip()
        if text and text not in recent:
            recent.append(text)
        del recent[:-10]
        internal.searches_total += decay
        if signals.budget is not None or "affordable" in signals.preferences or event.budget_max is not None:
            internal.budget_signals += decay
        for token in (*signals.terrain, *signals.usage, *signals.preferences):
            _add(internal.interest_tokens, token, decay)
    elif etype == EventType.SEARCH and event.budget_max is not None:
        internal.searches_total += decay
        internal.budget_signals += decay

    if event.product_id and etype != EventType.SEARCH:
        viewed = profile.observed.viewed_product_ids
        if event.product_id not in viewed:
            viewed.append(event.product_id)
        del viewed[:-20]

    for key in _category_keys(event, signals):
        _add(internal.category_scores, key, _INTEREST_WEIGHTS[etype] * decay)

    sport = _event_sport(event, query_sport)
    for tag in event.tags:
        token = normalize(tag)
        if token:
            _add(internal.interest_tokens, token, 0.5 * decay)
    if sport is None:
        return

    _add(internal.sport_scores, sport, _INTEREST_WEIGHTS[etype] * decay)

    level: str | None = None
    weight = 0.0
    if etype == EventType.SEARCH and signals is not None and signals.level != ExpertiseState.UNKNOWN:
        level, weight = signals.level.value, _SEARCH_LEVEL_WEIGHT
    elif etype in _EXPERTISE_WEIGHTS and event.product_level in ("amateur", "professional"):
        level, weight = event.product_level, _EXPERTISE_WEIGHTS[etype]
    if level:
        _add(internal.expertise_signals.setdefault(sport, {}), level, weight * decay)


def _recompute_outputs(profile: SportProfile) -> None:
    internal = profile.internal
    ov = profile.overrides
    hidden = {_sport_key(s) for s in ov.hidden_sports}
    provenance: dict[str, Any] = {}

    # ---- sport interests (observed) + user overrides
    interests: dict[str, float] = {}
    for sport, score in internal.sport_scores.items():
        value = round(score / (score + INTEREST_K), 2)
        if value >= 0.01 and sport not in hidden:
            interests[sport] = value
            provenance[f"sport_interests.{sport}"] = "observed"
    for sport, value in ov.sport_interests.items():
        if sport not in hidden:
            interests[sport] = round(value, 2)
            provenance[f"sport_interests.{sport}"] = "user_set"
    profile.sport_interests = dict(sorted(interests.items(), key=lambda kv: (-kv[1], kv[0])))

    # ---- category interests (observed): what the user keeps looking at
    profile.category_interests = dict(
        sorted(
            (
                (k, round(v / (v + INTEREST_K), 2))
                for k, v in internal.category_scores.items()
                if v / (v + INTEREST_K) >= 0.01
            ),
            key=lambda kv: (-kv[1], kv[0]),
        )
    )
    for key in profile.category_interests:
        provenance[f"category_interests.{key}"] = "observed"

    # ---- expertise: override > explicit choice > provisional inference
    expertise: dict[str, ExpertiseEntry] = {}
    sports = {*internal.expertise_signals, *internal.explicit_expertise, *ov.expertise}
    for sport in sports:
        if sport in hidden:
            continue
        level = ov.expertise.get(sport) or internal.explicit_expertise.get(sport)
        if level is not None:
            expertise[sport] = ExpertiseEntry(
                level=ExpertiseState(level.value), confidence=1.0, source="user_selected", provisional=False
            )
            provenance[f"expertise.{sport}"] = "user_set"
            continue
        entry = _infer_expertise(internal.expertise_signals.get(sport, {}))
        if entry is not None:
            expertise[sport] = entry
            provenance[f"expertise.{sport}"] = "inferred"
    profile.expertise = dict(sorted(expertise.items()))

    # ---- preferences
    prefs = Preferences()
    sensitivity = ov.budget_sensitivity or internal.explicit_budget_sensitivity
    if sensitivity:
        prefs.budget_sensitivity = sensitivity
        provenance["preferences.budget_sensitivity"] = "user_set"
    elif internal.searches_total >= 1.0 and internal.budget_signals > 0:
        ratio = internal.budget_signals / internal.searches_total
        prefs.budget_sensitivity = "high" if ratio >= 0.5 else "medium" if ratio >= 0.25 else "low"
        provenance["preferences.budget_sensitivity"] = "inferred"
    prefs.budget_max = internal.explicit_budget_max
    if prefs.budget_max is not None:
        provenance["preferences.budget_max"] = "user_set"
    if ov.interests is not None:
        prefs.interests = list(ov.interests)
        provenance["preferences.interests"] = "user_set"
    else:
        top = [t for t, v in sorted(internal.interest_tokens.items(), key=lambda kv: (-kv[1], kv[0])) if v >= 0.5]
        prefs.interests = list(dict.fromkeys([*internal.explicit_interests, *top]))[:6]
        if prefs.interests:
            provenance["preferences.interests"] = "user_set" if internal.explicit_interests else "observed"
    profile.preferences = prefs
    profile.provenance = provenance


def _infer_expertise(signals: Mapping[str, float]) -> ExpertiseEntry | None:
    amateur = signals.get("amateur", 0.0)
    professional = signals.get("professional", 0.0)
    total = amateur + professional
    if total < MIN_EXPERTISE_SIGNAL:
        return None
    share = max(amateur, professional) / total
    if share < 0.6:
        return ExpertiseEntry(level=ExpertiseState.UNKNOWN, confidence=0.0, source="inferred", provisional=True)
    level = ExpertiseState.AMATEUR if amateur >= professional else ExpertiseState.PROFESSIONAL
    confidence = round(min(MAX_INFERRED_CONFIDENCE, (total / (total + 3.0)) * share), 2)
    return ExpertiseEntry(level=level, confidence=confidence, source="inferred", provisional=True)
