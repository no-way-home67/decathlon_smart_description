"""Part-level review stats: parts are detected only from words actually present in the review text."""
from __future__ import annotations

from app.services.ai_engine.reviews.selector import select_relevant_reviews

FACTS = {"product_id": "p1", "name": "Vélo test", "category": "bike"}


def _rev(i: str, rating: float, text: str, title: str = "") -> dict:
    return {"review_id": i, "rating": rating, "text": text, "title": title}


def test_parts_detected_from_text_only() -> None:
    reviews = [
        _rev("a", 5, "Freins puissants et selle confortable."),
        _rev("b", 2, "Les pneus crèvent vite."),
        _rev("c", 4, "Très bon vélo, livraison rapide."),
    ]
    sel = select_relevant_reviews(FACTS, reviews, None, {"language": "fr", "use_llm": False})
    assert set(sel.part_stats) == {"brakes", "saddle", "tires"}
    assert sel.part_stats["brakes"].positive == 1
    assert sel.part_stats["tires"].critical == 1
    assert sel.part_stats["tires"].reviews[0].review.review_id == "b"
    # a review that names no part contributes to no part
    assert all("c" != r.review.review_id for st in sel.part_stats.values() for r in st.reviews)


def test_no_reviews_no_part_stats() -> None:
    sel = select_relevant_reviews(FACTS, [], None, {"language": "fr", "use_llm": False})
    assert sel.part_stats == {}
