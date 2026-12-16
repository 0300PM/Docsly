from __future__ import annotations

from assistant import build_provider


def test_local_provider_needs_no_api_key() -> None:
    provider = build_provider("gemma", "", "", "")
    assert provider.configured is True
    assert provider.model == "gemma-4-12b-it"
    assert provider.url.startswith("http://127.0.0.1")


def test_remote_provider_without_key_is_not_configured() -> None:
    assert build_provider("gemini", "", "", "").configured is False
    assert build_provider("gemini", "", "", "key").model == "gemma-4-12b-it"


def test_custom_provider_uses_given_url_and_model() -> None:
    provider = build_provider("custom", "http://127.0.0.1:9399/v1/chat/completions", "model-x", "")
    assert provider.configured is True
    assert provider.url.endswith("/v1/chat/completions")
    assert provider.model == "model-x"
