import json
from pathlib import Path

from app.models.product import ProductSummary

PRODUCT_FILES = {
    "socks": "chaussettes.json",
    "gravel": "velo.json",
}


class ProductDataError(Exception):
    pass


def list_products(data_dir: Path) -> list[ProductSummary]:
    products: list[ProductSummary] = []

    for product_id, filename in PRODUCT_FILES.items():
        path = data_dir / filename
        try:
            with path.open(encoding="utf-8") as product_file:
                data = json.load(product_file)
        except (OSError, json.JSONDecodeError) as error:
            raise ProductDataError(f"Unable to read product data: {path}") from error

        products.append(
            ProductSummary(
                id=product_id,
                brand=data["brandLabel"],
                name=data["webLabel"],
                catchline=data["catchline"],
            )
        )

    return products
