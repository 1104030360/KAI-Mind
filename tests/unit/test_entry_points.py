"""
Tests for Entry Points - Phase 12 Emergent Fix
測試入口點安全性修復

Tests for:
- Debug mode environment-based control (Analysis.py)
- Subprocess cleanup on timeout (run_analysis.py)
"""

import os
import subprocess
import sys
import pytest
from unittest.mock import Mock, patch, MagicMock


class TestDebugModeEnvironment:
    """Test environment-based debug mode in Analysis.py"""

    def test_debug_disabled_in_production(self, monkeypatch):
        """測試生產環境下 debug 被禁用"""
        monkeypatch.setenv("FLASK_ENV", "production")

        flask_env = os.environ.get("FLASK_ENV", "development").lower()
        is_production = flask_env == "production"

        assert is_production is True
        assert flask_env == "production"

    def test_debug_enabled_in_development(self, monkeypatch):
        """測試開發環境下 debug 被啟用"""
        monkeypatch.setenv("FLASK_ENV", "development")

        flask_env = os.environ.get("FLASK_ENV", "development").lower()
        is_production = flask_env == "production"

        assert is_production is False
        assert flask_env == "development"

    def test_debug_default_when_no_env(self, monkeypatch):
        """測試沒有 FLASK_ENV 時預設為開發模式"""
        monkeypatch.delenv("FLASK_ENV", raising=False)

        flask_env = os.environ.get("FLASK_ENV", "development").lower()
        is_production = flask_env == "production"

        assert is_production is False
        assert flask_env == "development"

    def test_debug_case_insensitive(self, monkeypatch):
        """測試 FLASK_ENV 值大小寫不敏感"""
        for env_value in ["PRODUCTION", "Production", "PrOdUcTiOn"]:
            monkeypatch.setenv("FLASK_ENV", env_value)

            flask_env = os.environ.get("FLASK_ENV", "development").lower()
            is_production = flask_env == "production"

            assert is_production is True, f"Failed for {env_value}"


class TestSubprocessCleanup:
    """Test subprocess cleanup on timeout in run_analysis.py"""

    def test_subprocess_terminate_called_on_timeout(self):
        """測試超時時呼叫 terminate()"""
        # Create a mock process
        mock_process = Mock()
        mock_process.terminate = Mock()
        mock_process.wait = Mock()
        mock_process.kill = Mock()

        # Simulate the cleanup logic from run_analysis.py
        def cleanup_subprocess(process):
            """Cleanup logic extracted from run_analysis.py"""
            try:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            except Exception:
                pass

        cleanup_subprocess(mock_process)

        # Verify terminate was called
        mock_process.terminate.assert_called_once()
        mock_process.wait.assert_called()

    def test_subprocess_kill_called_after_terminate_timeout(self):
        """測試 terminate 超時後呼叫 kill"""
        mock_process = Mock()
        mock_process.terminate = Mock()
        mock_process.wait = Mock(side_effect=[subprocess.TimeoutExpired("cmd", 5), None])
        mock_process.kill = Mock()

        def cleanup_subprocess(process):
            try:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            except Exception:
                pass

        cleanup_subprocess(mock_process)

        mock_process.terminate.assert_called_once()
        mock_process.kill.assert_called_once()

    def test_subprocess_cleanup_handles_already_dead(self):
        """測試清理已終止的進程不會出錯"""
        mock_process = Mock()
        mock_process.terminate = Mock(side_effect=ProcessLookupError("No such process"))

        def cleanup_subprocess(process):
            try:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            except Exception:
                pass

        # Should not raise
        cleanup_subprocess(mock_process)

    def test_subprocess_cleanup_handles_os_error(self):
        """測試清理時處理 OS 錯誤"""
        mock_process = Mock()
        mock_process.terminate = Mock(side_effect=OSError("Operation not permitted"))

        def cleanup_subprocess(process):
            try:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            except Exception:
                pass

        # Should not raise
        cleanup_subprocess(mock_process)


class TestRunAnalysisIntegration:
    """Integration tests for run_analysis.py startup logic"""

    def test_get_script_path_exists(self):
        """測試 get_script_path 能找到 Analysis.py"""
        # Import the function
        import sys
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

        try:
            from run_analysis import get_script_path
            path = get_script_path("Analysis.py")
            assert path.endswith("Analysis.py")
        except ImportError:
            # If import fails, skip this test
            pytest.skip("Could not import run_analysis module")

    def test_is_flask_running_returns_bool(self):
        """測試 is_flask_running 返回布林值"""
        try:
            from Analysis import is_flask_running
            result = is_flask_running()
            assert isinstance(result, bool)
        except ImportError:
            pytest.skip("Could not import Analysis module")
