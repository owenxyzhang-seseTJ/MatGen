"""OpenAI-compatible provider helpers."""
from __future__ import annotations

from dataclasses import dataclass

from ..model_router import ModelCapabilities


OPENAI_CHAT_COMPLETIONS = "openai-chat-completions"


@dataclass(frozen=True)
class ProviderPreset:
    provider: str
    default_base_url: str
    capabilities: ModelCapabilities


PROVIDER_PRESETS: dict[str, ProviderPreset] = {
    "openai": ProviderPreset(
        provider="openai",
        default_base_url="https://api.openai.com/v1",
        capabilities=ModelCapabilities(streaming=True, tools=True),
    ),
    "deepseek": ProviderPreset(
        provider="deepseek",
        default_base_url="https://api.deepseek.com/v1",
        capabilities=ModelCapabilities(
            streaming=True,
            tools=True,
            reasoning_content=True,
            requires_reasoning_replay=True,
        ),
    ),
    "openai-compatible": ProviderPreset(
        provider="openai-compatible",
        default_base_url="",
        capabilities=ModelCapabilities(streaming=True, tools=True),
    ),
}


def normalize_base_url(base_url: str, provider: str = "openai-compatible") -> str:
    raw = (base_url or PROVIDER_PRESETS.get(provider, PROVIDER_PRESETS["openai-compatible"]).default_base_url).strip()
    if not raw:
        return raw
    raw = raw.rstrip("/")
    return raw if raw.endswith("/v1") else f"{raw}/v1"


def capabilities_for(provider: str, model: str = "") -> ModelCapabilities:
    preset = PROVIDER_PRESETS.get(provider, PROVIDER_PRESETS["openai-compatible"])
    caps = preset.capabilities
    # DeepSeek legacy reasoner models historically need extra care around tool
    # calls; expose that as capability data instead of hiding it in prompts.
    if provider == "deepseek" and "reasoner" in model.lower():
        return ModelCapabilities(
            streaming=caps.streaming,
            tools=False,
            reasoning_content=True,
            requires_reasoning_replay=True,
        )
    return ModelCapabilities(
        streaming=caps.streaming,
        tools=caps.tools,
        reasoning_content=caps.reasoning_content,
        requires_reasoning_replay=caps.requires_reasoning_replay,
    )
