"""Preços por milhão de *tokens* (PRD E5a, §5.7, M5a.3.2)."""

import pytest

from llm_memory.evaluation.pricing import PRICES_PER_MILLION, PricingError, cost_usd


def test_the_prices_are_those_of_finding_9():
    assert PRICES_PER_MILLION == {
        "claude-sonnet-5-5": (2.00, 10.00),
        "claude-haiku-5-5": (0.10, 0.50),
        "qwen/qwen3-embedding-8b": (0.0100, 0.0),  # achado 16 da E11: só entrada
    }


@pytest.mark.parametrize(
    ("model", "expected"),
    [("claude-sonnet-5-5", 2.0 + 10.0), ("claude-haiku-5-5", 0.1 + 0.5)],
)
def test_a_million_input_and_a_million_output_tokens_cost_the_table_prices(model, expected):
    assert cost_usd(model, 1_000_000, 1_000_000) == pytest.approx(expected)


def test_input_and_output_tokens_are_priced_separately():
    assert cost_usd("claude-sonnet-5-5", 500_000, 0) == pytest.approx(1.0)
    assert cost_usd("claude-sonnet-5-5", 0, 500_000) == pytest.approx(5.0)
    assert cost_usd("claude-haiku-5-5", 0, 0) == 0


def test_a_model_outside_the_table_is_an_error_without_an_invented_price():
    with pytest.raises(PricingError, match="no price for model 'claude-opus-9'"):
        cost_usd("claude-opus-9", 1, 1)
