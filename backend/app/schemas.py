from typing import Literal

from pydantic import BaseModel, Field, field_validator

Tier = Literal["auto", "cheap", "medium", "premium"]
Provider = Literal["auto", "ollama", "vertex_ai", "gemini_api"]
ConcreteProvider = Literal["ollama", "vertex_ai", "gemini_api"]


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=8, max_length=128)


class ChatInput(BaseModel):
    prompt: str = Field(min_length=1, max_length=12000)
    tier: Tier = "auto"
    provider: Provider = "auto"
    max_output_tokens: int = Field(default=1024, ge=32, le=4096)

    @field_validator("prompt")
    @classmethod
    def prompt_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Prompt must contain non-whitespace text.")
        return value.strip()


class Pricing(BaseModel):
    input_per_million: float = Field(ge=0)
    output_per_million: float = Field(ge=0)


class SettingsUpdate(BaseModel):
    models: dict[str, str] | None = None
    provider_by_tier: dict[str, ConcreteProvider] | None = None
    pricing: dict[str, Pricing] | None = None
    judge_provider: ConcreteProvider | None = None
    judge_model: str | None = Field(default=None, min_length=1, max_length=160)

    @field_validator("models")
    @classmethod
    def validate_models(cls, value: dict[str, str] | None) -> dict[str, str] | None:
        if value is not None:
            allowed = {
                "ollama_cheap",
                "ollama_medium",
                "gcp_cheap",
                "gcp_medium",
                "gcp_premium",
            }
            if not set(value).issubset(allowed):
                raise ValueError("Unknown model setting.")
            if any(not model.strip() or len(model) > 160 for model in value.values()):
                raise ValueError("Model IDs must be between 1 and 160 characters.")
        return value

    @field_validator("provider_by_tier")
    @classmethod
    def validate_tier_defaults(
        cls, value: dict[str, ConcreteProvider] | None
    ) -> dict[str, ConcreteProvider] | None:
        if value is not None and not set(value).issubset({"cheap", "medium", "premium"}):
            raise ValueError("Provider defaults can only be set for known tiers.")
        return value


class BenchmarkInput(BaseModel):
    judge_provider: ConcreteProvider
    judge_model: str = Field(min_length=1, max_length=160)

