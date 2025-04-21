"""
Unit Tests for HistoryService Summary Feature (TDD+BDD)
歷史服務摘要功能單元測試

BDD Feature: 歷史紀錄摘要
  作為用戶，我希望在歷史紀錄頁面看到每次分析的摘要統計，
  以便快速了解該批資料的風險分布。

TDD Approach: Red → Green → Refactor
"""

import json
import os
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

from services.history_service import HistoryService


@pytest.fixture
def history_service_for_summary(tmp_path):
    """Create HistoryService instance for summary testing"""
    json_dir = tmp_path / "json_data"
    json_dir.mkdir(exist_ok=True)

    # Create service and override paths
    service = HistoryService()
    service.json_dir = str(json_dir)
    service.unclustered_dir = str(tmp_path / "excel_result_Unclustered")
    service.clustered_dir = str(tmp_path / "excel_result_Clustered")

    return service, json_dir


class TestListHistoryWithSummary:
    """
    BDD Scenario: 歷史頁面顯示摘要
    Given 我已上傳過檔案
    When 我瀏覽歷史紀錄頁面
    Then 每個項目應包含 summary 欄位
    """

    def test_list_history_returns_summary_from_json(self, history_service_for_summary):
        """
        TDD Test 6: 測試 list_history 從 JSON 讀取 summary

        Given: JSON 檔案包含 summary 欄位
        When: 呼叫 list_history
        Then: 返回的項目應包含 summary 資料
        """
        # Arrange
        service, json_dir = history_service_for_summary

        json_data = {
            "data": [
                {"id": "1", "riskLevel": "高風險"},
                {"id": "2", "riskLevel": "中風險"},
                {"id": "3", "riskLevel": "低風險"},
            ],
            "file": "test_file.xlsx",
            "analysisTime": "2025-01-01 12:00:00",
            "summary": {
                "total": 3,
                "high_risk": 1,
                "medium_risk": 1,
                "low_risk": 1,
                "ignore": 0
            }
        }

        # Write test JSON file
        json_file = json_dir / "result_20250101_120000.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f)

        # Act
        history = service.list_history()

        # Assert
        assert len(history) == 1
        item = history[0]
        assert "summary" in item, "History item should contain 'summary' field"
        assert item["summary"]["total"] == 3
        assert item["summary"]["high_risk"] == 1
        assert item["summary"]["medium_risk"] == 1
        assert item["summary"]["low_risk"] == 1
        assert item["summary"]["ignore"] == 0

    def test_list_history_handles_missing_summary(self, history_service_for_summary):
        """
        TDD Test 7: 測試 list_history 處理沒有 summary 的舊 JSON

        Given: JSON 檔案沒有 summary 欄位（舊格式）
        When: 呼叫 list_history
        Then: 返回的項目 summary 應為空字典
        """
        # Arrange
        service, json_dir = history_service_for_summary

        # Old format JSON without summary
        json_data = {
            "data": [{"id": "1", "riskLevel": "高風險"}],
            "file": "old_file.xlsx",
            "analysisTime": "2025-01-01 10:00:00"
        }

        json_file = json_dir / "result_20250101_100000.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f)

        # Act
        history = service.list_history()

        # Assert
        assert len(history) == 1
        item = history[0]
        assert "summary" in item, "History item should contain 'summary' field"
        assert item["summary"] == {}, "Missing summary should return empty dict"

    def test_list_history_multiple_files_with_summary(self, history_service_for_summary):
        """
        TDD Test 8: 測試 list_history 處理多個檔案

        Given: 多個 JSON 檔案，有些有 summary，有些沒有
        When: 呼叫 list_history
        Then: 所有項目都應正確返回 summary
        """
        # Arrange
        service, json_dir = history_service_for_summary

        # File 1: With summary
        json_data_1 = {
            "data": [{"id": "1", "riskLevel": "高風險"}],
            "file": "file1.xlsx",
            "analysisTime": "2025-01-02 12:00:00",
            "summary": {"total": 1, "high_risk": 1, "medium_risk": 0, "low_risk": 0, "ignore": 0}
        }

        # File 2: Without summary (old format)
        json_data_2 = {
            "data": [{"id": "2", "riskLevel": "中風險"}],
            "file": "file2.xlsx",
            "analysisTime": "2025-01-01 12:00:00"
        }

        # Write files
        with open(json_dir / "result_20250102_120000.json", 'w', encoding='utf-8') as f:
            json.dump(json_data_1, f)
        with open(json_dir / "result_20250101_120000.json", 'w', encoding='utf-8') as f:
            json.dump(json_data_2, f)

        # Act
        history = service.list_history()

        # Assert
        assert len(history) == 2

        # Find items by file name
        file1_item = next((h for h in history if h["file_name"] == "file1.xlsx"), None)
        file2_item = next((h for h in history if h["file_name"] == "file2.xlsx"), None)

        assert file1_item is not None
        assert file2_item is not None

        # File 1 should have summary
        assert file1_item["summary"]["high_risk"] == 1

        # File 2 should have empty summary
        assert file2_item["summary"] == {}
