import types

import pytest

import utils.ollama_client as ollama


class DummyResponse:
    def __init__(self, data, status_code=200, json_error=False, raise_error=False):
        self._data = data
        self.status_code = status_code
        self._json_error = json_error
        self._raise_error = raise_error

    def raise_for_status(self):
        if self._raise_error or self.status_code >= 400:
            import requests

            raise requests.HTTPError("error")

    def json(self):
        if self._json_error:
            import json

            raise json.JSONDecodeError("bad", "", 0)
        return self._data


def test_get_settings_missing_base_url(monkeypatch):
    class DummyLoader:
        def get_local_ollama_config(self):
            return {"api_key": "x", "default_model": "model"}

    monkeypatch.setattr(ollama, "ConfigLoader", lambda: DummyLoader())

    with pytest.raises(ollama.OllamaConfigurationError):
        ollama._get_settings()


def test_get_settings_success(monkeypatch):
    config = {"base_url": "https://api", "default_model": "model", "api_key": "key"}

    class DummyLoader:
        def get_local_ollama_config(self):
            return config

    monkeypatch.setattr(ollama, "ConfigLoader", lambda: DummyLoader())

    result = ollama._get_settings()
    assert result["base_url"] == "https://api"
    assert result["default_model"] == "model"


def test_handle_response_success():
    response = DummyResponse({"ok": True}, status_code=200)
    assert ollama._handle_response(response) == {"ok": True}


def test_handle_response_json_error():
    response = DummyResponse({}, status_code=200, json_error=True)
    with pytest.raises(ollama.OllamaRequestError):
        ollama._handle_response(response)


def test_handle_response_http_error():
    response = DummyResponse({"error": "boom"}, status_code=500)
    with pytest.raises(ollama.OllamaRequestError) as exc:
        ollama._handle_response(response)
    assert "boom" in str(exc.value)


def test_chat_and_generate(monkeypatch):
    settings = {"base_url": "https://api", "default_model": "model", "api_key": "k"}

    class DummyLoader:
        def get_local_ollama_config(self):
            return settings

    monkeypatch.setattr(ollama, "ConfigLoader", lambda: DummyLoader())

    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append((url, json))
        return DummyResponse({"response": "hello", "message": {"content": "hi"}}, status_code=200)

    monkeypatch.setattr(ollama.requests, "post", fake_post)

    assert ollama.generate_text("ping") == "hello"
    assert ollama.chat_text([{"role": "user", "content": "hi"}]) == "hi"
    assert calls[0][0].endswith("/api/generate")
    assert calls[1][0].endswith("/api/chat")

    with pytest.raises(NotImplementedError):
        ollama.chat([], stream=True)

    payload = ollama.generate("prompt text")
    assert payload["response"] == "hello"
