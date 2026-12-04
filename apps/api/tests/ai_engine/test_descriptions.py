import json

import pytest

from app.services.ai_engine import AIEngineInputError, build_sport_profile, generate_adaptive_description
from app.services.ai_engine.errors import LLMUnavailableError
from app.services.ai_engine.llm.fake import FakeLLM, NullProvider

N = NullProvider()


def gen(p, level=None, ctx=None, llm=None):
    return generate_adaptive_description(p, level, ctx, llm=llm or N)


def test_amateur_is_simpler_than_professional(bike):
    a, p = gen(bike, "amateur"), gen(bike, "professional")
    assert len(a.technical_highlights) <= 4 < len(p.technical_highlights)
    assert len(a.summary) <= len(p.summary) + 40
    assert a.suggested_sections != p.suggested_sections
    assert p.generated_by == a.generated_by == "template"


def test_professional_shows_warranty_and_limits(bike):
    p = gen(bike, "professional", {"language": "en"})
    blob = " ".join(p.maintenance_advice + p.usage_advice)
    assert "Warranty: 2" in blob and "Stated limit" in blob


def test_unknown_level_defaults_to_amateur_and_flags_it(bike):
    d = gen(bike, None)
    assert d.expertise_level.value == "amateur" and d.expertise_level_assumed is True
    assert gen(bike, "amateur").expertise_level_assumed is False


def test_level_from_profile(bike):
    prof = build_sport_profile([{"event_type": "expertise_selected", "sport": "cycling", "expertise_level": "professional"}])
    d = gen(bike, None, {"profile": prof})
    assert d.expertise_level.value == "professional" and not d.expertise_level_assumed


def test_works_for_other_product_type(socks):
    d = gen(socks, "amateur", {"language": "fr"})
    assert d.main_benefits and "Talon" in " ".join(d.main_benefits)


def test_no_invented_numbers_in_templates(bike, socks):
    from app.services.ai_engine import analyze_product
    from app.services.ai_engine.validators.grounding import facts_numbers, ungrounded_numbers

    for p in (bike, socks):
        facts = analyze_product(p)
        for lvl in ("amateur", "professional"):
            for lang in ("fr", "en"):
                d = gen(p, lvl, {"language": lang})
                texts = [d.title, d.summary, d.audio_summary_text, *d.main_benefits, *d.technical_highlights, *d.usage_advice, *d.maintenance_advice]
                assert ungrounded_numbers(texts, facts_numbers(facts)) == []


def test_missing_data_gives_warning_not_fiction():
    d = gen({"product_id": "X", "name": "Mystery"}, "professional")
    assert d.warnings and d.title == "Mystery" and d.technical_highlights == []


@pytest.mark.parametrize("bad", ["guru", 3])
def test_invalid_level_raises(bike, bad):
    with pytest.raises(AIEngineInputError):
        gen(bike, bad)


def test_invalid_product_raises():
    with pytest.raises(AIEngineInputError):
        gen({"nothing": 1})


GOOD = {
    "title": "Vélo gravel SRAM Apex",
    "summary": "Un vélo gravel confortable avec freins à disque hydrauliques.",
    "main_benefits": ["Transmission 12 vitesses", "Freins à disque hydrauliques", "Cadre aluminium"],
    "technical_highlights": ["12 vitesses", "Disques de 160 mm"],
    "usage_advice": ["Idéal pour les sorties régulières"],
    "maintenance_advice": ["Lubrifiez la transmission"],
    "audio_summary_text": "Un vélo gravel confortable.",
}


def test_valid_llm_output_is_used(bike):
    d = gen(bike, "amateur", llm=FakeLLM([GOOD]))
    assert d.generated_by == "llm" and d.title == GOOD["title"]


def test_hallucinated_numbers_are_rejected_then_retry(bike):
    bad = {**GOOD, "summary": "Pèse seulement 7 kg et coûte 499 euros."}
    llm = FakeLLM([bad, GOOD])
    d = gen(bike, "amateur", llm=llm)
    assert d.generated_by == "llm" and len(llm.calls) == 2
    assert "rejected" in llm.calls[1][1]


def test_two_bad_answers_fall_back_to_template(bike):
    bad = {**GOOD, "main_benefits": ["Garanti 25 ans"]}
    d = gen(bike, "amateur", llm=FakeLLM([bad, bad]))
    assert d.generated_by == "template" and any("rejected" in w for w in d.warnings)


@pytest.mark.parametrize("payload", ["not json at all", {"title": "x"}, [], {**GOOD, "summary": "<b>hi</b>"}])
def test_malformed_llm_output_falls_back(bike, payload):
    d = gen(bike, "amateur", llm=FakeLLM([payload, payload]))
    assert d.generated_by == "template"


def test_invented_compatibility_claim_rejected(socks):
    bad = {**GOOD, "summary": "Compatible avec tous les vélos."}
    d = gen(socks, "amateur", llm=FakeLLM([bad, bad]))
    assert d.generated_by == "template"


def test_llm_unavailable_falls_back(bike):
    d = gen(bike, "professional", llm=FakeLLM([LLMUnavailableError("429")]))
    assert d.generated_by == "template" and d.technical_highlights


def test_use_llm_false_never_calls_llm(bike):
    llm = FakeLLM([GOOD])
    gen(bike, "amateur", {"use_llm": False}, llm=llm)
    assert llm.calls == []


def test_prompt_contains_only_facts_and_no_secrets(bike):
    llm = FakeLLM([GOOD])
    gen(bike, "amateur", llm=llm)
    user = json.loads(llm.calls[0][1])
    assert set(user) == {"language", "expertise_level", "verified_facts"}


def test_intermediate_is_between_amateur_and_professional(bike):
    a, i, p = (gen(bike, lv) for lv in ("beginner", "intermediate", "expert"))
    assert (a.expertise_level.value, i.expertise_level.value, p.expertise_level.value) == ("amateur", "intermediate", "professional")
    assert len(a.technical_highlights) < len(i.technical_highlights) < len(p.technical_highlights)
    assert i.expertise_level_assumed is False


def test_backend_level_names_are_accepted(bike):
    from app.services.ai_engine.schemas import parse_level
    assert parse_level("Débutant").value == "amateur" and parse_level("EXPERT").value == "professional"
    assert parse_level("unknown") is None and parse_level(None) is None
    with pytest.raises(ValueError):
        parse_level("guru")
