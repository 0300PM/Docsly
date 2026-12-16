from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, get_args
from urllib.parse import urlparse

ProviderId = Literal["gemma", "gemini", "openai", "custom"]

PROVIDER_DEFAULTS: dict[str, tuple[str, str]] = {
    "gemma": ("http://127.0.0.1:9379/v1/chat/completions", "gemma-4-12b-it"),
    "gemini": (
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "gemma-4-12b-it",
    ),
    "openai": ("https://api.openai.com/v1/chat/completions", "gpt-4o-mini"),
    "custom": ("", ""),
}

PROVIDER_IDS: tuple[str, ...] = get_args(ProviderId)
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}


@dataclass(frozen=True)
class Provider:
    id: str
    model: str
    url: str
    configured: bool


def is_local(url: str) -> bool:
    return urlparse(url).hostname in LOCAL_HOSTS


def build_provider(provider_id: str, url: str, model: str, api_key: str) -> Provider:
    default_url, default_model = PROVIDER_DEFAULTS.get(provider_id, ("", ""))
    resolved_url = url or default_url
    resolved_model = model or default_model
    return Provider(
        id=provider_id,
        model=resolved_model,
        url=resolved_url,
        configured=bool(resolved_url and resolved_model and (api_key or is_local(resolved_url))),
    )
