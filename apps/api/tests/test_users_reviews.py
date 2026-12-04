from fastapi.testclient import TestClient

from app.repositories.json_store import JsonFileStore

USER_PAYLOAD = {
    "first_name": "Ari",
    "last_name": "Example",
    "email": "ari@example.com",
    "preferred_language": "fr",
    "experience_level": "beginner",
    "sport": "running",
    "goals": ["comfort"],
    "interests": ["running"],
    "accessibility": {"simplified_reading": True},
}


def test_user_profile_crud_keeps_private_fields_out_of_responses(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, store = api_context

    created = client.post("/api/users", json=USER_PAYLOAD)
    assert created.status_code == 201
    user = created.json()
    assert user["display_name"] == "Ari E."
    assert "email" not in user
    assert "first_name" not in user
    assert any(record["email"] == "ari@example.com" for record in store.read("users"))

    profile = client.get(f"/api/users/{user['id']}")
    assert profile.status_code == 200
    updated = client.patch(
        f"/api/users/{user['id']}",
        json={"experience_level": "intermediate"},
    )
    assert updated.status_code == 200
    assert updated.json()["experience_level"] == "intermediate"
    deleted = client.delete(f"/api/users/{user['id']}")
    assert deleted.status_code == 204
    assert not any(record["id"] == user["id"] for record in store.read("users"))


def test_user_email_is_unique_and_referenced_users_cannot_be_deleted(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, _ = api_context

    created = client.post("/api/users", json=USER_PAYLOAD)
    assert created.status_code == 201
    duplicate = client.post(
        "/api/users",
        json={**USER_PAYLOAD, "email": "ARI@example.com"},
    )
    assert duplicate.status_code == 409

    blocked = client.delete("/api/users/seed-user-001")
    assert blocked.status_code == 409


def test_reviews_are_filtered_and_new_reviews_are_unverified(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, store = api_context
    response = client.get("/api/reviews", params={"product_id": "socks"})

    assert response.status_code == 200
    assert response.json()["total"] == 38
    assert response.json()["average_rating"] is not None
    assert all(not review["verified_purchase"] for review in response.json()["items"])

    created = client.post(
        "/api/reviews",
        json={
            "product_id": "socks",
            "user_id": "seed-user-001",
            "rating": 5,
            "title": "Fits well",
            "body": "Comfortable for a regular training session.",
        },
    )
    assert created.status_code == 201
    assert created.json()["verified_purchase"] is False
    assert any(
        review["id"] == created.json()["id"]
        for review in store.read("reviews")
    )


def test_review_requires_existing_user_and_product(
    api_context: tuple[TestClient, JsonFileStore],
) -> None:
    client, _ = api_context
    payload = {
        "product_id": "socks",
        "user_id": "missing-user",
        "rating": 5,
        "title": "Test review",
        "body": "Review body.",
    }

    missing_user = client.post("/api/reviews", json=payload)
    assert missing_user.status_code == 404

    payload["user_id"] = "seed-user-001"
    payload["product_id"] = "missing-product"
    missing_product = client.post("/api/reviews", json=payload)
    assert missing_product.status_code == 404
