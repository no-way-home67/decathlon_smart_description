from decimal import Decimal
from typing import Any

from fastapi.testclient import TestClient

from app.repositories.json_store import JsonFileStore

SESSION_ID = "test-session-001"
USER_ID = "seed-user-001"
SESSION_HEADERS = {"X-Session-ID": SESSION_ID}


def online_variant(client: TestClient, product_id: str = "socks") -> dict[str, Any]:
    product = client.get(f"/api/products/{product_id}").json()
    return next(
        variant
        for variant in product["variants"]
        if variant["available_online"] is True
        and variant["sellable_online"] is True
    )


def test_cart_prices_come_from_catalog_and_quantity_changes_work(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, _ = api_context
    variant = online_variant(client)
    item = {
        "product_id": "socks",
        "variant_id": variant["variant_id"],
        "quantity": 2,
    }

    rejected_price = client.post(
        "/api/carts/items",
        headers=SESSION_HEADERS,
        json={**item, "price": 0.01},
    )
    assert rejected_price.status_code == 422

    added = client.post("/api/carts/items", headers=SESSION_HEADERS, json=item)
    assert added.status_code == 200
    expected_price = Decimal(variant["price"])
    assert added.json()["items"][0]["unit_price"] == str(expected_price)
    assert added.json()["subtotal"] == str(expected_price * 2)

    increased = client.post(
        "/api/carts/items",
        headers=SESSION_HEADERS,
        json={**item, "quantity": 1},
    )
    assert increased.json()["items"][0]["quantity"] == 3
    item_id = increased.json()["items"][0]["item_id"]
    updated = client.patch(
        f"/api/carts/items/{item_id}",
        headers=SESSION_HEADERS,
        json={"quantity": 4},
    )
    assert updated.json()["items"][0]["quantity"] == 4
    removed = client.delete(
        f"/api/carts/items/{item_id}",
        headers=SESSION_HEADERS,
    )
    assert removed.json()["items"] == []


def test_cart_rejects_unknown_and_offline_variants(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, _ = api_context
    missing = client.post(
        "/api/carts/items",
        headers=SESSION_HEADERS,
        json={"product_id": "socks", "variant_id": "missing", "quantity": 1},
    )
    assert missing.status_code == 404

    product = client.get("/api/products/socks").json()
    offline = next(
        variant
        for variant in product["variants"]
        if variant["available_online"] is False
    )
    response = client.post(
        "/api/carts/items",
        headers=SESSION_HEADERS,
        json={
            "product_id": "socks",
            "variant_id": offline["variant_id"],
            "quantity": 1,
        },
    )
    assert response.status_code == 409


def test_checkout_snapshots_catalog_prices_and_is_idempotent(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, store = api_context
    variant = online_variant(client)
    added = client.post(
        "/api/carts/items",
        headers=SESSION_HEADERS,
        json={
            "product_id": "socks",
            "variant_id": variant["variant_id"],
            "quantity": 2,
        },
    )
    assert added.status_code == 200

    key_headers = {**SESSION_HEADERS, "Idempotency-Key": "checkout-test-001"}
    checked_out = client.post(
        "/api/orders/checkout",
        headers=key_headers,
        json={"user_id": USER_ID},
    )
    assert checked_out.status_code == 201
    order = checked_out.json()
    expected_total = Decimal(variant["price"]) * 2
    assert order["simulated"] is True
    assert order["total"] == str(expected_total)
    assert order["items"][0]["unit_price"] == str(Decimal(variant["price"]))
    assert any(
        record["id"] == order["id"] for record in store.read("orders")
    )

    cart = client.get("/api/carts", headers=SESSION_HEADERS)
    assert cart.json()["status"] == "checked_out"
    assert cart.json()["items"] == []

    retry = client.post("/api/orders/checkout", headers=key_headers)
    assert retry.json()["id"] == order["id"]
    history = client.get(f"/api/users/{USER_ID}/orders")
    assert history.status_code == 200
    assert history.json()["items"][0]["id"] == order["id"]


def test_checkout_rejects_empty_cart_and_missing_session_header(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, _ = api_context

    empty = client.post("/api/orders/checkout", headers=SESSION_HEADERS)
    assert empty.status_code == 409
    missing_header = client.get("/api/carts")
    assert missing_header.status_code == 422
