import pytest

import utils.ollama_cloud_client as cloud


@pytest.fixture(autouse=True)
def _reset_cache():
    cloud._CLIENT_CACHE.clear()
    cloud._SETTINGS_CACHE.clear()


def _fake_loader_factory(config):
    class DummyLoader:
        def get_cloud_ollama_config(self):
            return config

    return lambda: DummyLoader()


def test_missing_base_url_triggers_configuration_error(monkeypatch):
    monkeypatch.setattr(
        cloud,
        "ConfigLoader",
        _fake_loader_factory({"api_key": "x", "default_model": "gpt-oss:120b"}),
    )

    with pytest.raises(cloud.CloudOllamaConfigurationError):
        cloud.generate_text("hi")


def test_generate_text_and_chat(monkeypatch):
    settings = {
        "base_url": "https://ollama.com",
        "default_model": "gpt-oss:120b",
        "api_key": "token",
        "timeout_seconds": 30,
    }
    monkeypatch.setattr(cloud, "ConfigLoader", _fake_loader_factory(settings))

    class DummyClient:
        def __init__(self, host, headers=None, timeout=60):
            self.host = host
            self.headers = headers
            self.timeout = timeout

        def generate(self, model, prompt, system=None, options=None, stream=False):
            return {"response": f"{model}:{prompt}"}

        def chat(self, model, messages, stream=False):
            if stream:
                return iter(
                    [
                        {"message": {"content": "part1"}},
                        {"message": {"content": "part2"}},
                    ]
                )
            return {"message": {"content": "chat-result"}}

    monkeypatch.setattr(cloud, "Client", DummyClient)

    text = cloud.generate_text("hello")
    assert text == "gpt-oss:120b:hello"

    chat_text = cloud.chat([{"role": "user", "content": "ping"}])
    assert chat_text == "chat-result"

    stream = cloud.chat([{"role": "user", "content": "ping"}], stream=True)
    assert "".join(stream) == "part1part2"
