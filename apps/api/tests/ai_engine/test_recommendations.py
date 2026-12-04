import pytest

from app.services.ai_engine import AIEngineInputError, build_sport_profile, recommend_products
from app.services.ai_engine.llm.fake import FakeLLM, NullProvider
from app.services.ai_engine.recommendations import ndcg_at_k, precision_at_k

CTX = {"language": "en", "budget_max": 1500, "currency": "EUR"}


def _run(bike, catalogue, profile=None, ctx=None, llm=None):
    return recommend_products(bike, catalogue, profile, ctx or CTX, llm=llm or NullProvider())


def _ids(res, cat=None):
    return [r.product_id for r in res.recommendations if cat is None or r.category.value == cat]


def _excluded(res):
    return {e.product_id: e.reason for e in res.excluded}


def test_four_categories_present(bike, catalogue):
    cats = {r.category.value for r in _run(bike, catalogue).recommendations}
    assert cats == {"complementary_accessory", "alternative", "complete_equipment", "maintenance_second_life"}


def test_hard_filters(bike, catalogue):
    res = _run(bike, catalogue)
    ex = _excluded(res)
    assert ex["MOCK-HELMET-02"] == "unavailable"
    assert ex["MOCK-BALLS-01"] == "different_sport"
    assert "342976" not in _ids(res)


def test_technical_accessory_needs_verified_compatibility(bike, catalogue):
    res = _run(bike, catalogue)
    ex = _excluded(res)
    assert ex["MOCK-PUMP-02"] == "compatibility_unverified"  # no compatibility data
    assert ex["MOCK-BAG-01"] == "incompatible"  # declares another wheel size
    pump = next(r for r in res.recommendations if r.product_id == "MOCK-PUMP-01")
    assert pump.compatibility.status.value == "verified" and pump.compatibility.matched_tokens


def test_universal_accessory_is_only_sport_match(bike, catalogue):
    helmet = next(r for r in _run(bike, catalogue).recommendations if r.product_id == "MOCK-HELMET-01")
    assert helmet.compatibility.status.value == "sport_match"
    assert "compatib" not in helmet.explanation.lower()


def test_strict_budget_is_a_hard_constraint(bike, catalogue):
    res = _run(bike, catalogue, ctx={**CTX, "budget_max": 30, "budget_strict": True})
    assert res.recommendations and all((r.price or 0) <= 30 for r in res.recommendations)
    assert _excluded(res)["MOCK-BIKE-02"] == "over_budget"


def test_strict_budget_excludes_unknown_price(bike):
    cand = {"product_id": "NOPRICE", "name": "Casque", "product_type": "helmet", "sport": "cycling", "sports": ["cycling"], "available": True}
    res = recommend_products(bike, [cand], None, {"budget_max": 50, "budget_strict": True}, llm=NullProvider())
    assert _excluded(res)["NOPRICE"] == "price_unknown_with_strict_budget"


def test_alternatives_cover_budget_kinds(bike, catalogue):
    alts = _run(bike, catalogue).recommendations
    texts = " ".join(r.explanation for r in alts if r.category.value == "alternative")
    assert "affordable" in texts and "higher-budget" in texts


def test_score_and_confidence_are_separate_and_bounded(bike, catalogue):
    for r in _run(bike, catalogue).recommendations:
        assert 0 <= r.score <= 1 and 0 <= r.confidence <= 1
        assert abs(sum(r.score_breakdown.values())) > 0
    assert len({r.confidence for r in _run(bike, catalogue).recommendations}) > 1


def test_profile_changes_ranking_inputs(bike, catalogue, mock_events):
    profile = build_sport_profile(mock_events)
    with_p = {r.product_id: r.score for r in _run(bike, catalogue, profile).recommendations}
    without = {r.product_id: r.score for r in _run(bike, catalogue).recommendations}
    assert with_p != without


def test_unknown_profile_warns(bike, catalogue):
    assert any("Sport DNA" in w for w in _run(bike, catalogue).warnings)


def test_missing_candidate_data_does_not_crash(bike):
    res = recommend_products(bike, [{"product_id": "X", "name": "x"}, {"junk": 1}, "oops"], llm=NullProvider())
    assert {e.product_id for e in res.excluded} >= {"X"}
    assert "invalid_candidate" in _excluded(res).values()


def test_empty_candidates_warns(bike):
    res = recommend_products(bike, [], llm=NullProvider())
    assert res.recommendations == [] and res.warnings


def test_invalid_inputs_raise(bike, catalogue):
    with pytest.raises(AIEngineInputError):
        recommend_products({}, catalogue)
    with pytest.raises(AIEngineInputError):
        recommend_products(bike, catalogue, None, {"budget_max": -5})


def test_maintenance_info_comes_from_host_data(bike, catalogue):
    m = _run(bike, catalogue).maintenance_info
    assert m.warranty_years == 2 and m.spare_parts_url and m.maintenance_tips


def _llm_for(recs_json, text_for):
    def respond(system, user):
        import json
        ids = [i["product_id"] for i in json.loads(user)["items"]]
        return {"explanations": {i: text_for(i) for i in ids}}
    return FakeLLM(respond)


def test_llm_rewrite_accepted_when_safe(bike, catalogue):
    res = _run(bike, catalogue, llm=_llm_for(None, lambda i: "A solid pick for your rides."))
    assert all(r.explanation_source == "llm" for r in res.recommendations)
    assert res.fallback_used is False


def test_llm_cannot_add_numbers_or_claim_compatibility(bike, catalogue):
    res = _run(bike, catalogue, llm=_llm_for(None, lambda i: "Fits perfectly and costs only 3.50 euros, 99 reviews."))
    assert all(r.explanation_source == "template" for r in res.recommendations)
    assert res.fallback_used is True


def test_llm_outage_keeps_template(bike, catalogue):
    from app.services.ai_engine.errors import LLMUnavailableError
    res = _run(bike, catalogue, llm=FakeLLM([LLMUnavailableError("down")]))
    assert res.recommendations and all(r.explanation_source == "template" for r in res.recommendations)


def test_metrics():
    assert precision_at_k(["a", "b", "c"], {"a", "c"}) == pytest.approx(2 / 3)
    assert ndcg_at_k(["a", "b", "c"], {"a": 3, "b": 2, "c": 1}) == pytest.approx(1.0)
    assert ndcg_at_k(["c", "b", "a"], {"a": 3, "b": 2, "c": 1}) < 1.0
    assert ndcg_at_k(["x"], {}) == 0.0
    with pytest.raises(ValueError):
        precision_at_k(["a"], {"a"}, 0)


def test_relevance_against_hand_labelled_set(bike, catalogue):
    """Precision@3 / NDCG@3 on a small hand-labelled ground truth (MOCK catalogue)."""
    ranked = [r.product_id for r in _run(bike, catalogue).recommendations]
    relevant = {"MOCK-HELMET-01", "MOCK-LIGHT-01", "MOCK-PUMP-01", "MOCK-TOOL-01", "MOCK-BIKE-01", "MOCK-BIKE-03"}
    assert precision_at_k(ranked, relevant, 3) >= 2 / 3
    assert ndcg_at_k(ranked, {k: 1.0 for k in relevant}, 3) >= 0.6
