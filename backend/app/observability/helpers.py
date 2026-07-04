"""Helper functions for observability tracing."""

from __future__ import annotations

import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


def extract_token_usage_from_stream(chunks: list) -> Optional[dict]:
    """Extract token usage from the final chunk of an OpenAI streaming response.

    Requires ``stream_options={'include_usage': True}`` in the API call.
    The last chunk carries a non-None ``usage`` attribute with
    ``prompt_tokens`` and ``completion_tokens``.
    """
    if not chunks:
        return None
    last = chunks[-1]
    usage = getattr(last, 'usage', None)
    if usage is not None:
        try:
            return {
                'input': usage.prompt_tokens,
                'output': usage.completion_tokens,
                'total': usage.total_tokens,
            }
        except AttributeError:
            pass
    return None


def serialize_messages_for_langfuse(
    messages: list,
    max_content_chars: int = 10000,
) -> list:
    """Serialize a message list for Langfuse ingestion.

    Truncates overly long content fields to keep trace sizes manageable.
    """
    out: list[dict] = []
    for msg in messages:
        entry = dict(msg)
        content = entry.get('content', '')
        if isinstance(content, str) and len(content) > max_content_chars:
            extra = len(content) - max_content_chars
            entry['content'] = (
                content[:max_content_chars]
                + f'\n...[truncated {extra} chars]'
            )
        out.append(entry)
    return out


def compute_retry_metadata(
    attempts: int,
    last_error: Optional[str] = None,
    model_chain: Optional[list[dict]] = None,
) -> dict:
    """Build a metadata dict describing retry and fallback information."""
    chain = model_chain or []
    return {
        'retry_count': max(0, attempts - 1),
        'last_error': (str(last_error)[:500] if last_error else None),
        'models_tried': [m.get('name', '?') for m in chain],
        'primary_model': chain[0].get('name', '?') if chain else None,
        'fallback_count': max(0, len(chain) - 1),
    }
