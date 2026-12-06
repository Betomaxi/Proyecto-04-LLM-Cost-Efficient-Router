import pytest

from app.costs import estimate_cost
from app.main import hash_password, verify_password
from app.routing import heuristic_tier
from app.services import routing_efficiency_score


def test_password_hash_is_salted_and_verifies():
    first = hash_password("test-password-123")
    second = hash_password("test-password-123")

    assert first != second
    assert verify_password("test-password-123", first)
    assert not verify_password("wrong-password", first)


@pytest.mark.parametrize(
    ("prompt", "expected"),
    [
        ("What is a health check endpoint?", "cheap"),
        ("Compare database options and explain the trade-offs.", "premium"),
        ("Design a REST API for managing architecture review requests.", "medium"),
    ],
)
def test_heuristic_tier_fallback(prompt, expected):
    tier, reason = heuristic_tier(prompt)

    assert tier == expected
    assert reason


def test_cost_estimate_uses_per_million_token_rates():
    pricing = {"gemini-test": {"input_per_million": 2.0, "output_per_million": 6.0}}

    assert estimate_cost("vertex_ai", "gemini-test", 500_000, 100_000, pricing, 0) == pytest.approx(1.6)
    assert estimate_cost("vertex_ai", "gemini-test", 0, 100, pricing, 20) == pytest.approx(0.00072)
    assert estimate_cost("vertex_ai", "gemini-test", 0, 100, pricing, None) is None
    assert estimate_cost("vertex_ai", "gemini-unknown", 100, 100, pricing, 0) is None
    assert estimate_cost("ollama", "local-model", 100, 100, pricing, None) == 0


def test_thinking_ratio_uses_thought_tokens_over_all_output_tokens():
    from app.services import thinking_ratio_percent

    assert thinking_ratio_percent(80, 20) == 20
    assert thinking_ratio_percent(0, 0) == 0
    assert thinking_ratio_percent(80, None) is None


def test_routing_efficiency_score_is_on_a_zero_to_one_hundred_scale():
    assert routing_efficiency_score(0.8, 50.0) == 40.0
    assert routing_efficiency_score(None, 50.0) is None
