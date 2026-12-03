from typing import Literal

from pydantic import BaseModel


class ProductSummary(BaseModel):
    id: Literal["socks", "gravel"]
    brand: str
    name: str
    catchline: str
