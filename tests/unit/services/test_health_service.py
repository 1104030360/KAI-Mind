"""
Unit tests for HealthService
系統健康檢查服務單元測試

Tests:
- Flask health check (always healthy)
- Database connectivity check
- Knowledge base status check
- AI service availability check
- Storage directory writability check
- Overall status determination
"""

import os
from unittest.mock import Mock, MagicMock, patch

import pytest

import services.health_service as health_service_module
from services.health_service import HealthService


# ==================== Fixtures ====================

@pytest.fixture
def mock_kb_service():
    """Mock KBService for health checks"""
    mock = Mock()
    mock.check_kb_health.return_value = {
        "healthy": True,
        "issues": [],
        "recommendations": []
    }
    return mock


@pytest.fixture
def service(monkeypatch, mock_kb_service):
    """Create HealthService with mocked dependencies"""
    # Mock get_config_loader
    mock_loader = Mock()
    monkeypatch.setattr(
        health_service_module,
        "get_config_loader",
        lambda: mock_loader
    )
    return HealthService(kb_service=mock_kb_service)


@pytest.fixture
def service_no_kb(monkeypatch):
    """Create HealthService without KBService"""
    mock_loader = Mock()
    monkeypatch.setattr(
        health_service_module,
        "get_config_loader",
        lambda: mock_loader
    )
    return HealthService(kb_service=None)


# ==================== Flask Health Check Tests ====================

class TestCheckFlask:
    """Tests for check_flask method"""

    def test_check_flask_always_healthy(self, service):
        """Flask check should always return healthy"""
        result = service.check_flask()

        assert result["status"] == "healthy"
        assert "latency_ms" in result
        assert result["latency_ms"] >= 0
        assert "message" in result

    def test_check_flask_includes_latency(self, service):
        """Flask check should include latency measurement"""
        result = service.check_flask()

        assert "latency_ms" in result
        assert isinstance(result["latency_ms"], (int, float))


# ==================== Database Health Check Tests ====================

class TestCheckDatabase:
    """Tests for check_database method"""

    def test_check_database_success(self, service, monkeypatch):
        """Database check should return healthy when connection succeeds"""
        mock_conn = Mock()
        mock_cursor = Mock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value = mock_cursor

        monkeypatch.setattr(
            health_service_module,
            "get_db_connection",
            lambda: mock_conn
        )

        result = service.check_database()

        assert result["status"] == "healthy"
        assert "latency_ms" in result
        assert "message" in result
        mock_cursor.execute.assert_called_once_with("SELECT 1")

    def test_check_database_failure_connection_error(self, service, monkeypatch):
        """Database check should return unhealthy when connection fails"""
        monkeypatch.setattr(
            health_service_module,
            "get_db_connection",
            lambda: (_ for _ in ()).throw(Exception("Connection refused"))
        )

        result = service.check_database()

        assert result["status"] == "unhealthy"
        assert "latency_ms" in result
        assert "Connection refused" in result["message"]

    def test_check_database_failure_unexpected_result(self, service, monkeypatch):
        """Database check should return unhealthy when query returns unexpected result"""
        mock_conn = Mock()
        mock_cursor = Mock()
        mock_cursor.fetchone.return_value = (0,)  # Unexpected result
        mock_conn.cursor.return_value = mock_cursor

        monkeypatch.setattr(
            health_service_module,
            "get_db_connection",
            lambda: mock_conn
        )

        result = service.check_database()

        assert result["status"] == "unhealthy"
        assert "unexpected result" in result["message"]


# ==================== Knowledge Base Health Check Tests ====================

class TestCheckKnowledgeBase:
    """Tests for check_knowledge_base method"""

    def test_check_knowledge_base_with_kb_service_healthy(self, service, mock_kb_service):
        """KB check should use KBService when available and healthy"""
        mock_kb_service.check_kb_health.return_value = {
            "healthy": True,
            "issues": [],
            "recommendations": []
        }

        result = service.check_knowledge_base()

        assert result["status"] == "healthy"
        assert result["healthy"] is True
        assert "latency_ms" in result
        mock_kb_service.check_kb_health.assert_called_once()

    def test_check_knowledge_base_with_kb_service_unhealthy(self, service, mock_kb_service):
        """KB check should return warning when KBService reports unhealthy"""
        mock_kb_service.check_kb_health.return_value = {
            "healthy": False,
            "issues": ["FAISS index missing"],
            "recommendations": ["Run build_kb.py"]
        }

        result = service.check_knowledge_base()

        assert result["status"] == "warning"
        assert result["healthy"] is False
        assert "FAISS index missing" in result["issues"]

    def test_check_knowledge_base_fallback_all_files_exist(self, service_no_kb, monkeypatch, tmp_path):
        """KB check should check files directly when KBService not available"""
        # Create mock KB files
        (tmp_path / "kb_index.faiss").touch()
        (tmp_path / "kb_metadata.json").touch()
        (tmp_path / "resultDB.db").touch()

        # Change working directory to tmp_path
        monkeypatch.chdir(tmp_path)

        result = service_no_kb.check_knowledge_base()

        assert result["status"] == "healthy"
        assert "All knowledge base files exist" in result["message"]

    def test_check_knowledge_base_fallback_missing_files(self, service_no_kb, monkeypatch, tmp_path):
        """KB check should return warning when KB files are missing"""
        # Only create one file
        (tmp_path / "resultDB.db").touch()

        monkeypatch.chdir(tmp_path)

        result = service_no_kb.check_knowledge_base()

        assert result["status"] == "warning"
        assert "missing_files" in result
        assert "kb_index.faiss" in result["missing_files"]

    def test_check_knowledge_base_exception(self, service, mock_kb_service):
        """KB check should return warning when exception occurs"""
        mock_kb_service.check_kb_health.side_effect = RuntimeError("KB check failed")

        result = service.check_knowledge_base()

        assert result["status"] == "warning"
        assert "KB check failed" in result["message"]


# ==================== AI Service Health Check Tests ====================

class TestCheckAIService:
    """Tests for check_ai_service method"""

    def test_check_ai_service_all_configured(self, service, monkeypatch):
        """AI check should return healthy when all services configured"""
        monkeypatch.setenv("POWERAUTOMATE_URL", "https://ai-builder.example.com")
        monkeypatch.setenv("OLLAMA_CLOUD_BASE_URL", "https://ollama.example.com")

        # Mock local Ollama as available
        monkeypatch.setattr(service, "_check_local_ollama", lambda url: True)

        result = service.check_ai_service()

        assert result["status"] == "healthy"
        assert len(result["available"]) >= 2
        assert "latency_ms" in result

    def test_check_ai_service_partial_configured(self, service, monkeypatch):
        """AI check should return warning when only one service configured"""
        monkeypatch.delenv("POWERAUTOMATE_URL", raising=False)
        monkeypatch.delenv("OLLAMA_CLOUD_BASE_URL", raising=False)

        # Mock local Ollama as available
        monkeypatch.setattr(service, "_check_local_ollama", lambda url: True)

        result = service.check_ai_service()

        # Only local Ollama available -> warning
        assert result["status"] == "warning"
        assert len(result["available"]) == 1

    def test_check_ai_service_none_configured(self, service, monkeypatch):
        """AI check should return warning when no services configured"""
        monkeypatch.delenv("POWERAUTOMATE_URL", raising=False)
        monkeypatch.delenv("OLLAMA_CLOUD_BASE_URL", raising=False)

        # Mock local Ollama as unavailable
        monkeypatch.setattr(service, "_check_local_ollama", lambda url: False)

        result = service.check_ai_service()

        assert result["status"] == "warning"
        assert len(result["available"]) == 0
        assert "No AI services available" in result["message"]

    def test_check_ai_service_exception(self, service, monkeypatch):
        """AI check should return warning when exception occurs"""
        def raise_error(*args, **kwargs):
            raise RuntimeError("Network error")

        monkeypatch.setattr(os, "getenv", raise_error)

        result = service.check_ai_service()

        assert result["status"] == "warning"
        assert "latency_ms" in result


class TestCheckLocalOllama:
    """Tests for _check_local_ollama method"""

    def test_check_local_ollama_success(self, service, monkeypatch):
        """Local Ollama check should return True when available"""
        mock_response = Mock()
        mock_response.status = 200
        mock_response.__enter__ = Mock(return_value=mock_response)
        mock_response.__exit__ = Mock(return_value=False)

        with patch("urllib.request.urlopen", return_value=mock_response):
            result = service._check_local_ollama("http://127.0.0.1:11434")

        assert result is True

    def test_check_local_ollama_failure(self, service, monkeypatch):
        """Local Ollama check should return False when unavailable"""
        with patch("urllib.request.urlopen", side_effect=Exception("Connection refused")):
            result = service._check_local_ollama("http://127.0.0.1:11434")

        assert result is False


# ==================== Storage Health Check Tests ====================

class TestCheckStorage:
    """Tests for check_storage method"""

    def test_check_storage_writable(self, service, monkeypatch, tmp_path):
        """Storage check should return healthy when directories are writable"""
        monkeypatch.chdir(tmp_path)

        result = service.check_storage()

        assert result["status"] == "healthy"
        assert "directories" in result
        assert "latency_ms" in result

    def test_check_storage_not_writable(self, service, monkeypatch, tmp_path):
        """Storage check should return unhealthy when directory is not writable"""
        # Create read-only directory
        readonly_dir = tmp_path / "uploads"
        readonly_dir.mkdir()
        readonly_dir.chmod(0o444)

        monkeypatch.chdir(tmp_path)

        result = service.check_storage()

        # Restore permissions for cleanup
        readonly_dir.chmod(0o755)

        assert result["status"] == "unhealthy"
        assert "issues" in result

    def test_check_storage_creates_missing_directories(self, service, monkeypatch, tmp_path):
        """Storage check should create missing directories"""
        monkeypatch.chdir(tmp_path)

        # Ensure directories don't exist
        assert not (tmp_path / "uploads").exists()

        result = service.check_storage()

        assert result["status"] == "healthy"
        assert (tmp_path / "uploads").exists()


# ==================== Overall Status Determination Tests ====================

class TestDetermineOverallStatus:
    """Tests for _determine_overall_status method"""

    def test_determine_overall_status_all_healthy(self, service):
        """Should return healthy when all components are healthy"""
        checks = {
            "flask": {"status": "healthy"},
            "database": {"status": "healthy"},
            "storage": {"status": "healthy"},
            "knowledge_base": {"status": "healthy"},
            "ai_service": {"status": "healthy"}
        }

        result = service._determine_overall_status(checks)

        assert result == "healthy"

    def test_determine_overall_status_required_unhealthy(self, service):
        """Should return unhealthy when required component is unhealthy"""
        checks = {
            "flask": {"status": "healthy"},
            "database": {"status": "unhealthy"},  # Required
            "storage": {"status": "healthy"},
            "knowledge_base": {"status": "healthy"},
            "ai_service": {"status": "healthy"}
        }

        result = service._determine_overall_status(checks)

        assert result == "unhealthy"

    def test_determine_overall_status_non_required_warning(self, service):
        """Should return degraded when non-required component has warning"""
        checks = {
            "flask": {"status": "healthy"},
            "database": {"status": "healthy"},
            "storage": {"status": "healthy"},
            "knowledge_base": {"status": "warning"},  # Non-required
            "ai_service": {"status": "healthy"}
        }

        result = service._determine_overall_status(checks)

        assert result == "degraded"

    def test_determine_overall_status_storage_unhealthy(self, service):
        """Should return unhealthy when storage is unhealthy (required)"""
        checks = {
            "flask": {"status": "healthy"},
            "database": {"status": "healthy"},
            "storage": {"status": "unhealthy"},  # Required
            "knowledge_base": {"status": "healthy"},
            "ai_service": {"status": "healthy"}
        }

        result = service._determine_overall_status(checks)

        assert result == "unhealthy"


# ==================== Check All Integration Tests ====================

class TestCheckAll:
    """Tests for check_all method"""

    def test_check_all_healthy(self, service, monkeypatch, tmp_path):
        """check_all should return healthy when all components pass"""
        # Mock database
        mock_conn = Mock()
        mock_cursor = Mock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value = mock_cursor
        monkeypatch.setattr(health_service_module, "get_db_connection", lambda: mock_conn)

        # Mock storage
        monkeypatch.chdir(tmp_path)

        # Mock AI service
        monkeypatch.setattr(service, "_check_local_ollama", lambda url: True)
        monkeypatch.setenv("POWERAUTOMATE_URL", "https://example.com")
        monkeypatch.setenv("OLLAMA_CLOUD_BASE_URL", "https://ollama.com")

        result = service.check_all()

        assert result["status"] == "healthy"
        assert "timestamp" in result
        assert "version" in result
        assert "total_latency_ms" in result
        assert "checks" in result
        assert len(result["checks"]) == 5

    def test_check_all_includes_all_components(self, service, monkeypatch, tmp_path):
        """check_all should include all 5 component checks"""
        # Mock database
        mock_conn = Mock()
        mock_cursor = Mock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value = mock_cursor
        monkeypatch.setattr(health_service_module, "get_db_connection", lambda: mock_conn)

        # Mock storage
        monkeypatch.chdir(tmp_path)

        result = service.check_all()

        expected_components = ["flask", "database", "knowledge_base", "ai_service", "storage"]
        for comp in expected_components:
            assert comp in result["checks"]
            assert "status" in result["checks"][comp]

    def test_check_all_response_structure(self, service, monkeypatch, tmp_path):
        """check_all response should have correct structure"""
        # Mock database
        mock_conn = Mock()
        mock_cursor = Mock()
        mock_cursor.fetchone.return_value = (1,)
        mock_conn.cursor.return_value = mock_cursor
        monkeypatch.setattr(health_service_module, "get_db_connection", lambda: mock_conn)

        monkeypatch.chdir(tmp_path)

        result = service.check_all()

        # Check top-level structure
        assert "status" in result
        assert result["status"] in ["healthy", "degraded", "unhealthy"]
        assert "timestamp" in result
        assert result["timestamp"].endswith("Z")
        assert "version" in result
        assert result["version"] == "1.0.0"
        assert "total_latency_ms" in result
        assert isinstance(result["total_latency_ms"], (int, float))
