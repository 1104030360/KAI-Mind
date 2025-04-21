"""
Local Ollama HTTP client helper

Provides a thin wrapper around the local Ollama REST API (default:
http://127.0.0.1:11434) so agents/services can fall back to on-prem
models when cloud access is unavailable.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Iterable, List, Optional

import requests
from requests import Response

from core.config_loader import ConfigLoader


class OllamaConfigurationError(RuntimeError):
    """Raised when the cloud Ollama endpoint is not properly configured."""


class OllamaRequestError(RuntimeError):
    """Raised when the cloud Ollama endpoint returns an error response."""


def _get_settings() -> Dict[str, Any]:
    """Return cached Ollama settings from the global configuration loader."""
    config = ConfigLoader().get_local_ollama_config()
    base_url = config.get("base_url", "").rstrip("/")
    if not base_url:
        raise OllamaConfigurationError("OLLAMA_LOCAL_BASE_URL is not configured.")
    return config


def _build_headers(api_key: str) -> Dict[str, str]:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _handle_response(response: Response) -> Dict[str, Any]:
    try:
        response.raise_for_status()
    except requests.HTTPError as exc:
        message = _extract_error_message(response)
        raise OllamaRequestError(message) from exc

    try:
        return response.json()
    except json.JSONDecodeError as exc:
        raise OllamaRequestError("Failed to decode Ollama response JSON.") from exc


def _extract_error_message(response: Response) -> str:
    try:
        data = response.json()
    except json.JSONDecodeError:
        return f"Ollama request failed with HTTP {response.status_code}"

    # Try to surface common error fields from the API
    for key in ("error", "message", "detail"):
        if key in data and isinstance(data[key], str):
            return f"Ollama request failed ({response.status_code}): {data[key]}"
    return f"Ollama request failed with HTTP {response.status_code}"


def chat(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    stream: bool = False,
    options: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Send a chat request to Ollama Cloud and return the JSON payload.

    Parameters
    ----------
    messages:
        Conversation history in Ollama chat format.
    model:
        Model identifier; defaults to `OLLAMA_DEFAULT_MODEL`.
    stream:
        Streaming is not yet implemented – set to False for now.
    options:
        Additional generation options supported by the API.
    """
    if stream:
        raise NotImplementedError("Streaming chat is not implemented yet.")

    settings = _get_settings()
    payload = {
        "model": model or settings["default_model"],
        "messages": messages,
        "stream": False,  # 明确指定非串流模式
    }
    if options:
        payload["options"] = options

    response = requests.post(
        f"{settings['base_url']}/api/chat",
        headers=_build_headers(settings.get("api_key", "")),
        json=payload,
        timeout=settings.get("timeout_seconds", 60),
    )
    return _handle_response(response)


def generate(
    prompt: str,
    model: Optional[str] = None,
    stream: bool = False,
    options: Optional[Dict[str, Any]] = None,
    system: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Call the `/api/generate` endpoint with a simple prompt.

    Returns the decoded JSON response (non-streaming).
    """
    if stream:
        raise NotImplementedError("Streaming generate is not implemented yet.")

    settings = _get_settings()
    payload: Dict[str, Any] = {
        "model": model or settings["default_model"],
        "prompt": prompt,
        "stream": False,  # 明确指定非串流模式
    }
    if system:
        payload["system"] = system
    if options:
        payload["options"] = options

    response = requests.post(
        f"{settings['base_url']}/api/generate",
        headers=_build_headers(settings.get("api_key", "")),
        json=payload,
        timeout=settings.get("timeout_seconds", 60),
    )
    return _handle_response(response)


def generate_text(
    prompt: str,
    model: Optional[str] = None,
    stream: bool = False,
    options: Optional[Dict[str, Any]] = None,
    system: Optional[str] = None,
) -> str:
    """
    Convenience helper that returns only the textual response field.

    Falls back to an empty string if the API payload does not contain the
    expected key. Callers should treat an empty string as a failure case.
    """
    payload = generate(
        prompt=prompt,
        model=model,
        stream=stream,
        options=options,
        system=system,
    )
    text = payload.get("response")
    return text if isinstance(text, str) else ""


def chat_text(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    stream: bool = False,
    options: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Invoke the chat endpoint and return the assistant message content.

    Returns an empty string when the payload does not include a textual
    response.
    """
    payload = chat(
        messages=messages,
        model=model,
        stream=stream,
        options=options,
    )
    message = payload.get("message") or {}
    text = message.get("content") if isinstance(message, dict) else ""
    return text if isinstance(text, str) else ""
