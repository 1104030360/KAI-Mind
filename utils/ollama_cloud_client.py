"""
Cloud Ollama client helper (三層 fallback 的第一層)

使用官方 `ollama` Python SDK 連線到雲端主機（預設 https://ollama.com），並提供
簡單的 `generate_text`、`chat` 以及 streaming 介面。上層模組在呼叫時若捕捉到
`CloudOllamaConfigurationError` 或 `CloudOllamaRequestError`，即可轉入下一層
Power Automate / 本地 Ollama。
"""

from __future__ import annotations

from typing import Dict, Iterable, Iterator, List, Optional

try:
    from ollama import Client  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    Client = None  # type: ignore

from core.config_loader import ConfigLoader


class CloudOllamaConfigurationError(RuntimeError):
    """Raised when the cloud Ollama endpoint is not properly configured."""


class CloudOllamaRequestError(RuntimeError):
    """Raised when the Ollama cloud request fails."""


_CLIENT_CACHE: Dict[str, Client] = {}
_SETTINGS_CACHE: Dict[str, Dict[str, str]] = {}


def _get_settings() -> Dict[str, str]:
    loader = ConfigLoader()
    settings = loader.get_cloud_ollama_config()
    base_url = settings.get("base_url", "").rstrip("/")
    if not base_url:
        raise CloudOllamaConfigurationError("OLLAMA_CLOUD_BASE_URL is not configured.")
    return settings


def _get_client() -> Client:
    settings = _get_settings()
    cache_key = settings["base_url"]
    if Client is None:
        raise CloudOllamaConfigurationError(
            "The 'ollama' Python package is not installed."
        )

    if cache_key not in _CLIENT_CACHE:
        # 臨時禁用 proxy 環境變數以避免 Claude Code sandbox 的 proxy 干擾
        import os
        proxy_vars = {}
        for key in list(os.environ.keys()):
            if 'PROXY' in key.upper():
                proxy_vars[key] = os.environ.pop(key)

        try:
            headers = {}
            api_key = settings.get("api_key")
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            _CLIENT_CACHE[cache_key] = Client(
                host=settings["base_url"],
                headers=headers or None,
                timeout=settings.get("timeout_seconds", 60),
            )
            _SETTINGS_CACHE[cache_key] = settings
        finally:
            # 恢復 proxy 環境變數以免影響其他模組
            os.environ.update(proxy_vars)

    return _CLIENT_CACHE[cache_key]


def _default_model() -> str:
    settings = _get_settings()
    return settings.get("default_model", "gpt-oss:120b")


def _ensure_messages(messages: Iterable[Dict[str, str]]) -> List[Dict[str, str]]:
    normalized = []
    for message in messages:
        normalized.append(
            {
                "role": message.get("role", "user"),
                "content": message.get("content", ""),
            }
        )
    return normalized


def chat(
    messages: Iterable[Dict[str, str]],
    *,
    model: Optional[str] = None,
    stream: bool = False,
) -> str | Iterator[str]:
    """
    呼叫雲端 Ollama 的 chat API。

    Returns either the完整回應字串，或在 `stream=True` 時回傳 iterator。
    """
    client = _get_client()
    model_name = model or _default_model()
    payload = _ensure_messages(messages)

    try:
        if stream:
            def _generator():
                try:
                    for part in client.chat(model_name, messages=payload, stream=True):
                        content = part.get("message", {}).get("content")
                        if content:
                            yield content
                except Exception as exc:  # pragma: no cover - streaming error
                    raise CloudOllamaRequestError(str(exc)) from exc

            return _generator()

        response = client.chat(model_name, messages=payload, stream=False)
        message = response.get("message") or {}
        return str(message.get("content", "")).strip()

    except CloudOllamaRequestError:
        raise
    except Exception as exc:
        raise CloudOllamaRequestError(str(exc)) from exc


def generate_text(
    prompt: str,
    *,
    model: Optional[str] = None,
    system: Optional[str] = None,
    stream: bool = False,
    options: Optional[Dict[str, object]] = None,
) -> str | Iterator[str]:
    """
    呼叫 `/generate` 端點並回傳文字回應。
    """
    client = _get_client()
    model_name = model or _default_model()
    try:
        if stream:
            def _generator():
                try:
                    for part in client.generate(
                        model_name,
                        prompt,
                        system=system,
                        options=options,
                        stream=True,
                    ):
                        content = part.get("response")
                        if content:
                            yield content
                except Exception as exc:  # pragma: no cover - streaming error
                    raise CloudOllamaRequestError(str(exc)) from exc

            return _generator()

        response = client.generate(
            model_name,
            prompt,
            system=system,
            options=options,
            stream=False,
        )
        text = response.get("response", "")
        return str(text).strip()

    except CloudOllamaRequestError:
        raise
    except Exception as exc:
        raise CloudOllamaRequestError(str(exc)) from exc
