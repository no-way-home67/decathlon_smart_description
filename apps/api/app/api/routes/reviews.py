from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import get_store
from app.models.review import ReviewCreate, ReviewPage, ReviewResponse
from app.repositories.json_store import JsonFileStore
from app.services.reviews import create_review, list_reviews

router = APIRouter()


@router.get("", response_model=ReviewPage)
def get_reviews(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    product_id: str | None = Query(default=None, min_length=1, max_length=80),
    store: JsonFileStore = Depends(get_store),
) -> ReviewPage:
    return list_reviews(
        store,
        skip=skip,
        limit=limit,
        product_id=product_id,
    )


@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def post_review(
    payload: ReviewCreate,
    store: JsonFileStore = Depends(get_store),
) -> ReviewResponse:
    return create_review(store, payload)
