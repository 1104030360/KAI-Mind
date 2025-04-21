"""
Unit Tests for HistoryService
HistoryService 单元测试

Tests:
- Historical analysis results listing
- Result retrieval
- Result deletion
- Batch operations
- File path management
- Pagination
"""

import pytest
import json
import os
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from services.history_service import HistoryService
from core import ValidationError


class TestHistoryService:
    """HistoryService 单元测试类"""

    @pytest.fixture
    def history_service(self, test_data_dir, monkeypatch):
        """Create HistoryService instance with test directories"""
        service = HistoryService()

        # Override directories to use test directories
        service.json_dir = os.path.join(test_data_dir, "json_data")
        service.unclustered_dir = os.path.join(test_data_dir, "excel_result_Unclustered")
        service.clustered_dir = os.path.join(test_data_dir, "excel_result_Clustered")
        service.uploads_dir = os.path.join(test_data_dir, "uploads")

        # Reset directories to ensure clean state per test
        for path in [
            service.json_dir,
            service.unclustered_dir,
            service.clustered_dir,
            service.uploads_dir
        ]:
            shutil.rmtree(path, ignore_errors=True)
            os.makedirs(path, exist_ok=True)

        return service

    @pytest.fixture
    def create_test_result(self, history_service):
        """Helper to create test result files"""
        def _create(uid="result_20251105_120000", records=2):
            # Create JSON file
            json_path = os.path.join(history_service.json_dir, f"{uid}.json")
            data = {
                "file": "test.xlsx",
                "analysisTime": "2025-11-05 12:00:00",
                "data": [
                    {"id": f"INC{i:03d}", "description": f"Test ticket {i}"}
                    for i in range(1, records + 1)
                ]
            }
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(data, f)

            # Create Excel result file
            excel_path = os.path.join(
                history_service.unclustered_dir,
                f"{uid}_Unclustered.xlsx"
            )
            Path(excel_path).write_text("dummy excel content")

            # Create original file
            timestamp = uid.replace("result_", "")
            original_path = os.path.join(
                history_service.uploads_dir,
                f"original_{timestamp}.xlsx"
            )
            Path(original_path).write_text("dummy original content")

            return uid

        return _create

    # ==================== List Operations Tests ====================

    def test_list_history_empty(self, history_service):
        """Test listing history when no results exist"""
        results = history_service.list_history()

        assert isinstance(results, list)
        assert len(results) == 0

    def test_list_history_with_results(self, history_service, create_test_result):
        """Test listing history with multiple results"""
        # Create test results
        create_test_result("result_20251105_120000", 3)
        create_test_result("result_20251105_130000", 5)
        create_test_result("result_20251105_140000", 2)

        results = history_service.list_history()

        assert len(results) == 3
        assert all("uid" in r for r in results)
        assert all("file_name" in r for r in results)
        assert all("created_at" in r for r in results)
        assert all("record_count" in r for r in results)

        # Check record counts
        record_counts = {r["uid"]: r["record_count"] for r in results}
        assert record_counts["result_20251105_120000"] == 3
        assert record_counts["result_20251105_130000"] == 5
        assert record_counts["result_20251105_140000"] == 2

    def test_list_history_sorted_by_time(self, history_service, create_test_result):
        """Test that results are sorted by created time (desc)"""
        # Create results with different timestamps
        create_test_result("result_20251105_100000")
        create_test_result("result_20251105_140000")
        create_test_result("result_20251105_120000")

        results = history_service.list_history()

        # Should be sorted desc by created_at
        assert results[0]["uid"] == "result_20251105_140000"
        assert results[1]["uid"] == "result_20251105_120000"
        assert results[2]["uid"] == "result_20251105_100000"

    def test_list_history_corrupted_json(self, history_service):
        """Test listing history with corrupted JSON file"""
        # Create corrupted JSON
        json_path = os.path.join(history_service.json_dir, "corrupted.json")
        Path(json_path).write_text("{ invalid json")

        # Should skip corrupted file
        results = history_service.list_history()
        assert len(results) == 0

    # ==================== Get Result Tests ====================

    def test_get_result_success(self, history_service, create_test_result):
        """Test getting a specific result"""
        uid = create_test_result("result_20251105_120000", 3)

        result = history_service.get_result(uid)

        assert result["file"] == "test.xlsx"
        assert result["analysisTime"] == "2025-11-05 12:00:00"
        assert len(result["data"]) == 3

    def test_get_result_not_found(self, history_service):
        """Test getting non-existent result"""
        with pytest.raises(ValidationError) as exc_info:
            history_service.get_result("result_20251105_999999")

        assert exc_info.value.status_code == 404
        assert "找不到結果" in str(exc_info.value.message)

    # ==================== Delete Operations Tests ====================

    def test_delete_result_success(self, history_service, create_test_result):
        """Test deleting a result"""
        uid = create_test_result("result_20251105_120000")

        result = history_service.delete_result(uid)

        assert result["status"] == "success"
        assert len(result["deleted_files"]) >= 2  # At least JSON + Excel

        # Verify files are deleted
        json_path = os.path.join(history_service.json_dir, f"{uid}.json")
        assert not os.path.exists(json_path)

    def test_delete_result_not_found(self, history_service):
        """Test deleting non-existent result"""
        with pytest.raises(ValidationError) as exc_info:
            history_service.delete_result("result_20251105_999999")

        assert exc_info.value.status_code == 404
        assert "找不到結果" in str(exc_info.value.message)

    def test_delete_result_with_clustered(self, history_service, create_test_result):
        """Test deleting result with clustered file"""
        uid = create_test_result("result_20251105_120000")

        # Create clustered file
        clustered_path = os.path.join(
            history_service.clustered_dir,
            f"{uid}_Clustered.xlsx"
        )
        Path(clustered_path).write_text("dummy clustered content")

        result = history_service.delete_result(uid)

        assert result["status"] == "success"
        # Should delete JSON + Unclustered + Clustered + Original = 4 files
        assert len(result["deleted_files"]) == 4

    def test_clear_all_history(self, history_service, create_test_result):
        """Test clearing all history"""
        # Create multiple results
        create_test_result("result_20251105_120000")
        create_test_result("result_20251105_130000")
        create_test_result("result_20251105_140000")

        result = history_service.clear_all_history()

        assert result["status"] == "success"
        assert result["deleted_count"] > 0

        # Verify all files are deleted
        json_files = os.listdir(history_service.json_dir)
        json_files = [f for f in json_files if f.endswith('.json')]
        assert len(json_files) == 0

    # ==================== File Path Retrieval Tests ====================

    def test_get_result_file_path_success(self, history_service, create_test_result):
        """Test getting result file path"""
        uid = create_test_result("result_20251105_120000")

        file_path = history_service.get_result_file_path(uid)

        assert os.path.exists(file_path)
        assert file_path.endswith("_Unclustered.xlsx")

    def test_get_result_file_path_not_found(self, history_service):
        """Test getting non-existent result file path"""
        with pytest.raises(ValidationError) as exc_info:
            history_service.get_result_file_path("result_20251105_999999")

        assert exc_info.value.status_code == 404
        assert "找不到結果檔案" in str(exc_info.value.message)

    def test_get_json_file_path_success(self, history_service, create_test_result):
        """Test getting JSON file path"""
        uid = create_test_result("result_20251105_120000")

        file_path = history_service.get_json_file_path(uid)

        assert os.path.exists(file_path)
        assert file_path.endswith(".json")

    def test_get_json_file_path_not_found(self, history_service):
        """Test getting non-existent JSON file path"""
        with pytest.raises(ValidationError) as exc_info:
            history_service.get_json_file_path("result_20251105_999999")

        assert exc_info.value.status_code == 404
        assert "找不到 JSON 檔案" in str(exc_info.value.message)

    def test_get_original_file_path_success(self, history_service, create_test_result):
        """Test getting original file path"""
        uid = create_test_result("result_20251105_120000")

        file_path = history_service.get_original_file_path(uid)

        assert os.path.exists(file_path)
        assert "original_" in file_path

    def test_get_original_file_path_not_found(self, history_service):
        """Test getting non-existent original file path"""
        with pytest.raises(ValidationError) as exc_info:
            history_service.get_original_file_path("result_20251105_999999")

        assert exc_info.value.status_code == 404
        assert "找不到原始檔案" in str(exc_info.value.message)

    # ==================== Pagination Tests ====================

    def test_get_all_results_pagination(self, history_service, create_test_result):
        """Test pagination of results"""
        # Create 10 results
        for i in range(10):
            create_test_result(f"result_2025110{i}_120000", i + 1)

        # Get first page
        result = history_service.get_all_results(page=1, per_page=3)

        assert result["page"] == 1
        assert result["per_page"] == 3
        assert result["total"] == 10
        assert len(result["results"]) == 3

        # Get second page
        result = history_service.get_all_results(page=2, per_page=3)

        assert result["page"] == 2
        assert len(result["results"]) == 3

        # Get last page
        result = history_service.get_all_results(page=4, per_page=3)

        assert result["page"] == 4
        assert len(result["results"]) == 1  # Only 1 result on last page

    def test_get_all_results_default_pagination(self, history_service, create_test_result):
        """Test default pagination parameters"""
        # Create 5 results
        for i in range(5):
            create_test_result(f"result_2025110{i}_120000")

        result = history_service.get_all_results()

        assert result["page"] == 1
        assert result["per_page"] == 100
        assert result["total"] == 5
        assert len(result["results"]) == 5

    def test_get_all_results_empty(self, history_service):
        """Test pagination with no results"""
        result = history_service.get_all_results()

        assert result["page"] == 1
        assert result["per_page"] == 100
        assert result["total"] == 0
        assert len(result["results"]) == 0

    # ==================== Download Methods Tests ====================

    def test_download_result(self, history_service, create_test_result):
        """Test download_result returns FileDownload object"""
        from core import FileDownload

        uid = create_test_result("result_20251105_120000")

        file_info = history_service.download_result(uid)

        assert isinstance(file_info, FileDownload)
        assert file_info.filename == f"{uid}_Unclustered.xlsx"
        assert file_info.as_attachment is True
        assert "spreadsheet" in file_info.mimetype.lower()

    def test_download_json(self, history_service, create_test_result):
        """Test download_json returns FileDownload object"""
        from core import FileDownload

        uid = create_test_result("result_20251105_120000")

        file_info = history_service.download_json(uid)

        assert isinstance(file_info, FileDownload)
        assert file_info.filename == f"{uid}.json"
        assert file_info.mimetype == "application/json"

    def test_download_original(self, history_service, create_test_result):
        """Test download_original returns FileDownload object"""
        from core import FileDownload

        uid = create_test_result("result_20251105_120000")

        file_info = history_service.download_original(uid)

        assert isinstance(file_info, FileDownload)
        assert "original_" in file_info.filename
        assert file_info.as_attachment is True
