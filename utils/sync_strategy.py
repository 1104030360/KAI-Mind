"""
Sync Strategy Interface and Factory

Defines abstract base class for synchronization strategies and factory function
for strategy instantiation.

Phase 1-3: Manual-first approach (2025-11-20)
- Only ManualSyncStrategy is implemented
- Graph API strategy reserved for Phase 2

Architecture:
    SyncStrategy (ABC)
        ├── ManualSyncStrategy (Phase 1-3) ✅
        └── GraphAPISyncStrategy (Phase 2) ⏳
"""

import logging
import os
from abc import ABC, abstractmethod
from typing import Optional

from utils.sync_status import SyncStatus


logger = logging.getLogger(__name__)


class SyncStrategy(ABC):
    """
    Abstract base class for file synchronization strategies.

    All sync strategies must implement these four methods to provide
    consistent interface for services layer.

    Usage:
        strategy = get_sync_strategy()
        status = strategy.sync_to_cloud(
            local_path="/path/to/file.xlsx",
            cloud_path="SharePoint/Documents/file.xlsx"
        )
    """

    @abstractmethod
    def sync_to_cloud(
        self,
        local_path: str,
        cloud_path: Optional[str] = None,
        timeout: int = 0
    ) -> SyncStatus:
        """
        Synchronize local file to cloud storage.

        Args:
            local_path: Path to local file
            cloud_path: Target path in cloud (optional, may auto-detect)
            timeout: Max seconds to wait (0 = no wait, reserved for future)

        Returns:
            SyncStatus with state and message

        Note:
            Phase 1-3 ManualSyncStrategy ignores timeout parameter
        """
        pass

    @abstractmethod
    def sync_from_cloud(
        self,
        cloud_path: str,
        local_path: str,
        timeout: int = 0
    ) -> SyncStatus:
        """
        Synchronize file from cloud to local storage.

        Args:
            cloud_path: Path in cloud storage
            local_path: Target local path
            timeout: Max seconds to wait (0 = no wait, reserved for future)

        Returns:
            SyncStatus with state and message

        Note:
            Phase 1-3 ManualSyncStrategy ignores timeout parameter
        """
        pass

    @abstractmethod
    def is_sync_available(self) -> bool:
        """
        Check if this sync strategy is available/configured.

        Returns:
            True if strategy can be used, False otherwise

        Note:
            ManualSyncStrategy always returns True (instructions always available)
            GraphAPISyncStrategy would check for valid credentials/tokens
        """
        pass

    @abstractmethod
    def get_sync_status(self, file_path: str) -> SyncStatus:
        """
        Get current synchronization status of a file.

        Args:
            file_path: Path to file (local or cloud)

        Returns:
            SyncStatus with current state

        Note:
            ManualSyncStrategy cannot auto-detect sync state,
            returns UNKNOWN with instructions to check manually
        """
        pass


def get_sync_strategy(force_strategy: Optional[str] = None) -> SyncStrategy:
    """
    Factory function to get synchronization strategy.

    Phase 1-3: Always returns ManualSyncStrategy regardless of input.
    Phase 2: Will support 'graph_api' and other strategies.

    Args:
        force_strategy: Strategy name to force ('manual', 'graph_api', etc.)
                       If None, checks SYNC_STRATEGY environment variable,
                       defaults to 'manual' if neither is set

    Returns:
        SyncStrategy instance (currently always ManualSyncStrategy)

    Usage:
        # Get default strategy (checks env, defaults to manual)
        strategy = get_sync_strategy()

        # Explicitly request manual (overrides env)
        strategy = get_sync_strategy(force_strategy="manual")

        # Request graph API (Phase 1-3: logs warning, returns manual)
        strategy = get_sync_strategy(force_strategy="graph_api")

        # Use environment variable
        os.environ['SYNC_STRATEGY'] = 'manual'
        strategy = get_sync_strategy()

    Warning:
        Any non-'manual' strategy request will log warning and fall back
        to ManualSyncStrategy, as other strategies are not yet implemented.
    """
    # Import here to avoid circular dependency
    from utils.sync_strategy_manual import ManualSyncStrategy

    # Determine strategy: force_strategy > SYNC_STRATEGY env > 'manual'
    if force_strategy:
        requested_strategy = force_strategy.lower().strip()
    else:
        requested_strategy = os.environ.get('SYNC_STRATEGY', 'manual').lower().strip()

    # Phase 1-3: Only manual strategy is available
    if requested_strategy != "manual":
        logger.warning(
            f"Sync strategy '{requested_strategy}' requested but not available. "
            f"Falling back to 'manual' strategy. "
            f"Note: Graph API and other automated strategies are Phase 2 work."
        )

    logger.info("Using ManualSyncStrategy (Phase 1-3)")
    return ManualSyncStrategy()
