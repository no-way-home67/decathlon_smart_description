"""Read ``products.json`` / ``users.json`` / ``reviews.json`` and keep a JSON cache.

Files use the backend (Mongo-like) document shape, so the same adapters work
whether the data comes from files or from a database later.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..errors import AIEngineInputError
from .cache import FileCache

DEFAULT_DIR = Path(__file__).resolve().parent.parent / "examples" / "seed"
_NAMES = {"products": "products_seed.json", "users": "users_seed.json", "reviews": "reviews_seed.json"}


def _id(doc: dict[str, Any]) -> str:
    v = doc.get("_id")
    if isinstance(v, dict):
        v = v.get("$oid")
    return str(v or "")


class JsonStore:
    def __init__(self, data_dir: str | Path | None = None, cache_file: str | Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir else DEFAULT_DIR
        self.cache_file = Path(cache_file) if cache_file else self.data_dir / "ai_cache.json"
        self._products = self._load("products")
        self._users = self._load("users")
        self._reviews = self._load("reviews")
        self.cache = FileCache(self.cache_file)

    # ---- data
    def _load(self, kind: str) -> list[dict[str, Any]]:
        path = self.data_dir / _NAMES[kind]
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise AIEngineInputError(f"cannot read {path}: {exc}") from exc
        if not isinstance(data, list):
            raise AIEngineInputError(f"{path} must contain a JSON list")
        return [d for d in data if isinstance(d, dict)]

    def products(self) -> list[dict[str, Any]]:
        return list(self._products)

    def product(self, product_id: str) -> dict[str, Any] | None:
        return next((p for p in self._products if _id(p) == product_id), None)

    def user(self, user_id: str | None) -> dict[str, Any] | None:
        if not user_id:
            return None
        return next((u for u in self._users if _id(u) == user_id), None)

    def users_by_id(self) -> dict[str, dict[str, Any]]:
        return {_id(u): u for u in self._users}

    def reviews(self, product_id: str) -> list[dict[str, Any]]:
        return [r for r in self._reviews if str(r.get("product_id")) == product_id]

    # ---- cache
    def cache_get(self, key: str) -> Any | None:
        return self.cache.get(key)

    def cache_put(self, key: str, value: Any) -> None:
        self.cache.put(key, value)
