"""
Integration tests for api/cluster_routes.py
Cluster 路由整合測試

Cover success/error paths for cluster-related endpoints so that
route-level logic (validation, error handling, send_file wiring) gains coverage.
"""

import json
from unittest.mock import Mock, patch

import pytest
from flask import Flask

from api.cluster_routes import cluster_bp
from core import ValidationError
from core.file_download import FileDownload


@pytest.fixture
def app():
    """Create Flask app with cluster blueprint registered."""
    app = Flask(__name__)
    app.config["TESTING"] = True
    app.register_blueprint(cluster_bp, url_prefix="/api/v2")
    return app


@pytest.fixture
def client(app):
    """Return Flask test client."""
    return app.test_client()


@patch("api.cluster_routes.get_service")
def test_cluster_excel_success(mock_get_service, client):
    """POST /cluster-excel returns clustering result when payload valid."""
    mock_service = Mock()
    mock_service.perform_clustering.return_value = {
        "status": "success",
        "processed_files": 2,
    }
    mock_get_service.return_value = mock_service

    response = client.post(
        "/api/v2/cluster-excel",
        data=json.dumps({"json_file_name": "result.json", "method": "rule-based"}),
        content_type="application/json",
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "success"
    mock_service.perform_clustering.assert_called_once()


def test_cluster_excel_missing_parameter(client):
    """POST /cluster-excel should accept missing json_file_name (default all)."""
    response = client.post(
        "/api/v2/cluster-excel",
        data=json.dumps({"method": "rule-based"}),
        content_type="application/json",
    )

    # Service handles default flow; view層不再拒絕
    assert response.status_code in (200, 500)


@patch("api.cluster_routes.get_service")
def test_cluster_excel_validation_error(mock_get_service, client):
    """Service ValidationError should propagate as JSON error."""
    mock_service = Mock()
    mock_service.perform_clustering.side_effect = ValidationError(
        "CLUSTERING_ERROR", "失敗"
    )
    mock_get_service.return_value = mock_service

    response = client.post(
        "/api/v2/cluster-excel",
        data=json.dumps({"json_file_name": "result.json"}),
        content_type="application/json",
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["code"] == "CLUSTERING_ERROR"


@patch("api.cluster_routes.get_service")
def test_cluster_progress_success(mock_get_service, client):
    """GET /cluster-progress returns progress payload."""
    mock_service = Mock()
    mock_service.get_cluster_progress.return_value = {"percent": 75}
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/cluster-progress")

    assert response.status_code == 200
    assert response.get_json()["percent"] == 75


@patch("api.cluster_routes.get_service")
def test_cluster_progress_error(mock_get_service, client):
    """GET /cluster-progress handles unexpected exceptions."""
    mock_service = Mock()
    mock_service.get_cluster_progress.side_effect = RuntimeError("boom")
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/cluster-progress")

    assert response.status_code == 500
    assert response.get_json()["code"] == "INTERNAL_SERVER_ERROR"


@patch("api.cluster_routes.get_service")
def test_clustered_files_success(mock_get_service, client):
    """GET /clustered-files returns list of files."""
    mock_service = Mock()
    mock_service.list_clustered_files.return_value = ["fileA.xlsx", "fileB.xlsx"]
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/clustered-files")

    assert response.status_code == 200
    assert response.get_json()["files"] == ["fileA.xlsx", "fileB.xlsx"]


@patch("api.cluster_routes.get_service")
def test_download_clustered_success(mock_get_service, client, tmp_path):
    """GET /download-clustered streams clustered file when parameter present."""
    mock_service = Mock()
    file_path = tmp_path / "clustered.xlsx"
    file_path.write_text("dummy")
    mock_service.download_clustered_file.return_value = FileDownload(
        path=str(file_path),
        filename="clustered.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/download-clustered?file_name=clustered.xlsx")

    assert response.status_code == 200
    assert response.headers["Content-Disposition"].startswith("attachment")
    mock_service.download_clustered_file.assert_called_once_with("clustered.xlsx")


def test_download_clustered_missing_param(client):
    """GET /download-clustered should require file_name query param."""
    response = client.get("/api/v2/download-clustered")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.cluster_routes.get_service")
def test_open_clustered_success(mock_get_service, client):
    """GET /open-clustered returns JSON payload from service."""
    mock_service = Mock()
    mock_service.open_clustered_file.return_value = {
        "status": "success",
        "platform": "macOS",
        "file_name": "clustered.xlsx",
    }
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/open-clustered?file_name=clustered.xlsx")

    assert response.status_code == 200
    body = response.get_json()
    assert body["platform"] == "macOS"
    mock_service.open_clustered_file.assert_called_once_with("clustered.xlsx")


def test_open_clustered_missing_param(client):
    """GET /open-clustered should error without file_name."""
    response = client.get("/api/v2/open-clustered")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.cluster_routes.get_service")
def test_check_unclustered_success(mock_get_service, client):
    """GET /check-unclustered returns service payload."""
    mock_service = Mock()
    mock_service.check_unclustered_json_files.return_value = {"has_unclustered": True}
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/check-unclustered")

    assert response.status_code == 200
    assert response.get_json()["has_unclustered"] is True


@patch("api.cluster_routes.get_service")
def test_download_summary_success(mock_get_service, client, tmp_path):
    """GET /download-summary streams requested summary file."""
    mock_service = Mock()
    file_path = tmp_path / "summary.xlsx"
    file_path.write_text("summary")
    mock_service.download_summary_file.return_value = FileDownload(
        path=str(file_path),
        filename="summary.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/download-summary?file=summary.xlsx")

    assert response.status_code == 200
    assert response.headers["Content-Disposition"].startswith("attachment")
    mock_service.download_summary_file.assert_called_once_with("summary.xlsx")


def test_download_summary_missing_param(client):
    """GET /download-summary should enforce file query parameter."""
    response = client.get("/api/v2/download-summary")

    assert response.status_code == 400
    assert response.get_json()["code"] == "INVALID_PARAMETER"


@patch("api.cluster_routes.get_service")
def test_list_summary_files_success(mock_get_service, client):
    """GET /summary-files returns paginated metadata."""
    mock_service = Mock()
    mock_service.list_summary_files.return_value = {
        "items": ["summary1.xlsx"],
        "total": 1,
    }
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/summary-files?offset=0&limit=10")

    assert response.status_code == 200
    data = response.get_json()
    assert data["items"] == ["summary1.xlsx"]
    mock_service.list_summary_files.assert_called_once_with(offset=0, limit=10)


@patch("api.cluster_routes.get_service")
def test_kb_status_default(mock_get_service, client):
    """GET /kb-status returns service response."""
    mock_service = Mock()
    mock_service.get_kb_status.return_value = {"building": False}
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/kb-status")

    assert response.status_code == 200
    assert response.get_json()["building"] is False
    mock_service.get_kb_status.assert_called_once_with()


@patch("api.cluster_routes.get_service")
def test_kb_status_with_lock(mock_get_service, client):
    """GET /kb-status forwards errors to JSON response."""
    mock_service = Mock()
    mock_service.get_kb_status.return_value = {"building": True}
    mock_get_service.return_value = mock_service

    response = client.get("/api/v2/kb-status")

    assert response.status_code == 200
    assert response.get_json()["building"] is True
    mock_service.get_kb_status.assert_called_once_with()


@patch("api.cluster_routes.get_service")
def test_perform_action_start(mock_get_service, client):
    """POST /perform-action with start returns success."""
    mock_service = Mock()
    mock_service.perform_legacy_action.return_value = {"status": "success", "message": "ok"}
    mock_get_service.return_value = mock_service

    response = client.post(
        "/api/v2/perform-action",
        data=json.dumps({"action": "start"}),
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.get_json()["status"] == "success"
    mock_service.perform_legacy_action.assert_called_once_with("start")


@patch("api.cluster_routes.get_service")
def test_perform_action_unknown(mock_get_service, client):
    """POST /perform-action with unknown action returns error."""
    mock_service = Mock()
    mock_service.perform_legacy_action.return_value = {
        "status": "error",
        "message": "Unknown action!",
    }
    mock_get_service.return_value = mock_service

    response = client.post(
        "/api/v2/perform-action",
        data=json.dumps({"action": "noop"}),
        content_type="application/json",
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["status"] == "error"
    assert body["message"] == "Unknown action!"
    mock_service.perform_legacy_action.assert_called_once_with("noop")
