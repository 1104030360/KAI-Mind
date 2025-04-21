"""
Test core/startup_tracker.py
Tests for startup status tracking module.

This module tests:
- record_startup_begin() - Record startup timestamp
- record_config_loaded() - Record config loading status
- record_directory_created() - Record directory creation
- record_directory_existing() - Record existing directory
- record_cache_cleanup() - Record cache cleanup count
- record_lock_cleanup() - Record lock file removal
- record_blueprint_registered() - Record blueprint registration
- record_error() - Record startup error
- get_startup_status() - Get structured status response
- reset_startup_state() - Reset state for testing
"""

import pytest
import time
from unittest.mock import patch


class TestStartupTrackerRecording:
    """Test recording functions for startup state."""

    def setup_method(self):
        """Reset state before each test."""
        # Import and reset the module state
        from core.startup_tracker import reset_startup_state
        reset_startup_state()

    def test_record_startup_begin_sets_timestamp(self):
        """Startup begin should record timestamp."""
        from core.startup_tracker import record_startup_begin, _startup_state

        before = time.time()
        record_startup_begin()
        after = time.time()

        assert _startup_state["start_time"] is not None
        assert before <= _startup_state["start_time"] <= after

    def test_record_config_loaded_success(self):
        """Config loaded success should record True status."""
        from core.startup_tracker import record_config_loaded, _startup_state

        record_config_loaded(True, {"env_file": True, "flask_config": True})

        assert _startup_state["config_loaded"] is True
        assert _startup_state["config_details"]["env_file"] is True
        assert _startup_state["config_details"]["flask_config"] is True

    def test_record_config_loaded_failure(self):
        """Config loaded failure should record False status."""
        from core.startup_tracker import record_config_loaded, _startup_state

        record_config_loaded(False)

        assert _startup_state["config_loaded"] is False

    def test_record_config_loaded_without_details(self):
        """Config loaded without details should use empty dict."""
        from core.startup_tracker import record_config_loaded, _startup_state

        record_config_loaded(True)

        assert _startup_state["config_loaded"] is True
        assert _startup_state["config_details"] == {}

    def test_record_directory_created(self):
        """Directory created should append to list."""
        from core.startup_tracker import record_directory_created, _startup_state

        record_directory_created("uploads")
        record_directory_created("cache")

        assert "uploads" in _startup_state["directories_created"]
        assert "cache" in _startup_state["directories_created"]
        assert len(_startup_state["directories_created"]) == 2

    def test_record_directory_existing(self):
        """Directory existing should append to list."""
        from core.startup_tracker import record_directory_existing, _startup_state

        record_directory_existing("logs")
        record_directory_existing("backup")

        assert "logs" in _startup_state["directories_existing"]
        assert "backup" in _startup_state["directories_existing"]
        assert len(_startup_state["directories_existing"]) == 2

    def test_record_cache_cleanup(self):
        """Cache cleanup should record file count."""
        from core.startup_tracker import record_cache_cleanup, _startup_state

        record_cache_cleanup(5)

        assert _startup_state["cache_files_deleted"] == 5

    def test_record_cache_cleanup_zero(self):
        """Cache cleanup with zero files should record 0."""
        from core.startup_tracker import record_cache_cleanup, _startup_state

        record_cache_cleanup(0)

        assert _startup_state["cache_files_deleted"] == 0

    def test_record_lock_cleanup_removed(self):
        """Lock cleanup removed should record True."""
        from core.startup_tracker import record_lock_cleanup, _startup_state

        record_lock_cleanup(True)

        assert _startup_state["lock_removed"] is True

    def test_record_lock_cleanup_not_needed(self):
        """Lock cleanup not needed should record False."""
        from core.startup_tracker import record_lock_cleanup, _startup_state

        record_lock_cleanup(False)

        assert _startup_state["lock_removed"] is False

    def test_record_blueprint_registered(self):
        """Blueprint registered should append to list."""
        from core.startup_tracker import record_blueprint_registered, _startup_state

        record_blueprint_registered("upload")
        record_blueprint_registered("chat")
        record_blueprint_registered("health")

        assert "upload" in _startup_state["blueprints_registered"]
        assert "chat" in _startup_state["blueprints_registered"]
        assert "health" in _startup_state["blueprints_registered"]
        assert len(_startup_state["blueprints_registered"]) == 3

    def test_record_error(self):
        """Error should append to errors list."""
        from core.startup_tracker import record_error, _startup_state

        record_error("Test error message")
        record_error("Another error")

        assert "Test error message" in _startup_state["errors"]
        assert "Another error" in _startup_state["errors"]
        assert len(_startup_state["errors"]) == 2


class TestGetStartupStatus:
    """Test get_startup_status() function."""

    def setup_method(self):
        """Reset and setup state for status tests."""
        from core.startup_tracker import reset_startup_state
        reset_startup_state()

    def _setup_healthy_state(self):
        """Setup a healthy startup state."""
        from core.startup_tracker import (
            record_startup_begin,
            record_config_loaded,
            record_directory_created,
            record_directory_existing,
            record_cache_cleanup,
            record_lock_cleanup,
            record_blueprint_registered
        )

        record_startup_begin()
        record_config_loaded(True, {"env_file": True})
        record_directory_created("uploads")
        record_directory_created("cache")
        record_directory_existing("logs")
        record_directory_existing("backup")
        record_directory_existing("chat_history")
        record_directory_existing("excel_result_Clustered")
        record_cache_cleanup(3)
        record_lock_cleanup(False)
        record_blueprint_registered("upload")
        record_blueprint_registered("chat")
        record_blueprint_registered("cluster")
        record_blueprint_registered("config")
        record_blueprint_registered("history")
        record_blueprint_registered("health")
        record_blueprint_registered("page")

    def test_status_ready_when_all_ok(self):
        """Status should be 'ready' when all components ok."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        assert status["status"] == "ready"
        assert status["startup_phase"] == "complete"
        assert status["can_proceed"] is True

    def test_status_failed_when_config_fails(self):
        """Status should be 'failed' when config loading fails."""
        from core.startup_tracker import (
            record_startup_begin,
            record_config_loaded,
            get_startup_status
        )

        record_startup_begin()
        record_config_loaded(False)

        status = get_startup_status()

        assert status["status"] == "failed"
        assert status["can_proceed"] is False

    def test_status_failed_when_errors_exist(self):
        """Status should be 'failed' when errors recorded."""
        from core.startup_tracker import record_error, get_startup_status

        self._setup_healthy_state()

        from core.startup_tracker import record_error
        record_error("Critical startup error")

        status = get_startup_status()

        assert status["status"] == "failed"
        assert "Critical startup error" in status["blocking_issues"]

    def test_uptime_calculation(self):
        """Uptime should be calculated correctly."""
        from core.startup_tracker import record_startup_begin, get_startup_status

        record_startup_begin()
        time.sleep(0.1)  # 100ms delay

        status = get_startup_status()

        assert status["uptime_seconds"] >= 0.1
        assert status["uptime_seconds"] < 1.0

    def test_uptime_zero_when_no_start_time(self):
        """Uptime should be 0 when no start time recorded."""
        from core.startup_tracker import get_startup_status

        status = get_startup_status()

        assert status["uptime_seconds"] == 0

    def test_timestamp_format(self):
        """Timestamp should be ISO format with timezone."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        assert "T" in status["timestamp"]
        # Should end with timezone info
        assert status["timestamp"].endswith("+00:00") or "Z" in status["timestamp"]

    def test_components_structure_config(self):
        """Components should have config with correct structure."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        config = status["components"]["config"]
        assert "status" in config
        assert "message" in config
        assert "details" in config

    def test_components_structure_directories(self):
        """Components should have directories with correct structure."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        dirs = status["components"]["directories"]
        assert "status" in dirs
        assert "message" in dirs
        assert "created" in dirs
        assert "existing" in dirs
        assert isinstance(dirs["created"], list)
        assert isinstance(dirs["existing"], list)

    def test_components_structure_cache_cleanup(self):
        """Components should have cache_cleanup with correct structure."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        cache = status["components"]["cache_cleanup"]
        assert "status" in cache
        assert "message" in cache
        assert "files_deleted" in cache

    def test_components_structure_lock_cleanup(self):
        """Components should have lock_cleanup with correct structure."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        lock = status["components"]["lock_cleanup"]
        assert "status" in lock
        assert "message" in lock
        assert "lock_removed" in lock

    def test_components_structure_services(self):
        """Components should have services with correct structure."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        services = status["components"]["services"]
        assert "status" in services
        assert "message" in services
        assert "registered" in services
        assert "initialized" in services

    def test_components_structure_blueprints(self):
        """Components should have blueprints with correct structure."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        blueprints = status["components"]["blueprints"]
        assert "status" in blueprints
        assert "message" in blueprints
        assert "list" in blueprints
        assert len(blueprints["list"]) == 7

    def test_blocking_issues_empty_when_healthy(self):
        """Blocking issues should be empty when healthy."""
        from core.startup_tracker import get_startup_status

        self._setup_healthy_state()
        status = get_startup_status()

        assert status["blocking_issues"] == []


class TestResetStartupState:
    """Test reset_startup_state() function."""

    def test_reset_clears_all_state(self):
        """Reset should clear all recorded state."""
        from core.startup_tracker import (
            record_startup_begin,
            record_config_loaded,
            record_directory_created,
            record_error,
            reset_startup_state,
            _startup_state
        )

        # Record some state
        record_startup_begin()
        record_config_loaded(True)
        record_directory_created("uploads")
        record_error("test error")

        # Reset
        reset_startup_state()

        # Verify all cleared
        assert _startup_state["start_time"] is None
        assert _startup_state["config_loaded"] is False
        assert _startup_state["directories_created"] == []
        assert _startup_state["errors"] == []
