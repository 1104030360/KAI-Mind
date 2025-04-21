"""
Integration tests for api/upload_routes.py
確保上傳路由在成功與錯誤情境下皆能正確回應。
"""

from io import BytesIO
import json
from unittest.mock import Mock, patch

import pytest
from flask import Flask

from api.upload_routes import upload_bp
from core import ValidationError


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(upload_bp, url_prefix="/api/v2")
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def _make_file(name="sample.xlsx", content=b"fake"):
    return (BytesIO(content), name)


@patch("api.upload_routes.get_service")
def test_preview_excel_success(mock_get_service, client):
    mock_service = Mock()
    mock_service.preview_file.return_value = {"rows": [{"id": 1}]}
    mock_get_service.return_value = mock_service

    data = {"file": _make_file()}
    response = client.post("/api/v2/preview", data=data, content_type="multipart/form-data")

    assert response.status_code == 200
    assert response.get_json()["rows"][0]["id"] == 1
    mock_service.preview_file.assert_called_once()


@patch("api.upload_routes.get_service")
def test_preview_excel_validation_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.preview_file.side_effect = ValidationError("EXCEL_PROCESSING_ERROR", "error")
    mock_get_service.return_value = mock_service

    data = {"file": _make_file()}
    response = client.post("/api/v2/preview", data=data, content_type="multipart/form-data")

    assert response.status_code == 400
    assert response.get_json()["code"] == "EXCEL_PROCESSING_ERROR"


@patch("api.upload_routes.get_service")
def test_preview_excel_unexpected_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.preview_file.side_effect = RuntimeError("boom")
    mock_get_service.return_value = mock_service

    data = {"file": _make_file()}
    response = client.post("/api/v2/preview", data=data, content_type="multipart/form-data")

    assert response.status_code == 500
    assert response.get_json()["code"] == "EXCEL_PROCESSING_ERROR"


@patch("api.upload_routes.get_service")
def test_upload_file_success(mock_get_service, client):
    mock_service = Mock()
    mock_service.upload_and_analyze.return_value = {"status": "ok"}
    mock_get_service.return_value = mock_service

    data = {
        "file": _make_file(),
        "weights": json.dumps({"severity_weight": 0.6, "frequency_weight": 0.4}),
        "resolution_priority": json.dumps(["solution", "notes"]),
        "summary_priority": json.dumps(["problem"]),
    }
    response = client.post("/api/v2/upload", data=data, content_type="multipart/form-data")

    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"
    mock_service.upload_and_analyze.assert_called_once()


def test_upload_file_missing_file(client):
    response = client.post("/api/v2/upload", data={}, content_type="multipart/form-data")

    assert response.status_code == 400
    assert response.get_json()["code"] == "FILE_MISSING"


@patch("api.upload_routes.get_service")
def test_upload_file_invalid_weights(mock_get_service, client):
    mock_service = Mock()
    mock_get_service.return_value = mock_service

    data = {
        "file": _make_file(),
        "weights": "not-json",
    }
    response = client.post("/api/v2/upload", data=data, content_type="multipart/form-data")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.upload_routes.get_service")
def test_upload_file_invalid_priority(mock_get_service, client):
    mock_service = Mock()
    mock_get_service.return_value = mock_service

    data = {
        "file": _make_file(),
        "summary_priority": "bad-json",
    }
    response = client.post("/api/v2/upload", data=data, content_type="multipart/form-data")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.upload_routes.get_service")
def test_upload_file_validation_error_from_service(mock_get_service, client):
    mock_service = Mock()
    mock_service.upload_and_analyze.side_effect = ValidationError("FILE_INVALID_FORMAT", "bad file")
    mock_get_service.return_value = mock_service

    data = {"file": _make_file()}
    response = client.post("/api/v2/upload", data=data, content_type="multipart/form-data")

    assert response.status_code == 400
    assert response.get_json()["code"] == "FILE_INVALID_FORMAT"


@patch("api.upload_routes.get_service")
def test_upload_file_generic_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.upload_and_analyze.side_effect = RuntimeError("boom")
    mock_get_service.return_value = mock_service

    data = {"file": _make_file()}
    response = client.post("/api/v2/upload", data=data, content_type="multipart/form-data")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.upload_routes.get_service")
def test_get_progress_success(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_upload_progress.return_value = {"progress": "done", "percentage": 80}
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/progress")

    assert response.status_code == 200
    data = response.get_json()
    assert data["progress"] == "done"
    assert data["percentage"] == 80


@patch("api.upload_routes.get_service")
def test_get_progress_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_upload_progress.side_effect = RuntimeError("offline")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/progress")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.upload_routes.get_service")
def test_get_file_list_success(mock_get_service, client):
    mock_service = Mock()
    mock_service.list_uploaded_files.return_value = ["a.xlsx", "b.xlsx"]
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/files")

    assert response.status_code == 200
    assert response.get_json()["files"] == ["a.xlsx", "b.xlsx"]


@patch("api.upload_routes.get_service")
def test_get_file_list_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.list_uploaded_files.side_effect = RuntimeError("io")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/files")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


def test_ping_endpoint(client):
    response = client.get("/api/v2/ping")

    assert response.status_code == 200
    assert response.data == b"pong"
