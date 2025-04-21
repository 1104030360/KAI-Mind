"""
Integration Tests for Startup Status Routes
啟動狀態路由整合測試

Tests complete HTTP request flows for:
- GET /api/v2/startup/status - Startup initialization status
"""

import json
from unittest.mock import patch

import pytest
from flask import Flask

from api.health_routes import health_bp


# ==================== Fixtures ====================

@pytest.fixture
def app():
    """Create Flask app with health blueprint"""
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test-key'

    app.register_blueprint(health_bp, url_prefix="/api/v2")

    return app


@pytest.fixture
def client(app):
    """Create test client"""
    return app.test_client()


# ==================== Startup Status Endpoint Tests ====================

class TestStartupStatusEndpoint:
    """Tests for GET /api/v2/startup/status"""

    @patch('api.health_routes.get_startup_status')
    def test_startup_status_returns_200_when_ready(self, mock_get_status, client):
        """Should return 200 with ready status when startup complete"""
        mock_get_status.return_value = {
            "status": "ready",
            "timestamp": "2025-11-28T12:00:00+00:00",
            "uptime_seconds": 2.5,
            "startup_phase": "complete",
            "components": {
                "config": {"status": "loaded", "message": "Configuration loaded from .env"},
                "directories": {"status": "ready", "message": "10 directories ready"},
                "cache_cleanup": {"status": "completed", "message": "Cleaned 3 cache files"},
                "lock_cleanup": {"status": "not_needed", "message": "No lock file found"},
                "services": {"status": "pending", "message": "Services initialize on first request"},
                "blueprints": {"status": "registered", "message": "7 blueprints registered"}
            },
            "can_proceed": True,
            "blocking_issues": []
        }

        response = client.get('/api/v2/startup/status')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "ready"
        assert data["can_proceed"] is True
        assert data["blocking_issues"] == []
        mock_get_status.assert_called_once()

    @patch('api.health_routes.get_startup_status')
    def test_startup_status_returns_200_when_failed(self, mock_get_status, client):
        """Should return 200 even when startup failed (informational endpoint)"""
        mock_get_status.return_value = {
            "status": "failed",
            "timestamp": "2025-11-28T12:00:00+00:00",
            "uptime_seconds": 0.5,
            "startup_phase": "failed",
            "components": {
                "config": {"status": "failed", "message": "Configuration loading failed"}
            },
            "can_proceed": False,
            "blocking_issues": ["Configuration loading failed"]
        }

        response = client.get('/api/v2/startup/status')

        # Should still be 200 - this is informational, not a health check
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "failed"
        assert data["can_proceed"] is False
        assert len(data["blocking_issues"]) > 0

    def test_startup_status_fallback_when_tracker_unavailable(self, client):
        """Should return fallback status when tracker module fails"""
        # Simulate ImportError by patching the import to raise
        with patch('api.health_routes.get_startup_status', side_effect=ImportError("Module not found")):
            response = client.get('/api/v2/startup/status')

            assert response.status_code == 200
            data = json.loads(response.data)
            # Should return safe defaults
            assert data["can_proceed"] is True

    @patch('api.health_routes.get_startup_status')
    def test_startup_status_handles_exception(self, mock_get_status, client):
        """Should return 200 with error info when exception occurs"""
        mock_get_status.side_effect = Exception("Unexpected error")

        response = client.get('/api/v2/startup/status')

        # Should still be 200 - this is informational
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["can_proceed"] is False
        assert "Unexpected error" in str(data.get("blocking_issues", []))

    @patch('api.health_routes.get_startup_status')
    def test_startup_status_includes_all_components(self, mock_get_status, client):
        """Should include all expected components in response"""
        mock_get_status.return_value = {
            "status": "ready",
            "timestamp": "2025-11-28T12:00:00+00:00",
            "uptime_seconds": 1.0,
            "startup_phase": "complete",
            "components": {
                "config": {"status": "loaded"},
                "directories": {"status": "ready"},
                "cache_cleanup": {"status": "completed"},
                "lock_cleanup": {"status": "not_needed"},
                "services": {"status": "pending"},
                "blueprints": {"status": "registered"}
            },
            "can_proceed": True,
            "blocking_issues": []
        }

        response = client.get('/api/v2/startup/status')

        assert response.status_code == 200
        data = json.loads(response.data)

        # Verify all components present
        assert "components" in data
        components = data["components"]
        expected_components = ["config", "directories", "cache_cleanup",
                              "lock_cleanup", "services", "blueprints"]
        for comp in expected_components:
            assert comp in components, f"Missing component: {comp}"
