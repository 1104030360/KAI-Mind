"""
Unit Tests for Delete Items API Endpoint
/delete-items API 端點單元測試

BDD Feature: 選擇性刪除 API
  作為前端應用程式，我希望能夠透過 API 刪除選中的檔案和資料夾。

TDD Approach: Red -> Green -> Refactor
"""

import json
from unittest.mock import patch, MagicMock

import pytest


class TestDeleteItemsEndpoint:
    """Tests for /delete-items API endpoint"""

    def test_delete_items_success(self, client):
        """Test successful deletion via API"""
        mock_result = {
            "status": "success",
            "deleted_count": 2,
            "failed_count": 0,
            "details": [
                {"path": "json_data/test1.json", "status": "deleted"},
                {"path": "json_data/test2.json", "status": "deleted"}
            ]
        }

        with patch('api.config_routes.get_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.delete_items.return_value = mock_result
            mock_get_service.return_value = mock_service

            response = client.post(
                '/api/v2/delete-items',
                json={
                    "items": [
                        {"type": "file", "path": "json_data/test1.json"},
                        {"type": "file", "path": "json_data/test2.json"}
                    ]
                }
            )

            assert response.status_code == 200
            data = response.get_json()
            assert data["status"] == "success"
            assert data["deleted_count"] == 2

    def test_delete_items_empty_list_returns_error(self, client):
        """Test that empty items list returns 400 error"""
        response = client.post(
            '/api/v2/delete-items',
            json={"items": []}
        )

        assert response.status_code == 400

    def test_delete_items_missing_items_returns_error(self, client):
        """Test that missing items field returns 400 error"""
        response = client.post(
            '/api/v2/delete-items',
            json={}
        )

        assert response.status_code == 400

    def test_delete_items_partial_failure(self, client):
        """Test that partial failure returns correct statistics"""
        mock_result = {
            "status": "success",
            "deleted_count": 1,
            "failed_count": 1,
            "details": [
                {"path": "json_data/exists.json", "status": "deleted"},
                {"path": "json_data/notfound.json", "error": "Not found"}
            ]
        }

        with patch('api.config_routes.get_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.delete_items.return_value = mock_result
            mock_get_service.return_value = mock_service

            response = client.post(
                '/api/v2/delete-items',
                json={
                    "items": [
                        {"type": "file", "path": "json_data/exists.json"},
                        {"type": "file", "path": "json_data/notfound.json"}
                    ]
                }
            )

            assert response.status_code == 200
            data = response.get_json()
            assert data["deleted_count"] == 1
            assert data["failed_count"] == 1


class TestFolderTreesEndpoint:
    """Tests for /folder-trees API endpoint"""

    def test_folder_trees_with_default_depth(self, client):
        """Test that depth defaults to 1 when not provided"""
        mock_tree = {
            "name": "json_data",
            "type": "directory",
            "children": [
                {"name": "file1.json", "type": "file", "size": 100}
            ]
        }

        with patch('api.config_routes.get_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.get_folder_structure.return_value = mock_tree
            mock_get_service.return_value = mock_service

            response = client.post(
                '/api/v2/folder-trees',
                json={"folders": ["json_data"]}
            )

            assert response.status_code == 200
            # Verify depth=1 was passed
            mock_service.get_folder_structure.assert_called_with("json_data", depth=1)

    def test_folder_trees_with_custom_depth(self, client):
        """Test that custom depth parameter is accepted and passed"""
        mock_tree = {
            "name": "json_data",
            "type": "directory",
            "children": [
                {
                    "name": "subfolder",
                    "type": "directory",
                    "children": [
                        {"name": "nested.json", "type": "file", "size": 50}
                    ]
                }
            ]
        }

        with patch('api.config_routes.get_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.get_folder_structure.return_value = mock_tree
            mock_get_service.return_value = mock_service

            response = client.post(
                '/api/v2/folder-trees',
                json={
                    "folders": ["json_data"],
                    "depth": 2
                }
            )

            assert response.status_code == 200
            # Verify depth=2 was passed
            mock_service.get_folder_structure.assert_called_with("json_data", depth=2)

    def test_folder_trees_missing_folders_returns_error(self, client):
        """Test that missing folders parameter returns 400"""
        response = client.post(
            '/api/v2/folder-trees',
            json={}
        )

        assert response.status_code == 400

    def test_folder_trees_empty_folders_returns_error(self, client):
        """Test that empty folders list returns 400"""
        response = client.post(
            '/api/v2/folder-trees',
            json={"folders": []}
        )

        assert response.status_code == 400

    def test_folder_trees_missing_folder_creates_placeholder(self, client):
        """Test that non-existent folders get placeholder response"""
        from core.error_handler import ValidationError

        with patch('api.config_routes.get_service') as mock_get_service:
            mock_service = MagicMock()
            mock_service.get_folder_structure.side_effect = ValidationError(
                "FOLDER_NOT_FOUND", "資料夾不存在"
            )
            mock_get_service.return_value = mock_service

            response = client.post(
                '/api/v2/folder-trees',
                json={"folders": ["nonexistent_folder"]}
            )

            assert response.status_code == 200
            data = response.get_json()
            assert len(data["trees"]) == 1
            assert data["trees"][0]["missing"] is True
