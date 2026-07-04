"""Urania models.json integration for MatGen-configured models."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from ..model_router import ModelConfig


MATGEN_PROVIDER_PREFIX = "urania-"
LEGACY_MATGEN_PROVIDER_PREFIX = "matgen-"


def default_urania_models_path() -> Path:
    return Path(
        os.getenv(
            "MATGEN_URANIA_MODELS_FILE",
            os.getenv("LEGACY_MATGEN_URANIA_MODELS_FILE", Path.home() / ".urania" / "agent" / "models.json"),
        )
    )


def urania_provider_id_for(model: ModelConfig) -> str:
    raw = f"{MATGEN_PROVIDER_PREFIX}{model.id or model.name}"
    return re.sub(r"[^a-zA-Z0-9_.-]+", "-", raw).strip("-").lower()


def urania_api_for(model: ModelConfig) -> str:
    if model.api_protocol == "openai-chat-completions":
        return "openai-completions"
    return model.api_protocol or "openai-completions"


def urania_compat_for(model: ModelConfig) -> dict:
    compat: dict = {
        "maxTokensField": "max_tokens",
    }
    if model.provider in {"deepseek", "openai-compatible"}:
        compat["supportsDeveloperRole"] = False
    if model.capabilities.reasoning_content:
        compat["thinkingFormat"] = "deepseek" if model.provider == "deepseek" else "reasoning_effort"
    if model.capabilities.requires_reasoning_replay:
        compat["requiresReasoningContentOnAssistantMessages"] = True
    return compat


def model_to_urania_provider(model: ModelConfig) -> tuple[str, dict]:
    provider_id = urania_provider_id_for(model)
    provider = {
        "baseUrl": model.base_url,
        "api": urania_api_for(model),
        "apiKey": model.api_key or "matgen",
        "authHeader": True,
        "compat": urania_compat_for(model),
        "models": [
            {
                "id": model.model,
                "name": model.name,
                "reasoning": model.capabilities.reasoning_content,
                "input": ["text"],
                "maxTokens": model.max_tokens,
            }
        ],
    }
    return provider_id, provider


def sync_matgen_models_to_urania(models: list[ModelConfig], path: Path | None = None) -> Path:
    """Upsert Urania providers into Urania's models.json without touching others."""
    target = path or default_urania_models_path()
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.exists():
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    else:
        data = {}

    providers = data.setdefault("providers", {})
    for key in list(providers.keys()):
        if key.startswith(MATGEN_PROVIDER_PREFIX) or key.startswith(LEGACY_MATGEN_PROVIDER_PREFIX):
            providers.pop(key)

    for model in models:
        provider_id, provider = model_to_urania_provider(model)
        providers[provider_id] = provider

    target.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return target
