"""
Additional integration tests for config and chat blueprints.
涵蓋錯誤處理與模板頁面以提升覆蓋率。
"""

import json
from unittest.mock import Mock, patch

import pytest
from flask import Flask

from api.config_routes import config_bp
from api.chat_routes import chat_bp
from core import ValidationError


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config["TESTING"] = True
    # Stub template rendering to avoid TemplateNotFound during tests
    import api.config_routes as config_routes
    import api.chat_routes as chat_routes

    config_routes.render_template = lambda template: f"rendered:{template}"
    chat_routes.render_template = lambda template: f"rendered:{template}"
    app.register_blueprint(config_bp, url_prefix="/api/v2")
    app.register_blueprint(chat_bp, url_prefix="/api/v2")
    return app


@pytest.fixture
def client(app):
    return app.test_client()


# ==================== Config Routes ====================

def test_config_page_renders(client):
    response = client.get("/api/v2/config")
    assert response.status_code == 200


@patch("api.config_routes.get_service")
def test_get_weight_config_validation_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_weight_config.side_effect = ValidationError("CONFIG_NOT_FOUND", "missing")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/config/weight")
    assert response.status_code == 400
    assert response.get_json()["code"] == "CONFIG_NOT_FOUND"


@patch("api.config_routes.get_service")
def test_update_weight_config_internal_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.update_weight_config.side_effect = RuntimeError("boom")
    mock_get_service.return_value = mock_service

    payload = {"severity_weight": 0.5, "frequency_weight": 0.5}
    response = client.post(
        "/api/v2/config/weight",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


def test_update_prompt_config_missing_payload(client):
    response = client.post("/api/v2/config/prompt", data="{}", content_type="application/json")
    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.config_routes.get_service")
def test_update_prompt_config_exception(mock_get_service, client):
    mock_service = Mock()
    mock_service.update_prompt_config.side_effect = RuntimeError("oops")
    mock_get_service.return_value = mock_service

    payload = {"default": {"model": "test"}}
    response = client.post(
        "/api/v2/config/prompt",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.config_routes.get_service")
def test_get_prompt_config_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_prompt_config.side_effect = RuntimeError("not found")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/config/prompt")
    assert response.status_code == 500
    assert response.get_json()["code"] == "CONFIG_NOT_FOUND"


@patch("api.config_routes.get_service")
def test_get_storage_address_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_storage_address.side_effect = RuntimeError("io")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/config/storage-address")
    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.config_routes.get_service")
def test_update_storage_address_validation_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.update_storage_address.side_effect = ValidationError("INVALID_PATH", "bad")
    mock_get_service.return_value = mock_service

    payload = {"path": "/tmp"}
    response = client.post(
        "/api/v2/config/storage-address",
        data=json.dumps(payload),
        content_type="application/json",
    )
    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PATH"


@patch("api.config_routes.get_service")
def test_validate_path_failure(mock_get_service, client):
    mock_service = Mock()
    mock_service.validate_path.side_effect = RuntimeError("fs error")
    mock_get_service.return_value = mock_service

    response = client.post(
        "/api/v2/validate-path",
        data=json.dumps({"path": "/tmp"}),
        content_type="application/json",
    )
    assert response.status_code == 500
    assert response.get_json()["valid"] is False


@patch("api.config_routes.get_service")
def test_sentence_routes_errors(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_all_sentences.side_effect = RuntimeError("db")
    mock_service.add_sentence.side_effect = RuntimeError("add fail")
    mock_service.delete_sentence.side_effect = RuntimeError("del fail")
    mock_service.update_sentence.side_effect = RuntimeError("update fail")
    mock_get_service.return_value = mock_service

    assert client.get("/api/v2/sentence-db").status_code == 500
    assert client.post(
        "/api/v2/sentence-db",
        data=json.dumps({"category": "net", "sentence": "wifi"}),
        content_type="application/json",
    ).status_code == 500
    assert client.delete(
        "/api/v2/sentence-db",
        data=json.dumps({"category": "net", "sentence": "wifi"}),
        content_type="application/json",
    ).status_code == 500
    assert client.put(
        "/api/v2/sentence-db",
        data=json.dumps(
            {"category": "net", "old_sentence": "wifi", "new_sentence": "wifi issue"}
        ),
        content_type="application/json",
    ).status_code == 500


@patch("api.config_routes.get_service")
def test_gpt_prompt_routes_errors(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_all_prompts.side_effect = RuntimeError("prompts")
    mock_service.add_prompt.side_effect = RuntimeError("add")
    mock_service.delete_prompt.side_effect = RuntimeError("delete")
    mock_service.get_prompt_map.side_effect = RuntimeError("map")
    mock_service.update_prompt_map.side_effect = RuntimeError("map update")
    mock_service.clear_folder.side_effect = RuntimeError("clear")
    mock_get_service.return_value = mock_service

    assert client.get("/api/v2/gpt-prompts").status_code == 500
    assert client.post(
        "/api/v2/gpt-prompts",
        data=json.dumps({"prompt_name": "summary", "prompt_text": "text"}),
        content_type="application/json",
    ).status_code == 500
    assert client.delete(
        "/api/v2/gpt-prompts",
        data=json.dumps({"prompt_name": "summary"}),
        content_type="application/json",
    ).status_code == 500
    assert client.get("/api/v2/gpt-prompt-map").status_code == 500
    assert client.post(
        "/api/v2/gpt-prompt-map",
        data=json.dumps({"default": {"model": "x"}}),
        content_type="application/json",
    ).status_code == 500
    assert client.post(
        "/api/v2/clear-folder",
        data=json.dumps({"folder": "tmp"}),
        content_type="application/json",
    ).status_code == 500


# ==================== Chat Routes ====================

def test_chat_ui_renders(client):
    response = client.get("/api/v2/chat_ui")
    assert response.status_code == 200


def test_chat_with_model_empty_query(client):
    response = client.post("/api/v2/chat", json={"query": ""})
    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.chat_routes.get_service")
def test_chat_with_model_validation_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.query.side_effect = ValidationError("INVALID_PARAMETER", "bad query")
    mock_get_service.return_value = mock_service

    response = client.post("/api/v2/chat", json={"query": "hi"})
    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.chat_routes.get_service")
def test_chat_with_model_generic_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.query.side_effect = RuntimeError("offline")
    mock_get_service.return_value = mock_service

    response = client.post("/api/v2/chat", json={"query": "hello"})
    assert response.status_code == 500
    assert response.get_json()["code"] == "AI_SERVICE_ERROR"


@patch("api.chat_routes.get_service")
def test_chat_history_list_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.list_sessions.side_effect = RuntimeError("db fail")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/chat-history-list")
    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.chat_routes.get_service")
def test_get_chat_history_validation_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_session.side_effect = ValidationError("NOT_FOUND", "missing")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/chat-history/abc")
    assert response.status_code == 400
    assert response.get_json()["code"] == "NOT_FOUND"


@patch("api.chat_routes.get_service")
def test_get_chat_history_generic_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_session.side_effect = RuntimeError("error")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/chat-history/xyz")
    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


def test_rename_chat_missing_params(client):
    response = client.post("/api/v2/rename-chat", json={"chat_id": ""})
    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.chat_routes.get_service")
def test_rename_chat_generic_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.rename_session.side_effect = RuntimeError("rename")
    mock_get_service.return_value = mock_service

    payload = {"chat_id": "1", "new_title": "Title"}
    response = client.post("/api/v2/rename-chat", json=payload)
    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.chat_routes.get_service")
def test_delete_chat_validation_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.delete_session.side_effect = ValidationError("NOT_FOUND", "missing")
    mock_get_service.return_value = mock_service

    response = client.delete("/api/v2/delete-chat/xyz")
    assert response.status_code == 400
    assert response.get_json()["code"] == "NOT_FOUND"


@patch("api.chat_routes.get_service")
def test_delete_chat_generic_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.delete_session.side_effect = RuntimeError("del")
    mock_get_service.return_value = mock_service

    response = client.delete("/api/v2/delete-chat/abc")
    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"
