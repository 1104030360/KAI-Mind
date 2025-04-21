"""
Unit Tests for ConfigService Folder Tree Feature (TDD+BDD)
資料夾樹狀結構功能單元測試

BDD Feature: 刪除確認 Modal 樹狀結構
  作為用戶，我希望在刪除資料前看到一個 Modal 顯示即將刪除的資料夾結構，
  以便確認我不會誤刪重要資料。

TDD Approach: Red -> Green -> Refactor
"""

import os
import json
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from services.config_service import ConfigService


@pytest.fixture
def config_service_for_tree():
    """Create ConfigService instance for tree testing"""
    service = ConfigService()
    return service


@pytest.fixture
def temp_folder_structure(tmp_path):
    """
    Create a temporary folder structure for testing

    Structure:
    tmp_path/
    ├── json_data/
    │   ├── result_20251101_120000.json
    │   └── result_20251102_143022.json
    ├── uploads/
    │   └── test_file.xlsx
    └── empty_folder/
    """
    # Create json_data folder with files
    json_dir = tmp_path / "json_data"
    json_dir.mkdir()
    (json_dir / "result_20251101_120000.json").write_text('{"data": []}')
    (json_dir / "result_20251102_143022.json").write_text('{"data": []}')

    # Create uploads folder with file
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    (uploads_dir / "test_file.xlsx").write_bytes(b"fake excel content")

    # Create empty folder
    empty_dir = tmp_path / "empty_folder"
    empty_dir.mkdir()

    return tmp_path


class TestGetFolderStructureSingleLevel:
    """
    BDD Scenario: 獲取單層資料夾結構
    Given 我有一個資料夾包含檔案
    When 我呼叫 get_folder_structure
    Then 應返回該資料夾的結構，包含檔案列表
    """

    def test_get_folder_structure_single_level(self, config_service_for_tree, temp_folder_structure):
        """
        TDD Test 1: 測試單層資料夾結構

        Given: json_data 資料夾包含 2 個 JSON 檔案
        When: 呼叫 get_folder_structure
        Then: 返回正確的資料夾結構
        """
        # Arrange
        folder_path = str(temp_folder_structure / "json_data")

        # Act
        result = config_service_for_tree.get_folder_structure(folder_path)

        # Assert
        assert result["name"] == "json_data"
        assert result["type"] == "directory"
        assert "children" in result
        assert len(result["children"]) == 2

        # Check file entries
        file_names = [child["name"] for child in result["children"]]
        assert "result_20251101_120000.json" in file_names
        assert "result_20251102_143022.json" in file_names

        # Check each child has correct type
        for child in result["children"]:
            assert child["type"] == "file"
            assert "size" in child

    def test_get_folder_structure_empty_folder(self, config_service_for_tree, temp_folder_structure):
        """
        TDD Test 2: 測試空資料夾返回空 children

        Given: 空資料夾
        When: 呼叫 get_folder_structure
        Then: 返回空的 children 陣列
        """
        # Arrange
        folder_path = str(temp_folder_structure / "empty_folder")

        # Act
        result = config_service_for_tree.get_folder_structure(folder_path)

        # Assert
        assert result["name"] == "empty_folder"
        assert result["type"] == "directory"
        assert result["children"] == []

    def test_get_folder_structure_invalid_folder(self, config_service_for_tree, temp_folder_structure):
        """
        TDD Test 3: 測試無效資料夾返回錯誤

        Given: 不存在的資料夾路徑
        When: 呼叫 get_folder_structure
        Then: 應拋出 ValidationError
        """
        from core import ValidationError

        # Arrange
        folder_path = str(temp_folder_structure / "nonexistent_folder")

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            config_service_for_tree.get_folder_structure(folder_path)

        # Phase 13: Error code changed from FOLDER_NOT_FOUND to PATH_NOT_FOUND
        # since get_folder_structure now supports both files and directories
        assert exc_info.value.code == "PATH_NOT_FOUND"


class TestGetFolderStructureNested:
    """
    BDD Scenario: 獲取巢狀資料夾結構
    Given 我有一個資料夾包含子資料夾
    When 我呼叫 get_folder_structure 並指定深度
    Then 應返回指定深度的資料夾結構
    """

    @pytest.fixture
    def nested_folder_structure(self, tmp_path):
        """
        Create nested folder structure

        Structure:
        tmp_path/
        └── parent/
            ├── child1/
            │   ├── grandchild/
            │   │   └── file.txt
            │   └── child_file.txt
            └── child2/
                └── another_file.txt
        """
        parent = tmp_path / "parent"
        parent.mkdir()

        child1 = parent / "child1"
        child1.mkdir()
        (child1 / "child_file.txt").write_text("child content")

        grandchild = child1 / "grandchild"
        grandchild.mkdir()
        (grandchild / "file.txt").write_text("grandchild content")

        child2 = parent / "child2"
        child2.mkdir()
        (child2 / "another_file.txt").write_text("another content")

        return tmp_path / "parent"

    def test_get_folder_structure_nested_depth_1(self, config_service_for_tree, nested_folder_structure):
        """
        TDD Test 4: 測試巢狀資料夾結構 (深度 1)

        Given: parent 資料夾包含 child1, child2 子資料夾
        When: 呼叫 get_folder_structure(depth=1)
        Then: 只返回一層子項目，子資料夾標記為 expandable
        """
        # Arrange
        folder_path = str(nested_folder_structure)

        # Act
        result = config_service_for_tree.get_folder_structure(folder_path, depth=1)

        # Assert
        assert result["name"] == "parent"
        assert result["type"] == "directory"
        assert len(result["children"]) == 2

        # Check children are marked correctly
        child_names = {child["name"] for child in result["children"]}
        assert "child1" in child_names
        assert "child2" in child_names

        # Children should be directories with expandable flag
        for child in result["children"]:
            assert child["type"] == "directory"
            assert child.get("expandable") == True

    def test_get_folder_structure_nested_depth_2(self, config_service_for_tree, nested_folder_structure):
        """
        TDD Test 5: 測試巢狀資料夾結構 (深度 2)

        Given: parent 資料夾包含子資料夾和孫資料夾
        When: 呼叫 get_folder_structure(depth=2)
        Then: 返回兩層深度的結構
        """
        # Arrange
        folder_path = str(nested_folder_structure)

        # Act
        result = config_service_for_tree.get_folder_structure(folder_path, depth=2)

        # Assert
        assert result["name"] == "parent"

        # Find child1
        child1 = next((c for c in result["children"] if c["name"] == "child1"), None)
        assert child1 is not None
        assert "children" in child1

        # child1 should have grandchild and child_file.txt
        child1_names = {c["name"] for c in child1["children"]}
        assert "grandchild" in child1_names
        assert "child_file.txt" in child1_names


class TestGetFolderStructureWithFiles:
    """
    BDD Scenario: 資料夾結構包含檔案資訊
    Given 我有一個資料夾包含各種檔案
    When 我呼叫 get_folder_structure
    Then 應返回檔案的詳細資訊（名稱、大小、類型）
    """

    def test_get_folder_structure_with_files_includes_size(self, config_service_for_tree, temp_folder_structure):
        """
        TDD Test 6: 測試檔案包含大小資訊

        Given: 資料夾包含檔案
        When: 呼叫 get_folder_structure
        Then: 每個檔案應包含 size 欄位
        """
        # Arrange
        folder_path = str(temp_folder_structure / "json_data")

        # Act
        result = config_service_for_tree.get_folder_structure(folder_path)

        # Assert
        for child in result["children"]:
            if child["type"] == "file":
                assert "size" in child
                assert isinstance(child["size"], int)
                assert child["size"] >= 0

    def test_get_folder_structure_mixed_content(self, config_service_for_tree, tmp_path):
        """
        TDD Test 7: 測試混合內容（檔案 + 資料夾）

        Given: 資料夾同時包含檔案和子資料夾
        When: 呼叫 get_folder_structure
        Then: 應正確區分檔案和資料夾類型
        """
        # Arrange - Create mixed structure
        mixed_dir = tmp_path / "mixed"
        mixed_dir.mkdir()
        (mixed_dir / "file.txt").write_text("content")
        (mixed_dir / "subfolder").mkdir()
        (mixed_dir / "subfolder" / "nested.txt").write_text("nested")

        folder_path = str(mixed_dir)

        # Act
        result = config_service_for_tree.get_folder_structure(folder_path, depth=1)

        # Assert
        files = [c for c in result["children"] if c["type"] == "file"]
        directories = [c for c in result["children"] if c["type"] == "directory"]

        assert len(files) == 1
        assert files[0]["name"] == "file.txt"

        assert len(directories) == 1
        assert directories[0]["name"] == "subfolder"
        assert directories[0].get("expandable") == True


class TestGetFolderStructureByKey:
    """
    BDD Scenario: 使用資料夾鍵值獲取結構
    Given 系統有預定義的資料夾鍵值
    When 我使用鍵值呼叫 get_folder_structure_by_key
    Then 應返回對應資料夾的結構
    """

    def test_get_folder_structure_by_key_json_data(self, config_service_for_tree, tmp_path, monkeypatch):
        """
        TDD Test 8: 測試使用 'json_data' 鍵值獲取結構

        Given: 系統有 json_data 資料夾
        When: 呼叫 get_folder_structure_by_key('json_data')
        Then: 返回 json_data 資料夾的結構
        """
        # Arrange - Create json_data folder
        json_dir = tmp_path / "json_data"
        json_dir.mkdir()
        (json_dir / "test.json").write_text('{}')

        # Mock the folder mapping
        monkeypatch.chdir(tmp_path)

        # Act
        result = config_service_for_tree.get_folder_structure_by_key("json_data", depth=1)

        # Assert
        assert result["name"] == "json_data"
        assert result["type"] == "directory"

    def test_get_folder_structure_by_key_invalid_key(self, config_service_for_tree):
        """
        TDD Test 9: 測試無效鍵值返回錯誤

        Given: 使用不存在的鍵值
        When: 呼叫 get_folder_structure_by_key
        Then: 應拋出 ValidationError
        """
        from core import ValidationError

        # Act & Assert
        with pytest.raises(ValidationError) as exc_info:
            config_service_for_tree.get_folder_structure_by_key("invalid_key_xyz")

        # Phase 13: Updated to include PATH_NOT_FOUND since get_folder_structure now
        # handles both files and directories
        assert exc_info.value.code in ["PATH_NOT_FOUND", "INVALID_FOLDER_KEY"]
