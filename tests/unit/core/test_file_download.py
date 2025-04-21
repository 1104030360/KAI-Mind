"""
Unit Tests for FileDownload
FileDownload 数据类测试
"""

import pytest
from core import FileDownload


class TestFileDownload:
    """FileDownload 单元测试类"""

    def test_file_download_creation(self):
        """Test creating a FileDownload object"""
        file_info = FileDownload(
            path="/path/to/file.xlsx",
            filename="test.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True
        )

        assert file_info.path == "/path/to/file.xlsx"
        assert file_info.filename == "test.xlsx"
        assert file_info.mimetype == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        assert file_info.as_attachment is True

    def test_file_download_defaults(self):
        """Test FileDownload with default values"""
        file_info = FileDownload(
            path="/path/to/file.json",
            filename="data.json"
        )

        assert file_info.path == "/path/to/file.json"
        assert file_info.filename == "data.json"
        assert file_info.mimetype is None  # Default
        assert file_info.as_attachment is True  # Default

    def test_file_download_empty_path(self):
        """Test validation of empty path"""
        with pytest.raises(ValueError) as exc_info:
            FileDownload(path="", filename="test.xlsx")

        assert "path cannot be empty" in str(exc_info.value)

    def test_file_download_empty_filename(self):
        """Test validation of empty filename"""
        with pytest.raises(ValueError) as exc_info:
            FileDownload(path="/path/to/file", filename="")

        assert "Filename cannot be empty" in str(exc_info.value)

    def test_file_download_as_attachment_false(self):
        """Test FileDownload with as_attachment=False"""
        file_info = FileDownload(
            path="/path/to/file.pdf",
            filename="document.pdf",
            as_attachment=False
        )

        assert file_info.as_attachment is False
