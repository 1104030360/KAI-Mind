"""
Test utils/cluster_utils.py
測試分群分析工具

Tests for:
- clean_filename() - Remove invalid filename characters
- append_cluster_progress() - Update clustering progress
- apply_excel_formatting_cluster() - Apply cluster Excel formatting
- apply_excel_formatting_summary() - Apply summary Excel formatting
"""

import pytest
import json
from pathlib import Path


class TestCleanFilename:
    """Test clean_filename() function"""

    def test_clean_filename_no_invalid_chars(self):
        """測試無無效字元的檔名"""
        from utils.cluster_utils import clean_filename

        result = clean_filename("normal_filename")

        assert result == "normal_filename"

    def test_clean_filename_windows_invalid_chars(self):
        """測試 Windows 無效字元被替換"""
        from utils.cluster_utils import clean_filename

        # Test all Windows invalid characters: < > : " / \ | ? *
        result = clean_filename("file<>:\"/\\|?*name")

        # All invalid chars should be replaced with underscore
        assert "<" not in result
        assert ">" not in result
        assert ":" not in result
        assert '"' not in result
        assert "/" not in result
        assert "\\" not in result
        assert "|" not in result
        assert "?" not in result
        assert "*" not in result
        assert "file" in result
        assert "name" in result

    def test_clean_filename_strips_whitespace(self):
        """測試去除前後空白"""
        from utils.cluster_utils import clean_filename

        result = clean_filename("  filename  ")

        assert result == "filename"

    def test_clean_filename_unicode(self):
        """測試 Unicode 字元保留"""
        from utils.cluster_utils import clean_filename

        result = clean_filename("測試檔案名稱")

        assert result == "測試檔案名稱"

    def test_clean_filename_mixed(self):
        """測試混合情況"""
        from utils.cluster_utils import clean_filename

        result = clean_filename("測試/檔案:2025.xlsx")

        assert "/" not in result
        assert ":" not in result
        assert "測試" in result
        assert "檔案" in result
        assert "2025" in result


class TestAppendClusterProgress:
    """Test append_cluster_progress() function"""

    def test_append_cluster_progress_creates_file(self, tmp_path, monkeypatch):
        """測試創建進度檔案"""
        from utils.cluster_utils import append_cluster_progress

        # Change to tmp directory
        import os
        os.chdir(tmp_path)

        append_cluster_progress("處理中", 50, 100)

        progress_file = tmp_path / "cluster_progress.json"
        assert progress_file.exists()

    def test_append_cluster_progress_correct_content(self, tmp_path, monkeypatch):
        """測試寫入正確內容"""
        from utils.cluster_utils import append_cluster_progress

        import os
        os.chdir(tmp_path)

        append_cluster_progress("正在分析第10筆", 10, 50)

        progress_file = tmp_path / "cluster_progress.json"
        content = json.loads(progress_file.read_text(encoding='utf-8'))

        assert content["progress"] == 10
        assert content["total"] == 50
        assert content["status"] == "正在分析第10筆"

    def test_append_cluster_progress_unicode(self, tmp_path, monkeypatch):
        """測試 Unicode 訊息"""
        from utils.cluster_utils import append_cluster_progress

        import os
        os.chdir(tmp_path)

        append_cluster_progress("正在處理工單分析📊", 25, 100)

        progress_file = tmp_path / "cluster_progress.json"
        content = json.loads(progress_file.read_text(encoding='utf-8'))

        assert content["status"] == "正在處理工單分析📊"


class TestApplyExcelFormattingCluster:
    """Test apply_excel_formatting_cluster() function"""

    def test_formatting_requires_openpyxl(self):
        """測試需要 openpyxl"""
        try:
            from openpyxl import Workbook
            assert True
        except ImportError:
            pytest.skip("openpyxl not installed")

    def test_apply_excel_formatting_cluster_basic(self, tmp_path):
        """測試基本格式化功能"""
        try:
            from openpyxl import Workbook
            from utils.cluster_utils import apply_excel_formatting_cluster

            # Create test Excel file
            test_file = tmp_path / "test.xlsx"
            wb = Workbook()
            ws = wb.active
            ws.title = "ClusterDetails"

            # Add test data with analysisTime
            ws['A1'] = 'id'
            ws['B1'] = 'text'
            ws['C1'] = 'analysisTime'
            ws['A2'] = 'INC001'
            ws['B2'] = '測試'
            ws['C2'] = '2025-01-01 10:00:00'

            wb.save(str(test_file))
            wb.close()

            # Apply formatting
            apply_excel_formatting_cluster(str(test_file), sheet_name="ClusterDetails")

            # Should not raise error
            assert test_file.exists()

        except ImportError:
            pytest.skip("openpyxl not available")


class TestApplyExcelFormattingSummary:
    """Test apply_excel_formatting_summary() function"""

    def test_apply_excel_formatting_summary_basic(self, tmp_path):
        """測試 Summary 格式化"""
        try:
            from openpyxl import Workbook
            from utils.cluster_utils import apply_excel_formatting_summary

            test_file = tmp_path / "test.xlsx"
            wb = Workbook()
            ws = wb.active
            ws.title = "Summary"

            # Add test data
            ws['A1'] = 'Cluster'
            ws['B1'] = 'Count'
            ws['A2'] = 'Cluster 1'
            ws['B2'] = 10

            wb.save(str(test_file))
            wb.close()

            # Apply formatting
            apply_excel_formatting_summary(str(test_file), sheet_name="Summary")

            assert test_file.exists()

        except ImportError:
            pytest.skip("openpyxl not available")


class TestEdgeCases:
    """Test edge cases"""

    def test_clean_filename_empty_string(self):
        """測試空字串"""
        from utils.cluster_utils import clean_filename

        result = clean_filename("")

        assert result == ""

    def test_clean_filename_only_invalid_chars(self):
        """測試僅包含無效字元"""
        from utils.cluster_utils import clean_filename

        result = clean_filename("<>:\"/\\|?*")

        # Should be all underscores
        assert all(c == "_" for c in result)

    def test_append_cluster_progress_zero_values(self, tmp_path):
        """測試零值"""
        from utils.cluster_utils import append_cluster_progress

        import os
        os.chdir(tmp_path)

        append_cluster_progress("開始", 0, 0)

        progress_file = tmp_path / "cluster_progress.json"
        content = json.loads(progress_file.read_text(encoding='utf-8'))

        assert content["progress"] == 0
        assert content["total"] == 0
