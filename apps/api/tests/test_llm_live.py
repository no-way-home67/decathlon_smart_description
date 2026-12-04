"""Real LLM check (Groq...). Skipped unless LLM_LIVE=1 and a key is configured.

Windows CMD:
    set LLM_PROVIDER=groq
    set LLM_API_KEY=<your key>
    set LLM_LIVE=1
    .venv\\Scripts\\python -m pytest tests/test_llm_live.py -v -s
"""
import json
import os
import time

import pytest

from app.core.config import PRODUCTS_DIR
from app.services.ai_engine import analyze_product, generate_adaptive_description
from app.services.ai_engine.cart_advisor import advise_cart
from app.services.ai_engine.config import Settings
from app.services.ai_engine.llm.factory import build_provider

LIVE = os.environ.get("LLM_LIVE") == "1" and Settings.from_env().llm_enabled
pytestmark = pytest.mark.skipif(not LIVE, reason="set LLM_LIVE=1, LLM_PROVIDER and LLM_API_KEY to run")


@pytest.fixture(scope="module")
def llm():
    return build_provider()


@pytest.fixture(scope="module")
def bike():
    data = json.loads((PRODUCTS_DIR / "velo.json").read_text(encoding="utf-8"))
    return analyze_product(data).model_copy(update={"product_id": "gravel"})


def _retry(fn, attempts=3, wait=20):
    for i in range(attempts):
        result = fn()
        if result[0]:
            return result
        if i < attempts - 1:
            time.sleep(wait)  # free tier rate limit (HTTP 429)
    return result


def test_llm_answers_json(llm):
    raw = llm.complete_json('Return exactly {"ok": true} as JSON.', "ping")
    assert raw.get("ok") is True


def test_llm_description_is_used_and_grounded(llm, bike):
    def run():
        d = generate_adaptive_description(bike, "intermediate", {"language": "fr"}, llm=llm)
        return d.generated_by == "llm", d

    ok, d = _retry(run)
    print("\n[description]", d.generated_by, d.summary[:200], d.warnings)
    assert ok, f"LLM output rejected or unavailable: {d.warnings}"


def test_llm_cart_advice(llm, bike):
    lines = [{"product_id": "gravel", "quantity": 1, "line_total": "1149.99", "currency": "EUR"}]

    def run():
        a = advise_cart(lines, {"gravel": bike}, "intermediate", "fr", llm=llm)
        return a.advice_source == "llm", a

    ok, a = _retry(run)
    print("\n[cart advice]", a.advice_source, a.advice)
    assert ok, "LLM cart advice rejected or unavailable"
