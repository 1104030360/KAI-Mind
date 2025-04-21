"""
Unit Tests for ConfigService Selective Delete Feature
選擇性刪除功能單元測試

BDD Feature: 選擇性刪除資料夾和檔案
  作為用戶，我希望能夠勾選特定的資料夾或檔案進行刪除，而不是只能刪除全部。

TDD Approach: Red -> Green -> Refactor
"""

import os
import shutil
from pathlib import Path
from unittest.mock import patch

import pytest

from services.config_service import ConfigService


@pytest.fixture
def config_service():
    """Create ConfigService instance for testing"""
    return ConfigService()


@pytest.fixture
def temp_delete_structure(tmp_path):
    """
    Create a temporary folder structure for delete testing

    Structure:
    tmp_path/
    ├── json_data/
    │   ├── result_1.json
    │   └── result_2.json
    ├── uploads/
    │   └── test_file.xlsx
    ├── resultDB.db          (Phase 13: Now a file, not a folder)
    └── IncidentAnalysisDB.db (Phase 13: Now a file, not a folder)
    """
    # Create json_data folder with files
    json_dir = tmp_path / "json_data"
    json_dir.mkdir()
    (json_dir / "result_1.json").write_text('{"data": []}')
    (json_dir / "result_2.json").write_text('{"data": []}')

    # Create uploads folder with file
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    (uploads_dir / "test_file.xlsx").write_bytes(b"fake xlsx content")

    # Phase 13 Fix: Create DB files (not folders) with actual .db extension
    (tmp_path / "resultDB.db").write_bytes(b"fake sqlite db content")
    (tmp_path / "IncidentAnalysisDB.db").write_bytes(b"fake sqlite db content")

    return tmp_path


class TestDeleteItemsService:
    """Tests for delete_items service method"""

    def test_delete_single_file(self, config_service, temp_delete_structure):
        """Test deleting a single file"""
        # Patch base_dir to use temp directory
        config_service.base_dir = str(temp_delete_structure)

        items = [{"type": "file", "path": "json_data/result_1.json"}]
        result = config_service.delete_items(items)

        assert result["status"] == "success"
        assert result["deleted_count"] == 1
        assert result["failed_count"] == 0
        assert not (temp_delete_structure / "json_data" / "result_1.json").exists()

    def test_delete_single_directory(self, config_service, temp_delete_structure):
        """Test deleting a single directory"""
        config_service.base_dir = str(temp_delete_structure)

        items = [{"type": "directory", "path": "uploads"}]
        result = config_service.delete_items(items)

        assert result["status"] == "success"
        assert result["deleted_count"] == 1
        assert result["failed_count"] == 0
        assert not (temp_delete_structure / "uploads").exists()

    def test_delete_multiple_items(self, config_service, temp_delete_structure):
        """Test deleting multiple items at once"""
        config_service.base_dir = str(temp_delete_structure)

        items = [
            {"type": "file", "path": "json_data/result_1.json"},
            {"type": "file", "path": "json_data/result_2.json"},
            {"type": "directory", "path": "uploads"}
        ]
        result = config_service.delete_items(items)

        assert result["status"] == "success"
        assert result["deleted_count"] == 3
        assert result["failed_count"] == 0

    def test_delete_nonexistent_item(self, config_service, temp_delete_structure):
        """Test deleting a non-existent item returns 'Not found'"""
        config_service.base_dir = str(temp_delete_structure)

        items = [{"type": "file", "path": "json_data/nonexistent.json"}]
        result = config_service.delete_items(items)

        assert result["status"] == "success"
        assert result["deleted_count"] == 0
        assert result["failed_count"] == 1
        assert result["details"][0]["error"] == "Not found"

    def test_delete_security_violation_path_traversal(self, config_service, temp_delete_structure):
        """Test that path traversal attacks are blocked"""
        config_service.base_dir = str(temp_delete_structure)

        items = [{"type": "file", "path": "../../../etc/passwd"}]
        result = config_service.delete_items(items)

        assert result["failed_count"] == 1
        assert "security violation" in result["details"][0]["error"].lower()

    def test_delete_security_violation_absolute_path(self, config_service, temp_delete_structure):
        """Test that absolute paths are blocked"""
        config_service.base_dir = str(temp_delete_structure)

        items = [{"type": "file", "path": "/etc/passwd"}]
        result = config_service.delete_items(items)

        assert result["failed_count"] == 1
        assert "security violation" in result["details"][0]["error"].lower()


class TestIsPathSafe:
    """Tests for _is_safe_path method"""

    def test_safe_path_allowed_folder(self, config_service):
        """Test that paths within allowed folders pass validation"""
        assert config_service._is_safe_path("json_data/test.json") is True
        assert config_service._is_safe_path("uploads/file.xlsx") is True
        assert config_service._is_safe_path("excel_result_Clustered/report.xlsx") is True
        # Phase 13: KB files with extensions
        assert config_service._is_safe_path("kb_metadata.json") is True
        assert config_service._is_safe_path("kb_index.faiss") is True

    def test_safe_path_blocked_folder(self, config_service):
        """Test that paths outside allowed folders are blocked"""
        assert config_service._is_safe_path("sensitive_data/secret.txt") is False
        assert config_service._is_safe_path("system/config.ini") is False

    def test_safe_path_blocks_traversal(self, config_service):
        """Test that path traversal attempts are blocked"""
        assert config_service._is_safe_path("../secret.txt") is False
        assert config_service._is_safe_path("json_data/../../../etc/passwd") is False
        assert config_service._is_safe_path("..") is False

    def test_safe_path_blocks_absolute(self, config_service):
        """Test that absolute paths are blocked"""
        assert config_service._is_safe_path("/etc/passwd") is False
        assert config_service._is_safe_path("/Users/data") is False

    def test_safe_path_empty_string(self, config_service):
        """Test that empty paths are blocked"""
        assert config_service._is_safe_path("") is False


class TestWhitelistConfiguration:
    """Tests for whitelist configuration"""

    def test_whitelist_includes_resultdb(self, config_service):
        """Test that resultDB.db is in the allowed folders whitelist (Phase 13: .db suffix)"""
        assert "resultDB.db" in config_service.ALLOWED_DELETE_FOLDERS

    def test_whitelist_includes_incidentanalysisdb(self, config_service):
        """Test that IncidentAnalysisDB.db is in the allowed folders whitelist (Phase 13: .db suffix)"""
        assert "IncidentAnalysisDB.db" in config_service.ALLOWED_DELETE_FOLDERS

    def test_whitelist_includes_all_standard_folders(self, config_service):
        """Test that all standard folders are in the whitelist"""
        expected_folders = [
            'json_data', 'uploads', 'excel_result_Unclustered',
            'excel_result_Clustered', 'cache', 'chat_history',
            'backup', 'category_memory'
        ]
        for folder in expected_folders:
            assert folder in config_service.ALLOWED_DELETE_FOLDERS, \
                f"Missing folder: {folder}"

    def test_delete_resultdb_file(self, config_service, temp_delete_structure):
        """Test that resultDB.db file can be deleted (Phase 13: now a file, not folder)"""
        config_service.base_dir = str(temp_delete_structure)

        items = [{"type": "file", "path": "resultDB.db"}]
        result = config_service.delete_items(items)

        assert result["status"] == "success"
        assert result["deleted_count"] == 1
        assert result["failed_count"] == 0
        assert not (temp_delete_structure / "resultDB.db").exists()

    def test_delete_incidentanalysisdb_file(self, config_service, temp_delete_structure):
        """Test that IncidentAnalysisDB.db file can be deleted (Phase 13: now a file, not folder)"""
        config_service.base_dir = str(temp_delete_structure)

        items = [{"type": "file", "path": "IncidentAnalysisDB.db"}]
        result = config_service.delete_items(items)

        assert result["status"] == "success"
        assert result["deleted_count"] == 1
        assert result["failed_count"] == 0
        assert not (temp_delete_structure / "IncidentAnalysisDB.db").exists()


class TestDeleteItemsEdgeCases:
    """Edge case tests for delete_items"""

    def test_delete_empty_list(self, config_service):
        """Test deleting with empty list"""
        result = config_service.delete_items([])

        assert result["status"] == "success"
        assert result["deleted_count"] == 0
        assert result["failed_count"] == 0

    def test_delete_type_mismatch_auto_detect(self, config_service, temp_delete_structure):
        """Test that type mismatch is auto-detected and handled"""
        config_service.base_dir = str(temp_delete_structure)

        # Try to delete a directory as a file (should auto-detect and delete)
        items = [{"type": "file", "path": "json_data"}]
        result = config_service.delete_items(items)

        # Should still succeed due to auto-detection
        assert result["deleted_count"] == 1

    def test_delete_returns_details(self, config_service, temp_delete_structure):
        """Test that delete returns details for each item"""
        config_service.base_dir = str(temp_delete_structure)

        items = [
            {"type": "file", "path": "json_data/result_1.json"},
            {"type": "file", "path": "json_data/nonexistent.json"}
        ]
        result = config_service.delete_items(items)

        assert len(result["details"]) == 2
        # First item should be deleted
        assert result["details"][0]["status"] == "deleted"
        # Second item should have error
        assert "error" in result["details"][1]
