import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import DATA_DIR
from app.core.dependencies import get_store
from app.main import app
from app.repositories.json_store import JsonFileStore


@pytest.fixture
def api_context(tmp_path: Path) -> Iterator[tuple[TestClient, JsonFileStore]]:
    data_dir = tmp_path / "data"
    shutil.copytree(DATA_DIR, data_dir)
    store = JsonFileStore(data_dir)
    store.initialize()
    app.dependency_overrides[get_store] = lambda: store

    try:
        with TestClient(app) as client:
            yield client, store
    finally:
        app.dependency_overrides.clear()
