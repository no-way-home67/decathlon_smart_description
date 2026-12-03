from fastapi import APIRouter, HTTPException, status

from app.core.config import get_settings
from app.models.product import ProductSummary
from app.services.products import ProductDataError, list_products

router = APIRouter()


@router.get("", response_model=list[ProductSummary])
def get_products() -> list[ProductSummary]:
    try:
        return list_products(get_settings().data_dir)
    except ProductDataError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Product data is unavailable.",
        ) from error
