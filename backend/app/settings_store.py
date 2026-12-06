import json
from typing import Any

from sqlalchemy.orm import Session

from app.config import settings
from app.models import AppSetting

DEFAULT_MODELS = {
    "ollama_cheap": settings.ollama_cheap_model,
    "ollama_medium": settings.ollama_medium_model,
    "gcp_cheap": settings.gcp_cheap_model,
    "gcp_medium": settings.gcp_medium_model,
    "gcp_premium": settings.gcp_premium_model,
}
DEFAULT_PROVIDERS = {
    "cheap": "ollama",
    "medium": "ollama",
    "premium": "vertex_ai",
}
DEFAULT_SETTINGS: dict[str, Any] = {
    "models": DEFAULT_MODELS,
    "provider_by_tier": DEFAULT_PROVIDERS,
    "pricing": {},
    "judge_provider": "vertex_ai",
    "judge_model": settings.gcp_premium_model,
}
LEGACY_OLLAMA_MODELS = {
    "ollama_cheap": "qwen3.5:4b",
    "ollama_medium": "bonsai-2:9b",
}


def migrate_legacy_model_defaults(db: Session) -> bool:
    setting = db.get(AppSetting, "models")
    if setting is None:
        return False
    try:
        models = json.loads(setting.value)
    except json.JSONDecodeError as error:
        raise RuntimeError("Stored model settings contain invalid JSON.") from error

    changed = False
    for key, legacy_value in LEGACY_OLLAMA_MODELS.items():
        if models.get(key) == legacy_value:
            models[key] = DEFAULT_MODELS[key]
            changed = True
    if changed:
        setting.value = json.dumps(models, separators=(",", ":"), sort_keys=True)
    return changed


def get_app_settings(db: Session) -> dict[str, Any]:
    stored = {setting.key: setting.value for setting in db.query(AppSetting).all()}
    result: dict[str, Any] = {}
    for key, default in DEFAULT_SETTINGS.items():
        raw = stored.get(key)
        if raw is None:
            result[key] = default
            continue
        try:
            result[key] = json.loads(raw)
        except json.JSONDecodeError as error:
            raise RuntimeError(f"Stored application setting '{key}' contains invalid JSON.") from error
    return result


def save_app_settings(db: Session, updates: dict[str, Any]) -> dict[str, Any]:
    for key, value in updates.items():
        setting = db.get(AppSetting, key)
        encoded = json.dumps(value, separators=(",", ":"), sort_keys=True)
        if setting is None:
            db.add(AppSetting(key=key, value=encoded))
        else:
            setting.value = encoded
    db.commit()
    return get_app_settings(db)


def model_for(provider: str, tier: str, models: dict[str, str]) -> str:
    if provider == "ollama":
        return models["ollama_cheap"] if tier == "cheap" else models["ollama_medium"]
    key = {
        "cheap": "gcp_cheap",
        "medium": "gcp_medium",
        "premium": "gcp_premium",
    }[tier]
    return models[key]
