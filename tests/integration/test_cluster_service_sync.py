"""
Integration tests for ClusterService sync functionality (Phase 1-4)
測試 ClusterService 與 sync_strategy 的整合
"""

import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from services.cluster_service import ClusterService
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
def cluster_service(mock_excel_client, mock_sync_strategy):
    """ClusterService with mocked dependencies"""
    return ClusterService(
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


class TestClusterServiceSyncIntegration:
    """Integration tests for ClusterService sync operations"""

    def test_handle_sync_result_manual_pending(self, cluster_service, capsys):
        """測試 MANUAL_PENDING 狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Please manually sync this cluster file to OneDrive",
            local_path="/path/to/cluster.xlsx",
            cloud_path="/OneDrive/cluster.xlsx"
        )

        # Act
        with patch('utils.pending_sync.log_pending_sync') as mock_log:
            result = cluster_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "manual_pending"
        assert "Please manually sync" in result["message"]

        # Verify user notification was printed
        captured = capsys.readouterr()
        assert "MANUAL SYNC REQUIRED" in captured.out

        # Verify log_pending_sync was called
        mock_log.assert_called_once()
        call_args = mock_log.call_args[0][0]
        assert call_args.local_path == "/path/to/cluster.xlsx"
        assert call_args.state == SyncState.MANUAL_PENDING

    def test_handle_sync_result_failed(self, cluster_service):
        """測試 FAILED 狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.FAILED,
            method="manual",
            message="Cluster sync failed",
            local_path="/path/to/cluster.xlsx",
            error="Disk full"
        )

        # Act
        with patch('utils.pending_sync.log_pending_sync') as mock_log:
            result = cluster_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "failed"
        assert result["error"] == "Disk full"

        # Verify log_pending_sync was called
        mock_log.assert_called_once()
        call_args = mock_log.call_args[0][0]
        assert call_args.state == SyncState.FAILED
        assert call_args.error == "Disk full"

    def test_handle_sync_result_synced(self, cluster_service):
        """測試 SYNCED 狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.SYNCED,
            method="manual",
            message="Cluster file synced successfully",
            local_path="/path/to/cluster.xlsx"
        )

        # Act
        result = cluster_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "synced"
        assert "success" in result["message"].lower()

    def test_log_pending_sync_error_handling(self, cluster_service):
        """測試 _log_pending_sync 錯誤處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Test message",
            local_path="/path/to/cluster.xlsx"
        )

        # Act - mock log_pending_sync to raise exception
        with patch('utils.pending_sync.log_pending_sync', side_effect=Exception("Write error")):
            # Should not raise, just log error
            cluster_service._log_pending_sync(status)

        # Assert - no exception should be raised
        # (error is logged but not propagated)

    def test_notify_manual_sync_required(self, cluster_service, capsys):
        """測試手動同步通知"""
        # Arrange
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Please sync /path/to/cluster.xlsx to OneDrive manually",
            local_path="/path/to/cluster.xlsx",
            cloud_path="/OneDrive/cluster.xlsx"
        )

        # Act
        cluster_service._notify_manual_sync_required(status)

        # Assert
        captured = capsys.readouterr()
        assert "MANUAL SYNC REQUIRED" in captured.out
        assert "Please sync /path/to/cluster.xlsx to OneDrive manually" in captured.out
        assert "=" * 80 in captured.out

    def test_multiple_cluster_syncs_accumulate(self, cluster_service):
        """測試多個 cluster sync 累積"""
        # Arrange
        statuses = [
            SyncStatus(
                state=SyncState.MANUAL_PENDING,
                method="manual",
                message="Sync cluster 1",
                local_path="/path/to/cluster1.xlsx",
                cloud_path="/OneDrive/cluster1.xlsx"
            ),
            SyncStatus(
                state=SyncState.MANUAL_PENDING,
                method="manual",
                message="Sync summary 1",
                local_path="/path/to/summary1.xlsx",
                cloud_path="/OneDrive/summary1.xlsx"
            ),
            SyncStatus(
                state=SyncState.FAILED,
                method="manual",
                message="Sync cluster 2 failed",
                local_path="/path/to/cluster2.xlsx",
                error="Network error"
            ),
        ]

        # Act
        with patch('utils.pending_sync.log_pending_sync') as mock_log:
            for status in statuses:
                cluster_service._handle_sync_result(status)

        # Assert - verify log_pending_sync was called 3 times
        assert mock_log.call_count == 3

        # Verify each call
        calls = mock_log.call_args_list
        assert calls[0][0][0].local_path == "/path/to/cluster1.xlsx"
        assert calls[1][0][0].local_path == "/path/to/summary1.xlsx"
        assert calls[2][0][0].local_path == "/path/to/cluster2.xlsx"
        assert calls[2][0][0].state == SyncState.FAILED

    def test_handle_sync_result_not_synced(self, cluster_service):
        """測試 NOT_SYNCED 狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.NOT_SYNCED,
            method="manual",
            message="File has not been synced yet",
            local_path="/path/to/cluster.xlsx"
        )

        # Act
        result = cluster_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "not_synced"
        assert "not been synced" in result["message"].lower()

    def test_handle_sync_result_unknown_state(self, cluster_service):
        """測試 UNKNOWN 狀態處理"""
        # Arrange
        status = SyncStatus(
            state=SyncState.UNKNOWN,
            method="manual",
            message="Cannot determine sync status",
            local_path="/path/to/cluster.xlsx"
        )

        # Act
        result = cluster_service._handle_sync_result(status)

        # Assert
        assert result["sync_status"] == "unknown"
        assert "Cannot determine sync status" in result["message"]

    def test_cluster_and_summary_sync_integration(self, cluster_service):
        """測試 cluster 和 summary 同時同步的整合情況"""
        # Arrange - simulate cluster export and summary generation
        cluster_status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Sync cluster file",
            local_path="/path/to/Cluster_[CI]System_[AI]Login.xlsx",
            cloud_path="/OneDrive/Details/Cluster_[CI]System_[AI]Login.xlsx"
        )

        summary_status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Sync summary file",
            local_path="/path/to/Summary_[CI]System_[AI]Login.xlsx",
            cloud_path="/OneDrive/Summaries/Summary_[CI]System_[AI]Login.xlsx"
        )

        # Act
        with patch('utils.pending_sync.log_pending_sync') as mock_log:
            cluster_result = cluster_service._handle_sync_result(cluster_status)
            summary_result = cluster_service._handle_sync_result(summary_status)

        # Assert
        assert cluster_result["sync_status"] == "manual_pending"
        assert summary_result["sync_status"] == "manual_pending"

        # Verify both are logged
        assert mock_log.call_count == 2
        calls = mock_log.call_args_list
        paths = [calls[0][0][0].local_path, calls[1][0][0].local_path]
        assert "/path/to/Cluster_[CI]System_[AI]Login.xlsx" in paths
        assert "/path/to/Summary_[CI]System_[AI]Login.xlsx" in paths

    def test_sync_status_persistence_across_calls(self, cluster_service):
        """測試 sync status 在多次呼叫間持久化"""
        # Arrange
        status1 = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="First sync",
            local_path="/path/to/file1.xlsx",
            cloud_path="/OneDrive/file1.xlsx"
        )

        status2 = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Second sync",
            local_path="/path/to/file2.xlsx",
            cloud_path="/OneDrive/file2.xlsx"
        )

        # Act - Both calls
        with patch('utils.pending_sync.log_pending_sync') as mock_log:
            cluster_service._handle_sync_result(status1)
            cluster_service._handle_sync_result(status2)

        # Assert - verify both syncs were logged
        assert mock_log.call_count == 2
        calls = mock_log.call_args_list
        assert calls[0][0][0].local_path == "/path/to/file1.xlsx"
        assert calls[1][0][0].local_path == "/path/to/file2.xlsx"


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
