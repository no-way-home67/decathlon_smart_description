import json

import pytest

from app.services.ai_engine import AIEngineInputError, build_sport_profile, search_products, understand_query
from app.services.ai_engine.llm.fake import NullProvider
from tests.ai_engine.conftest import DATA

CAT = json.loads((DATA / "mock_search_catalogue.json").read_text(encoding="utf-8"))


def run(text, profile=None, ctx=None):
    q = understand_query(text, llm=NullProvider())
    return q, search_products(q, CAT, profile, ctx)


def test_generic_bike_defaults_to_beginner_friendly_first():
    q, r = run("vélo")
    assert (r.level_used.value, r.level_source, r.level_assumed) == ("amateur", "default", True)
    assert r.hits[0].target_expertise == "amateur"
    assert r.hits[-1].target_expertise == "professional"  # pro bikes still shown, last


@pytest.mark.parametrize("text,subtype", [("VTT", "mountain"), ("vélo de course", "road"), ("road bike", "road")])
def test_vtt_and_road_bike_imply_professional(text, subtype):
    q, r = run(text)
    assert q.product_subtype == subtype and q.implied_level.value == "professional"
    assert q.experience_level.value == "unknown"  # the user is never labelled
    assert r.level_source == "implied_by_product" and r.level_assumed is False
    assert r.hits[0].target_expertise == "professional"
    assert all(h.product_subtype == subtype for h in r.hits)


def test_explicit_level_beats_implied():
    q, r = run("VTT pour débutant")
    assert r.level_source == "query" and r.level_used.value == "amateur"
    assert r.hits[0].target_expertise == "amateur"


def test_gravel_and_generic_do_not_imply_a_level():
    assert understand_query("vélo gravel", llm=NullProvider()).implied_level.value == "unknown"


def test_profile_level_used_when_query_is_neutral():
    prof = build_sport_profile([{"event_type": "expertise_selected", "sport": "cycling", "expertise_level": "professional"}])
    q, r = run("vélo cyclisme", prof)
    assert r.level_source == "profile" and r.hits[0].target_expertise == "professional"


def test_strict_budget_filters():
    q, r = run("velo de course budget max 1000 euros")
    assert [h.product_id for h in r.hits] == ["MOCK-S-ROAD-01"]


def test_no_match_warns():
    q, r = run("raquette de tennis")
    assert r.hits == [] and r.warnings


def test_invalid_input():
    with pytest.raises(AIEngineInputError):
        search_products({"intent": "nonsense-intent", "original_query": 5}, CAT)


def _mountain_profile():
    ev = [{"event_type": "search", "event_id": f"s{i}", "query": "VTT"} for i in range(2)]
    ev.append({"event_type": "product_view", "event_id": "v1", "product_type": "bike", "product_subtype": "mountain", "sport": "cycling"})
    return build_sport_profile(ev)


def test_category_score_is_built_from_searches_and_views():
    p = _mountain_profile()
    assert p.category_interests["bike:mountain"] > 0.5 and p.category_interests["bike"] > 0.5
    assert p.provenance["category_interests.bike:mountain"] == "observed"


def test_next_visit_generic_search_shows_the_usual_category_first():
    q = understand_query("vélo", llm=NullProvider())
    plain = search_products(q, CAT)
    learned = search_products(q, CAT, _mountain_profile())
    assert learned.preferred_category == "bike:mountain" and plain.preferred_category is None
    assert learned.hits[0].product_subtype == "mountain" and plain.hits[0].product_subtype != "mountain"
    assert "matches_your_usual_category" in learned.hits[0].reasons
    assert len(learned.hits) == len(plain.hits)  # a boost, never a filter


def test_category_score_decays_and_respects_consent():
    from datetime import UTC, datetime
    old = [{"event_type": "search", "event_id": "o1", "query": "VTT", "timestamp": "2026-01-01T00:00:00Z"}]
    p = build_sport_profile(old, now=datetime(2026, 12, 1, tzinfo=UTC))
    assert p.category_interests.get("bike:mountain", 0) < 0.01
    p = build_sport_profile([], None)
    p.consent.personalization = False
    p2 = build_sport_profile([{"event_type": "search", "event_id": "x", "query": "VTT"}], p)
    assert p2.category_interests == {}


def test_explicit_subtype_in_query_ignores_preference():
    r = search_products(understand_query("vélo de course", llm=NullProvider()), CAT, _mountain_profile())
    assert r.preferred_category is None and all(h.product_subtype == "road" for h in r.hits)
