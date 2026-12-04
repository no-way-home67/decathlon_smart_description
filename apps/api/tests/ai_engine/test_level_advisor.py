from __future__ import annotations

from app.services.ai_engine import analyze_product, suggest_level
from app.services.ai_engine.llm.fake import FakeLLM, NullProvider


def _facts(bike):
    return analyze_product(bike)


def test_unknown_user_defaults_to_amateur(bike):
    s = suggest_level(_facts(bike), llm=NullProvider())
    assert s.level.value == "amateur" and s.assumed and s.source == "default"


def test_llm_picks_level_from_hints(bike):
    llm = FakeLLM([{"level": "intermediate", "confidence": 0.7, "reasons": ["<b>trains</b> often"]}])
    s = suggest_level(_facts(bike), hints={"goals": ["competition"]}, llm=llm)
    assert s.level.value == "intermediate" and s.source == "llm"
    assert "<" not in s.reasons[0]


def test_invalid_llm_level_falls_back_to_rules(bike):
    s = suggest_level(_facts(bike), llm=FakeLLM([{"level": "wizard"}]))
    assert s.level.value == "amateur" and s.source == "default"


def test_llm_failure_falls_back(bike):
    s = suggest_level(_facts(bike), llm=FakeLLM(["not json"]))
    assert s.level.value == "amateur"


def test_strong_signal_not_overruled_by_two_steps(bike):
    hints = {"query_level": "expert"}
    # query hint has confidence 0.6 (<0.7): the LLM may adjust it
    s = suggest_level(_facts(bike), hints=hints, llm=FakeLLM([{"level": "amateur"}]))
    assert s.level.value == "amateur"
    assert suggest_level(_facts(bike), hints=hints, llm=NullProvider()).level.value == "professional"


def test_use_llm_false_skips_llm(bike):
    llm = FakeLLM([{"level": "professional"}])
    s = suggest_level(_facts(bike), use_llm=False, llm=llm)
    assert llm.calls == [] and s.level.value == "amateur"
