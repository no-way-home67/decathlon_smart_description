from datetime import UTC, datetime

from app.services.ai_engine import apply_user_overrides, build_sport_profile, forget_user, resolve_expertise

NOW = datetime(2026, 12, 1, tzinfo=UTC)


def test_profile_from_events(mock_events):
    p = build_sport_profile(mock_events, visitor_id="v1", now=NOW)
    assert p.sport_interests["cycling"] > p.sport_interests["tennis"]
    assert all(0 <= v <= 1 for v in p.sport_interests.values())
    assert p.preferences.budget_max == 1500


def test_inference_is_provisional_and_labelled(mock_events):
    p = build_sport_profile(mock_events, now=NOW)
    entry = p.expertise.get("cycling")
    if entry:
        assert entry.provisional and entry.confidence <= 0.8 and entry.source == "inferred"


def test_duplicate_events_are_ignored(mock_events):
    once = build_sport_profile(mock_events, now=NOW)
    twice = build_sport_profile(mock_events, once, now=NOW)
    assert twice.sport_interests == once.sport_interests
    assert twice.internal.seen_event_ids == once.internal.seen_event_ids


def test_explicit_choice_wins():
    ev = [{"event_type": "expertise_selected", "sport": "cycling", "expertise_level": "professional"}]
    r = resolve_expertise(build_sport_profile(ev, now=NOW), "cycling")
    assert r.level.value == "professional" and r.source == "user_selected"


def test_unknown_when_no_data():
    assert resolve_expertise(None, "cycling").level.value == "unknown"
    assert resolve_expertise(build_sport_profile([], now=NOW), "cycling").level.value == "unknown"


def test_no_consent_ignores_behaviour():
    p = build_sport_profile([{"event_type": "product_view", "sport": "cycling"}], now=NOW)
    p.consent.personalization = False
    p2 = build_sport_profile([{"event_type": "product_view", "sport": "tennis", "event_id": "n1"}], p, now=NOW)
    assert "tennis" not in p2.sport_interests


def test_overrides_and_forget(mock_events):
    p = build_sport_profile(mock_events, now=NOW)
    p = apply_user_overrides(p, {"expertise": {"cycling": "professional"}, "hidden_sports": ["tennis"]})
    assert resolve_expertise(p, "cycling").level.value == "professional"
    assert "tennis" not in p.sport_interests
    empty = forget_user("v1")
    assert not empty.sport_interests and empty.observed.viewed_product_ids == []
