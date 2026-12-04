"""Run every public function on the example data and write JSON to examples/output/.

Usage (from apps/api):  python -m app.services.ai_engine.examples.run_demo
Works offline: with LLM_PROVIDER unset or "none" it uses the deterministic templates.
Reviews and the candidate catalogue are MOCK data (the backend does not exist yet).
"""
from __future__ import annotations

import json
from pathlib import Path

from app.services.ai_engine import (
    analyze_product,
    build_sport_profile,
    generate_adaptive_description,
    recommend_products,
    search_products,
    select_relevant_reviews,
    understand_query,
)

HERE = Path(__file__).parent
IN, OUT = HERE / "input", HERE / "output"


def _load(name: str):
    return json.loads((IN / name).read_text(encoding="utf-8"))


def _dump(name: str, obj) -> None:
    data = obj.model_dump(mode="json") if hasattr(obj, "model_dump") else obj
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote output/{name}")


def main() -> None:
    OUT.mkdir(exist_ok=True)
    bike, socks = _load("velo.json"), _load("chaussettes.json")
    catalogue, reviews, events = _load("mock_catalogue.json"), _load("mock_reviews.json"), _load("mock_events.json")

    _dump("query_understanding_en.json", understand_query("I need a gravel bike for beginners under 1200 euros"))
    _dump("query_understanding_fr.json", understand_query("casque pour mon vélo gravel, budget max 50 euros"))
    _dump("product_analysis_bike.json", analyze_product(bike))
    _dump("product_analysis_socks.json", analyze_product(socks))

    profile = build_sport_profile(events, visitor_id="demo-visitor")
    _dump("sport_profile.json", profile)

    for label, product in (("bike", bike), ("socks", socks)):
        for level in ("amateur", "professional"):
            _dump(f"description_{label}_{level}_fr.json", generate_adaptive_description(product, level, {"language": "fr"}))
    _dump("description_bike_unknown_level.json", generate_adaptive_description(bike, None, {"language": "en"}))

    ctx = {"language": "en", "budget_max": 1500, "currency": "EUR"}
    _dump("recommendations_bike_no_profile.json", recommend_products(bike, catalogue, None, ctx))
    _dump("recommendations_bike_with_profile.json", recommend_products(bike, catalogue, profile, ctx))
    _dump("recommendations_bike_strict_budget.json", recommend_products(bike, catalogue, profile, {**ctx, "budget_max": 100, "budget_strict": True}))
    search_cat = _load("mock_search_catalogue.json")
    for label, text in (("generic", "vélo"), ("vtt", "VTT"), ("road", "vélo de course")):
        _dump(f"search_{label}.json", search_products(understand_query(text), search_cat, profile))
    _dump("reviews_bike_personalized.json", select_relevant_reviews(bike, reviews, profile, {"language": "fr", "max_reviews": 4}))


if __name__ == "__main__":
    main()
