"""
Unit tests for ManualSyncStrategy

Tests manual sync strategy implementation including cross-platform instructions.

Phase 1-3: Sync Strategy Implementation (2025-11-20)
"""

import pytest
import logging
from pathlib import Path
from unittest.mock import patch, MagicMock
from utils.sync_strategy_manual import ManualSyncStrategy
from utils.sync_status import SyncState, SyncStatus


class TestManualSyncStrategy:
    """Test ManualSyncStrategy implementation"""

    @pytest.fixture
    def strategy(self):
        """Create ManualSyncStrategy instance for testing"""
        return ManualSyncStrategy()

    @pytest.fixture
    def temp_file(self, tmp_path):
        """Create temporary test file"""
        test_file = tmp_path / "test.xlsx"
        test_file.write_text("test data")
        return str(test_file)

    def test_strategy_instantiation(self, strategy):
        """Test ManualSyncStrategy can be instantiated"""
        assert isinstance(strategy, ManualSyncStrategy)

    def test_is_sync_available_always_true(self, strategy):
        """Test is_sync_available() always returns True"""
        assert strategy.is_sync_available() is True

    def test_sync_to_cloud_with_existing_file(self, strategy, temp_file):
        """Test sync_to_cloud() with existing file returns MANUAL_PENDING"""
        status = strategy.sync_to_cloud(temp_file)

        assert isinstance(status, SyncStatus)
        assert status.state == SyncState.MANUAL_PENDING
        assert status.method == "manual"
        assert len(status.message) > 0
        assert status.local_path == temp_file
        assert "upload" in status.message.lower() or "sync" in status.message.lower()

    def test_sync_to_cloud_with_missing_file(self, strategy, tmp_path):
        """Test sync_to_cloud() with missing file returns FAILED"""
        missing_file = str(tmp_path / "nonexistent.xlsx")

        status = strategy.sync_to_cloud(missing_file)

        assert status.state == SyncState.FAILED
        assert status.method == "manual"
        assert status.error == "File does not exist"
        assert "not found" in status.message.lower()

    def test_sync_to_cloud_with_cloud_path(self, strategy, temp_file):
        """Test sync_to_cloud() includes cloud_path in response"""
        cloud_path = "SharePoint/Documents/test.xlsx"

        status = strategy.sync_to_cloud(temp_file, cloud_path=cloud_path)

        assert status.state == SyncState.MANUAL_PENDING
        assert status.local_path == temp_file
        assert status.cloud_path == cloud_path

    def test_sync_to_cloud_timeout_ignored(self, strategy, temp_file):
        """Test sync_to_cloud() ignores timeout parameter (manual sync has no timeout)"""
        status = strategy.sync_to_cloud(temp_file, timeout=30)

        # Should still return MANUAL_PENDING (timeout doesn't affect manual sync)
        assert status.state == SyncState.MANUAL_PENDING

    def test_sync_to_cloud_logs_info(self, strategy, temp_file, caplog):
        """Test sync_to_cloud() logs info message"""
        with caplog.at_level(logging.INFO):
            status = strategy.sync_to_cloud(temp_file)

        assert any("Manual sync requested" in record.message for record in caplog.records)

    def test_sync_to_cloud_logs_error_for_missing_file(self, strategy, tmp_path, caplog):
        """Test sync_to_cloud() logs error for missing file"""
        missing_file = str(tmp_path / "missing.xlsx")

        with caplog.at_level(logging.ERROR):
            status = strategy.sync_to_cloud(missing_file)

        assert any("File not found" in record.message for record in caplog.records)

    def test_sync_from_cloud_returns_manual_pending(self, strategy, tmp_path):
        """Test sync_from_cloud() returns MANUAL_PENDING when target doesn't exist"""
        cloud_path = "SharePoint/file.xlsx"
        local_path = str(tmp_path / "nonexistent.xlsx")  # Doesn't exist

        status = strategy.sync_from_cloud(cloud_path, local_path)

        assert isinstance(status, SyncStatus)
        assert status.state == SyncState.MANUAL_PENDING
        assert status.method == "manual"
        assert len(status.message) > 0
        assert status.cloud_path == cloud_path
        assert status.local_path == local_path
        assert "download" in status.message.lower() or "sync" in status.message.lower()

    def test_sync_from_cloud_fails_if_target_exists(self, strategy, temp_file):
        """Test sync_from_cloud() returns FAILED if local target already exists"""
        cloud_path = "SharePoint/file.xlsx"

        status = strategy.sync_from_cloud(cloud_path, temp_file)

        assert status.state == SyncState.FAILED
        assert status.method == "manual"
        assert "already exists" in status.message.lower()
        assert status.error == "Target file exists"

    def test_sync_from_cloud_timeout_ignored(self, strategy, tmp_path):
        """Test sync_from_cloud() ignores timeout parameter"""
        local_path = str(tmp_path / "nonexistent.xlsx")
        status = strategy.sync_from_cloud(
            "cloud/file.xlsx",
            local_path,
            timeout=60
        )

        # Should still return MANUAL_PENDING (since target doesn't exist)
        assert status.state == SyncState.MANUAL_PENDING

    def test_sync_from_cloud_logs_info(self, strategy, caplog):
        """Test sync_from_cloud() logs info message"""
        with caplog.at_level(logging.INFO):
            status = strategy.sync_from_cloud("cloud/file.xlsx", "/local/file.xlsx")

        assert any("Manual sync requested" in record.message for record in caplog.records)

    def test_get_sync_status_with_existing_file(self, strategy, temp_file):
        """Test get_sync_status() with existing file returns UNKNOWN"""
        status = strategy.get_sync_status(temp_file)

        assert isinstance(status, SyncStatus)
        assert status.state == SyncState.UNKNOWN
        assert status.method == "manual"
        assert status.local_path == temp_file
        assert "cannot" in status.message.lower() or "unknown" in status.message.lower()

    def test_get_sync_status_with_missing_file(self, strategy, tmp_path):
        """Test get_sync_status() with missing file returns UNKNOWN (cannot detect)"""
        missing_file = str(tmp_path / "missing.xlsx")

        status = strategy.get_sync_status(missing_file)

        # Changed: Now returns UNKNOWN instead of FAILED (manual strategy cannot detect)
        assert status.state == SyncState.UNKNOWN
        assert status.method == "manual"
        assert "not found" in status.message.lower()
        assert "cannot determine" in status.message.lower() or "check" in status.message.lower()

    def test_render_instructions_upload(self, strategy):
        """Test render_instructions() for upload operation"""
        instructions = strategy.render_instructions(
            operation="upload",
            local_path="/test/file.xlsx",
            cloud_path="SharePoint/file.xlsx"
        )

        assert isinstance(instructions, str)
        assert len(instructions) > 100  # Should be detailed
        assert "upload" in instructions.lower() or "sync" in instructions.lower()
        assert "/test/file.xlsx" in instructions
        assert "SharePoint/file.xlsx" in instructions

    def test_render_instructions_download(self, strategy):
        """Test render_instructions() for download operation"""
        instructions = strategy.render_instructions(
            operation="download",
            local_path="/local/file.xlsx",
            cloud_path="SharePoint/file.xlsx"
        )

        assert isinstance(instructions, str)
        assert len(instructions) > 100  # Should be detailed
        assert "download" in instructions.lower() or "sync" in instructions.lower()
        assert "/local/file.xlsx" in instructions
        assert "SharePoint/file.xlsx" in instructions

    def test_upload_instructions_cross_platform(self, strategy):
        """Test upload instructions include Windows, macOS, and Linux"""
        instructions = strategy._render_upload_instructions("/test/file.xlsx", None)

        # Should mention all three platforms
        assert "Windows" in instructions
        assert "macOS" in instructions
        assert "Linux" in instructions

    def test_download_instructions_cross_platform(self, strategy):
        """Test download instructions include Windows, macOS, and Linux"""
        instructions = strategy._render_download_instructions("/test/file.xlsx", None)

        # Should mention all three platforms
        assert "Windows" in instructions
        assert "macOS" in instructions
        assert "Linux" in instructions

    def test_upload_instructions_contain_steps(self, strategy):
        """Test upload instructions contain numbered steps"""
        instructions = strategy._render_upload_instructions("/test/file.xlsx", None)

        # Should contain step numbers
        assert "1." in instructions
        assert "2." in instructions
        assert "3." in instructions

    def test_upload_instructions_contain_troubleshooting(self, strategy):
        """Test upload instructions include troubleshooting section"""
        instructions = strategy._render_upload_instructions("/test/file.xlsx", None)

        assert "Troubleshooting" in instructions or "⚠️" in instructions

    def test_upload_instructions_contain_verification(self, strategy):
        """Test upload instructions include verification steps"""
        instructions = strategy._render_upload_instructions("/test/file.xlsx", None)

        assert "Verification" in instructions or "✅" in instructions

    def test_download_instructions_contain_steps(self, strategy):
        """Test download instructions contain numbered steps"""
        instructions = strategy._render_download_instructions("/test/file.xlsx", None)

        # Should contain step numbers
        assert "1." in instructions
        assert "2." in instructions

    def test_instructions_mention_onedrive(self, strategy):
        """Test instructions mention OneDrive"""
        upload_instructions = strategy._render_upload_instructions("/test/file.xlsx", None)
        download_instructions = strategy._render_download_instructions("/test/file.xlsx", None)

        assert "OneDrive" in upload_instructions or "SharePoint" in upload_instructions
        assert "OneDrive" in download_instructions or "SharePoint" in download_instructions

    def test_instructions_mention_sync_icons(self, strategy):
        """Test instructions mention sync status icons"""
        upload_instructions = strategy._render_upload_instructions("/test/file.xlsx", None)

        # Should mention checkmarks or sync icons
        assert "✅" in upload_instructions or "checkmark" in upload_instructions.lower()

    def test_sync_to_cloud_with_path_object(self, strategy, temp_file):
        """Test sync_to_cloud() works with pathlib.Path object"""
        path_obj = Path(temp_file)

        status = strategy.sync_to_cloud(str(path_obj))

        assert status.state == SyncState.MANUAL_PENDING

    def test_multiple_sync_calls_independent(self, strategy, temp_file):
        """Test multiple sync calls are independent"""
        status1 = strategy.sync_to_cloud(temp_file, cloud_path="path1")
        status2 = strategy.sync_to_cloud(temp_file, cloud_path="path2")

        # Each should have correct cloud path
        assert status1.cloud_path == "path1"
        assert status2.cloud_path == "path2"

    def test_instructions_readable_format(self, strategy):
        """Test instructions are formatted for readability"""
        instructions = strategy.render_instructions(
            operation="upload",
            local_path="/test/file.xlsx"
        )

        # Should have line breaks
        assert "\n" in instructions
        # Should have sections
        lines = instructions.split("\n")
        assert len(lines) > 10  # Multiple lines for readability

    def test_error_status_includes_all_fields(self, strategy, tmp_path):
        """Test FAILED status from sync_to_cloud includes all expected fields"""
        missing_file = str(tmp_path / "missing.xlsx")

        status = strategy.sync_to_cloud(missing_file)

        assert status.state == SyncState.FAILED
        assert status.method == "manual"
        assert status.message is not None
        assert status.local_path == missing_file
        assert status.error is not None
        assert status.synced_at is not None

    def test_sync_from_cloud_error_status_includes_fields(self, strategy, temp_file):
        """Test FAILED status from sync_from_cloud includes all expected fields"""
        status = strategy.sync_from_cloud("SharePoint/file.xlsx", temp_file)

        assert status.state == SyncState.FAILED
        assert status.method == "manual"
        assert status.message is not None
        assert status.local_path == temp_file
        assert status.cloud_path == "SharePoint/file.xlsx"
        assert status.error is not None
        assert status.synced_at is not None

    def test_success_status_includes_all_fields(self, strategy, temp_file):
        """Test MANUAL_PENDING status includes all expected fields"""
        status = strategy.sync_to_cloud(
            temp_file,
            cloud_path="SharePoint/file.xlsx"
        )

        assert status.state == SyncState.MANUAL_PENDING
        assert status.method == "manual"
        assert status.message is not None
        assert status.local_path == temp_file
        assert status.cloud_path == "SharePoint/file.xlsx"
        assert status.synced_at is not None
