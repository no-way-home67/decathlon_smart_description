from __future__ import annotations

import json
import shutil

from app.services.ai_engine.llm.fake import NullProvider
from app.services.ai_engine.store import JsonStore, build_product_page
from app.services.ai_engine.store.json_store import DEFAULT_DIR


def _store(tmp_path):
    for n in ("products_seed.json", "users_seed.json", "reviews_seed.json"):
        shutil.copy(DEFAULT_DIR / n, tmp_path / n)
    return JsonStore(tmp_path)


def test_anonymous_page_is_amateur_and_assumed(tmp_path):
    page = build_product_page(_store(tmp_path), "grvl-af", llm=NullProvider())
    assert page.description.expertise_level.value == "amateur"
    assert page.description.expertise_level_assumed is True
    assert page.reviews.selected


def test_user_level_is_used(tmp_path):
    s = _store(tmp_path)
    users = json.loads((tmp_path / "users_seed.json").read_text(encoding="utf-8"))
    pro = next(u for u in users if u.get("experience_level") == "expert")
    page = build_product_page(s, "grvl-af", str(pro["_id"]), llm=NullProvider())
    assert page.description.expertise_level.value == "professional"
    assert page.level.source == "user_selected"


def test_template_fallback_is_not_cached(tmp_path):
    s = _store(tmp_path)
    build_product_page(s, "grvl-af", llm=NullProvider())
    assert not (tmp_path / "ai_cache.json").exists()


def test_unknown_product_raises(tmp_path):
    import pytest
    from app.services.ai_engine import AIEngineInputError
    with pytest.raises(AIEngineInputError):
        build_product_page(_store(tmp_path), "nope", llm=NullProvider())


def test_cached_description_is_reused_after_reload(tmp_path):
    s = _store(tmp_path)
    page = build_product_page(s, "grvl-af", llm=NullProvider())
    s.cache_put("description:grvl-af:amateur:fr", page.description.model_dump(mode="json"))
    again = build_product_page(JsonStore(tmp_path), "grvl-af", llm=NullProvider())
    assert again.from_cache is True
