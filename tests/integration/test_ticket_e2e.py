import json
from io import BytesIO

import pytest
from flask import Flask
from werkzeug.datastructures import FileStorage


class StubTicketService:
    def __init__(self):
        self.upload_calls = []
        self.last_uid = "result_20251107_000001"
        self.last_data = [
            {"id": "INC001", "riskLevel": "High"},
            {"id": "INC002", "riskLevel": "Medium"},
        ]
        self.progress = {"progress": "分析完成", "percentage": 100}

    def upload_and_analyze(self, file: FileStorage, weights=None, resolution_priority=None, summary_priority=None):
        self.upload_calls.append(file.filename)
        return {
            "status": "success",
            "uid": self.last_uid,
            "file_name": file.filename,
            "data": self.last_data,
        }

    def get_upload_progress(self):
        return self.progress

    def list_uploaded_files(self):
        return self.upload_calls[:]


class StubHistoryService:
    def __init__(self, ticket_service: StubTicketService):
        self.ticket_service = ticket_service

    def list_history(self, page=1):
        return [
            {
                "uid": self.ticket_service.last_uid,
                "file_name": self.ticket_service.upload_calls[-1] if self.ticket_service.upload_calls else "unknown.xlsx",
                "created_at": "2025-11-07 10:00:00",
                "record_count": len(self.ticket_service.last_data),
            }
        ]

    def get_result(self, uid: str):
        return {
            "file": f"{uid}.xlsx",
            "data": self.ticket_service.last_data,
        }


class StubClusterService:
    def __init__(self, ticket_service: StubTicketService):
        self.ticket_service = ticket_service

    def get_cluster_progress(self):
        return {"progress": 75, "current_step": "聚類完成"}

    def list_clustered_files(self):
        return [
            {
                "filename": f"{self.ticket_service.last_uid}_Clustered.xlsx",
                "path": f"/tmp/{self.ticket_service.last_uid}_Clustered.xlsx",
            }
        ]


@pytest.fixture
def app(monkeypatch):
    """Create Flask app with relevant blueprints and stub services."""
    ticket_service = StubTicketService()
    history_service = StubHistoryService(ticket_service)
    cluster_service = StubClusterService(ticket_service)

    def stub_get_service(name: str):
        if name == "ticket":
            return ticket_service
        if name == "history":
            return history_service
        if name == "cluster":
            return cluster_service
        raise KeyError(name)

    monkeypatch.setattr("api.upload_routes.get_service", stub_get_service)
    monkeypatch.setattr("api.history_routes.get_service", stub_get_service)
    monkeypatch.setattr("api.cluster_routes.get_service", stub_get_service)

    app = Flask(__name__)
    app.config["TESTING"] = True

    from api.upload_routes import upload_bp
    from api.history_routes import history_bp
    from api.cluster_routes import cluster_bp

    app.register_blueprint(upload_bp, url_prefix="/api/v2")
    app.register_blueprint(history_bp, url_prefix="/api/v2")
    app.register_blueprint(cluster_bp, url_prefix="/api/v2")

    return app


@pytest.fixture
def client(app):
    return app.test_client()


def test_ticket_workflow_end_to_end(client):
    """Full ticket workflow: upload -> progress -> history -> result -> cluster outputs."""
    # Step 1: Upload file
    response = client.post(
        "/api/v2/upload",
        data={
            "file": (BytesIO(b"fake excel content"), "demo.xlsx"),
            "weights": json.dumps({"severity_weight": 0.6, "frequency_weight": 0.4}),
            "resolution_priority": json.dumps(["Close notes", "Description"]),
            "summary_priority": json.dumps(["Short description"]),
        },
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    upload_data = response.get_json()
    assert upload_data["status"] == "success"
    uid = upload_data["uid"]

    # Step 2: Progress endpoint
    progress_resp = client.get("/api/v2/progress")
    assert progress_resp.status_code == 200
    progress_data = progress_resp.get_json()
    assert progress_data["percentage"] == 100

    # Step 3: History list should include uploaded file
    history_resp = client.get("/api/v2/history-list")
    assert history_resp.status_code == 200
    history = history_resp.get_json()
    assert history["results"][0]["uid"] == uid

    # Step 4: Fetch analysis result
    result_resp = client.get(f"/api/v2/results/{uid}")
    assert result_resp.status_code == 200
    result = result_resp.get_json()
    assert result["data"][0]["id"] == "INC001"

    # Step 5: Cluster progress & files
    cluster_progress = client.get("/api/v2/cluster-progress")
    assert cluster_progress.status_code == 200
    assert cluster_progress.get_json()["progress"] == 75

    cluster_files = client.get("/api/v2/clustered-files")
    assert cluster_files.status_code == 200
    files_data = cluster_files.get_json()
    assert files_data["files"][0]["filename"].endswith("_Clustered.xlsx")
