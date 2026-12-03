from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.core.dependencies import get_store
from app.core.errors import EntityNotFoundError
from app.models.product import ProductDetail, ProductSummary
from app.repositories.json_store import JsonFileStore
from app.services.products import ProductDataError, get_product_detail, list_products

router = APIRouter()


class ProductPage(BaseModel):
    items: list[ProductSummary]
    total: int
    skip: int
    limit: int


@router.get("", response_model=ProductPage)
def get_products(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    category: str | None = Query(default=None, min_length=1, max_length=100),
    brand: str | None = Query(default=None, min_length=1, max_length=100),
    search: str | None = Query(default=None, min_length=1, max_length=100),
    store: JsonFileStore = Depends(get_store),
) -> ProductPage:
    try:
        items, total = list_products(
            store.products_dir,
            skip=skip,
            limit=limit,
            category=category,
            brand=brand,
            search=search,
        )
    except ProductDataError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Product catalog data is unavailable.",
        ) from error
    return ProductPage(items=items, total=total, skip=skip, limit=limit)


@router.get("/{product_id}", response_model=ProductDetail)
def get_product(
    product_id: str,
    store: JsonFileStore = Depends(get_store),
) -> ProductDetail:
    product = get_product_detail(store.products_dir, product_id)
    if product is None:
        raise EntityNotFoundError("Product not found.")
    return product
