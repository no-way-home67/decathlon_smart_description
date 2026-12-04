import json
from decimal import Decimal

from fastapi.testclient import TestClient

from app.repositories.json_store import JsonFileStore
from app.services.products import PRODUCT_FILES


def test_products_are_paginated_and_filtered(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, store = api_context

    response = client.get("/api/products", params={"limit": 1})
    assert response.status_code == 200
    assert response.json()["total"] == len(PRODUCT_FILES)  # 2 challenge files + extra catalogue files
    assert len(response.json()["items"]) == 1

    socks_source = json.loads(
        (store.products_dir / "chaussettes.json").read_text(encoding="utf-8")
    )
    socks = client.get(
        "/api/products",
        params={"category": socks_source["natureLabel"]},
    )
    assert socks.status_code == 200
    assert [item["id"] for item in socks.json()["items"]] == ["socks"]

    gravel_source = json.loads(
        (store.products_dir / "velo.json").read_text(encoding="utf-8")
    )
    gravel = client.get(
        "/api/products",
        params={
            "category": gravel_source["natureLabel"],
            "brand": gravel_source["brandLabel"],
        },
    )
    assert gravel.status_code == 200
    assert [item["id"] for item in gravel.json()["items"]] == ["gravel"]


def test_product_detail_preserves_complete_source_and_variants(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, store = api_context

    for product_id, filename in (
        ("socks", "chaussettes.json"),
        ("gravel", "velo.json"),
    ):
        source = json.loads(
            (store.products_dir / filename).read_text(encoding="utf-8")
        )
        response = client.get(f"/api/products/{product_id}")

        assert response.status_code == 200
        product = response.json()
        assert product["source"] == source
        assert product["brand"] == source["brandLabel"]
        assert product["category"] == source["natureLabel"]
        assert product["variants"]
        source_skus = {
            str(sku["skuId"])
            for model in source["models"]
            for sku in model.get("skus", [])
            if sku.get("skuId") is not None
        }
        assert {variant["variant_id"] for variant in product["variants"]} == source_skus
        assert all("size" in variant for variant in product["variants"])


def test_missing_product_returns_404(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, _ = api_context

    response = client.get("/api/products/not-a-product")

    assert response.status_code == 404


def test_health_reports_json_storage_and_missing_files(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, store = api_context

    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "storage": "json"}

    (store.data_dir / "users.json").unlink()
    unavailable = client.get("/api/health")
    assert unavailable.status_code == 503


def test_json_collections_have_sample_records_and_catalog_references(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    _, store = api_context
    expected_counts = {"users": 12, "reviews": 74, "orders": 12, "carts": 12}
    users = {user["id"] for user in store.read("users")}

    for collection, expected_count in expected_counts.items():
        records = store.read(collection)
        # the API writes to these files during real use (accounts, carts, orders): seed data is a minimum
        assert len(records) >= expected_count
        assert all("is_demo" not in record for record in records)

    for collection in ("reviews", "orders", "carts"):
        assert all(
            record.get("user_id") in users
            for record in store.read(collection)
            if record.get("user_id") is not None
        )

    product_details = {
        product_id: store.products_dir / filename
        for product_id, filename in (
            ("socks", "chaussettes.json"),
            ("gravel", "velo.json"),
        )
    }
    valid_variants: set[tuple[str, str, str, str]] = set()
    valid_variant_ids: set[tuple[str, str]] = set()
    for product_id, path in product_details.items():
        source = json.loads(path.read_text(encoding="utf-8"))
        for model in source["models"]:
            for sku in model.get("skus", []):
                if sku.get("skuId") is not None and sku.get("price") is not None:
                    variant_id = str(sku["skuId"])
                    valid_variants.add(
                        (
                            product_id,
                            variant_id,
                            str(sku["price"]),
                            sku["currency"],
                        )
                    )
                    valid_variant_ids.add((product_id, variant_id))

    for order in store.read("orders"):
        item = order["items"][0]
        assert (
            item["product_id"],
            item["variant_id"],
            item["unit_price"],
            item["currency"],
        ) in valid_variants
        assert item["line_total"] == str(
            Decimal(item["unit_price"]) * item["quantity"]
        )

    for cart in store.read("carts"):
        for item in cart["items"]:
            assert (item["product_id"], item["variant_id"]) in valid_variant_ids
