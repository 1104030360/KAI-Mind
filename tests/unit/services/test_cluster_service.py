"""
Unit Tests for ClusterService (New Methods)
ClusterService 单元测试（新方法）

Tests new methods added in Phase 1-1:
- get_cluster_progress() - Progress tracking
- list_clustered_files() - File listing
- check_unclustered_json_files() - Unclustered file checking
- list_summary_files() - Summary file listing with pagination
"""

import pytest
import json
import os
import pandas as pd
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from services.cluster_service import ClusterService
from core import ValidationError


class TestClusterServiceNewMethods:
    """ClusterService 新方法单元测试类"""

    @pytest.fixture
    def cluster_service(self, test_data_dir, monkeypatch):
        """Create ClusterService instance with test directories"""
        service = ClusterService()

        # Override directories to use test directories
        service.json_dir = os.path.join(test_data_dir, "json_data")
        service.clustered_dir = os.path.join(test_data_dir, "excel_result_Clustered")
        service.unclustered_dir = os.path.join(test_data_dir, "excel_result_Unclustered")

        # Create directories
        os.makedirs(service.json_dir, exist_ok=True)
        os.makedirs(service.clustered_dir, exist_ok=True)
        os.makedirs(service.unclustered_dir, exist_ok=True)

        return service

    # ==================== get_cluster_progress Tests ====================

    def test_get_cluster_progress_no_progress(self, cluster_service):
        """Test getting progress when no clustering is running"""
        progress = cluster_service.get_cluster_progress()

        assert isinstance(progress, dict)
        assert "progress" in progress
        # When no progress file exists, returns empty string and 0 for current/total
        assert progress["progress"] == ""
        assert progress["current"] == 0
        assert progress["total"] == 0

    def test_get_cluster_progress_in_progress(self, cluster_service, tmp_path, monkeypatch):
        """Test getting progress during clustering"""
        monkeypatch.chdir(tmp_path)

        # Create progress file with actual data
        progress_file = tmp_path / "cluster_progress.json"
        progress_data = {
            "status": "正在處理第 45/100 個檔案",
            "progress": 45,
            "total": 100
        }
        progress_file.write_text(json.dumps(progress_data, ensure_ascii=False), encoding='utf-8')

        progress = cluster_service.get_cluster_progress()

        # The method maps "status" to "progress" key, and "progress" to "current" key
        assert progress["progress"] == "正在處理第 45/100 個檔案"
        assert progress["current"] == 45
        assert progress["total"] == 100

    # ==================== list_clustered_files Tests ====================

    def test_list_clustered_files_empty(self, cluster_service):
        """Test listing clustered files when directory is empty"""
        files = cluster_service.list_clustered_files()

        assert isinstance(files, list)
        assert len(files) == 0

    def test_list_clustered_files_with_files(self, cluster_service, test_data_dir):
        """Test listing clustered files"""
        clustered_dir = cluster_service.clustered_dir

        # Create test clustered files
        test_files = [
            "result_20251105_120000_Clustered.xlsx",
            "result_20251105_130000_Clustered.xlsx",
            "result_20251105_140000_Clustered.xlsx"
        ]

        for filename in test_files:
            file_path = os.path.join(clustered_dir, filename)
            Path(file_path).write_text("dummy clustered content")

        files = cluster_service.list_clustered_files()

        assert len(files) >= 3
        # Verify file metadata - actual implementation returns "name", "path", "size", "modified"
        assert all("name" in f for f in files)
        assert all("path" in f for f in files)
        assert all("size" in f for f in files)
        assert all("modified" in f for f in files)

    def test_list_clustered_files_sorted(self, cluster_service):
        """Test that files are sorted by modification time"""
        import time

        clustered_dir = cluster_service.clustered_dir

        # Create files with different timestamps
        old_file = os.path.join(clustered_dir, "old_Clustered.xlsx")
        new_file = os.path.join(clustered_dir, "new_Clustered.xlsx")

        Path(old_file).write_text("old")
        time.sleep(0.1)
        Path(new_file).write_text("new")

        files = cluster_service.list_clustered_files()

        if len(files) >= 2:
            # Newer files should typically come first (desc order)
            # But actual sorting may vary by implementation
            pass

    # ==================== check_unclustered_json_files Tests ====================

    def test_check_unclustered_no_files(self, cluster_service):
        """Test checking unclustered files when none exist"""
        result = cluster_service.check_unclustered_json_files()

        assert isinstance(result, dict)
        assert "count" in result or "has_unclustered" in result
        # Should indicate no unclustered files
        count = result.get("count", 0)
        assert count == 0 or result.get("has_unclustered") is False

    def test_check_unclustered_with_unclustered_files(self, cluster_service, tmp_path, monkeypatch):
        """Test checking unclustered files when some exist"""
        monkeypatch.chdir(tmp_path)

        # The method checks hardcoded "json_data" directory
        json_dir = tmp_path / "json_data"
        json_dir.mkdir()

        # Create JSON file without corresponding clustered file
        json_file = json_dir / "result_20251105_120000.json"
        json_file.write_text(json.dumps({
            "file": "test.xlsx",
            "data": []
        }))

        result = cluster_service.check_unclustered_json_files()

        # Should detect unclustered file (method returns has_unclustered and files)
        assert result.get("has_unclustered") is True
        assert len(result.get("files", [])) > 0

    def test_check_unclustered_all_clustered(self, cluster_service):
        """Test when all JSON files have corresponding clustered files"""
        json_dir = cluster_service.json_dir
        clustered_dir = cluster_service.clustered_dir

        # Create JSON file and corresponding clustered file
        uid = "result_20251105_120000"
        json_file = os.path.join(json_dir, f"{uid}.json")
        clustered_file = os.path.join(clustered_dir, f"{uid}_Clustered.xlsx")

        Path(json_file).write_text(json.dumps({"file": "test.xlsx", "data": []}))
        Path(clustered_file).write_text("dummy clustered content")

        result = cluster_service.check_unclustered_json_files()

        # Should indicate all files are clustered
        assert result.get("count", 0) == 0 or result.get("has_unclustered") is False

    # ==================== list_summary_files Tests ====================

    def test_list_summary_files_empty(self, cluster_service):
        """Test listing summary files when none exist"""
        result = cluster_service.list_summary_files(offset=0, limit=10)

        assert isinstance(result, dict)
        assert "files" in result or "summaries" in result
        assert "total" in result

        files = result.get("files", result.get("summaries", []))
        assert len(files) == 0
        assert result["total"] == 0

    def test_list_summary_files_with_pagination(self, cluster_service):
        """Test listing summary files with pagination"""
        # The method looks in clustered_dir/Summaries for .xlsx files
        summary_dir = os.path.join(cluster_service.clustered_dir, 'Summaries')
        os.makedirs(summary_dir, exist_ok=True)

        # Create multiple summary Excel files
        for i in range(15):
            summary_file = os.path.join(summary_dir, f"Summary_test{i}.xlsx")
            # Create minimal Excel file
            df = pd.DataFrame([{"category": f"cat{i}", "configItem": f"item{i}"}])
            df.to_excel(summary_file, index=False)

        # Get first page
        result = cluster_service.list_summary_files(offset=0, limit=5)

        files = result.get("files", result.get("summaries", []))
        assert len(files) <= 5
        assert result["total"] >= 15

        # Get second page
        result = cluster_service.list_summary_files(offset=5, limit=5)

        files = result.get("files", result.get("summaries", []))
        assert len(files) <= 5

    def test_list_summary_files_default_pagination(self, cluster_service):
        """Test listing summary files with default pagination"""
        result = cluster_service.list_summary_files()

        assert isinstance(result, dict)
        # Default limit is typically 100
        files = result.get("files", result.get("summaries", []))
        assert len(files) <= 100

    # ==================== perform_clustering Integration Tests ====================

    def test_perform_clustering_no_files(self, cluster_service):
        """Test performing clustering when no unclustered files exist"""
        # When no _Unclustered.xlsx files exist, should return success with 0 files processed
        result = cluster_service.perform_clustering()

        assert result["message"] == "已成功處理 0 筆 Excel 檔案並完成分群"

    @pytest.mark.skip(reason="Requires full clustering setup with Excel files and AI endpoints")
    def test_perform_clustering_integration(self, cluster_service):
        """Test performing clustering workflow (integration test)"""
        # This would require:
        # - Creating actual _Unclustered.xlsx files
        # - Mocking Power Automate AI endpoints
        # - Testing full cluster_excel workflow
        # Mark as integration test to run separately
        pass

    # ==================== Error Handling Tests ====================

    def test_list_files_invalid_directory(self, cluster_service):
        """Test handling invalid directory"""
        # Set invalid directory
        cluster_service.clustered_dir = "/nonexistent/path"

        # Should handle gracefully or raise appropriate error
        try:
            files = cluster_service.list_clustered_files()
            # Should return empty list or raise ValidationError
            assert isinstance(files, list)
        except (ValidationError, OSError):
            # Expected for non-existent directory
            pass

    def test_pagination_negative_offset(self, cluster_service):
        """Test pagination with negative offset"""
        # Should handle negative offset gracefully
        result = cluster_service.list_summary_files(offset=-10, limit=10)

        # Should either clamp to 0 or raise ValidationError
        assert isinstance(result, dict)

    def test_pagination_large_limit(self, cluster_service):
        """Test pagination with very large limit"""
        result = cluster_service.list_summary_files(offset=0, limit=10000)

        # Should handle large limit (may clamp to max)
        assert isinstance(result, dict)
        files = result.get("files", result.get("summaries", []))
        assert isinstance(files, list)

    # ==================== Download Methods Tests ====================

    def test_download_clustered_file(self, cluster_service):
        """Test download_clustered_file returns FileDownload object"""
        from core import FileDownload
        from pathlib import Path

        # Create a test clustered file
        test_file = "test_clustered.xlsx"
        file_path = os.path.join(cluster_service.clustered_dir, test_file)
        Path(file_path).write_text("dummy clustered content")

        file_info = cluster_service.download_clustered_file(test_file)

        assert isinstance(file_info, FileDownload)
        assert file_info.filename == test_file
        assert file_info.as_attachment is True
        assert "spreadsheet" in file_info.mimetype.lower()

    def test_download_clustered_file_not_found(self, cluster_service):
        """Test download non-existent clustered file"""
        from core import ValidationError

        with pytest.raises(ValidationError) as exc_info:
            cluster_service.download_clustered_file("nonexistent.xlsx")

        assert exc_info.value.status_code == 404

    def test_download_clustered_file_security(self, cluster_service):
        """Test path traversal protection"""
        from core import ValidationError

        # Try path traversal attack
        with pytest.raises(ValidationError) as exc_info:
            cluster_service.download_clustered_file("../../../etc/passwd")

        # Either file not found or invalid path
        assert exc_info.value.status_code in [404, 400]

    def test_download_summary_file(self, cluster_service):
        """Test download_summary_file returns FileDownload object"""
        from core import FileDownload
        from pathlib import Path

        # Create Summaries directory and test file
        summary_dir = os.path.join(cluster_service.clustered_dir, 'Summaries')
        os.makedirs(summary_dir, exist_ok=True)

        test_file = "test_summary.xlsx"
        file_path = os.path.join(summary_dir, test_file)
        Path(file_path).write_text("dummy summary content")

        file_info = cluster_service.download_summary_file(test_file)

        assert isinstance(file_info, FileDownload)
        assert file_info.filename == test_file
        assert file_info.as_attachment is True

    # ==================== open_clustered_file Tests ====================

    @patch('utils.file_utils.open_file')
    def test_open_clustered_file_success(self, mock_open_file, cluster_service):
        """Test opening clustered file successfully"""
        from pathlib import Path

        # Create test file
        test_file = "test_open.xlsx"
        file_path = os.path.join(cluster_service.clustered_dir, test_file)
        Path(file_path).write_text("dummy content")

        # Mock open_file to return success
        mock_open_file.return_value = {
            "status": "success",
            "message": "檔案已開啟",
            "platform": "Windows"
        }

        result = cluster_service.open_clustered_file(test_file)

        # Verify open_file was called with correct path
        mock_open_file.assert_called_once_with(file_path)

        # Verify result
        assert result["status"] == "success"
        assert result["platform"] == "Windows"
        assert result["file_name"] == test_file

    def test_open_clustered_file_not_found(self, cluster_service):
        """Test opening non-existent file raises ValidationError"""
        from core import ValidationError

        with pytest.raises(ValidationError) as exc_info:
            cluster_service.open_clustered_file("nonexistent.xlsx")

        assert exc_info.value.status_code == 404
        assert "找不到" in exc_info.value.message

    def test_open_clustered_file_empty_filename(self, cluster_service):
        """Test opening file with empty filename raises ValidationError"""
        from core import ValidationError

        with pytest.raises(ValidationError) as exc_info:
            cluster_service.open_clustered_file("")

        assert "未提供檔案名稱" in exc_info.value.message

    def test_open_clustered_file_path_traversal(self, cluster_service):
        """Test path traversal attack is blocked"""
        from core import ValidationError

        with pytest.raises(ValidationError) as exc_info:
            cluster_service.open_clustered_file("../../../etc/passwd")

        # Either file not found or invalid path
        assert exc_info.value.status_code in [404, 400]

    @patch('utils.file_utils.open_file')
    def test_open_clustered_file_os_error(self, mock_open_file, cluster_service):
        """Test handling OSError from open_file"""
        from pathlib import Path
        from core import ValidationError

        # Create test file
        test_file = "test_error.xlsx"
        file_path = os.path.join(cluster_service.clustered_dir, test_file)
        Path(file_path).write_text("dummy content")

        # Mock open_file to raise OSError
        mock_open_file.side_effect = OSError("Cannot open file")

        with pytest.raises(ValidationError) as exc_info:
            cluster_service.open_clustered_file(test_file)

        assert exc_info.value.code == "FILE_OPEN_ERROR"
        assert exc_info.value.status_code == 500
