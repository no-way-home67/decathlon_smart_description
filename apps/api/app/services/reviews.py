from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from app.core.errors import EntityNotFoundError
from app.models.review import ReviewCreate, ReviewPage, ReviewResponse
from app.repositories.json_store import JsonFileStore
from app.services.products import load_product_record


def _review_response(document: dict[str, Any]) -> ReviewResponse:
    return ReviewResponse.model_validate(document)


def create_review(store: JsonFileStore, payload: ReviewCreate) -> ReviewResponse:
    if load_product_record(store.products_dir, payload.product_id) is None:
        raise EntityNotFoundError("Product not found.")

    def add_review(
        collections: dict[str, list[dict[str, Any]]],
    ) -> ReviewResponse:
        user = next(
            (
                record
                for record in collections["users"]
                if record.get("id") == payload.user_id
            ),
            None,
        )
        if user is None:
            raise EntityNotFoundError("User not found.")

        document = {
            "id": uuid4().hex,
            "product_id": payload.product_id,
            "user_id": payload.user_id,
            "author_name": f"{user.get('first_name', 'Sportif')} "
            f"{user.get('last_name', '')[:1]}.".strip(),
            "rating": payload.rating,
            "title": payload.title,
            "body": payload.body,
            "verified_purchase": False,
            "status": "published",
            "created_at": datetime.now(UTC),
        }
        collections["reviews"].append(document)
        return _review_response(document)

    return store.mutate_many(("users", "reviews"), add_review)


def list_reviews(
    store: JsonFileStore,
    *,
    skip: int,
    limit: int,
    product_id: str | None,
) -> ReviewPage:
    if product_id is not None and load_product_record(store.products_dir, product_id) is None:
        raise EntityNotFoundError("Product not found.")
    reviews = [
        review
        for review in store.read("reviews")
        if review.get("status", "published") == "published"
        and (product_id is None or review.get("product_id") == product_id)
    ]
    reviews.sort(key=lambda review: review.get("created_at", ""), reverse=True)
    ratings = [review["rating"] for review in reviews]
    return ReviewPage(
        items=[_review_response(review) for review in reviews[skip : skip + limit]],
        total=len(reviews),
        average_rating=sum(ratings) / len(ratings) if ratings else None,
        skip=skip,
        limit=limit,
    )
