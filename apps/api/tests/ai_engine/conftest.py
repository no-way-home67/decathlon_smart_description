"""Shared fixtures. Makes ``app`` importable no matter where pytest is launched from."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

API_ROOT = Path(__file__).resolve().parents[2]
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from app.services.ai_engine.llm.fake import FakeLLM, NullProvider  # noqa: E402

DATA = API_ROOT / "app" / "services" / "ai_engine" / "examples" / "input"


def _load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def bike():
    return _load("velo.json")


@pytest.fixture(scope="session")
def socks():
    return _load("chaussettes.json")


@pytest.fixture(scope="session")
def catalogue():
    return _load("mock_catalogue.json")


@pytest.fixture(scope="session")
def mock_reviews():
    return _load("mock_reviews.json")


@pytest.fixture(scope="session")
def mock_events():
    return _load("mock_events.json")


@pytest.fixture()
def null_llm():
    return NullProvider()


@pytest.fixture()
def fake_llm():
    return FakeLLM
