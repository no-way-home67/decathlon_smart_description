"""End-to-end journey through the API: anonymous visit, account, cart, AI suggestions, checkout."""
from decimal import Decimal

import pytest

from app.services.ai_engine.llm import factory
from app.services.ai_engine.llm.fake import NullProvider
from app.services.auth import hash_password, verify_password

ACCOUNT = {
    "first_name": "Sami",
    "last_name": "Ben Ali",
    "email": "sami.test@example.com",
    "password": "correct horse battery",
    "experience_level": "expert",
    "sport": "cycling",
    "goals": ["bikepacking"],
}


@pytest.fixture(autouse=True)
def no_llm(monkeypatch):
    monkeypatch.setattr(factory, "_default_provider", NullProvider())


def test_password_hash_roundtrip():
    encoded = hash_password("s3cret-pass")
    assert encoded.startswith("scrypt$") and "s3cret" not in encoded
    assert verify_password("s3cret-pass", encoded)
    assert not verify_password("wrong-pass", encoded)
    assert not verify_password("x", "garbage")


def test_register_login_me_logout(api_context):
    client, store = api_context
    reg = client.post("/api/auth/register", json=ACCOUNT)
    assert reg.status_code == 201
    body = reg.json()
    assert body["token"] and body["user"]["experience_level"] == "expert"
    assert "password" not in str(body["user"]) and "email" not in body["user"]
    # secrets are stored apart from public profiles, hashed
    assert all("password" not in str(u) for u in store.read("users"))
    cred = store.read("credentials")[-1]
    assert cred["password_hash"].startswith("scrypt$")
    assert all(body["token"] not in str(s) for s in store.read("sessions"))

    assert client.post("/api/auth/register", json=ACCOUNT).status_code == 409
    assert client.post("/api/auth/login", json={"email": ACCOUNT["email"], "password": "nope-nope"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "nope-nope"}).status_code == 401

    login = client.post("/api/auth/login", json={"email": "SAMI.TEST@example.com", "password": ACCOUNT["password"]})
    assert login.status_code == 200
    token = login.json()["token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["id"] == body["user"]["id"]
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer forged"}).status_code == 401
    assert client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"}).status_code == 204
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_password_too_short_is_rejected(api_context):
    client, _ = api_context
    assert client.post("/api/auth/register", json={**ACCOUNT, "password": "short"}).status_code == 422


def test_full_journey_anonymous_then_account(api_context):
    client, _ = api_context
    session = {"X-Session-ID": "e2e-session-0001"}

    # anonymous visitor: accessible level, suggestions without account
    anon = client.get("/api/ai/products/gravel/page").json()
    assert anon["description"]["expertise_level"] == "amateur"
    sugg = client.get("/api/ai/products/gravel/suggestions").json()
    assert sugg[0]["id"] == "helmet" and sugg[0]["priority"] == "essential"

    # empty cart advice
    empty = client.get("/api/ai/cart/suggestions", headers=session).json()
    assert empty["items_count"] == 0 and empty["suggestions"] == []

    # add the bike (first available size) to the cart
    product = client.get("/api/products/gravel").json()
    variant = next(v for v in product["variants"] if v["sku_available"] and v["available_online"])
    cart = client.post("/api/carts/items", headers=session, json={"product_id": "gravel", "variant_id": variant["variant_id"], "quantity": 1})
    assert cart.status_code == 200

    # account created after browsing: page and cart advice adapt to the expert profile
    user = client.post("/api/auth/register", json=ACCOUNT).json()["user"]
    page = client.get(f"/api/ai/products/gravel/page?user_id={user['id']}").json()
    assert page["description"]["expertise_level"] == "professional"
    advice = client.get(f"/api/ai/cart/suggestions?user_id={user['id']}", headers=session).json()
    assert advice["items_count"] == 1
    assert Decimal(advice["subtotal"]) == Decimal(str(variant["price"]))
    ids = [s["id"] for s in advice["suggestions"]]
    assert ids[:2] == ["helmet", "lights"] and "tubeless" in ids and "bags" in ids
    assert all(s["grounded_on"] for s in advice["suggestions"] if s["id"] in ("tubeless", "pads", "bags"))
    assert advice["advice_source"] == "template" and "casque" in advice["advice"].lower()

    # checkout is recorded for the account
    order = client.post("/api/orders/checkout", headers=session, json={"user_id": user["id"]})
    assert order.status_code == 201
    history = client.get(f"/api/users/{user['id']}/orders").json()
    assert history["total"] == 1
