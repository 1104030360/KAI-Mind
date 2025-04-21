"""
Test utils/config_utils.py
測試配置工具函數

Tests for:
- read_sync_path() - Read synchronization path
- write_sync_path() - Write synchronization path
- get_sync_target_path() - Get full sync target path
- validate_path_writable() - Validate path writability
- get_custom_export_dir() - Get custom export directory
"""

import pytest
import os
import json
from pathlib import Path


class TestReadSyncPath:
    """Test read_sync_path() function"""

    def test_read_sync_path_file_exists(self, tmp_path, monkeypatch):
        """測試讀取已存在的同步路徑"""
        from utils.config_utils import read_sync_path

        # Create test storage file
        storage_dir = tmp_path / "StorageAddress"
        storage_dir.mkdir()
        storage_file = storage_dir / "SyncAddress.json"
        storage_file.write_text(json.dumps({"path": "/test/sync/path"}, ensure_ascii=False))

        # Mock STORAGE_FILE
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        path = read_sync_path()

        assert path == "/test/sync/path"

    def test_read_sync_path_file_not_exists(self, monkeypatch):
        """測試讀取不存在的檔案返回空字串"""
        from utils.config_utils import read_sync_path

        # Mock with nonexistent file
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", "/nonexistent/file.json")

        path = read_sync_path()

        assert path == ""

    def test_read_sync_path_strips_whitespace(self, tmp_path, monkeypatch):
        """測試讀取時自動去除空白"""
        from utils.config_utils import read_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_dir.mkdir()
        storage_file = storage_dir / "SyncAddress.json"
        storage_file.write_text(json.dumps({"path": "  /test/path  "}, ensure_ascii=False))

        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        path = read_sync_path()

        assert path == "/test/path"  # Whitespace stripped

    def test_read_sync_path_empty_value(self, tmp_path, monkeypatch):
        """測試讀取空值"""
        from utils.config_utils import read_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_dir.mkdir()
        storage_file = storage_dir / "SyncAddress.json"
        storage_file.write_text(json.dumps({"path": ""}, ensure_ascii=False))

        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        path = read_sync_path()

        assert path == ""

    def test_read_sync_path_missing_key(self, tmp_path, monkeypatch):
        """測試缺少 path 鍵值"""
        from utils.config_utils import read_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_dir.mkdir()
        storage_file = storage_dir / "SyncAddress.json"
        storage_file.write_text(json.dumps({"other_key": "value"}, ensure_ascii=False))

        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        path = read_sync_path()

        assert path == ""

    def test_read_sync_path_invalid_json(self, tmp_path, monkeypatch):
        """測試無效的 JSON 格式"""
        from utils.config_utils import read_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_dir.mkdir()
        storage_file = storage_dir / "SyncAddress.json"
        storage_file.write_text("invalid json content")

        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        path = read_sync_path()

        assert path == ""  # Should return empty on error


class TestWriteSyncPath:
    """Test write_sync_path() function"""

    def test_write_sync_path_creates_directory(self, tmp_path, monkeypatch):
        """測試自動創建目錄"""
        from utils.config_utils import write_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        result = write_sync_path("/test/path")

        assert result is True
        assert storage_dir.exists()

    def test_write_sync_path_creates_file(self, tmp_path, monkeypatch):
        """測試創建配置檔案"""
        from utils.config_utils import write_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        result = write_sync_path("/test/path")

        assert result is True
        assert storage_file.exists()

    def test_write_sync_path_correct_content(self, tmp_path, monkeypatch):
        """測試寫入正確內容"""
        from utils.config_utils import write_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        write_sync_path("/test/sync/path")

        # Verify content
        content = json.loads(storage_file.read_text(encoding='utf-8'))
        assert content["path"] == "/test/sync/path"

    def test_write_sync_path_overwrites_existing(self, tmp_path, monkeypatch):
        """測試覆寫已存在的檔案"""
        from utils.config_utils import write_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_dir.mkdir()
        storage_file = storage_dir / "SyncAddress.json"
        storage_file.write_text(json.dumps({"path": "/old/path"}, ensure_ascii=False))

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        write_sync_path("/new/path")

        # Verify overwritten
        content = json.loads(storage_file.read_text(encoding='utf-8'))
        assert content["path"] == "/new/path"

    def test_write_sync_path_handles_unicode(self, tmp_path, monkeypatch):
        """測試處理 Unicode 字元"""
        from utils.config_utils import write_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        write_sync_path("/測試/路徑/中文")

        content = json.loads(storage_file.read_text(encoding='utf-8'))
        assert content["path"] == "/測試/路徑/中文"


class TestGetSyncTargetPath:
    """Test get_sync_target_path() function"""

    def test_get_sync_target_path_combines_correctly(self, tmp_path, monkeypatch):
        """測試正確組合路徑"""
        from utils.config_utils import get_sync_target_path, write_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        write_sync_path("/test/base/dir")

        target_path = get_sync_target_path()

        assert target_path == "/test/base/dir/IncidentAnalysisDB.xlsx"

    def test_get_sync_target_path_empty_base(self, monkeypatch):
        """測試空基礎路徑"""
        from utils.config_utils import get_sync_target_path

        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", "/nonexistent/file.json")

        target_path = get_sync_target_path()

        assert target_path == "/IncidentAnalysisDB.xlsx"


class TestValidatePathWritable:
    """Test validate_path_writable() function"""

    def test_validate_path_writable_success(self, tmp_path):
        """測試驗證成功的路徑"""
        from utils.config_utils import validate_path_writable

        base_path = tmp_path

        success, message = validate_path_writable(str(base_path))

        assert success is True
        assert message == ""

    def test_validate_path_writable_creates_subdirectories(self, tmp_path):
        """測試創建子目錄"""
        from utils.config_utils import validate_path_writable

        base_path = tmp_path

        validate_path_writable(str(base_path))

        # Verify subdirectories created
        assert (base_path / "excel_result_Clustered").exists()
        assert (base_path / "excel_result_Clustered" / "Details").exists()

    def test_validate_path_writable_custom_folders(self, tmp_path):
        """測試自訂資料夾名稱"""
        from utils.config_utils import validate_path_writable

        base_path = tmp_path

        validate_path_writable(str(base_path), default_subfolder="custom_output", details_folder="custom_details")

        # Verify custom folders created
        assert (base_path / "custom_output").exists()
        assert (base_path / "custom_output" / "custom_details").exists()

    def test_validate_path_writable_nonexistent_path(self):
        """測試不存在的路徑"""
        from utils.config_utils import validate_path_writable

        success, message = validate_path_writable("/nonexistent/path/12345")

        assert success is False
        assert "不存在" in message or "不是資料夾" in message

    def test_validate_path_writable_empty_path(self):
        """測試空路徑"""
        from utils.config_utils import validate_path_writable

        success, message = validate_path_writable("")

        assert success is False

    def test_validate_path_writable_file_instead_of_dir(self, tmp_path):
        """測試提供檔案而非目錄"""
        from utils.config_utils import validate_path_writable

        # Create a file
        test_file = tmp_path / "test_file.txt"
        test_file.write_text("test")

        success, message = validate_path_writable(str(test_file))

        assert success is False

    def test_validate_path_writable_idempotent(self, tmp_path):
        """測試多次驗證不會出錯（冪等性）"""
        from utils.config_utils import validate_path_writable

        base_path = tmp_path

        # Validate twice
        success1, _ = validate_path_writable(str(base_path))
        success2, _ = validate_path_writable(str(base_path))

        assert success1 is True
        assert success2 is True


class TestGetCustomExportDir:
    """Test get_custom_export_dir() function"""

    def test_get_custom_export_dir_default(self, tmp_path, monkeypatch):
        """測試預設匯出目錄"""
        from utils.config_utils import get_custom_export_dir, write_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        write_sync_path("/test/base")

        export_dir = get_custom_export_dir()

        assert export_dir == "/test/base/excel_result_Clustered/Details"

    def test_get_custom_export_dir_custom_folders(self, tmp_path, monkeypatch):
        """測試自訂匯出目錄"""
        from utils.config_utils import get_custom_export_dir, write_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        write_sync_path("/test/base")

        export_dir = get_custom_export_dir(default_subfolder="output", details_folder="data")

        assert export_dir == "/test/base/output/data"


class TestIntegrationScenarios:
    """Test real-world scenarios"""

    def test_full_sync_path_workflow(self, tmp_path, monkeypatch):
        """測試完整同步路徑流程"""
        from utils.config_utils import write_sync_path, read_sync_path, get_sync_target_path, validate_path_writable

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        # 1. Write path
        write_result = write_sync_path(str(tmp_path / "sync"))
        assert write_result is True

        # 2. Create sync directory
        (tmp_path / "sync").mkdir()

        # 3. Read path
        path = read_sync_path()
        assert path == str(tmp_path / "sync")

        # 4. Get target path
        target = get_sync_target_path()
        assert target == str(tmp_path / "sync" / "IncidentAnalysisDB.xlsx")

        # 5. Validate path
        success, _ = validate_path_writable(str(tmp_path / "sync"))
        assert success is True

    def test_read_after_write(self, tmp_path, monkeypatch):
        """測試寫入後立即讀取"""
        from utils.config_utils import write_sync_path, read_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        original_path = "/test/original/path"

        write_sync_path(original_path)
        read_path = read_sync_path()

        assert read_path == original_path


class TestEdgeCases:
    """Test edge cases"""

    def test_write_sync_path_with_special_characters(self, tmp_path, monkeypatch):
        """測試包含特殊字元的路徑"""
        from utils.config_utils import write_sync_path, read_sync_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        special_path = "/test/path/with spaces/and-dashes/under_scores"

        write_sync_path(special_path)
        read_path = read_sync_path()

        assert read_path == special_path

    def test_validate_path_writable_none_parameter(self):
        """測試 None 參數"""
        from utils.config_utils import validate_path_writable

        success, message = validate_path_writable(None)

        assert success is False

    def test_get_sync_target_path_with_unicode(self, tmp_path, monkeypatch):
        """測試 Unicode 路徑"""
        from utils.config_utils import write_sync_path, get_sync_target_path

        storage_dir = tmp_path / "StorageAddress"
        storage_file = storage_dir / "SyncAddress.json"

        monkeypatch.setattr("utils.config_utils.STORAGE_DIR", str(storage_dir))
        monkeypatch.setattr("utils.config_utils.STORAGE_FILE", str(storage_file))

        write_sync_path("/測試/中文/路徑")

        target = get_sync_target_path()

        assert target == "/測試/中文/路徑/IncidentAnalysisDB.xlsx"
