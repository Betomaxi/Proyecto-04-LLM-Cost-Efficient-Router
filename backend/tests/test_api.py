import pytest

from app import services
from app.providers import Generation, ProviderError


def create_account(client, username="alice"):
    response = client.post(
        "/api/auth/register",
        json={"username": username, "password": "correct-horse-123"},
    )
    assert response.status_code == 201
    return response


def test_authentication_and_user_scoped_history(client):
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/auth/me").json() == {"user": None}
    create_account(client)
    assert client.get("/api/auth/me").json()["user"]["username"] == "alice"
    client.post("/api/auth/logout")
    create_account(client, "bob")

    response = client.get("/api/history")
    assert response.status_code == 200
    assert response.json() == []


def test_chat_uses_manual_tier_and_persists_response(client, monkeypatch):
    create_account(client)

    async def fake_generate(provider, model, prompt, system_instruction, max_output_tokens, think=False):
        assert provider == "ollama"
        assert model
        return Generation("Use a readiness endpoint.", 12, 8, 2, "Check the service state.")

    monkeypatch.setattr(services, "generate", fake_generate)
    response = client.post(
        "/api/chat",
        json={"prompt": "Explain a health check.", "tier": "cheap", "provider": "ollama"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["response"] == "Use a readiness endpoint."
    assert payload["requested_tier"] == "cheap"
    assert payload["routed_tier"] == "cheap"
    assert payload["effective_provider"] == "ollama"
    assert payload["estimated_cost_usd"] == 0
    assert payload["thought_tokens"] == 2
    assert payload["thoughts"] == "Check the service state."
    assert payload["billable_output_tokens"] == 10
    assert payload["thinking_ratio_percent"] == 20
    saved = client.get("/api/history").json()[0]
    assert saved["id"] == payload["id"]
    assert saved["thought_tokens"] == 2
    assert saved["thoughts"] == "Check the service state."
    exported = client.get("/api/history/export")
    assert exported.status_code == 200
    assert "thought_tokens" in exported.text
    assert "Check the service state." in exported.text

    metrics = client.get("/api/metrics").json()
    assert metrics["total_thought_tokens"] == 2
    assert metrics["total_billable_output_tokens"] == 10
    assert metrics["avg_thinking_ratio_percent"] == 20


def test_gcp_failure_is_recorded_as_local_degraded_fallback(client, monkeypatch):
    create_account(client)

    async def fake_classify(prompt, model):
        return "premium", "Detailed design question.", False

    calls = []

    async def fake_generate(provider, model, prompt, system_instruction, max_output_tokens, think=False):
        calls.append(provider)
        if provider != "ollama":
            raise ProviderError("quota unavailable")
        return Generation("Local fallback answer.", 20, 10, 4, "Consider a local recovery.")

    monkeypatch.setattr(services, "classify_prompt", fake_classify)
    monkeypatch.setattr(services, "generate", fake_generate)
    response = client.post(
        "/api/chat",
        json={"prompt": "Design a distributed system.", "tier": "auto", "provider": "vertex_ai"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert calls == ["vertex_ai", "ollama"]
    assert payload["routed_tier"] == "premium"
    assert payload["effective_tier"] == "medium"
    assert payload["effective_provider"] == "ollama"
    assert payload["fallback_used"] is True
    assert "quota unavailable" in payload["fallback_reason"]


def test_failed_generation_returns_explicit_error_and_keeps_history(client, monkeypatch):
    create_account(client)

    async def fake_generate(provider, model, prompt, system_instruction, max_output_tokens, think=False):
        raise ProviderError("offline")

    monkeypatch.setattr(services, "generate", fake_generate)
    response = client.post(
        "/api/chat",
        json={"prompt": "Explain DNS.", "tier": "cheap", "provider": "ollama"},
    )

    assert response.status_code == 502
    history = client.get("/api/history").json()
    assert len(history) == 1
    assert history[0]["status"] == "error"
    assert "offline" in history[0]["error_message"]


def test_settings_hide_provider_secrets_and_accept_model_rates(client):
    create_account(client)

    response = client.patch(
        "/api/settings",
        json={
            "models": {"ollama_cheap": "qwen3.5:4b"},
            "pricing": {"sample": {"input_per_million": 1.0, "output_per_million": 2.0}},
        },
    )

    assert response.status_code == 200
    assert response.json()["models"]["ollama_cheap"] == "qwen3.5:4b"
    assert "google_api_key" not in response.json()


def test_benchmark_judges_each_case_and_records_judge_metadata(client, monkeypatch):
    create_account(client)

    async def fake_classify(prompt, model):
        return "cheap", "Mocked route.", False

    async def fake_generate(provider, model, prompt, system_instruction, max_output_tokens, think=False):
        if "quality evaluator" in system_instruction:
            return Generation('{"score":4,"rationale":"Clear and relevant."}', 80, 12, 0, "")
        return Generation("A helpful infrastructure answer.", 20, 12, 3, "Reasoning summary.")

    monkeypatch.setattr(services, "classify_prompt", fake_classify)
    monkeypatch.setattr(services, "generate", fake_generate)
    response = client.post(
        "/api/benchmarks/run",
        json={"judge_provider": "ollama", "judge_model": "judge-test:4b"},
    )

    assert response.status_code == 200
    result = response.json()
    assert result["total_cases"] == 6
    assert result["judge_provider"] == "ollama"
    assert result["judge_model"] == "judge-test:4b"
    assert all(case["judge_score"] == 4 for case in result["results"])
    assert all(case["judged_at"] for case in result["results"])
    assert all(case["judge_thought_tokens"] == 0 for case in result["results"])
    assert all(case["judge_thoughts"] == "" for case in result["results"])
    metrics = client.get("/api/metrics").json()
    assert metrics["known_judge_evaluations"] == 6
    assert metrics["estimated_judge_cost_usd"] == 0
    latest = client.get("/api/benchmarks/latest").json()
    assert latest["results"][0]["judge_model"] == "judge-test:4b"
    assert latest["results"][0]["judge_thoughts"] == ""
