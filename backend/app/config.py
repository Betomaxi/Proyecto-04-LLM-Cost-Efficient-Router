from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Cost-Optimized LLM Router"
    session_secret: str = "local-development-secret-change-before-sharing"
    database_url: str = "sqlite:///./data/router.db"
    cors_origins: str = "http://127.0.0.1:5174,http://localhost:5174,http://localhost:8080"

    ollama_base_url: str = "http://localhost:11434"
    ollama_cheap_model: str = "qwen3.5:4b-CC"
    ollama_medium_model: str = "bonsai-2:9b-CC"
    gcp_cheap_model: str = "gemini-3.5-flash-lite"
    gcp_medium_model: str = "gemini-3.5-flash-lite"
    gcp_premium_model: str = "gemini-3.8-flash"

    google_api_key: str = ""
    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"

    request_timeout_seconds: float = 120.0
    max_prompt_chars: int = 12000
    max_output_tokens: int = 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
