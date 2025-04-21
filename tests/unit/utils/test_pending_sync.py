"""
Unit tests for utils.pending_sync module

Tests pending sync JSON file management.

Phase 1-3: Sync Strategy Implementation (2025-11-20)
"""

import pytest
import json
from pathlib import Path
from datetime import datetime
from utils.pending_sync import (
    log_pending_sync,
    read_pending_syncs,
    clear_pending_sync,
    clear_all_pending_syncs,
    get_pending_sync_count,
    get_pending_syncs_by_state
)
from utils.sync_status import SyncState, SyncStatus


class TestPendingSyncManagement:
    """Test pending_sync.json management functions"""

    @pytest.fixture
    def pending_sync_file(self, tmp_path):
        """Create temporary pending_sync.json file"""
        return tmp_path / "pending_sync.json"

    @pytest.fixture
    def sample_status(self):
        """Create sample SyncStatus"""
        return SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Please sync manually",
            local_path="/test/file.xlsx",
            cloud_path="SharePoint/file.xlsx"
        )

    def test_log_pending_sync_creates_file(self, pending_sync_file, sample_status):
        """Test log_pending_sync creates file if it doesn't exist"""
        assert not pending_sync_file.exists()

        result = log_pending_sync(sample_status, pending_sync_file)

        assert result is True
        assert pending_sync_file.exists()

    def test_log_pending_sync_appends_to_existing(self, pending_sync_file, sample_status):
        """Test log_pending_sync appends to existing file"""
        # Log first status
        log_pending_sync(sample_status, pending_sync_file)

        # Log second status
        status2 = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Another sync",
            local_path="/test/file2.xlsx"
        )
        log_pending_sync(status2, pending_sync_file)

        # Verify both are in file
        pending = read_pending_syncs(pending_sync_file)
        assert len(pending) == 2
        assert pending[0]['local_path'] == "/test/file.xlsx"
        assert pending[1]['local_path'] == "/test/file2.xlsx"

    def test_log_pending_sync_serializes_correctly(self, pending_sync_file, sample_status):
        """Test log_pending_sync serializes SyncStatus correctly"""
        log_pending_sync(sample_status, pending_sync_file)

        with open(pending_sync_file, 'r') as f:
            data = json.load(f)

        assert len(data) == 1
        assert data[0]['state'] == "manual_pending"
        assert data[0]['method'] == "manual"
        assert data[0]['local_path'] == "/test/file.xlsx"
        assert 'synced_at' in data[0]

    def test_read_pending_syncs_returns_empty_if_no_file(self, pending_sync_file):
        """Test read_pending_syncs returns empty list if file doesn't exist"""
        pending = read_pending_syncs(pending_sync_file)

        assert pending == []

    def test_read_pending_syncs_returns_list(self, pending_sync_file, sample_status):
        """Test read_pending_syncs returns list of dicts"""
        log_pending_sync(sample_status, pending_sync_file)

        pending = read_pending_syncs(pending_sync_file)

        assert isinstance(pending, list)
        assert len(pending) == 1
        assert isinstance(pending[0], dict)

    def test_read_pending_syncs_handles_invalid_json(self, pending_sync_file):
        """Test read_pending_syncs handles invalid JSON"""
        # Write invalid JSON
        with open(pending_sync_file, 'w') as f:
            f.write("{invalid json")

        pending = read_pending_syncs(pending_sync_file)

        assert pending == []

    def test_read_pending_syncs_handles_wrong_format(self, pending_sync_file):
        """Test read_pending_syncs handles non-list format"""
        # Write dict instead of list
        with open(pending_sync_file, 'w') as f:
            json.dump({"not": "a list"}, f)

        pending = read_pending_syncs(pending_sync_file)

        assert pending == []

    def test_clear_pending_sync_removes_specific_file(self, pending_sync_file):
        """Test clear_pending_sync removes specific file from list"""
        # Add two files
        status1 = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Test 1",
            local_path="/test/file1.xlsx"
        )
        status2 = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Test 2",
            local_path="/test/file2.xlsx"
        )
        log_pending_sync(status1, pending_sync_file)
        log_pending_sync(status2, pending_sync_file)

        # Clear file1
        result = clear_pending_sync("/test/file1.xlsx", pending_sync_file)

        assert result is True
        pending = read_pending_syncs(pending_sync_file)
        assert len(pending) == 1
        assert pending[0]['local_path'] == "/test/file2.xlsx"

    def test_clear_pending_sync_returns_false_if_not_found(self, pending_sync_file, sample_status):
        """Test clear_pending_sync returns False if file not in list"""
        log_pending_sync(sample_status, pending_sync_file)

        result = clear_pending_sync("/nonexistent/file.xlsx", pending_sync_file)

        assert result is False
        # Original file still there
        pending = read_pending_syncs(pending_sync_file)
        assert len(pending) == 1

    def test_clear_all_pending_syncs_empties_file(self, pending_sync_file):
        """Test clear_all_pending_syncs removes all entries"""
        # Add multiple files
        for i in range(3):
            status = SyncStatus(
                state=SyncState.MANUAL_PENDING,
                method="manual",
                message=f"Test {i}",
                local_path=f"/test/file{i}.xlsx"
            )
            log_pending_sync(status, pending_sync_file)

        # Clear all
        result = clear_all_pending_syncs(pending_sync_file)

        assert result is True
        pending = read_pending_syncs(pending_sync_file)
        assert pending == []

    def test_get_pending_sync_count_returns_zero_if_no_file(self, pending_sync_file):
        """Test get_pending_sync_count returns 0 if file doesn't exist"""
        count = get_pending_sync_count(pending_sync_file)

        assert count == 0

    def test_get_pending_sync_count_returns_correct_count(self, pending_sync_file):
        """Test get_pending_sync_count returns correct number"""
        # Add 3 files
        for i in range(3):
            status = SyncStatus(
                state=SyncState.MANUAL_PENDING,
                method="manual",
                message=f"Test {i}",
                local_path=f"/test/file{i}.xlsx"
            )
            log_pending_sync(status, pending_sync_file)

        count = get_pending_sync_count(pending_sync_file)

        assert count == 3

    def test_get_pending_syncs_by_state_filters_correctly(self, pending_sync_file):
        """Test get_pending_syncs_by_state filters by state"""
        # Add files with different states
        status1 = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Pending",
            local_path="/test/file1.xlsx"
        )
        status2 = SyncStatus(
            state=SyncState.FAILED,
            method="manual",
            message="Failed",
            local_path="/test/file2.xlsx"
        )
        status3 = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Pending 2",
            local_path="/test/file3.xlsx"
        )

        log_pending_sync(status1, pending_sync_file)
        log_pending_sync(status2, pending_sync_file)
        log_pending_sync(status3, pending_sync_file)

        # Get manual_pending only
        manual_pending = get_pending_syncs_by_state("manual_pending", pending_sync_file)
        assert len(manual_pending) == 2

        # Get failed only
        failed = get_pending_syncs_by_state("failed", pending_sync_file)
        assert len(failed) == 1
        assert failed[0]['local_path'] == "/test/file2.xlsx"

    def test_get_pending_syncs_by_state_returns_empty_if_no_match(self, pending_sync_file, sample_status):
        """Test get_pending_syncs_by_state returns empty list if no matches"""
        log_pending_sync(sample_status, pending_sync_file)

        synced = get_pending_syncs_by_state("synced", pending_sync_file)

        assert synced == []

    def test_pending_sync_with_all_fields(self, pending_sync_file):
        """Test pending sync with all SyncStatus fields populated"""
        status = SyncStatus(
            state=SyncState.FAILED,
            method="manual",
            message="Sync failed",
            local_path="/test/file.xlsx",
            cloud_path="SharePoint/file.xlsx",
            synced_at=datetime(2025, 11, 20, 10, 30, 0),
            error="Connection timeout"
        )

        log_pending_sync(status, pending_sync_file)

        pending = read_pending_syncs(pending_sync_file)
        assert len(pending) == 1
        assert pending[0]['state'] == "failed"
        assert pending[0]['error'] == "Connection timeout"
        assert pending[0]['cloud_path'] == "SharePoint/file.xlsx"
