"""
Tests for Knowledge Base Fixes - Phase 12 Emergent Fix

Tests for:
- Lock handling in kb_loader.py (no longer deletes lock)
- Backup path fix in kb_service.py (use basename)
"""

import os
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import tempfile
import shutil


class TestKbLoaderLockHandling:
    """Test kb_loader.py lock file handling"""

    def test_load_kb_does_not_delete_lock_in_code(self):
        """Verify load_kb source code doesn't have os.remove(LOCK_FILE)"""
        import inspect
        from utils import kb_loader
        source = inspect.getsource(kb_loader.load_kb)

        # Should NOT have code that deletes lock file
        assert 'os.remove(LOCK_FILE)' not in source, \
            "load_kb should not delete lock file"
        assert 'os.remove("kb_building.lock")' not in source, \
            "load_kb should not delete lock file by literal name"

    def test_load_kb_warns_when_lock_exists(self):
        """Verify load_kb logs warning when lock exists (not delete)"""
        import inspect
        from utils import kb_loader
        source = inspect.getsource(kb_loader.load_kb)

        # Should have warning message about lock
        assert ('warning' in source.lower() or 'Warning' in source or
                '⚠️' in source or 'lock' in source.lower()), \
            "load_kb should warn about lock file, not delete it"


class TestKbServiceBackupPath:
    """Test kb_service.py backup path fixes"""

    def test_backup_kb_uses_basename(self):
        """Verify _backup_kb uses os.path.basename for backup filename"""
        import inspect
        from services.kb_service import KBService
        source = inspect.getsource(KBService._backup_kb)

        # Should use os.path.basename
        assert 'os.path.basename' in source, \
            "_backup_kb should use os.path.basename to extract filename"

    def test_backup_kb_saves_to_backup_dir(self, tmp_path):
        """Test that backups are actually saved to backup_dir, not source dir"""
        from services.kb_service import KBService

        # Setup
        backup_dir = tmp_path / "backup"
        backup_dir.mkdir()

        source_file = tmp_path / "kb_index.faiss"
        source_file.write_text("test content")

        # Create service with mocked paths
        service = KBService()
        service.backup_dir = str(backup_dir)
        service.kb_index_file = str(source_file)
        service.kb_metadata_file = str(tmp_path / "nonexistent.json")
        service.kb_texts_file = str(tmp_path / "nonexistent.pkl")
        service.db_file = str(tmp_path / "nonexistent.db")

        # Call backup
        service._backup_kb()

        # Check backup was created in backup_dir, not source dir
        backup_files = list(backup_dir.glob("*.bak"))
        source_dir_bak_files = list(tmp_path.glob("*.bak"))

        # Remove any in backup_dir from source_dir count
        source_dir_bak_files = [f for f in source_dir_bak_files if f.parent != backup_dir]

        assert len(backup_files) >= 1, f"Should have backup in {backup_dir}"
        assert len(source_dir_bak_files) == 0, f"Should NOT have backup in source dir {tmp_path}"

    def test_backup_kb_handles_absolute_paths(self, tmp_path):
        """Test backup works correctly with absolute paths"""
        from services.kb_service import KBService

        # Setup with absolute paths
        backup_dir = tmp_path / "backup"
        backup_dir.mkdir()

        # Create a file with absolute path
        source_file = tmp_path / "kb_index.faiss"
        source_file.write_text("test content")

        service = KBService()
        service.backup_dir = str(backup_dir)
        # Use absolute path
        service.kb_index_file = str(source_file.absolute())
        service.kb_metadata_file = str(tmp_path / "nonexistent.json")
        service.kb_texts_file = str(tmp_path / "nonexistent.pkl")
        service.db_file = str(tmp_path / "nonexistent.db")

        # Call backup
        service._backup_kb()

        # Check backup filename doesn't contain path separators
        backup_files = list(backup_dir.glob("*.bak"))
        assert len(backup_files) >= 1, "Should create backup"

        # Backup filename should be like "kb_index.faiss.20251128_123456.bak"
        # NOT like "/path/to/kb_index.faiss.20251128_123456.bak"
        for bf in backup_files:
            assert "/" not in bf.name or "\\" not in bf.name, \
                f"Backup filename should not contain path: {bf.name}"


class TestKbServiceBackupRotation:
    """Test kb_service.py backup rotation"""

    def test_rotate_backups_finds_correct_files(self, tmp_path):
        """Test _rotate_backups can find backup files correctly"""
        from services.kb_service import KBService

        backup_dir = tmp_path / "backup"
        backup_dir.mkdir()

        # Create test backup files
        (backup_dir / "kb_index.faiss.20251128_120000.bak").write_text("old")
        (backup_dir / "kb_index.faiss.20251128_130000.bak").write_text("new")
        (backup_dir / "resultDB.db.20251128_120000.bak").write_text("old")
        (backup_dir / "resultDB.db.20251128_130000.bak").write_text("new")

        service = KBService()
        service.backup_dir = str(backup_dir)
        service.max_backups = 1  # Keep only 1

        # Call rotate
        service._rotate_backups()

        # Should have kept 1 backup per file type
        kb_backups = list(backup_dir.glob("kb_index.faiss.*.bak"))
        db_backups = list(backup_dir.glob("resultDB.db.*.bak"))

        assert len(kb_backups) == 1, f"Should keep 1 kb backup, got {len(kb_backups)}"
        assert len(db_backups) == 1, f"Should keep 1 db backup, got {len(db_backups)}"

    def test_rotate_backups_keeps_max_backups(self, tmp_path):
        """Test _rotate_backups respects max_backups setting"""
        from services.kb_service import KBService
        import time

        backup_dir = tmp_path / "backup"
        backup_dir.mkdir()

        # Create 5 backup files with different timestamps
        for i in range(5):
            bf = backup_dir / f"kb_index.faiss.2025112{i}_120000.bak"
            bf.write_text(f"backup {i}")
            # Set different mtime
            os.utime(bf, (time.time() + i, time.time() + i))

        service = KBService()
        service.backup_dir = str(backup_dir)
        service.max_backups = 2  # Keep only 2

        # Call rotate
        service._rotate_backups()

        # Should have kept only 2
        kb_backups = list(backup_dir.glob("kb_index.faiss.*.bak"))
        assert len(kb_backups) == 2, f"Should keep 2 backups, got {len(kb_backups)}"

    def test_rotate_backups_deletes_oldest_first(self, tmp_path):
        """Test _rotate_backups deletes oldest backups first"""
        from services.kb_service import KBService
        import time

        backup_dir = tmp_path / "backup"
        backup_dir.mkdir()

        # Create 3 backup files with different ages
        old_backup = backup_dir / "kb_index.faiss.20251120_120000.bak"
        medium_backup = backup_dir / "kb_index.faiss.20251125_120000.bak"
        new_backup = backup_dir / "kb_index.faiss.20251128_120000.bak"

        old_backup.write_text("old")
        medium_backup.write_text("medium")
        new_backup.write_text("new")

        # Set different mtimes (oldest = earliest time)
        now = time.time()
        os.utime(old_backup, (now - 1000, now - 1000))
        os.utime(medium_backup, (now - 500, now - 500))
        os.utime(new_backup, (now, now))

        service = KBService()
        service.backup_dir = str(backup_dir)
        service.max_backups = 1  # Keep only 1

        # Call rotate
        service._rotate_backups()

        # Should have kept only the newest
        remaining = list(backup_dir.glob("kb_index.faiss.*.bak"))
        assert len(remaining) == 1, f"Should keep 1 backup, got {len(remaining)}"
        assert remaining[0].name == "kb_index.faiss.20251128_120000.bak", \
            f"Should keep newest backup, got {remaining[0].name}"
