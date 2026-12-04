import json
import re
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.models.product import ProductDetail, ProductSummary

from app.core.config import PRODUCTS_DIR

BASE_PRODUCT_FILES = {
    "socks": "chaussettes.json",
    "gravel": "velo.json",
}
_EXTRA_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")


def _discover_product_files(products_dir: Path) -> dict[str, str]:
    """The two challenge files plus any extra catalogue file ``<id>.json`` in data/products."""
    files = dict(BASE_PRODUCT_FILES)
    known = set(files.values())
    if products_dir.is_dir():
        for path in sorted(products_dir.glob("*.json")):
            if path.name not in known and _EXTRA_ID.match(path.stem):
                files[path.stem] = path.name
    return files


PRODUCT_FILES = _discover_product_files(PRODUCTS_DIR)


class ProductDataError(Exception):
    pass


@lru_cache(maxsize=128)
def read_product_source(data_dir: Path, product_id: str) -> dict[str, Any]:
    try:
        filename = PRODUCT_FILES[product_id]
    except KeyError as error:
        raise ProductDataError(f"Unknown product source: {product_id}") from error

    path = data_dir / filename
    try:
        with path.open(encoding="utf-8") as product_file:
            data = json.load(product_file)
    except (OSError, json.JSONDecodeError) as error:
        raise ProductDataError(f"Unable to read product data: {path}") from error

    if not isinstance(data, dict):
        raise ProductDataError(f"Product data must be a JSON object: {path}")
    return data


def _decimal(value: Any) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def _image_urls(source: dict[str, Any]) -> list[str]:
    result: list[str] = []
    for model in source.get("models", []):
        if not isinstance(model, dict):
            continue
        medias = model.get("medias")
        images = medias.get("images") if isinstance(medias, dict) else None
        product_images = images.get("product") if isinstance(images, dict) else None
        if not isinstance(product_images, list):
            continue
        for image in product_images:
            url = image.get("url") if isinstance(image, dict) else None
            if isinstance(url, str) and url not in result:
                result.append(url)
    return result


def build_product_document(product_id: str, source: dict[str, Any]) -> dict[str, Any]:
    variants: list[dict[str, Any]] = []
    prices: list[Decimal] = []
    online_prices: list[Decimal] = []
    currencies: set[str] = set()

    for model in source.get("models", []):
        if not isinstance(model, dict):
            continue
        for sku in model.get("skus", []):
            if not isinstance(sku, dict) or sku.get("skuId") is None:
                continue
            price = _decimal(sku.get("price"))
            currency = sku.get("currency")
            if price is not None:
                prices.append(price)
                if (
                    sku.get("availableOnline") is True
                    and sku.get("sellableOnline") is True
                ):
                    online_prices.append(price)
            if isinstance(currency, str):
                currencies.add(currency)
            variants.append(
                {
                    "variant_id": str(sku["skuId"]),
                    "model_id": (
                        str(model["modelId"]) if model.get("modelId") is not None else None
                    ),
                    "sku_code": sku.get("skuCode"),
                    "model_label": model.get("webLabel"),
                    "label": sku.get("sizeValueLabel") or sku.get("webLabel"),
                    "size": sku.get("size"),
                    "colors": model.get("colors", []),
                    "price": price,
                    "currency": currency if isinstance(currency, str) else None,
                    "available_online": sku.get("availableOnline"),
                    "sellable_online": sku.get("sellableOnline"),
                    "sku_available": sku.get("isSkuAvailable"),
                    "size_groups": sku.get("sizeGroups"),
                }
            )

    categories = source.get("categoriesNames")
    if not isinstance(categories, list):
        categories = []
    display_prices = online_prices or prices
    return {
        "_id": product_id,
        "product_id": product_id,
        "name": source.get("webLabel"),
        "brand": source.get("brandLabel"),
        "category": source.get("natureLabel"),
        "description": source.get("description"),
        "catchline": source.get("catchline"),
        "price": min(display_prices) if display_prices else None,
        "currency": next(iter(currencies)) if len(currencies) == 1 else None,
        "images": _image_urls(source),
        "available_online": source.get("availableOnline"),
        "sellable_online": source.get("sellableOnline"),
        "categories": categories,
        "reviews": source.get("reviews"),
        "product_benefits": source.get("productBenefits", []),
        "variants": variants,
        "source": deepcopy(source),
    }


def load_product_record(data_dir: Path, product_id: str) -> dict[str, Any] | None:
    if product_id not in PRODUCT_FILES:
        return None
    source = read_product_source(data_dir, product_id)
    return build_product_document(product_id, source)


def _response_document(document: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(document)
    result["id"] = str(result.pop("_id"))
    return result


def list_products(
    data_dir: Path,
    *,
    skip: int,
    limit: int,
    category: str | None = None,
    brand: str | None = None,
    search: str | None = None,
) -> tuple[list[ProductSummary], int]:
    products = [
        build_product_document(
            product_id,
            read_product_source(data_dir, product_id),
        )
        for product_id in PRODUCT_FILES
    ]
    if category:
        products = [
            product
            for product in products
            if (product.get("category") or "").casefold() == category.casefold()
        ]
    if brand:
        products = [
            product
            for product in products
            if (product.get("brand") or "").casefold() == brand.casefold()
        ]
    if search:
        expression = re.compile(re.escape(search), re.IGNORECASE)
        products = [
            product
            for product in products
            if any(
                isinstance(product.get(field), str)
                and expression.search(product[field])
                for field in ("name", "description", "catchline")
            )
        ]

    products.sort(key=lambda product: product.get("name") or "")
    total = len(products)
    try:
        items = [
            ProductSummary.model_validate(_response_document(product))
            for product in products[skip : skip + limit]
        ]
    except ValidationError as error:
        raise ProductDataError("Product source data is invalid.") from error
    return items, total


def get_product_detail(data_dir: Path, product_id: str) -> ProductDetail | None:
    document = load_product_record(data_dir, product_id)
    if document is None:
        return None
    try:
        return ProductDetail.model_validate(_response_document(document))
    except ValidationError as error:
        raise ProductDataError(f"Product source data is invalid: {product_id}") from error
