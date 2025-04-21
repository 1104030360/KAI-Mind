"""
Unit Tests for TicketService Summary Feature (TDD+BDD)
摘要功能單元測試

BDD Feature: 歷史紀錄摘要
  作為用戶，我希望在歷史紀錄頁面看到每次分析的摘要統計，
  以便快速了解該批資料的風險分布。

TDD Approach: Red → Green → Refactor
"""

import json
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

import pytest

from services.ticket_service import TicketService


@pytest.fixture
def ticket_service_for_summary(test_data_dir):
    """Create TicketService instance for summary testing"""
    mock_risk_service = Mock()
    service = TicketService(
        ticket_repo=None,
        ai_utils=None,
        risk_service=mock_risk_service
    )

    service.uploads_dir = test_data_dir
    service.json_dir = os.path.join(test_data_dir, "json_data")
    service.results_dir = os.path.join(test_data_dir, "results")

    os.makedirs(service.json_dir, exist_ok=True)
    os.makedirs(service.results_dir, exist_ok=True)

    return service


class TestCalculateSummary:
    """
    BDD Scenario: 上傳檔案後摘要被儲存
    Given 我有一個包含多筆資料的分析結果
    When 系統計算摘要
    Then summary 應包含 total, high_risk, medium_risk, low_risk, ignore 統計
    """

    def test_calculate_summary_counts_risk_levels(self, ticket_service_for_summary):
        """
        TDD Test 1: 測試 _calculate_summary 正確統計各風險等級數量

        Given: 10 筆資料，分布為 2高/3中/4低/1忽略
        When: 呼叫 _calculate_summary
        Then: 返回正確的統計數字
        """
        # Arrange
        results = [
            {"id": "1", "riskLevel": "高風險"},
            {"id": "2", "riskLevel": "高風險"},
            {"id": "3", "riskLevel": "中風險"},
            {"id": "4", "riskLevel": "中風險"},
            {"id": "5", "riskLevel": "中風險"},
            {"id": "6", "riskLevel": "低風險"},
            {"id": "7", "riskLevel": "低風險"},
            {"id": "8", "riskLevel": "低風險"},
            {"id": "9", "riskLevel": "低風險"},
            {"id": "10", "riskLevel": "忽略"},
        ]

        # Act
        summary = ticket_service_for_summary._calculate_summary(results)

        # Assert
        assert summary["total"] == 10
        assert summary["high_risk"] == 2
        assert summary["medium_risk"] == 3
        assert summary["low_risk"] == 4
        assert summary["ignore"] == 1

    def test_calculate_summary_handles_empty_data(self, ticket_service_for_summary):
        """
        TDD Test 2: 測試空資料返回全零摘要

        Given: 空的結果列表
        When: 呼叫 _calculate_summary
        Then: 返回全零的摘要
        """
        # Arrange
        results = []

        # Act
        summary = ticket_service_for_summary._calculate_summary(results)

        # Assert
        assert summary["total"] == 0
        assert summary["high_risk"] == 0
        assert summary["medium_risk"] == 0
        assert summary["low_risk"] == 0
        assert summary["ignore"] == 0

    def test_calculate_summary_handles_missing_risk_level(self, ticket_service_for_summary):
        """
        TDD Test 3: 測試缺少 riskLevel 欄位的資料

        Given: 有些資料沒有 riskLevel 欄位
        When: 呼叫 _calculate_summary
        Then: 這些資料不計入任何風險類別，但計入 total
        """
        # Arrange
        results = [
            {"id": "1", "riskLevel": "高風險"},
            {"id": "2"},  # 沒有 riskLevel
            {"id": "3", "riskLevel": None},  # riskLevel 為 None
        ]

        # Act
        summary = ticket_service_for_summary._calculate_summary(results)

        # Assert
        assert summary["total"] == 3
        assert summary["high_risk"] == 1
        assert summary["medium_risk"] == 0
        assert summary["low_risk"] == 0
        assert summary["ignore"] == 0

    def test_calculate_summary_handles_all_same_level(self, ticket_service_for_summary):
        """
        TDD Test 4: 測試所有資料同一風險等級

        Given: 5 筆全部是高風險
        When: 呼叫 _calculate_summary
        Then: high_risk = 5，其他為 0
        """
        # Arrange
        results = [{"id": str(i), "riskLevel": "高風險"} for i in range(5)]

        # Act
        summary = ticket_service_for_summary._calculate_summary(results)

        # Assert
        assert summary["total"] == 5
        assert summary["high_risk"] == 5
        assert summary["medium_risk"] == 0
        assert summary["low_risk"] == 0
        assert summary["ignore"] == 0


class TestSaveAnalysisFilesWithSummary:
    """
    BDD Scenario: JSON 檔案包含 summary
    Given 分析完成後
    When 系統儲存結果到 JSON
    Then JSON 檔案應包含 summary 欄位
    """

    def test_save_analysis_files_includes_summary(self, ticket_service_for_summary, test_data_dir, monkeypatch, tmp_path):
        """
        TDD Test 5: 測試 save_analysis_files 將 summary 寫入 JSON

        Given: 分析結果包含 3 筆資料
        When: 呼叫 save_analysis_files
        Then: JSON 檔案包含正確的 summary 欄位
        """
        # Arrange
        result = {
            "data": [
                {"id": "1", "riskLevel": "高風險", "analysisTime": "2025-01-01"},
                {"id": "2", "riskLevel": "中風險", "analysisTime": "2025-01-01"},
                {"id": "3", "riskLevel": "低風險", "analysisTime": "2025-01-01"},
            ],
            "file": "test_file.xlsx",
            "analysisTime": "2025-01-01 12:00:00"
        }
        uid = "test_uid_summary"

        # Mock json.dump to capture what gets written
        mock_dump = MagicMock()

        # Mock file operations
        with patch('services.ticket_service.json.dump', mock_dump):
            with patch.object(ticket_service_for_summary, 'excel_client') as mock_excel:
                mock_excel.write_excel.return_value = {"success": True}
                mock_excel.apply_formatting.return_value = {"success": True}

                # Act
                ticket_service_for_summary.save_analysis_files(result, uid)

        # Assert - Check json.dump was called with summary
        assert mock_dump.called, "json.dump should have been called"

        # Find the call that has our analysis data (with 'data' and 'summary' keys)
        json_data = None
        for call in mock_dump.call_args_list:
            data = call[0][0]  # First positional arg
            # Our analysis data has 'data' and 'file' keys
            if isinstance(data, dict) and 'data' in data and 'file' in data:
                json_data = data
                break

        assert json_data is not None, "Should find json.dump call with analysis data"
        assert "summary" in json_data, "JSON should contain 'summary' field"
        assert json_data["summary"]["total"] == 3
        assert json_data["summary"]["high_risk"] == 1
        assert json_data["summary"]["medium_risk"] == 1
        assert json_data["summary"]["low_risk"] == 1
        assert json_data["summary"]["ignore"] == 0
