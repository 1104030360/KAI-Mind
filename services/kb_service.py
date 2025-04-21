"""
KB Service
知識庫管理服務

Handles:
- Knowledge base synchronization (Excel → SQLite → FAISS)
- Lock file management
- Backup rotation
- KB status checking

Following Linus philosophy:
- Simple: Wrap existing build_kb.py logic
- Practical: Maintain same KB building workflow
- No breaking changes: Keep same KB format
"""

import os
import json
import time
from typing import Dict, Optional
from datetime import datetime

from core import ValidationError, log_info, log_error, log_exception, LogContext
from repositories.faiss_repository import FAISSRepository


class KBService:
    """
    Knowledge base management service

    Responsibilities:
    - Sync knowledge base from JSON files
    - Build FAISS index and SQLite database
    - Manage lock files to prevent concurrent builds
    - Track KB build status and progress
    - Handle backup rotation
    """

    def __init__(self, faiss_repo: Optional[FAISSRepository] = None):
        """Initialize KBService"""
        self.faiss_repo = faiss_repo or FAISSRepository()
        self.lock_file = "kb_building.lock"
        self.kb_status_file = "kb_status.json"
        self.kb_index_file = str(self.faiss_repo.index_path)
        self.kb_metadata_file = str(self.faiss_repo.metadata_path)
        self.kb_texts_file = str(self.faiss_repo.texts_path)
        self.db_file = str(self.faiss_repo.db_path)

        # Backup settings
        self.backup_dir = "backup"
        self.max_backups = 1  # Keep only 1 most recent backup

    # ==================== Knowledge Base Sync ====================

    def sync_knowledge_base(self, force: bool = False) -> Dict:
        """
        Sync knowledge base from JSON files

        Workflow:
            1. Check lock file (prevent concurrent builds)
            2. Create lock file
            3. Backup existing KB
            4. Call build_kb.py to rebuild FAISS + SQLite
            5. Remove lock file
            6. Return status

        Args:
            force: Force rebuild even if lock exists

        Returns:
            {
                "status": "success",
                "message": "知識庫同步完成",
                "processed_files": 5,
                "total_records": 1250,
                "duration_seconds": 45.2
            }

        Raises:
            ValidationError: If KB is locked or sync fails
        """
        with LogContext("Syncing knowledge base"):
            try:
                # Check lock
                if self._is_kb_locked() and not force:
                    raise ValidationError(
                        "KB_LOCKED",
                        "知識庫正在建置中，請稍後再試",
                        details={"lock_file": self.lock_file}
                    )

                # Create lock
                self._create_lock()

                try:
                    start_time = time.time()

                    log_info("Starting KB sync...")

                    # Backup existing KB
                    self._backup_kb()

                    # Call build_kb.py (TEMPORARY: Use existing function)
                    from build_kb import build_kb

                    build_kb()

                    # Calculate duration
                    duration = time.time() - start_time

                    log_info(f"KB sync completed in {duration:.2f} seconds")

                    # Get KB stats
                    stats = self._get_kb_stats()

                    return {
                        "status": "success",
                        "message": "知識庫同步完成",
                        "duration_seconds": round(duration, 2),
                        **stats
                    }

                finally:
                    # Always remove lock
                    self._remove_lock()

            except ValidationError:
                raise
            except Exception as e:
                log_exception(f"KB sync error: {str(e)}")
                self._remove_lock()  # Ensure lock is removed
                raise ValidationError(
                    "KB_SYNC_ERROR",
                    f"知識庫同步失敗: {str(e)}"
                )

    # ==================== Status Checking ====================

    def get_kb_status(self) -> Dict:
        """
        Get knowledge base status

        Returns:
            {
                "is_building": False,
                "last_sync_time": "2025-11-04 12:34:56",
                "total_records": 1250,
                "faiss_index_exists": True,
                "sqlite_db_exists": True,
                "metadata_exists": True
            }
        """
        try:
            return {
                "is_building": self._is_kb_locked(),
                "last_sync_time": self.faiss_repo.get_last_sync_time(),
                "total_records": self.faiss_repo.get_record_count(),
                "faiss_index_exists": self.faiss_repo.index_path.exists(),
                "sqlite_db_exists": self.faiss_repo.db_path.exists(),
                "metadata_exists": self.faiss_repo.metadata_path.exists()
            }

        except Exception as e:
            log_error(f"Get KB status error: {str(e)}")
            return {
                "is_building": False,
                "last_sync_time": "",
                "total_records": 0,
                "faiss_index_exists": False,
                "sqlite_db_exists": False,
                "metadata_exists": False,
                "error": str(e)
            }

    def check_kb_health(self) -> Dict:
        """
        Check knowledge base health

        Returns:
            {
                "healthy": True,
                "issues": [],
                "recommendations": []
            }
        """
        issues = []
        recommendations = []

        # Check if KB files exist
        if not os.path.exists(self.kb_index_file):
            issues.append("FAISS index 檔案不存在")
            recommendations.append("執行知識庫同步以建立索引")

        if not os.path.exists(self.db_file):
            issues.append("SQLite 資料庫不存在")
            recommendations.append("執行知識庫同步以建立資料庫")

        if not os.path.exists(self.kb_metadata_file):
            issues.append("Metadata 檔案不存在")
            recommendations.append("執行知識庫同步以建立 metadata")

        # Check if KB is locked for too long
        if self._is_kb_locked():
            lock_age = self._get_lock_age_seconds()
            if lock_age > 600:  # 10 minutes
                issues.append(f"知識庫鎖定時間過長 ({lock_age:.0f} 秒)")
                recommendations.append("檢查是否有建置程序卡住，考慮使用 force=true 強制重建")

        healthy = len(issues) == 0

        return {
            "healthy": healthy,
            "issues": issues,
            "recommendations": recommendations
        }

    # ==================== Lock Management ====================

    def _is_kb_locked(self) -> bool:
        """Check if KB is currently locked"""
        return os.path.exists(self.lock_file)

    def _create_lock(self):
        """Create lock file"""
        try:
            with open(self.lock_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "locked_at": datetime.now().isoformat(),
                    "pid": os.getpid()
                }, f)

            log_info("Created KB lock file")

        except Exception as e:
            log_error(f"Failed to create lock file: {str(e)}")
            raise

    def _remove_lock(self):
        """Remove lock file"""
        try:
            if os.path.exists(self.lock_file):
                os.remove(self.lock_file)
                log_info("Removed KB lock file")

        except Exception as e:
            log_error(f"Failed to remove lock file: {str(e)}")

    def _get_lock_age_seconds(self) -> float:
        """Get lock file age in seconds"""
        if not os.path.exists(self.lock_file):
            return 0

        try:
            with open(self.lock_file, 'r', encoding='utf-8') as f:
                lock_data = json.load(f)

            locked_at = datetime.fromisoformat(lock_data["locked_at"])
            age = (datetime.now() - locked_at).total_seconds()
            return age

        except Exception:
            # If can't parse, use file modification time
            return time.time() - os.path.getmtime(self.lock_file)

    # ==================== Backup Management ====================

    def _backup_kb(self):
        """Backup existing KB files"""
        try:
            if not os.path.exists(self.backup_dir):
                os.makedirs(self.backup_dir)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

            # Backup files
            files_to_backup = [
                self.kb_index_file,
                self.kb_metadata_file,
                self.kb_texts_file,
                self.db_file
            ]

            backup_count = 0
            for filename in files_to_backup:
                if os.path.exists(filename):
                    # Phase 12 Emergent Fix: Use basename to avoid path issues
                    # Before: backup_filename = f"{filename}.{timestamp}.bak"
                    # Problem: If filename is absolute path, os.path.join ignores backup_dir
                    base_filename = os.path.basename(filename)
                    backup_filename = f"{base_filename}.{timestamp}.bak"
                    backup_path = os.path.join(self.backup_dir, backup_filename)

                    import shutil
                    shutil.copy2(filename, backup_path)
                    backup_count += 1

            log_info(f"Backed up {backup_count} KB files to {self.backup_dir}")

            # Rotate old backups (keep only MAX_BACKUPS)
            self._rotate_backups()

        except Exception as e:
            log_error(f"Backup KB error: {str(e)}")
            # Don't raise - backup failure shouldn't block KB sync

    def _rotate_backups(self):
        """Rotate backups, keeping only the most recent ones"""
        try:
            if not os.path.exists(self.backup_dir):
                return

            # Get all backup files
            backup_files = [
                f for f in os.listdir(self.backup_dir)
                if f.endswith(".bak")
            ]

            # Group by original filename
            from collections import defaultdict
            backups_by_file = defaultdict(list)

            for backup_file in backup_files:
                # Extract original filename (before timestamp)
                parts = backup_file.rsplit(".", 2)
                if len(parts) >= 3:
                    original_name = parts[0]
                    backups_by_file[original_name].append(backup_file)

            # For each file, keep only MAX_BACKUPS most recent
            deleted_count = 0
            for original_name, backups in backups_by_file.items():
                if len(backups) > self.max_backups:
                    # Sort by modification time (oldest first)
                    backups.sort(key=lambda x: os.path.getmtime(
                        os.path.join(self.backup_dir, x)
                    ))

                    # Delete oldest backups
                    to_delete = backups[:-self.max_backups]
                    for backup_file in to_delete:
                        os.remove(os.path.join(self.backup_dir, backup_file))
                        deleted_count += 1

            if deleted_count > 0:
                log_info(f"Rotated backups: deleted {deleted_count} old backups")

        except Exception as e:
            log_error(f"Rotate backups error: {str(e)}")

    # ==================== Stats ====================

    def _get_kb_stats(self) -> Dict:
        """Get KB statistics"""
        try:
            stats = {
                "total_records": self.faiss_repo.get_record_count(),
                "index_size_mb": self.faiss_repo.get_index_size_mb(),
                "db_size_mb": self.faiss_repo.get_db_size_mb()
            }
            return stats

        except Exception as e:
            log_error(f"Get KB stats error: {str(e)}")
            return {}
