from app.services.ai_engine import understand_query
from app.services.ai_engine.llm.fake import FakeLLM, NullProvider
from app.services.ai_engine.errors import LLMUnavailableError


def test_english_bike_budget_beginner():
    q = understand_query("I need a gravel bike for beginners under 1200 euros", llm=NullProvider())
    assert q.language == "en" and q.product_category == "bike" and q.product_subtype == "gravel"
    assert q.sport == "cycling" and q.experience_level.value == "amateur"
    assert q.budget and q.budget.max == 1200 and q.budget.currency == "EUR"


def test_french_accessory():
    q = understand_query("casque pour mon vélo gravel, budget max 50 euros", llm=NullProvider())
    assert q.language == "fr" and q.product_category == "helmet" and q.intent == "accessory_search"
    assert q.budget.max == 50


def test_arabic():
    q = understand_query("نحب دراجة جبلية للمبتدئين", llm=NullProvider())
    assert q.language == "ar" and q.experience_level.value == "amateur"


def test_socks_are_not_accessory_intent():
    q = understand_query("chaussettes de tennis", llm=NullProvider())
    assert q.product_category == "socks" and q.intent != "accessory_search"


def test_empty_query_is_rejected():
    import pytest
    from app.services.ai_engine import AIEngineInputError

    for bad in ("   ", "", None, 5):
        with pytest.raises(AIEngineInputError):
            understand_query(bad, llm=NullProvider())


def test_gibberish_has_low_confidence():
    q = understand_query("zzqx plorb", llm=NullProvider())
    assert q.confidence < 0.65 and q.intent == "unknown"


def test_llm_fills_gaps_but_cannot_invent_budget():
    llm = FakeLLM([{"language": "ar", "experience_level": "amateur", "budget": {"max": 999, "currency": "EUR"}, "terrain": ["gravel", "moon"]}])
    q = understand_query("bch nchri velo lel gravel", llm=llm)
    assert q.source == "hybrid"
    assert q.budget is None  # 999 is not in the query
    assert "moon" not in q.terrain


def test_llm_failure_falls_back_to_rules():
    llm = FakeLLM([LLMUnavailableError("down")])
    q = understand_query("bch nchri velo lel gravel", llm=llm)
    assert q.source == "rules"


def test_llm_not_called_when_rules_are_confident():
    llm = FakeLLM([])
    understand_query("I need a gravel bike for beginners under 1200 euros", llm=llm)
    assert llm.calls == []
