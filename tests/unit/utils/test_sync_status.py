"""
Unit tests for utils.sync_status module

Tests SyncState enum and SyncStatus dataclass including serialization,
deserialization, and datetime handling.

Phase 1-3: Sync Strategy Implementation (2025-11-20)
"""

import pytest
from datetime import datetime, timedelta
from utils.sync_status import SyncState, SyncStatus


class TestSyncState:
    """Test SyncState enum"""

    def test_sync_state_values(self):
        """Test all SyncState enum values exist"""
        assert SyncState.NOT_SYNCED.value == "not_synced"
        assert SyncState.MANUAL_PENDING.value == "manual_pending"
        assert SyncState.SYNCING.value == "syncing"
        assert SyncState.SYNCED.value == "synced"
        assert SyncState.FAILED.value == "failed"
        assert SyncState.UNKNOWN.value == "unknown"

    def test_sync_state_count(self):
        """Test total number of sync states"""
        assert len(SyncState) == 6


class TestSyncStatus:
    """Test SyncStatus dataclass"""

    def test_sync_status_creation_minimal(self):
        """Test creating SyncStatus with minimal required fields"""
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Please sync manually"
        )

        assert status.state == SyncState.MANUAL_PENDING
        assert status.method == "manual"
        assert status.message == "Please sync manually"
        assert status.local_path is None
        assert status.cloud_path is None
        assert status.error is None
        assert isinstance(status.synced_at, datetime)

    def test_sync_status_creation_full(self):
        """Test creating SyncStatus with all fields"""
        test_time = datetime(2025, 11, 20, 10, 30, 0)
        status = SyncStatus(
            state=SyncState.SYNCED,
            method="manual",
            message="Sync completed",
            local_path="/path/to/file.xlsx",
            cloud_path="SharePoint/Documents/file.xlsx",
            synced_at=test_time,
            error=None
        )

        assert status.state == SyncState.SYNCED
        assert status.method == "manual"
        assert status.message == "Sync completed"
        assert status.local_path == "/path/to/file.xlsx"
        assert status.cloud_path == "SharePoint/Documents/file.xlsx"
        assert status.synced_at == test_time
        assert status.error is None

    def test_sync_status_with_error(self):
        """Test creating SyncStatus with error field"""
        status = SyncStatus(
            state=SyncState.FAILED,
            method="manual",
            message="Sync failed",
            error="File not found"
        )

        assert status.state == SyncState.FAILED
        assert status.error == "File not found"

    def test_sync_status_auto_timestamp(self):
        """Test that synced_at is auto-populated if not provided"""
        before = datetime.utcnow()
        status = SyncStatus(
            state=SyncState.SYNCED,
            method="manual",
            message="Synced"
        )
        after = datetime.utcnow()

        assert before <= status.synced_at <= after

    def test_to_dict_minimal(self):
        """Test to_dict() with minimal fields"""
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Please sync"
        )

        data = status.to_dict()

        assert data['state'] == "manual_pending"
        assert data['method'] == "manual"
        assert data['message'] == "Please sync"
        assert data['local_path'] is None
        assert data['cloud_path'] is None
        assert data['error'] is None
        assert isinstance(data['synced_at'], str)  # ISO format string

    def test_to_dict_full(self):
        """Test to_dict() with all fields"""
        test_time = datetime(2025, 11, 20, 10, 30, 0)
        status = SyncStatus(
            state=SyncState.SYNCED,
            method="manual",
            message="Completed",
            local_path="/local/file.xlsx",
            cloud_path="cloud/file.xlsx",
            synced_at=test_time,
            error=None
        )

        data = status.to_dict()

        assert data['state'] == "synced"
        assert data['method'] == "manual"
        assert data['message'] == "Completed"
        assert data['local_path'] == "/local/file.xlsx"
        assert data['cloud_path'] == "cloud/file.xlsx"
        assert data['synced_at'] == "2025-11-20T10:30:00"
        assert data['error'] is None

    def test_from_dict_minimal(self):
        """Test from_dict() with minimal fields"""
        data = {
            'state': 'manual_pending',
            'method': 'manual',
            'message': 'Please sync'
        }

        status = SyncStatus.from_dict(data)

        assert status.state == SyncState.MANUAL_PENDING
        assert status.method == "manual"
        assert status.message == "Please sync"
        assert status.local_path is None
        assert status.cloud_path is None

    def test_from_dict_full(self):
        """Test from_dict() with all fields"""
        data = {
            'state': 'synced',
            'method': 'manual',
            'message': 'Completed',
            'local_path': '/local/file.xlsx',
            'cloud_path': 'cloud/file.xlsx',
            'synced_at': '2025-11-20T10:30:00',
            'error': None
        }

        status = SyncStatus.from_dict(data)

        assert status.state == SyncState.SYNCED
        assert status.method == "manual"
        assert status.message == "Completed"
        assert status.local_path == "/local/file.xlsx"
        assert status.cloud_path == "cloud/file.xlsx"
        assert status.synced_at == datetime(2025, 11, 20, 10, 30, 0)
        assert status.error is None

    def test_from_dict_with_error(self):
        """Test from_dict() with error field"""
        data = {
            'state': 'failed',
            'method': 'manual',
            'message': 'Sync failed',
            'error': 'Connection timeout'
        }

        status = SyncStatus.from_dict(data)

        assert status.state == SyncState.FAILED
        assert status.error == "Connection timeout"

    def test_from_dict_invalid_state(self):
        """Test from_dict() raises ValueError for invalid state"""
        data = {
            'state': 'invalid_state',
            'method': 'manual',
            'message': 'Test'
        }

        with pytest.raises(ValueError, match="Invalid sync state"):
            SyncStatus.from_dict(data)

    def test_from_dict_missing_required_field(self):
        """Test from_dict() raises KeyError for missing required field"""
        data = {
            'state': 'synced',
            'method': 'manual'
            # Missing 'message'
        }

        with pytest.raises(TypeError):
            SyncStatus.from_dict(data)

    def test_roundtrip_serialization(self):
        """Test to_dict() -> from_dict() roundtrip"""
        original = SyncStatus(
            state=SyncState.SYNCED,
            method="manual",
            message="Test sync",
            local_path="/test/file.xlsx",
            cloud_path="SharePoint/file.xlsx",
            synced_at=datetime(2025, 11, 20, 12, 0, 0)
        )

        # Serialize and deserialize
        data = original.to_dict()
        restored = SyncStatus.from_dict(data)

        assert restored.state == original.state
        assert restored.method == original.method
        assert restored.message == original.message
        assert restored.local_path == original.local_path
        assert restored.cloud_path == original.cloud_path
        assert restored.synced_at == original.synced_at

    def test_datetime_with_microseconds(self):
        """Test datetime serialization includes microseconds"""
        test_time = datetime(2025, 11, 20, 10, 30, 45, 123456)
        status = SyncStatus(
            state=SyncState.SYNCED,
            method="manual",
            message="Test",
            synced_at=test_time
        )

        data = status.to_dict()
        restored = SyncStatus.from_dict(data)

        assert restored.synced_at == test_time

    def test_none_datetime_handling(self):
        """Test handling of None datetime (should auto-populate)"""
        status = SyncStatus(
            state=SyncState.SYNCED,
            method="manual",
            message="Test",
            synced_at=None
        )

        # Should auto-populate to current time
        assert status.synced_at is not None
        assert isinstance(status.synced_at, datetime)

    def test_all_sync_states_serialization(self):
        """Test serialization of all possible sync states"""
        states = [
            SyncState.NOT_SYNCED,
            SyncState.MANUAL_PENDING,
            SyncState.SYNCING,
            SyncState.SYNCED,
            SyncState.FAILED,
            SyncState.UNKNOWN
        ]

        for state in states:
            status = SyncStatus(
                state=state,
                method="test",
                message=f"Testing {state.value}"
            )

            # Serialize and deserialize
            data = status.to_dict()
            restored = SyncStatus.from_dict(data)

            assert restored.state == state
            assert data['state'] == state.value
