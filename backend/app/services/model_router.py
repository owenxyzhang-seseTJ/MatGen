"""Model router — 支持自定义 OpenAI 兼容 API 端点.

用户可以在 Settings 页面添加任意 OpenAI 兼容的 LLM 服务：
- 填入 Base URL、API Key、Model Name
- 前端立即可用
- 不需要硬编码 provider 列表
"""
from __future__ import annotations
import os
import json
import logging
from pathlib import Path
from dataclasses import MISSING, dataclass, field, asdict
from typing import Optional, AsyncGenerator

try:
    from openai import AsyncOpenAI
except ImportError:
    AsyncOpenAI = None

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 用户自定义模型配置
# ---------------------------------------------------------------------------

@dataclass
class ModelCapabilities:
    """Provider/model feature flags for OpenAI-compatible APIs."""
    streaming: bool = True
    tools: bool = True
    reasoning_content: bool = False
    requires_reasoning_replay: bool = False

    @classmethod
    def from_dict(cls, d: Optional[dict]) -> "ModelCapabilities":
        if not isinstance(d, dict):
            return cls()
        allowed = cls.__dataclass_fields__
        return cls(**{k: d.get(k, f.default) for k, f in allowed.items()})


@dataclass
class ModelConfig:
    """单条模型配置 — 用户在 Settings 页面添加。"""
    id: str                         # 唯一ID (如 "my-llama")
    name: str                       # 显示名 (如 "My Llama 3")
    base_url: str                   # OpenAI 兼容 API 地址
    api_key: str                    # API Key
    model: str                      # 模型名 (如 "gpt-4o-mini", "claude-3-sonnet")
    provider: str = "openai-compatible"
    api_protocol: str = "openai-chat-completions"
    max_tokens: int = 4096
    temperature: float = 0.4
    capabilities: ModelCapabilities = field(default_factory=ModelCapabilities)

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items()}

    @classmethod
    def from_dict(cls, d: dict) -> "ModelConfig":
        fields = cls.__dataclass_fields__
        values = {}
        for key, field_info in fields.items():
            if key == "capabilities":
                values[key] = ModelCapabilities.from_dict(d.get("capabilities"))
            elif key in d:
                values[key] = d[key]
            elif field_info.default is not MISSING:
                values[key] = field_info.default
            elif field_info.default_factory is not MISSING:
                values[key] = field_info.default_factory()
            else:
                values[key] = None
        return cls(**values)


# ---------------------------------------------------------------------------
# 模型配置存储
# ---------------------------------------------------------------------------

def get_config_dir() -> Path:
    p = Path(os.getenv("MATGEN_CONFIG_DIR", os.getenv("LEGACY_MATGEN_CONFIG_DIR", str(Path.home() / ".matgen"))))
    p.mkdir(parents=True, exist_ok=True)
    return p


MODELS_FILE = get_config_dir() / "models.json"


def _encrypt_key(key: str) -> str:
    """Encrypt an API key using SSHKeyManager Fernet, or return as-is if unavailable."""
    if not key:
        return ''
    try:
        from .ssh import SSHKeyManager
        return SSHKeyManager.encrypt(key)
    except Exception:
        logger.warning('SSHKeyManager not available — storing API key in plaintext')
        return key


def _decrypt_key(cipher: str) -> str:
    """Decrypt an API key, returning as-is if it's already plaintext or unavailable."""
    if not cipher:
        return ''
    try:
        from .ssh import SSHKeyManager
        try:
            return SSHKeyManager.decrypt(cipher)
        except Exception:
            return cipher  # Not encrypted or decryption failed — treat as plaintext
    except Exception:
        return cipher


def load_models() -> dict[str, ModelConfig]:
    """从磁盘加载用户自定义模型列表（自动解密 api_key）。"""
    if not MODELS_FILE.exists():
        return {}
    try:
        data = json.loads(MODELS_FILE.read_text())
        models = {}
        for k, v in data.items():
            if isinstance(v, dict) and v.get('api_key'):
                v['api_key'] = _decrypt_key(v['api_key'])
            models[k] = ModelConfig.from_dict(v)
        return models
    except Exception as exc:
        logger.warning("Failed to load models: %s", exc)
        return {}


def save_models(models: dict[str, ModelConfig]):
    """持久化模型配置（api_key 自动加密后存储）。"""
    data = {}
    for k, v in models.items():
        d = v.to_dict()
        if d.get('api_key'):
            d['api_key'] = _encrypt_key(d['api_key'])
        data[k] = d
    MODELS_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False))
    try:
        MODELS_FILE.chmod(0o600)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------

class ModelRouterError(Exception):
    pass


class ModelRouter:
    """根据用户配置动态路由到任意 OpenAI 兼容的 LLM API。
    
    使用类级缓存避免每次构造都读盘。调用 `reload()` 可在修改后刷新。
    """
    _default_instance: Optional['ModelRouter'] = None

    @classmethod
    def get_default(cls) -> 'ModelRouter':
        if cls._default_instance is None:
            cls._default_instance = cls()
        return cls._default_instance

    def __init__(self, force_reload: bool = False):
        # 从磁盘加载（带缓存）
        self._models: dict[str, ModelConfig] = {}
        self._clients: dict[str, AsyncOpenAI] = {}
        self.reload()

    def reload(self):
        """重新从磁盘加载模型配置。"""
        self._models = load_models()
        self._clients.clear()

    # ── 动态增删改 ─────────────────────────────────────────────────

    def register(self, cfg: ModelConfig):
        self._models[cfg.id] = cfg
        self._clients.pop(cfg.id, None)  # 清除缓存
        save_models(self._models)
        ModelRouter._default_instance = None  # 使默认实例下次重建

    def unregister(self, model_id: str):
        self._models.pop(model_id, None)
        self._clients.pop(model_id, None)
        save_models(self._models)
        ModelRouter._default_instance = None

    def get_config(self, model_id: str) -> Optional[ModelConfig]:
        return self._models.get(model_id)

    @property
    def all_models(self) -> list[ModelConfig]:
        return list(self._models.values())

    @property
    def available_names(self) -> list[str]:
        """给前端下拉框用的模型名称列表。"""
        return [m.name for m in self._models.values()]

    # ── 查找模型 ───────────────────────────────────────────────────

    def _resolve(self, name: str) -> ModelConfig:
        """根据显示名找到 ModelConfig。"""
        for cfg in self._models.values():
            if cfg.name == name:
                return cfg
        raise ModelRouterError(f"未找到模型: {name}。请先在 Settings 中添加 LLM 配置。")

    def resolve_by_name(self, name: str) -> ModelConfig:
        """Public lookup used by alternate runtimes such as Urania core."""
        return self._resolve(name)

    def _get_client(self, cfg: ModelConfig) -> AsyncOpenAI:
        if cfg.id not in self._clients:
            if AsyncOpenAI is None:
                raise ModelRouterError("openai 库未安装: pip install openai")
            self._clients[cfg.id] = AsyncOpenAI(
                base_url=cfg.base_url,
                api_key=cfg.api_key,
            )
        return self._clients[cfg.id]

    # ── Streaming 调用 ─────────────────────────────────────────────

    async def stream_chat(
        self,
        *,
        model: str,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system: Optional[str] = None,
    ) -> AsyncGenerator[dict, None]:
        cfg = self._resolve(model)
        client = self._get_client(cfg)

        full_messages: list[dict] = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        kwargs: dict = dict(
            model=cfg.model,
            messages=full_messages,
            temperature=temperature if temperature is not None else cfg.temperature,
            max_tokens=max_tokens if max_tokens is not None else cfg.max_tokens,
            stream=True,
        )
        if tools and cfg.capabilities.tools:
            kwargs["tools"] = tools
        elif tools and not cfg.capabilities.tools:
            logger.warning("model tools disabled by capability  name=%s model=%s", cfg.name, cfg.model)

        logger.info("stream_chat  name=%s model=%s base=%s",
                     cfg.name, cfg.model, cfg.base_url)

        stream = await client.chat.completions.create(**kwargs)

        async for chunk in stream:
            choices = chunk.choices
            if not choices:
                continue
            delta = choices[0].delta
            if delta is None:
                continue
            yield {
                "role": delta.role,
                "content": delta.content,
                "tool_calls": (
                    _serialise_tool_calls(delta.tool_calls)
                    if delta.tool_calls else None
                ),
            }

    # ── 非 Streaming ───────────────────────────────────────────────

    async def chat(
        self,
        *,
        model: str,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system: Optional[str] = None,
    ) -> dict:
        cfg = self._resolve(model)
        client = self._get_client(cfg)

        full_messages: list[dict] = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        kwargs: dict = dict(
            model=cfg.model,
            messages=full_messages,
            temperature=temperature if temperature is not None else cfg.temperature,
            max_tokens=max_tokens if max_tokens is not None else cfg.max_tokens,
        )
        if tools and cfg.capabilities.tools:
            kwargs["tools"] = tools
        elif tools and not cfg.capabilities.tools:
            logger.warning("model tools disabled by capability  name=%s model=%s", cfg.name, cfg.model)

        resp = await client.chat.completions.create(**kwargs)
        choice = resp.choices[0]
        msg = choice.message

        return {
            "role": msg.role,
            "content": msg.content,
            "tool_calls": _serialise_tool_calls(msg.tool_calls),
        }


def _serialise_tool_calls(tool_calls) -> Optional[list[dict]]:
    if not tool_calls:
        return None
    out = []
    for tc in tool_calls:
        out.append({
            "id": tc.id,
            "type": "function",
            "function": {
                "name": tc.function.name,
                "arguments": tc.function.arguments,
            },
        })
    return out
