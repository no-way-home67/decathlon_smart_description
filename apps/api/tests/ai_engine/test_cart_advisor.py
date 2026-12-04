from __future__ import annotations

from app.services.ai_engine import analyze_product
from app.services.ai_engine.cart_advisor import advise_cart, suggest_gear
from app.services.ai_engine.llm.fake import FakeLLM, NullProvider

LINE = {"product_id": "bike", "quantity": 1, "line_total": "1149.99", "currency": "EUR"}


def _bike(bike):
    return analyze_product(bike).model_copy(update={"product_id": "bike"})


def test_bike_gets_safety_first(bike):
    ids = [s.id for s in suggest_gear([_bike(bike)], "amateur")]
    assert ids[:2] == ["helmet", "lights"]
    assert all(s.priority != "optional" for s in suggest_gear([_bike(bike)], "amateur"))


def test_grounded_suggestions_cite_the_sheet(bike):
    by_id = {s.id: s for s in suggest_gear([_bike(bike)], "professional")}
    assert any("tubeless" in g.lower() for g in by_id["tubeless"].grounded_on)
    assert any("110" in g for g in by_id["bags"].grounded_on)


def test_socks_never_get_bike_gear(socks):
    suggestions = suggest_gear([analyze_product(socks)], "professional")
    by_id = {suggestion.id: suggestion for suggestion in suggestions}
    assert {"court_shoes", "sportswear", "racket_accessories"} <= by_id.keys()
    assert not {"helmet", "lights", "repair"} & by_id.keys()
    assert all(suggestion.grounded_on for suggestion in suggestions)


def test_cart_totals_and_template(bike):
    a = advise_cart([LINE, {**LINE, "quantity": 2, "line_total": "2299.98"}], {"bike": _bike(bike)}, llm=NullProvider())
    assert a.items_count == 3 and a.subtotal == "3449.97" and a.advice_source == "template"


def test_unknown_product_is_reported(bike):
    a = advise_cart([{**LINE, "product_id": "ghost"}], {}, llm=NullProvider())
    assert a.warnings and a.suggestions == []


def test_llm_advice_accepted_when_grounded(bike):
    llm = FakeLLM([{"advice": "Pensez au casque et à l'éclairage avant votre première sortie gravel."}])
    a = advise_cart([LINE], {"bike": _bike(bike)}, llm=llm)
    assert a.advice_source == "llm"


def test_llm_advice_with_invented_number_rejected(bike):
    llm = FakeLLM([{"advice": "Ajoutez un casque à 49 euros."}])
    assert advise_cart([LINE], {"bike": _bike(bike)}, llm=llm).advice_source == "template"


def test_llm_advice_with_compatibility_claim_rejected(bike):
    llm = FakeLLM([{"advice": "Ce casque est compatible avec votre vélo."}])
    assert advise_cart([LINE], {"bike": _bike(bike)}, llm=llm).advice_source == "template"


def test_no_lights_suggested_when_the_bike_has_them(bike):
    data = dict(bike)
    data["structurationValues"] = [*bike.get("structurationValues", []), {"structurationTypeLabel": "Éclairage", "structurationValueLabel": "dynamo bouteille"}]
    ids = [s.id for s in suggest_gear([analyze_product(data)], "amateur")]
    assert "helmet" in ids and "lights" not in ids
