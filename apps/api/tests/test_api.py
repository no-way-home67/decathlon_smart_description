from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_check() -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_product_catalog_returns_both_products() -> None:
    response = client.get("/api/v1/products")

    assert response.status_code == 200
    products = response.json()
    assert [product["id"] for product in products] == ["socks", "gravel"]
