import json

import httpx

from app.config import settings
from app.providers import ProviderError

TIERS = {"cheap", "medium", "premium"}


async def classify_prompt(prompt: str, classifier_model: str) -> tuple[str, str, bool]:
    system = (
        "Classify the required reasoning effort for an infrastructure architecture assistant. "
        'Return only JSON: {"tier":"cheap|medium|premium","reason":"brief explanation"}. '
        "cheap is a direct fact or short explanation; medium is a comparison, design, or multi-step task; "
        "premium is a complex architecture decision, deep trade-off analysis, or multi-constraint plan."
    )
    try:
        async with httpx.AsyncClient(timeout=min(settings.request_timeout_seconds, 45.0)) as client:
            response = await client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/chat",
                json={
                    "model": classifier_model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt},
                    ],
                    "think": False,
                    "stream": False,
                    "format": "json",
                    "options": {"num_predict": 128},
                },
            )
            response.raise_for_status()
            raw = response.json().get("message", {}).get("content", "")
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise ValueError("Classifier response must be a JSON object.")
        tier = result.get("tier")
        reason = result.get("reason")
        if tier not in TIERS or not isinstance(reason, str) or not reason.strip():
            raise ValueError("Classifier response did not match the required schema.")
        return tier, reason.strip()[:500], False
    except (httpx.HTTPError, ValueError, TypeError, json.JSONDecodeError, KeyError) as error:
        tier, reason = heuristic_tier(prompt)
        return tier, f"Local classifier unavailable; deterministic heuristic used ({type(error).__name__}). {reason}", True


def heuristic_tier(prompt: str) -> tuple[str, str]:
    normalized = prompt.lower()
    premium_signals = (
        "trade-off",
        "tradeoff",
        "multi-cloud",
        "multicloud",
        "scaling strategy",
        "security architecture",
        "design an end-to-end",
        "compare alternatives",
        "migration plan",
    )
    medium_signals = (
        "design",
        "compare",
        "explain how",
        "implementation",
        "architecture",
        "debug",
        "analyze",
    )
    if any(signal in normalized for signal in premium_signals) or len(prompt) > 1800:
        return "premium", "Complex design, trade-off, or multi-constraint signals were detected."
    if any(signal in normalized for signal in medium_signals) or len(prompt.split()) > 60:
        return "medium", "A design, comparison, or multi-step signal was detected."
    return "cheap", "The prompt appears to be a short, direct question."
