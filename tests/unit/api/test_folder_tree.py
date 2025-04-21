"""
Unit Tests for Folder Tree API Endpoint (TDD+BDD)
資料夾樹狀結構 API 端點測試

BDD Feature: 刪除確認 Modal 樹狀結構 API
  作為前端，我希望能夠透過 API 獲取資料夾結構，
  以便在刪除確認 Modal 中顯示樹狀結構。

TDD Approach: Red -> Green -> Refactor
"""

import os
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import pytest


class TestFolderTreeAPI:
    """
    BDD Scenario: 透過 API 獲取資料夾結構
    Given 我有一個存在的資料夾
    When 我呼叫 /folder-tree API
    Then 應返回該資料夾的樹狀結構
    """

    @pytest.fixture
    def client(self, app):
        """Get Flask test client"""
        return app.test_client()

    @pytest.fixture
    def temp_folders(self, tmp_path, monkeypatch):
        """
        Create temporary folder structure and change working directory
        """
        # Create json_data folder with files
        json_dir = tmp_path / "json_data"
        json_dir.mkdir()
        (json_dir / "result_20251101_120000.json").write_text('{"data": []}')
        (json_dir / "result_20251102_143022.json").write_text('{"data": []}')

        # Create uploads folder
        uploads_dir = tmp_path / "uploads"
        uploads_dir.mkdir()
        (uploads_dir / "test_file.xlsx").write_bytes(b"fake excel")

        # Create empty folder
        empty_dir = tmp_path / "empty_folder"
        empty_dir.mkdir()

        # Change working directory to tmp_path so relative paths work
        monkeypatch.chdir(tmp_path)

        return tmp_path

    def test_get_folder_tree_returns_structure(self, client, temp_folders):
        """
        TDD Test 1: 測試 API 返回正確的資料夾結構

        Given: json_data 資料夾存在並包含檔案
        When: GET /api/v2/folder-tree?folder=json_data
        Then: 應返回正確的樹狀結構 JSON
        """
        # Act
        response = client.get('/api/v2/folder-tree?folder=json_data')

        # Assert
        assert response.status_code == 200
        data = response.get_json()

        assert data["name"] == "json_data"
        assert data["type"] == "directory"
        assert "children" in data
        assert len(data["children"]) == 2

    def test_get_folder_tree_handles_empty_folder(self, client, temp_folders):
        """
        TDD Test 2: 測試空資料夾返回空 children

        Given: 空資料夾存在
        When: GET /api/v2/folder-tree?folder=empty_folder
        Then: 應返回 children 為空陣列
        """
        # Act
        response = client.get('/api/v2/folder-tree?folder=empty_folder')

        # Assert
        assert response.status_code == 200
        data = response.get_json()

        assert data["name"] == "empty_folder"
        assert data["children"] == []

    def test_get_folder_tree_respects_depth_limit(self, client, temp_folders):
        """
        TDD Test 3: 測試 depth 參數限制展開深度

        Given: 巢狀資料夾結構
        When: GET /api/v2/folder-tree?folder=json_data&depth=1
        Then: 應只展開一層
        """
        # Arrange - Create nested structure
        nested = temp_folders / "nested_test"
        nested.mkdir()
        child = nested / "child"
        child.mkdir()
        (child / "file.txt").write_text("content")
        grandchild = child / "grandchild"
        grandchild.mkdir()

        # Act - depth=1 should not expand grandchild
        response = client.get('/api/v2/folder-tree?folder=nested_test&depth=1')

        # Assert
        assert response.status_code == 200
        data = response.get_json()

        # Find child folder
        child_node = next((c for c in data["children"] if c["name"] == "child"), None)
        assert child_node is not None
        assert child_node["type"] == "directory"
        # At depth=1, child should be marked as expandable but not have expanded children
        assert child_node.get("expandable") == True

    def test_get_folder_tree_invalid_folder(self, client, temp_folders):
        """
        TDD Test 4: 測試無效資料夾返回錯誤

        Given: 資料夾不存在
        When: GET /api/v2/folder-tree?folder=nonexistent
        Then: 應返回 404 錯誤
        """
        # Act
        response = client.get('/api/v2/folder-tree?folder=nonexistent_folder_xyz')

        # Assert
        assert response.status_code == 404
        data = response.get_json()
        assert data["status"] == "error"

    def test_get_folder_tree_missing_folder_param(self, client, temp_folders):
        """
        TDD Test 5: 測試缺少 folder 參數返回錯誤

        Given: 沒有提供 folder 參數
        When: GET /api/v2/folder-tree
        Then: 應返回 400 錯誤
        """
        # Act
        response = client.get('/api/v2/folder-tree')

        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert data["status"] == "error"


class TestFolderTreeByKeyAPI:
    """
    BDD Scenario: 使用預定義鍵值獲取資料夾結構
    Given 系統有預定義的資料夾鍵值
    When 我使用鍵值呼叫 API
    Then 應返回對應資料夾的結構
    """

    @pytest.fixture
    def client(self, app):
        """Get Flask test client"""
        return app.test_client()

    @pytest.fixture
    def system_folders(self, tmp_path, monkeypatch):
        """
        Create system folders used by the application
        """
        # Create typical system folders
        folders = ['json_data', 'uploads', 'excel_result_Unclustered', 'cache']
        for folder in folders:
            folder_path = tmp_path / folder
            folder_path.mkdir()
            (folder_path / "test_file.txt").write_text("test content")

        monkeypatch.chdir(tmp_path)
        return tmp_path

    def test_get_folder_tree_by_key_valid(self, client, system_folders):
        """
        TDD Test 6: 測試使用有效鍵值獲取結構

        Given: json_data 資料夾存在
        When: GET /api/v2/folder-tree-by-key?key=json_data
        Then: 應返回 json_data 資料夾的結構
        """
        # Act
        response = client.get('/api/v2/folder-tree-by-key?key=json_data')

        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert data["name"] == "json_data"
        assert data["type"] == "directory"

    def test_get_folder_tree_by_key_invalid(self, client, system_folders):
        """
        TDD Test 7: 測試使用無效鍵值返回錯誤

        Given: 無效的鍵值
        When: GET /api/v2/folder-tree-by-key?key=invalid_key
        Then: 應返回 400 錯誤
        """
        # Act
        response = client.get('/api/v2/folder-tree-by-key?key=invalid_key_xyz')

        # Assert
        assert response.status_code == 400
        data = response.get_json()
        assert data["status"] == "error"

    def test_get_folder_tree_by_key_missing_param(self, client, system_folders):
        """
        TDD Test 8: 測試缺少 key 參數返回錯誤

        Given: 沒有提供 key 參數
        When: GET /api/v2/folder-tree-by-key
        Then: 應返回 400 錯誤
        """
        # Act
        response = client.get('/api/v2/folder-tree-by-key')

        # Assert
        assert response.status_code == 400


class TestMultipleFoldersTreeAPI:
    """
    BDD Scenario: 獲取多個資料夾的樹狀結構
    Given 我需要顯示多個資料夾（用於刪除確認）
    When 我呼叫批次獲取 API
    Then 應返回所有資料夾的結構
    """

    @pytest.fixture
    def client(self, app):
        """Get Flask test client"""
        return app.test_client()

    @pytest.fixture
    def multiple_folders(self, tmp_path, monkeypatch):
        """Create multiple folders for batch testing"""
        folders = ['json_data', 'uploads', 'excel_result_Unclustered']
        for folder in folders:
            folder_path = tmp_path / folder
            folder_path.mkdir()
            (folder_path / f"{folder}_file.txt").write_text(f"content in {folder}")

        monkeypatch.chdir(tmp_path)
        return tmp_path

    def test_get_multiple_folder_trees(self, client, multiple_folders):
        """
        TDD Test 9: 測試批次獲取多個資料夾結構

        Given: 多個系統資料夾存在
        When: POST /api/v2/folder-trees (with folder list)
        Then: 應返回所有資料夾的結構陣列
        """
        # Act
        response = client.post(
            '/api/v2/folder-trees',
            json={"folders": ["json_data", "uploads", "excel_result_Unclustered"]},
            content_type='application/json'
        )

        # Assert
        assert response.status_code == 200
        data = response.get_json()
        assert "trees" in data
        assert len(data["trees"]) == 3

        # Check each folder is represented
        folder_names = [tree["name"] for tree in data["trees"]]
        assert "json_data" in folder_names
        assert "uploads" in folder_names
        assert "excel_result_Unclustered" in folder_names
