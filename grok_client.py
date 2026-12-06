"""Minimal xAI Grok API client (OpenAI-compatible Chat Completions).

Standard library only. The API key is read from the XAI_API_KEY
environment variable and is never logged, stored or printed.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

API_URL = "https://api.x.ai/v1/chat/completions"
DEFAULT_MODEL = "grok-4.7"


class GrokUnavailable(RuntimeError):
    """Raised when the Grok API cannot be used (no key, network, HTTP error)."""


def has_key() -> bool:
    return bool(os.environ.get("XAI_API_KEY", "").strip())


def chat(messages, model: str | None = None, timeout: float = 90.0) -> str:
    """Send chat messages to Grok and return the assistant text."""
    key = os.environ.get("XAI_API_KEY", "").strip()
    if not key:
        raise GrokUnavailable("XAI_API_KEY is not set")
    model = model or os.environ.get("XAI_MODEL") or DEFAULT_MODEL
    body = json.dumps({"model": model, "messages": messages}).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=body,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        # Fixed https:// URL above, so no file:// or custom scheme is possible.
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise GrokUnavailable(f"xAI API returned HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError) as exc:
        raise GrokUnavailable(f"network error: {getattr(exc, 'reason', exc)}") from None
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise GrokUnavailable("unexpected response format") from None


def extract_json(text: str):
    """Extract the first JSON object/array from a model reply (handles ```json fences)."""
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1)
    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not starts:
        raise ValueError("no JSON found in reply")
    start = min(starts)
    closer = "}" if text[start] == "{" else "]"
    end = text.rfind(closer)
    if end <= start:
        raise ValueError("unterminated JSON in reply")
    return json.loads(text[start : end + 1])
