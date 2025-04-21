"""
Integration tests for additional history routes scenarios.
補齊 download、JSON/Excel 取得與錯誤處理覆蓋率。
"""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from flask import Flask

from api.history_routes import history_bp
from core import ValidationError
from core.file_download import FileDownload


@pytest.fixture
def app(tmp_path):
    app = Flask(__name__)
    app.config["TESTING"] = True
    import api.history_routes as history_routes_module

    history_routes_module.render_template = lambda template: f"rendered:{template}"
    app.register_blueprint(history_bp, url_prefix="/api/v2")
    # create sample files for download endpoints
    result = tmp_path / "result.xlsx"
    result.write_text("excel")
    json_file = tmp_path / "result.json"
    json_file.write_text("{}")
    original = tmp_path / "original.xlsx"
    original.write_text("original")
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def _file_download(path: Path, name: str) -> FileDownload:
    return FileDownload(path=str(path), filename=name, mimetype="application/octet-stream")


def test_history_page_renders(client):
    response = client.get("/api/v2/history")
    assert response.status_code == 200


@patch("api.history_routes.get_service")
def test_download_result_success(mock_get_service, client, tmp_path):
    file_path = tmp_path / "downloaded.xlsx"
    file_path.write_text("ok")
    mock_service = Mock()
    mock_service.download_result.return_value = _file_download(file_path, "downloaded.xlsx")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/download-result/uid-123")

    assert response.status_code == 200
    mock_service.download_result.assert_called_once_with("uid-123")


@patch("api.history_routes.get_service")
def test_download_result_validation_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.download_result.side_effect = ValidationError("NOT_FOUND", "missing")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/download-result/uid-404")

    assert response.status_code == 400
    assert response.get_json()["code"] == "NOT_FOUND"


@patch("api.history_routes.get_service")
def test_download_result_generic_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.download_result.side_effect = RuntimeError("disk")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/download-result/uid-err")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


def test_get_json_missing_uid(client):
    response = client.get("/api/v2/get-json")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.history_routes.get_service")
def test_get_json_success(mock_get_service, client, tmp_path):
    json_path = tmp_path / "data.json"
    json_path.write_text("{}")
    mock_service = Mock()
    mock_service.download_json.return_value = _file_download(json_path, "data.json")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/get-json?uid=abc")

    assert response.status_code == 200
    mock_service.download_json.assert_called_once_with("abc")


@patch("api.history_routes.get_service")
def test_get_json_validation_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.download_json.side_effect = ValidationError("NOT_FOUND", "missing")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/get-json?uid=xyz")

    assert response.status_code == 400
    assert response.get_json()["code"] == "NOT_FOUND"


def test_download_excel_missing_uid(client):
    response = client.get("/api/v2/download-excel")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.history_routes.get_service")
def test_download_excel_success(mock_get_service, client, tmp_path):
    excel_path = tmp_path / "excel.xlsx"
    excel_path.write_text("excel")
    mock_service = Mock()
    mock_service.download_excel.return_value = _file_download(excel_path, "excel.xlsx")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/download-excel?uid=excel")

    assert response.status_code == 200
    mock_service.download_excel.assert_called_once_with("excel")


@patch("api.history_routes.get_service")
def test_download_original_success(mock_get_service, client, tmp_path):
    original_path = tmp_path / "orig.xlsx"
    original_path.write_text("orig")
    mock_service = Mock()
    mock_service.download_original.return_value = _file_download(original_path, "orig.xlsx")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/download-original?uid=orig")

    assert response.status_code == 200
    mock_service.download_original.assert_called_once_with("orig")


def test_download_original_missing_uid(client):
    response = client.get("/api/v2/download-original")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.history_routes.get_service")
def test_get_results_success(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_all_results.return_value = {"items": [], "total": 0}
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/get-results?page=2&per_page=50")

    assert response.status_code == 200
    mock_service.get_all_results.assert_called_once_with(page=2, per_page=50)


@patch("api.history_routes.get_service")
def test_get_results_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_all_results.side_effect = RuntimeError("db")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/get-results")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.history_routes.get_service")
def test_history_list_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.list_history.side_effect = RuntimeError("boom")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/history-list")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.history_routes.get_service")
def test_delete_result_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.delete_result.side_effect = RuntimeError("io")
    mock_get_service.return_value = mock_service

    response = client.delete("/api/v2/delete-result/uid-err")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.history_routes.get_service")
def test_get_result_error(mock_get_service, client):
    mock_service = Mock()
    mock_service.get_result.side_effect = RuntimeError("boom")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/results/uid-err")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"
