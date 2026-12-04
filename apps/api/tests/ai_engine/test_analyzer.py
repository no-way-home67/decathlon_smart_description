import pytest

from app.services.ai_engine import AIEngineInputError, analyze_product


def test_socks_real_json(socks):
    f = analyze_product(socks)
    assert f.product_id == "300219"
    assert f.product_type == "socks" and f.sport == "tennis"
    assert f.target_expertise == "amateur"
    assert f.weight_kg == pytest.approx(0.112)
    assert f.price.min is not None and f.price.currency


def test_bike_real_json(bike):
    f = analyze_product(bike)
    assert f.product_type == "bike" and f.product_subtype == "gravel" and f.sport == "cycling"
    assert f.target_expertise == "professional"
    assert {"brake:disc", "gears:12", "wheel_size:700"} <= set(f.compat_tokens)
    assert "drivetrain" in f.spec_groups and "brakes" in f.spec_groups


def test_idempotent_on_normalized(bike):
    f = analyze_product(bike)
    assert analyze_product(f) == f
    assert analyze_product(f.model_dump(mode="json")).product_id == f.product_id


def test_missing_data_is_reported_not_invented():
    f = analyze_product({"product_id": "X1", "name": "Mystery item"})
    assert f.price.min is None and f.rating.average is None
    assert f.missing_fields


@pytest.mark.parametrize("bad", [None, 42, "text", {}, {"foo": "bar"}, []])
def test_invalid_input_raises(bad):
    with pytest.raises(AIEngineInputError):
        analyze_product(bad)
