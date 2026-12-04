import json

import pytest

from app.services.ai_engine import AIEngineInputError, generate_adaptive_description, select_relevant_reviews
from app.services.ai_engine.adapters import (
    events_from_cart,
    events_from_orders,
    language_from_user,
    level_from_user,
    product_from_doc,
    profile_from_user,
    review_from_doc,
    reviews_from_docs,
    verified_pairs_from_orders,
)
from app.services.ai_engine.llm.fake import NullProvider
from tests.ai_engine.conftest import DATA

SEED = DATA.parent / "seed"
U1, U2, U3 = "a00000000000000000000001", "a00000000000000000000002", "a00000000000000000000003"  # Amine, Sarra, Karim


def seed(name):
    return json.loads((SEED / f"{name}_seed.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def products():
    return {p["_id"]: p for p in seed("products")}


@pytest.fixture(scope="module")
def users():
    return {u["_id"]: u for u in seed("users")}


@pytest.fixture(scope="module")
def reviews():
    return seed("reviews")


def test_seed_matches_backend_schema(products, users, reviews):
    assert set(products["grvl-af"]) >= {"_id", "name", "brand", "category", "description", "price", "images", "highlights", "variants", "attributes", "rating", "created_at", "updated_at"}
    assert set(reviews[0]) == {"_id", "product_id", "user_id", "rating", "title", "comment", "status", "is_demo", "created_at"}
    assert all(r["is_demo"] is True for r in reviews) and all(u["is_demo"] for u in users.values())
    assert len(reviews) == 60 and {r["user_id"] for r in reviews} <= set(users)


def test_full_product_uses_all_catalogue_detail(products):
    f = product_from_doc(products["grvl-af"])
    assert f.product_id == "grvl-af" and f.product_type == "bike" and f.product_subtype == "gravel"
    assert f.spec_groups.get("brakes") and f.maintenance_advice and f.warranty_years == 2


def test_thin_product_is_mapped_not_invented():
    thin = {"_id": "grvl-af", "name": "Gravel GRVL AF", "brand": "Van Rysel", "category": "cycling", "price": {"amount": 999.99, "currency": "EUR"}, "attributes": {"frame": "Aluminium", "weight": "11.3 kg", "transmission": "SRAM Apex"}, "rating": {"average": 4.5, "count": 120}}
    f = product_from_doc(thin)
    assert f.product_type == "bike" and f.sport == "cycling" and f.price.min == 999.99
    d = generate_adaptive_description(f, "expert", {"language": "fr"}, llm=NullProvider())
    assert d.technical_highlights == ["frame: Aluminium", "weight: 11.3 kg", "transmission: SRAM Apex"]
    assert "detailed_specs" in f.missing_fields


def test_bad_product_doc():
    with pytest.raises(AIEngineInputError):
        product_from_doc({"name": "no id"})


@pytest.mark.parametrize("raw,expected", [("beginner", "amateur"), ("intermediate", "intermediate"), ("expert", "professional"), ("Débutant", "amateur"), (None, None), ("weird", None)])
def test_user_level_mapping(raw, expected):
    level = level_from_user({"experience_level": raw})
    assert (level.value if level else None) == expected
    assert level_from_user(None) is None


def test_language_from_user():
    assert language_from_user({"preferred_language": "ar"}) == "ar"
    assert language_from_user({"preferred_language": "xx"}) == "fr" and language_from_user(None) == "fr"


def test_reviews_join_users_orders_and_filter_unpublished(reviews, users):
    docs = reviews[:3] + [{**reviews[3], "status": "pending"}, {"_id": "x", "product_id": "grvl-af", "rating": 9, "comment": "bad"}]
    orders = [{"user_id": reviews[0]["user_id"], "status": "confirmed", "items": [{"product_id": "grvl-af"}]}, {"user_id": reviews[1]["user_id"], "status": "cancelled", "items": [{"product_id": "grvl-af"}]}]
    items = reviews_from_docs(docs, users, verified_pairs_from_orders(orders))
    assert len(items) == 3
    assert items[0].verified_purchase and not items[1].verified_purchase
    assert items[0].reviewer_level.value == "intermediate" and items[0].reviewer_sport == "cycling"
    assert all(i.source == "MOCK" for i in items) and items[0].text.startswith("Très confortable")


def test_review_without_demo_flag_is_not_labelled_mock():
    item = review_from_doc({"_id": {"$oid": "abc"}, "product_id": "p", "rating": 4, "comment": "Bien", "created_at": "2026-11-01T10:00:00Z"})
    assert item.review_id == "abc" and item.source is None and item.date is not None


def test_intermediate_user_gets_adventure_reviews_first(products, users, reviews):
    amine = users[U1]
    profile = profile_from_user(amine)
    assert profile.expertise["general"].level.value == "intermediate" and profile.expertise["general"].source == "user_selected"
    assert {"adventure", "gravel"} <= set(profile.preferences.interests)
    facts = product_from_doc(products["grvl-af"])
    revs = reviews_from_docs([r for r in reviews if r["product_id"] == "grvl-af"], users)
    out = select_relevant_reviews(facts, revs, profile, {"language": "fr", "max_reviews": 4}, llm=NullProvider())
    assert out.personalized and len(out.selected) == 4
    assert any(s.stance != "positive" for s in out.selected)
    top = out.selected[0]
    assert {"adventure", "aventure", "gravel", "bikepacking", "chemin", "chemins"} & set(top.matched_on)
    assert out.theme_counts["comfort"] >= 5 and "brakes" in out.theme_counts


def test_different_users_see_different_reviews(products, users, reviews):
    facts = product_from_doc(products["grvl-af"])
    revs = reviews_from_docs([r for r in reviews if r["product_id"] == "grvl-af"], users)
    tops = {}
    for uid in (U1, U3, U2):
        p = profile_from_user(users[uid])
        tops[uid] = [s.review.review_id for s in select_relevant_reviews(facts, revs, p, {"max_reviews": 3}, llm=NullProvider()).selected]
    assert len({tuple(v) for v in tops.values()}) >= 2


def test_anonymous_user_defaults_to_beginner(products):
    facts = product_from_doc(products["grvl-af"])
    d = generate_adaptive_description(facts, level_from_user(None), {"language": "fr"}, llm=NullProvider())
    assert d.expertise_level.value == "amateur" and d.expertise_level_assumed
    assert profile_from_user(None, visitor_id="session_123").visitor_id == "session_123"


def test_events_from_cart_and_orders(products):
    facts = {"grvl-af": product_from_doc(products["grvl-af"])}
    cart = {"_id": "c1", "session_id": "session_123", "updated_at": "2026-12-03T10:30:00Z", "items": [{"item_id": "item_001", "product_id": "grvl-af", "quantity": 1}]}
    ev = events_from_cart(cart, facts)
    assert ev[0]["event_type"] == "cart_add" and ev[0]["product_subtype"] == "gravel"
    p = profile_from_user(None, None, ev, visitor_id="session_123")
    assert p.category_interests["bike:gravel"] > 0
    p2 = profile_from_user(None, p, ev)  # same cart sent again: counted once
    assert p2.category_interests == p.category_interests
    orders = [{"order_number": "ORD-1", "status": "confirmed", "created_at": "2026-12-03T10:00:00Z", "items": [{"product_id": "grvl-af"}]}, {"order_number": "ORD-2", "status": "pending", "items": [{"product_id": "grvl-af"}]}]
    assert [e["event_id"] for e in events_from_orders(orders, facts)] == ["order:ORD-1:grvl-af"]
    # purchases are ignored unless the user authorised purchase history
    assert "purchase" not in profile_from_user(None, None, events_from_orders(orders, facts)).observed.event_counts
