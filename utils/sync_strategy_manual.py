"""
Manual Sync Strategy

Provides cross-platform manual synchronization instructions for SharePoint/OneDrive.
This strategy does not perform actual sync but provides clear instructions for users
to manually sync files.

Phase 1-3: Manual-first approach (2025-11-20)
Future: Automated sync via Graph API (Phase 2)
"""

import logging
from pathlib import Path
from typing import Optional

from utils.sync_strategy import SyncStrategy
from utils.sync_status import SyncState, SyncStatus


logger = logging.getLogger(__name__)


class ManualSyncStrategy(SyncStrategy):
    """
    Manual synchronization strategy with cross-platform instructions.

    This strategy provides detailed instructions for users to manually sync files
    via OneDrive/SharePoint desktop client or web interface. It does not perform
    actual synchronization.

    Platform Support:
        - Windows: File Explorer + OneDrive sync icons
        - macOS: Finder + OneDrive menu bar
        - Linux: OneDrive CLI or web upload

    Usage:
        strategy = ManualSyncStrategy()
        status = strategy.sync_to_cloud("/path/to/file.xlsx")
        if status.state == SyncState.MANUAL_PENDING:
            print(status.message)  # Show instructions to user
    """

    def sync_to_cloud(
        self,
        local_path: str,
        cloud_path: Optional[str] = None,
        timeout: int = 0
    ) -> SyncStatus:
        """
        Provide instructions to manually sync local file to cloud.

        Args:
            local_path: Path to local file
            cloud_path: Target cloud path (informational, not used in Phase 1-3)
            timeout: Ignored (manual sync has no timeout)

        Returns:
            SyncStatus with MANUAL_PENDING state and instructions, or
            FAILED state if file doesn't exist

        Example:
            status = strategy.sync_to_cloud("/data/report.xlsx")
            # Returns: MANUAL_PENDING with cross-platform instructions
        """
        path = Path(local_path)

        # File existence check
        if not path.exists():
            logger.error(f"File not found for sync: {local_path}")
            return SyncStatus(
                state=SyncState.FAILED,
                method="manual",
                message=f"File not found: {local_path}",
                local_path=local_path,
                error="File does not exist"
            )

        # Generate instructions
        instructions = self.render_instructions(
            operation="upload",
            local_path=local_path,
            cloud_path=cloud_path
        )

        logger.info(f"Manual sync requested: {local_path} -> cloud")
        return SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message=instructions,
            local_path=local_path,
            cloud_path=cloud_path
        )

    def sync_from_cloud(
        self,
        cloud_path: str,
        local_path: str,
        timeout: int = 0
    ) -> SyncStatus:
        """
        Provide instructions to manually sync file from cloud to local.

        Args:
            cloud_path: Cloud file path (informational)
            local_path: Target local path
            timeout: Ignored (manual sync has no timeout)

        Returns:
            SyncStatus with MANUAL_PENDING state and instructions, or
            FAILED state if local_path already exists (sync target conflict)

        Example:
            status = strategy.sync_from_cloud(
                "SharePoint/Reports/file.xlsx",
                "/local/file.xlsx"
            )
        """
        # Check if local target already exists (potential conflict)
        local = Path(local_path)
        if local.exists():
            logger.warning(f"Sync target already exists: {local_path}")
            return SyncStatus(
                state=SyncState.FAILED,
                method="manual",
                message=f"Target file already exists: {local_path}. Please remove or rename it first.",
                local_path=local_path,
                cloud_path=cloud_path,
                error="Target file exists"
            )

        instructions = self.render_instructions(
            operation="download",
            local_path=local_path,
            cloud_path=cloud_path
        )

        logger.info(f"Manual sync requested: cloud -> {local_path}")
        return SyncStatus(
            state=SyncState.MANUAL_PENDING,
            method="manual",
            message=instructions,
            local_path=local_path,
            cloud_path=cloud_path
        )

    def is_sync_available(self) -> bool:
        """
        Check if manual sync is available.

        Returns:
            Always True (instructions are always available)

        Note:
            Unlike automated strategies, manual sync doesn't require
            credentials or API access.
        """
        return True

    def get_sync_status(self, file_path: str) -> SyncStatus:
        """
        Get sync status of a file (manual strategy cannot auto-detect).

        Args:
            file_path: Path to file

        Returns:
            SyncStatus with UNKNOWN state (manual strategy cannot detect sync state)

        Note:
            Manual strategy cannot automatically determine sync status.
            Users must check OneDrive sync icons manually.
            Returns UNKNOWN even if file doesn't exist (user should check manually).
        """
        path = Path(file_path)

        if not path.exists():
            return SyncStatus(
                state=SyncState.UNKNOWN,
                method="manual",
                message=(
                    f"File not found: {file_path}. "
                    f"Cannot determine sync status. "
                    f"Please check if file exists in OneDrive/SharePoint or if it needs to be synced down."
                ),
                local_path=file_path
            )

        return SyncStatus(
            state=SyncState.UNKNOWN,
            method="manual",
            message=(
                "Cannot auto-detect sync status with manual strategy. "
                "Please check OneDrive/SharePoint sync icon status manually."
            ),
            local_path=file_path
        )

    def render_instructions(
        self,
        operation: str,
        local_path: Optional[str] = None,
        cloud_path: Optional[str] = None
    ) -> str:
        """
        Generate formatted cross-platform sync instructions.

        Args:
            operation: 'upload' or 'download'
            local_path: Local file path (optional)
            cloud_path: Cloud file path (optional)

        Returns:
            Formatted instruction string with emoji and steps

        Example:
            instructions = strategy.render_instructions(
                operation="upload",
                local_path="/data/file.xlsx"
            )
        """
        if operation == "upload":
            return self._render_upload_instructions(local_path, cloud_path)
        else:
            return self._render_download_instructions(local_path, cloud_path)

    def _render_upload_instructions(
        self,
        local_path: Optional[str],
        cloud_path: Optional[str]
    ) -> str:
        """
        Generate upload (local to cloud) instructions.
        """
        instructions = [
            "📤 Manual Sync Required: Upload to Cloud",
            "",
            "File needs to be synced to SharePoint/OneDrive manually.",
            ""
        ]

        if local_path:
            instructions.append(f"Local file: {local_path}")
        if cloud_path:
            instructions.append(f"Target cloud path: {cloud_path}")

        instructions.extend([
            "",
            "📋 Instructions (cross-platform):",
            "",
            "Windows:",
            "  1. Ensure OneDrive desktop app is running",
            "  2. Move/copy file to your OneDrive/SharePoint folder",
            "  3. Wait for green checkmark (✅) or cloud icon on file",
            "  4. Right-click file → 'Free up space' if needed",
            "",
            "macOS:",
            "  1. Ensure OneDrive is running (menu bar icon)",
            "  2. Move/copy file to OneDrive/SharePoint folder",
            "  3. Check OneDrive menu → 'View sync status'",
            "  4. Wait for 'Up to date' status",
            "",
            "Linux:",
            "  1. Option A: Use OneDrive CLI (onedrived/rclone)",
            "     $ rclone copy <file> onedrive:<path>",
            "  2. Option B: Upload via SharePoint web interface",
            "     - Open SharePoint site in browser",
            "     - Navigate to document library",
            "     - Click 'Upload' and select file",
            "",
            "⚠️ Troubleshooting:",
            "  - If sync icon shows ❌: Check internet connection",
            "  - If sync paused: Click OneDrive icon → 'Resume syncing'",
            "  - If file too large: Consider SharePoint web upload",
            "",
            "✅ Verification:",
            "  - Check file appears in SharePoint web interface",
            "  - Verify file modification time matches",
            "  - Test: Open file from another device/browser"
        ])

        return "\n".join(instructions)

    def _render_download_instructions(
        self,
        local_path: Optional[str],
        cloud_path: Optional[str]
    ) -> str:
        """
        Generate download (cloud to local) instructions.
        """
        instructions = [
            "📥 Manual Sync Required: Download from Cloud",
            "",
            "File needs to be synced from SharePoint/OneDrive manually.",
            ""
        ]

        if cloud_path:
            instructions.append(f"Cloud file: {cloud_path}")
        if local_path:
            instructions.append(f"Target local path: {local_path}")

        instructions.extend([
            "",
            "📋 Instructions (cross-platform):",
            "",
            "Windows:",
            "  1. Open OneDrive/SharePoint folder in File Explorer",
            "  2. Locate the file (may show cloud icon ☁️)",
            "  3. Right-click → 'Always keep on this device'",
            "  4. Wait for download to complete (✅ icon)",
            "",
            "macOS:",
            "  1. Open OneDrive/SharePoint folder in Finder",
            "  2. Locate the file",
            "  3. Right-click → 'Download' if file is online-only",
            "  4. Check OneDrive menu for sync status",
            "",
            "Linux:",
            "  1. Option A: Use OneDrive CLI",
            "     $ rclone copy onedrive:<path> <local-dir>",
            "  2. Option B: Download via SharePoint web",
            "     - Open file in SharePoint",
            "     - Click 'Download'",
            "     - Move to target location",
            "",
            "⚠️ Troubleshooting:",
            "  - If file not visible: Ensure folder is synced",
            "  - If download fails: Check disk space",
            "  - If file locked: Close other applications",
            "",
            "✅ Verification:",
            "  - File exists at target location",
            "  - File size matches cloud version",
            "  - File can be opened successfully"
        ])

        return "\n".join(instructions)
