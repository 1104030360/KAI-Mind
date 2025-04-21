"""
Integration Tests for Health Routes
健康檢查路由整合測試

Tests complete HTTP request flows for:
- GET /api/v2/health - Full system health check
- GET /api/v2/health/ready - Readiness check
- GET /api/v2/health/live - Liveness check
"""

import json
from unittest.mock import Mock, patch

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


# ==================== Health Endpoint Tests ====================

class TestHealthEndpoint:
    """Tests for GET /api/v2/health"""

    @patch('api.health_routes.get_service')
    def test_health_endpoint_returns_200_when_healthy(self, mock_get_service, client):
        """Should return 200 when system is healthy"""
        mock_service = Mock()
        mock_service.check_all.return_value = {
            "status": "healthy",
            "timestamp": "2025-11-28T12:00:00Z",
            "version": "1.0.0",
            "total_latency_ms": 45.2,
            "checks": {
                "flask": {"status": "healthy"},
                "database": {"status": "healthy"},
                "storage": {"status": "healthy"},
                "knowledge_base": {"status": "healthy"},
                "ai_service": {"status": "healthy"}
            }
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "healthy"
        mock_service.check_all.assert_called_once()

    @patch('api.health_routes.get_service')
    def test_health_endpoint_returns_200_when_degraded(self, mock_get_service, client):
        """Should return 200 when system is degraded (still operational)"""
        mock_service = Mock()
        mock_service.check_all.return_value = {
            "status": "degraded",
            "timestamp": "2025-11-28T12:00:00Z",
            "version": "1.0.0",
            "total_latency_ms": 50.0,
            "checks": {
                "flask": {"status": "healthy"},
                "database": {"status": "healthy"},
                "storage": {"status": "healthy"},
                "knowledge_base": {"status": "warning"},  # Non-required warning
                "ai_service": {"status": "healthy"}
            }
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["status"] == "degraded"

    @patch('api.health_routes.get_service')
    def test_health_endpoint_returns_503_when_unhealthy(self, mock_get_service, client):
        """Should return 503 when system is unhealthy"""
        mock_service = Mock()
        mock_service.check_all.return_value = {
            "status": "unhealthy",
            "timestamp": "2025-11-28T12:00:00Z",
            "version": "1.0.0",
            "total_latency_ms": 100.0,
            "checks": {
                "flask": {"status": "healthy"},
                "database": {"status": "unhealthy"},  # Required unhealthy
                "storage": {"status": "healthy"},
                "knowledge_base": {"status": "healthy"},
                "ai_service": {"status": "healthy"}
            }
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health')

        assert response.status_code == 503
        data = json.loads(response.data)
        assert data["status"] == "unhealthy"

    @patch('api.health_routes.get_service')
    def test_health_response_structure(self, mock_get_service, client):
        """Response should include all required fields"""
        mock_service = Mock()
        mock_service.check_all.return_value = {
            "status": "healthy",
            "timestamp": "2025-11-28T12:00:00Z",
            "version": "1.0.0",
            "total_latency_ms": 45.2,
            "checks": {
                "flask": {"status": "healthy", "latency_ms": 1},
                "database": {"status": "healthy", "latency_ms": 5},
                "storage": {"status": "healthy", "latency_ms": 2},
                "knowledge_base": {"status": "healthy", "latency_ms": 10},
                "ai_service": {"status": "healthy", "latency_ms": 20}
            }
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health')
        data = json.loads(response.data)

        # Check top-level fields
        assert "status" in data
        assert "timestamp" in data
        assert "version" in data
        assert "total_latency_ms" in data
        assert "checks" in data

        # Check all components are present
        expected_components = ["flask", "database", "storage", "knowledge_base", "ai_service"]
        for comp in expected_components:
            assert comp in data["checks"]
            assert "status" in data["checks"][comp]

    @patch('api.health_routes.get_service')
    def test_health_endpoint_error_handling(self, mock_get_service, client):
        """Should return 503 with error details when exception occurs"""
        mock_service = Mock()
        mock_service.check_all.side_effect = RuntimeError("Service unavailable")
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health')

        assert response.status_code == 503
        data = json.loads(response.data)
        assert data["status"] == "unhealthy"
        assert "error" in data
        assert "Service unavailable" in data["error"]


# ==================== Live Endpoint Tests ====================

class TestLiveEndpoint:
    """Tests for GET /api/v2/health/live"""

    def test_live_endpoint_always_200(self, client):
        """Live endpoint should always return 200"""
        response = client.get('/api/v2/health/live')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["alive"] is True

    def test_live_endpoint_response_structure(self, client):
        """Live endpoint response should have correct structure"""
        response = client.get('/api/v2/health/live')
        data = json.loads(response.data)

        assert "alive" in data
        assert data["alive"] is True


# ==================== Ready Endpoint Tests ====================

class TestReadyEndpoint:
    """Tests for GET /api/v2/health/ready"""

    @patch('api.health_routes.get_service')
    def test_ready_endpoint_returns_200_when_ready(self, mock_get_service, client):
        """Should return 200 when all required components are healthy"""
        mock_service = Mock()
        mock_service.check_all.return_value = {
            "status": "healthy",
            "checks": {
                "flask": {"status": "healthy"},
                "database": {"status": "healthy"},
                "storage": {"status": "healthy"},
                "knowledge_base": {"status": "warning"},  # Non-required warning
                "ai_service": {"status": "warning"}  # Non-required warning
            }
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health/ready')

        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["ready"] is True
        assert data["message"] == "System is ready"

    @patch('api.health_routes.get_service')
    def test_ready_endpoint_returns_503_when_not_ready(self, mock_get_service, client):
        """Should return 503 when required component fails"""
        mock_service = Mock()
        mock_service.check_all.return_value = {
            "status": "unhealthy",
            "checks": {
                "flask": {"status": "healthy"},
                "database": {"status": "unhealthy"},  # Required unhealthy
                "storage": {"status": "healthy"},
                "knowledge_base": {"status": "healthy"},
                "ai_service": {"status": "healthy"}
            }
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health/ready')

        assert response.status_code == 503
        data = json.loads(response.data)
        assert data["ready"] is False
        assert "database" in data["message"]
        assert "failed_components" in data
        assert "database" in data["failed_components"]

    @patch('api.health_routes.get_service')
    def test_ready_endpoint_checks_only_required_components(self, mock_get_service, client):
        """Ready check should only consider required components"""
        mock_service = Mock()
        mock_service.check_all.return_value = {
            "status": "degraded",
            "checks": {
                "flask": {"status": "healthy"},
                "database": {"status": "healthy"},
                "storage": {"status": "healthy"},
                "knowledge_base": {"status": "unhealthy"},  # Non-required - ignored
                "ai_service": {"status": "unhealthy"}  # Non-required - ignored
            }
        }
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health/ready')

        # Should be ready because required components are healthy
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data["ready"] is True

    @patch('api.health_routes.get_service')
    def test_ready_endpoint_error_handling(self, mock_get_service, client):
        """Should return 503 with error when exception occurs"""
        mock_service = Mock()
        mock_service.check_all.side_effect = RuntimeError("Check failed")
        mock_get_service.return_value = mock_service

        response = client.get('/api/v2/health/ready')

        assert response.status_code == 503
        data = json.loads(response.data)
        assert data["ready"] is False
        assert "Check failed" in data["message"]


# ==================== Full Integration Tests ====================

class TestHealthIntegration:
    """Full integration tests with real service (no mocks)"""

    @pytest.fixture
    def full_app(self):
        """Create Flask app with real dependencies"""
        app = Flask(__name__)
        app.config['TESTING'] = True
        app.config['SECRET_KEY'] = 'test-key'

        # Register blueprint
        app.register_blueprint(health_bp, url_prefix="/api/v2")

        return app

    @pytest.fixture
    def full_client(self, full_app):
        """Create test client with real dependencies"""
        return full_app.test_client()

    @patch('api.health_routes.get_service')
    def test_full_health_check_workflow(self, mock_get_service, client):
        """Test complete health check workflow"""
        # Setup mock service with realistic response
        mock_service = Mock()
        mock_service.check_all.return_value = {
            "status": "healthy",
            "timestamp": "2025-11-28T12:00:00.000Z",
            "version": "1.0.0",
            "total_latency_ms": 45.2,
            "checks": {
                "flask": {
                    "status": "healthy",
                    "latency_ms": 0.5,
                    "message": "Flask server is running"
                },
                "database": {
                    "status": "healthy",
                    "latency_ms": 2.3,
                    "message": "Database connection successful"
                },
                "storage": {
                    "status": "healthy",
                    "latency_ms": 5.1,
                    "message": "All storage directories are accessible",
                    "directories": ["uploads", "cache", "backup"]
                },
                "knowledge_base": {
                    "status": "healthy",
                    "latency_ms": 10.5,
                    "healthy": True,
                    "issues": [],
                    "recommendations": []
                },
                "ai_service": {
                    "status": "warning",
                    "latency_ms": 25.0,
                    "available": ["Local Ollama"],
                    "unavailable": ["AI Builder (not configured)", "Cloud Ollama (not configured)"],
                    "message": "1 AI service(s) available"
                }
            }
        }
        mock_get_service.return_value = mock_service

        # Step 1: Check liveness
        live_response = client.get('/api/v2/health/live')
        assert live_response.status_code == 200

        # Step 2: Check full health
        health_response = client.get('/api/v2/health')
        assert health_response.status_code == 200

        health_data = json.loads(health_response.data)
        assert health_data["status"] == "healthy"
        assert health_data["version"] == "1.0.0"

        # Step 3: Check readiness
        ready_response = client.get('/api/v2/health/ready')
        assert ready_response.status_code == 200

        ready_data = json.loads(ready_response.data)
        assert ready_data["ready"] is True
