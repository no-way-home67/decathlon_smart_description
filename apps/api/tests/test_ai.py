import pytest

from app.services.ai_engine.llm import factory
from app.services.ai_engine.llm.fake import NullProvider


@pytest.fixture(autouse=True)
def no_llm(monkeypatch):
    """Tests never call a real LLM, whatever LLM_* variables are set on the machine."""
    monkeypatch.setattr(factory, "_default_provider", NullProvider())


def test_anonymous_page_defaults_to_amateur(api_context):
    client, _ = api_context
    body = client.get("/api/ai/products/gravel/page").json()
    assert body["product_id"] == "gravel"
    assert body["description"]["expertise_level"] == "amateur"
    assert body["description"]["expertise_level_assumed"] is True
    assert body["reviews"]["selected"]


def test_user_level_drives_the_description(api_context):
    client, store = api_context
    users = store.read("users")
    expert = next(u for u in users if u["experience_level"] == "expert")
    body = client.get(f"/api/ai/products/gravel/page?user_id={expert['id']}").json()
    assert body["description"]["expertise_level"] == "professional"
    assert body["level"]["source"] == "user_selected"


def test_unknown_product_and_user(api_context):
    client, _ = api_context
    assert client.get("/api/ai/products/nope/page").status_code == 404
    assert client.get("/api/ai/products/socks/page?user_id=nope").status_code == 404


def test_template_fallback_is_not_cached(api_context):
    client, store = api_context
    cache = store.data_dir / "ai_cache.json"
    cache.unlink(missing_ok=True)  # the repo may ship a pre-generated cache
    body = client.get("/api/ai/products/socks/page").json()
    assert body["description"]["generated_by"] == "template"
    assert not cache.exists()


def test_facts_endpoint(api_context):
    client, _ = api_context
    body = client.get("/api/ai/products/gravel/facts").json()
    assert body["product_id"] == "gravel"
    assert body["spec_groups"]["drivetrain"]
    assert client.get("/api/ai/products/nope/facts").status_code == 404


def test_catalogue_lists_challenge_and_extra_bikes(api_context):
    client, _ = api_context
    items = {i["id"]: i for i in client.get("/api/ai/catalogue").json()}
    assert {"gravel", "socks"} <= set(items)
    assert items["gravel"]["challenge_file"] is True and items["gravel"]["colors"][0]["hex"]
    extras = [i for i in items.values() if not i["challenge_file"]]
    for item in extras:
        assert item["sources"], item["id"]  # every extra product cites its sources
        assert item["colors"]
        if item["product_type"] == "bike":
            assert item["x3d"]["kind"]  # only bikes drive the 3D model
