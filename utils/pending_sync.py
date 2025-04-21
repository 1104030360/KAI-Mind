"""
Pending Sync Management

Utilities for managing pending_sync.json file which tracks files awaiting
manual synchronization to SharePoint/OneDrive.

Phase 1-3: Manual-first approach (2025-11-20)
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime

from utils.sync_status import SyncStatus


logger = logging.getLogger(__name__)

# Default path for pending sync file
DEFAULT_PENDING_SYNC_PATH = Path("pending_sync.json")


def log_pending_sync(
    status: SyncStatus,
    sync_file_path: Path = DEFAULT_PENDING_SYNC_PATH,
    requested_by: str = "system",
    service: str = "unknown"
) -> bool:
    """
    Log a SyncStatus to pending_sync.json file.

    Args:
        status: SyncStatus to log
        sync_file_path: Path to pending_sync.json (default: ./pending_sync.json)
        requested_by: User/system identifier (default: "system")
        service: Service name (e.g., "ticket", "cluster", "kb")

    Returns:
        True if logged successfully, False otherwise

    Usage:
        status = strategy.sync_to_cloud("/path/to/file.xlsx")
        if status.state == SyncState.MANUAL_PENDING:
            log_pending_sync(status, requested_by="user123", service="ticket")
    """
    from datetime import datetime

    try:
        # Read existing pending syncs
        pending_syncs = read_pending_syncs(sync_file_path)

        # Convert status to dict and enhance with additional fields
        status_dict = status.to_dict()

        # Phase 1-4 enhancement: Add requested_by, created_at, status string, service
        status_dict['requested_by'] = requested_by
        status_dict['created_at'] = datetime.now().isoformat()
        status_dict['status_string'] = status.state.value  # Human-readable status
        status_dict['service'] = service

        # Add to list
        pending_syncs.append(status_dict)

        # Write back to file
        with open(sync_file_path, 'w', encoding='utf-8') as f:
            json.dump(pending_syncs, f, indent=2, ensure_ascii=False)

        logger.info(f"Logged pending sync to {sync_file_path}: {status.local_path} (by {requested_by}, service={service})")
        return True

    except Exception as e:
        logger.error(f"Failed to log pending sync: {e}")
        return False


def read_pending_syncs(sync_file_path: Path = DEFAULT_PENDING_SYNC_PATH) -> List[Dict[str, Any]]:
    """
    Read all pending syncs from pending_sync.json.

    Args:
        sync_file_path: Path to pending_sync.json

    Returns:
        List of SyncStatus dictionaries

    Usage:
        pending = read_pending_syncs()
        for sync in pending:
            print(f"Pending: {sync['local_path']}")
    """
    if not sync_file_path.exists():
        return []

    try:
        with open(sync_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if not isinstance(data, list):
                logger.warning(f"Invalid pending_sync.json format (not a list), resetting")
                return []
            return data
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse pending_sync.json: {e}")
        return []
    except Exception as e:
        logger.error(f"Failed to read pending_sync.json: {e}")
        return []


def clear_pending_sync(file_path: str, sync_file_path: Path = DEFAULT_PENDING_SYNC_PATH) -> bool:
    """
    Remove a file from pending_sync.json (e.g., after successful sync).

    Args:
        file_path: Local path of file to remove from pending list
        sync_file_path: Path to pending_sync.json

    Returns:
        True if removed, False if not found or error

    Usage:
        # After user confirms sync is complete
        clear_pending_sync("/path/to/file.xlsx")
    """
    try:
        pending_syncs = read_pending_syncs(sync_file_path)

        # Filter out the specified file
        original_count = len(pending_syncs)
        pending_syncs = [s for s in pending_syncs if s.get('local_path') != file_path]

        if len(pending_syncs) == original_count:
            logger.warning(f"File not found in pending syncs: {file_path}")
            return False

        # Write back
        with open(sync_file_path, 'w', encoding='utf-8') as f:
            json.dump(pending_syncs, f, indent=2, ensure_ascii=False)

        logger.info(f"Removed from pending syncs: {file_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to clear pending sync: {e}")
        return False


def clear_all_pending_syncs(sync_file_path: Path = DEFAULT_PENDING_SYNC_PATH) -> bool:
    """
    Clear all pending syncs (e.g., after bulk sync operation).

    Args:
        sync_file_path: Path to pending_sync.json

    Returns:
        True if cleared successfully, False otherwise

    Usage:
        # After user confirms all files are synced
        clear_all_pending_syncs()
    """
    try:
        with open(sync_file_path, 'w', encoding='utf-8') as f:
            json.dump([], f, indent=2)

        logger.info("Cleared all pending syncs")
        return True

    except Exception as e:
        logger.error(f"Failed to clear all pending syncs: {e}")
        return False


def get_pending_sync_count(sync_file_path: Path = DEFAULT_PENDING_SYNC_PATH) -> int:
    """
    Get count of pending syncs.

    Args:
        sync_file_path: Path to pending_sync.json

    Returns:
        Number of pending syncs

    Usage:
        count = get_pending_sync_count()
        print(f"You have {count} files waiting to be synced")
    """
    return len(read_pending_syncs(sync_file_path))


def get_pending_syncs_by_state(
    state: str,
    sync_file_path: Path = DEFAULT_PENDING_SYNC_PATH
) -> List[Dict[str, Any]]:
    """
    Get pending syncs filtered by state.

    Args:
        state: SyncState value (e.g., "manual_pending", "failed")
        sync_file_path: Path to pending_sync.json

    Returns:
        List of SyncStatus dictionaries matching the state

    Usage:
        manual_pending = get_pending_syncs_by_state("manual_pending")
        failed = get_pending_syncs_by_state("failed")
    """
    pending_syncs = read_pending_syncs(sync_file_path)
    return [s for s in pending_syncs if s.get('state') == state]
