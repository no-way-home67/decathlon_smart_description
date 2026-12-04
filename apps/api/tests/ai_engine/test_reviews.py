from datetime import UTC, datetime

import pytest

from app.services.ai_engine import AIEngineInputError, select_relevant_reviews
from app.services.ai_engine.llm.fake import FakeLLM, NullProvider

N = NullProvider()
NOW = datetime(2026, 12, 1, tzinfo=UTC)


def sel(bike, reviews, profile=None, ctx=None, llm=None):
    return select_relevant_reviews(bike, reviews, profile, ctx, llm=llm or N, now=NOW)


def test_matching_interests_rank_first(bike, mock_reviews):
    out = sel(bike, mock_reviews, {"preferences": {"interests": ["freins", "confort"]}}, {"max_reviews": 3})
    assert out.selected[0].matched_on and out.personalized
    assert {"freins", "confort"} & set(out.selected[0].matched_on)


def test_different_interests_change_selection(bike, mock_reviews):
    a = sel(bike, mock_reviews, {"preferences": {"interests": ["freins"]}}, {"max_reviews": 2})
    b = sel(bike, mock_reviews, {"preferences": {"interests": ["bikepacking", "stabilite"]}}, {"max_reviews": 2})
    assert a.selected[0].review.review_id != b.selected[0].review.review_id


def test_balanced_includes_a_critical_review(bike, mock_reviews):
    out = sel(bike, mock_reviews, {"preferences": {"interests": ["confort"]}}, {"max_reviews": 3})
    assert any(s.stance != "positive" for s in out.selected)


def test_limit_respected_and_mock_flagged(bike, mock_reviews):
    out = sel(bike, mock_reviews, ctx={"max_reviews": 2})
    assert len(out.selected) == 2 and any("MOCK" in w for w in out.warnings)


def test_no_reviews_is_handled(bike):
    out = sel(bike, [])
    assert out.selected == [] and out.warnings and out.summary is None


def test_invalid_and_foreign_reviews_ignored(bike, mock_reviews):
    junk = [{"review_id": "z", "rating": 12, "text": "x"}, {"review_id": "o", "product_id": "OTHER", "rating": 5, "text": "autre produit"}]
    out = sel(bike, mock_reviews + junk)
    assert out.considered == len(mock_reviews)
    assert any("invalid" in w for w in out.warnings)


def test_duplicate_ids_collapsed(bike, mock_reviews):
    assert sel(bike, mock_reviews + mock_reviews).considered == len(mock_reviews)


def test_template_summary_is_grounded(bike, mock_reviews):
    out = sel(bike, mock_reviews, ctx={"language": "en", "max_reviews": 3})
    assert out.summary_source == "template" and "selected reviews" in out.summary


def test_llm_summary_accepted_or_rejected(bike, mock_reviews):
    ok = sel(bike, mock_reviews, llm=FakeLLM([{"summary": "Customers like the comfort and the brakes."}]))
    assert ok.summary_source == "llm"
    bad = sel(bike, mock_reviews, llm=FakeLLM([{"summary": "Rated 4.9/5 by 12000 riders."}]))
    assert bad.summary_source == "template"


def test_invalid_context_raises(bike, mock_reviews):
    with pytest.raises(AIEngineInputError):
        sel(bike, mock_reviews, ctx={"max_reviews": 0})
