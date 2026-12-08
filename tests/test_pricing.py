import pytest

from llm_trace.pricing import PRICES, cost_usd


def test_cost_math():
    # mock-small: 0.15/0.60 per 1M -> 1M in + 1M out = $0.75
    assert abs(cost_usd("mock-small", 1_000_000, 1_000_000) - 0.75) < 1e-12


def test_cost_zero_tokens():
    assert cost_usd("mock-mid", 0, 0) == 0.0


def test_unknown_model_raises():
    with pytest.raises(KeyError):
        cost_usd("no-such-model", 1, 1)


def test_custom_prices_override():
    assert cost_usd("x", 1_000_000, 0, {"x": (2.0, 0.0)}) == 2.0
