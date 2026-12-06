from typing import Any


def estimate_cost(
    provider: str,
    model: str,
    input_tokens: int | None,
    output_tokens: int | None,
    pricing: dict[str, Any],
    thought_tokens: int | None,
) -> float | None:
    if provider == "ollama":
        return 0.0
    if input_tokens is None or output_tokens is None or thought_tokens is None:
        return None
    price = pricing.get(model)
    if not isinstance(price, dict):
        return None
    input_rate = price.get("input_per_million")
    output_rate = price.get("output_per_million")
    if not isinstance(input_rate, (int, float)) or not isinstance(output_rate, (int, float)):
        return None
    billable_output_tokens = output_tokens + thought_tokens
    return (input_tokens * input_rate + billable_output_tokens * output_rate) / 1_000_000
