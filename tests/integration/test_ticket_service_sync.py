"""
Integration tests for TicketService sync functionality (Phase 1-4)
測試 TicketService 與 sync_strategy 的整合
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from services.ticket_service import TicketService
from utils.sync_status import SyncStatus, SyncState
from utils.pending_sync import DEFAULT_PENDING_SYNC_PATH


@pytest.fixture
def mock_excel_client():
    """Mock Excel client"""
    client = Mock()
    client.write_excel.return_value = {"success": True}
    client.apply_formatting.return_value = {"success": True}
    client.read_excel.return_value = {"success": True, "data": None}
    return client


@pytest.fixture
def mock_sync_strategy():
    """Mock sync strategy"""
    strategy = Mock()
    return strategy


@pytest.fixture
def ticket_service(mock_excel_client, mock_sync_strategy):
    """TicketService with mocked dependencies"""
    return TicketService(
        excel_client=mock_excel_client,
        sync_strategy=mock_sync_strategy
    )


@pytest.fixture
def temp_pending_sync_file(tmp_path):
    """Temporary pending_sync.json file"""
    sync_file = tmp_path / "pending_sync.json"
    yield sync_file
    if sync_file.exists():
        sync_file.unlink()


class TestTicketServiceSyncIntegration:
    """Integration tests for TicketService sync operations"""

    def test_handle_sync_result_manual_pending(self, ticket_service, capsys):
        """測試 MANUAL_PENDING 狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Please manually sync this file to OneDrive",
            local_path="/path/to/file.xlsx",
            cloud_path="/OneDrive/file.xlsx"
        )

        # Act
        with patch('utils.pending_sync.log_pending_sync') as mock_log:
            result = ticket_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "manual_pending"
        assert "Please manually sync" in result["message"]

        # Verify user notification was printed
        captured = capsys.readouterr()
        assert "MANUAL SYNC REQUIRED" in captured.out

        # Verify log_pending_sync was called
        mock_log.assert_called_once()
        call_args = mock_log.call_args[0][0]  # First positional argument
        assert call_args.local_path == "/path/to/file.xlsx"
        assert call_args.state == SyncState.MANUAL_PENDING

    def test_handle_sync_result_failed(self, ticket_service):
        """測試 FAILED 狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.FAILED,
            method="manual",
            message="Sync failed",
            local_path="/path/to/file.xlsx",
            error="Permission denied"
        )

        # Act
        with patch('utils.pending_sync.log_pending_sync') as mock_log:
            result = ticket_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "failed"
        assert result["error"] == "Permission denied"

        # Verify log_pending_sync was called
        mock_log.assert_called_once()
        call_args = mock_log.call_args[0][0]
        assert call_args.state == SyncState.FAILED
        assert call_args.error == "Permission denied"

    def test_handle_sync_result_synced(self, ticket_service):
        """測試 SYNCED 狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.SYNCED,
            method="manual",
            message="File synced successfully",
            local_path="/path/to/file.xlsx"
        )

        # Act
        result = ticket_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "synced"
        assert "success" in result["message"].lower()

    def test_log_pending_sync_error_handling(self, ticket_service, capsys):
        """測試 _log_pending_sync 錯誤處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Test message",
            local_path="/path/to/file.xlsx"
        )

        # Act - mock log_pending_sync to raise exception
        with patch('utils.pending_sync.log_pending_sync', side_effect=Exception("Write error")):
            # Should not raise, just log error
            ticket_service._log_pending_sync(status)

        # Assert - error should be logged
        # No assertion needed, just verify it doesn't crash

    def test_notify_manual_sync_required(self, ticket_service, capsys):
        """測試手動同步通知"""
        # Arrange
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Please sync /path/to/file.xlsx to OneDrive manually",
            local_path="/path/to/file.xlsx",
            cloud_path="/OneDrive/file.xlsx"
        )

        # Act
        ticket_service._notify_manual_sync_required(status)

        # Assert
        captured = capsys.readouterr()
        assert "MANUAL SYNC REQUIRED" in captured.out
        assert "Please sync /path/to/file.xlsx to OneDrive manually" in captured.out
        assert "=" * 80 in captured.out

    def test_multiple_pending_syncs_accumulate(self, ticket_service):
        """測試多個 pending sync 累積"""
        # Arrange
        statuses = [
            SyncStatus(
                state=SyncState.MANUAL_PENDING,
                method="manual",
                message="Sync file 1",
                local_path="/path/to/file1.xlsx",
                cloud_path="/OneDrive/file1.xlsx"
            ),
            SyncStatus(
                state=SyncState.MANUAL_PENDING,
                method="manual",
                message="Sync file 2",
                local_path="/path/to/file2.xlsx",
                cloud_path="/OneDrive/file2.xlsx"
            ),
            SyncStatus(
                state=SyncState.FAILED,
                method="manual",
                message="Sync file 3 failed",
                local_path="/path/to/file3.xlsx",
                error="Network error"
            ),
        ]

        # Act
        with patch('utils.pending_sync.log_pending_sync') as mock_log:
            for status in statuses:
                ticket_service._handle_sync_result(status)

        # Assert - verify log_pending_sync was called 3 times
        assert mock_log.call_count == 3

        # Verify each call
        calls = mock_log.call_args_list
        assert calls[0][0][0].local_path == "/path/to/file1.xlsx"
        assert calls[1][0][0].local_path == "/path/to/file2.xlsx"
        assert calls[2][0][0].local_path == "/path/to/file3.xlsx"
        assert calls[2][0][0].state == SyncState.FAILED

    def test_handle_sync_result_unknown_state(self, ticket_service):
        """測試未知狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.UNKNOWN,
            method="manual",
            message="Cannot determine sync status",
            local_path="/path/to/file.xlsx"
        )

        # Act
        result = ticket_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "unknown"
        assert "Cannot determine sync status" in result["message"]

if __name__ == '__main__':
    pytest.main([__file__, '-v'])
