import json
import os
from collections.abc import Callable, Sequence
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from threading import RLock
from typing import Any, TypeVar

COLLECTION_FILES = {
    "users": "users.json",
    "reviews": "reviews.json",
    "orders": "orders.json",
    "carts": "carts.json",
    # account secrets live apart from public profiles and are git-ignored
    "credentials": "credentials.json",
    "sessions": "sessions.json",
}

Result = TypeVar("Result")


class JsonDataError(Exception):
    pass


class JsonFileStore:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.products_dir = data_dir / "products"
        self._lock = RLock()

    def initialize(self) -> None:
        with self._lock:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            for collection in COLLECTION_FILES:
                path = self._path(collection)
                if not path.exists():
                    self._write(collection, [])
                self._load(collection)

    def check(self) -> None:
        for collection in COLLECTION_FILES:
            self.read(collection)

    def read(self, collection: str) -> list[dict[str, Any]]:
        with self._lock:
            return self._load(collection)

    def write(self, collection: str, records: list[dict[str, Any]]) -> None:
        with self._lock:
            self._write(collection, records)

    def mutate(
        self,
        collection: str,
        operation: Callable[[list[dict[str, Any]]], Result],
    ) -> Result:
        return self.mutate_many(
            (collection,),
            lambda records: operation(records[collection]),
        )

    def mutate_many(
        self,
        collections: Sequence[str],
        operation: Callable[[dict[str, list[dict[str, Any]]]], Result],
    ) -> Result:
        names = tuple(dict.fromkeys(collections))
        with self._lock:
            records = {name: self._load(name) for name in names}
            result = operation(records)
            for name in names:
                self._write(name, records[name])
            return result

    def _path(self, collection: str) -> Path:
        try:
            filename = COLLECTION_FILES[collection]
        except KeyError as error:
            raise ValueError(f"Unknown JSON collection: {collection}") from error
        return self.data_dir / filename

    def _load(self, collection: str) -> list[dict[str, Any]]:
        path = self._path(collection)
        try:
            with path.open(encoding="utf-8") as data_file:
                records = json.load(data_file)
        except (OSError, json.JSONDecodeError) as error:
            raise JsonDataError(f"Unable to read JSON data file: {path}") from error
        if not isinstance(records, list) or not all(
            isinstance(record, dict) for record in records
        ):
            raise JsonDataError(f"JSON data file must contain an array of objects: {path}")
        return records

    def _write(self, collection: str, records: list[dict[str, Any]]) -> None:
        path = self._path(collection)
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        try:
            with temporary_path.open("w", encoding="utf-8", newline="\n") as data_file:
                json.dump(
                    records,
                    data_file,
                    ensure_ascii=False,
                    indent=2,
                    default=self._json_default,
                )
                data_file.write("\n")
            os.replace(temporary_path, path)
        except OSError as error:
            raise JsonDataError(f"Unable to write JSON data file: {path}") from error
        finally:
            if temporary_path.exists():
                temporary_path.unlink()

    @staticmethod
    def _json_default(value: Any) -> str:
        if isinstance(value, (datetime, Decimal)):
            return value.isoformat() if isinstance(value, datetime) else str(value)
        raise TypeError(f"Value of type {type(value).__name__} is not JSON serializable.")
