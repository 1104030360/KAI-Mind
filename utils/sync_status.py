"""
Sync Status Data Model

Provides SyncState enum and SyncStatus dataclass for tracking file synchronization
state across SharePoint/OneDrive/local storage.

Phase 1-3: Manual-first sync strategy (2025-11-20)
Future: Graph API integration (Phase 2)
"""

from enum import Enum
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, Dict, Any


class SyncState(Enum):
    """
    Synchronization state enumeration.

    States:
        NOT_SYNCED: File has not been synced yet
        MANUAL_PENDING: Waiting for user to manually sync
        SYNCING: Sync in progress (reserved for future API)
        SYNCED: Successfully synced
        FAILED: Sync failed with error
        UNKNOWN: Cannot determine sync state
    """
    NOT_SYNCED = "not_synced"
    MANUAL_PENDING = "manual_pending"
    SYNCING = "syncing"
    SYNCED = "synced"
    FAILED = "failed"
    UNKNOWN = "unknown"


@dataclass
class SyncStatus:
    """
    Synchronization status with metadata.

    Attributes:
        state: Current sync state
        method: Sync method used ('manual', 'graph_api', etc.)
        message: Human-readable status message
        local_path: Local file path (optional)
        cloud_path: Cloud storage path (optional)
        synced_at: Timestamp of status creation (UTC)
        error: Error message if state is FAILED (optional)

    Usage:
        # Create status
        status = SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message="Please sync file manually via OneDrive",
            local_path="/path/to/file.xlsx"
        )

        # Serialize to JSON
        data = status.to_dict()

        # Deserialize from JSON
        status = SyncStatus.from_dict(data)
    """
    state: SyncState
    method: str
    message: str
    local_path: Optional[str] = None
    cloud_path: Optional[str] = None
    synced_at: datetime = None
    error: Optional[str] = None

    def __post_init__(self):
        """
        Initialize synced_at to current UTC time if not provided.
        """
        if self.synced_at is None:
            self.synced_at = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        """
        Convert to dictionary for JSON serialization.

        Returns:
            Dictionary with all fields, datetime as ISO format string

        Example:
            {
                "state": "manual_pending",
                "method": "manual",
                "message": "Please sync manually",
                "synced_at": "2025-11-20T10:30:00.000000"
            }
        """
        data = asdict(self)
        # Convert enum to string value
        data['state'] = self.state.value
        # Convert datetime to ISO format string
        data['synced_at'] = self.synced_at.isoformat() if self.synced_at else None
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SyncStatus":
        """
        Create SyncStatus from dictionary.

        Args:
            data: Dictionary with SyncStatus fields

        Returns:
            SyncStatus instance

        Raises:
            ValueError: If state value is invalid
            KeyError: If required fields are missing

        Example:
            data = {
                "state": "manual_pending",
                "method": "manual",
                "message": "Please sync"
            }
            status = SyncStatus.from_dict(data)
        """
        # Create a copy to avoid modifying input dict (good taste - no side effects)
        data_copy = data.copy()

        # Convert state string to enum
        state_value = data_copy.get('state')
        if isinstance(state_value, str):
            try:
                data_copy['state'] = SyncState(state_value)
            except ValueError:
                raise ValueError(f"Invalid sync state: {state_value}")

        # Convert synced_at string to datetime
        synced_at_str = data_copy.get('synced_at')
        if synced_at_str and isinstance(synced_at_str, str):
            data_copy['synced_at'] = datetime.fromisoformat(synced_at_str)

        return cls(**data_copy)
