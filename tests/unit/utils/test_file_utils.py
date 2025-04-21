"""
Unit Tests for File Utils
文件工具单元测试

Tests:
- Cross-platform file opening
- Path validation
- Security checks
"""

import pytest
import os
import platform
from pathlib import Path
from unittest.mock import patch, MagicMock

from utils.file_utils import open_file, validate_file_in_directory


class TestFileUtils:
    """File utilities unit tests"""

    # ==================== open_file Tests ====================

    def test_open_file_not_found(self):
        """Test opening non-existent file raises FileNotFoundError"""
        with pytest.raises(FileNotFoundError):
            open_file("/nonexistent/file.xlsx")

    def test_open_file_directory_raises_error(self, tmp_path):
        """Test opening a directory raises OSError"""
        # Create a directory
        test_dir = tmp_path / "test_dir"
        test_dir.mkdir()

        with pytest.raises(OSError) as exc_info:
            open_file(str(test_dir))

        assert "not a file" in str(exc_info.value)

    @patch('platform.system')
    @patch('os.startfile', create=True)  # create=True allows mocking non-existent attribute
    def test_open_file_windows(self, mock_startfile, mock_system, tmp_path):
        """Test opening file on Windows"""
        mock_system.return_value = "Windows"

        # Create test file
        test_file = tmp_path / "test.xlsx"
        test_file.write_text("dummy content")

        result = open_file(str(test_file))

        mock_startfile.assert_called_once_with(str(test_file))
        assert result["status"] == "success"
        assert result["platform"] == "Windows"
        assert "已開啟" in result["message"]

    @patch('platform.system')
    @patch('subprocess.run')
    def test_open_file_macos(self, mock_run, mock_system, tmp_path):
        """Test opening file on macOS"""
        mock_system.return_value = "Darwin"
        mock_run.return_value = MagicMock(returncode=0)

        # Create test file
        test_file = tmp_path / "test.xlsx"
        test_file.write_text("dummy content")

        result = open_file(str(test_file))

        mock_run.assert_called_once_with(['open', str(test_file)], check=True)
        assert result["status"] == "success"
        assert result["platform"] == "macOS"

    @patch('platform.system')
    @patch('subprocess.run')
    def test_open_file_linux(self, mock_run, mock_system, tmp_path):
        """Test opening file on Linux"""
        mock_system.return_value = "Linux"
        mock_run.return_value = MagicMock(returncode=0)

        # Create test file
        test_file = tmp_path / "test.xlsx"
        test_file.write_text("dummy content")

        result = open_file(str(test_file))

        mock_run.assert_called_once_with(['xdg-open', str(test_file)], check=True)
        assert result["status"] == "success"
        assert result["platform"] == "Linux"

    @patch('platform.system')
    def test_open_file_unsupported_platform(self, mock_system, tmp_path):
        """Test opening file on unsupported platform raises OSError"""
        mock_system.return_value = "UnknownOS"

        # Create test file
        test_file = tmp_path / "test.xlsx"
        test_file.write_text("dummy content")

        with pytest.raises(OSError) as exc_info:
            open_file(str(test_file))

        assert "Unsupported platform" in str(exc_info.value)

    # ==================== validate_file_in_directory Tests ====================

    def test_validate_file_in_directory_valid(self, tmp_path):
        """Test validating file in allowed directory"""
        # Create test directory and file
        test_dir = tmp_path / "allowed"
        test_dir.mkdir()
        test_file = test_dir / "test.xlsx"
        test_file.write_text("content")

        result = validate_file_in_directory(str(test_file), str(test_dir))

        assert result is True

    def test_validate_file_in_directory_path_traversal(self, tmp_path):
        """Test path traversal attack is blocked"""
        # Create test directories
        allowed_dir = tmp_path / "allowed"
        allowed_dir.mkdir()
        forbidden_dir = tmp_path / "forbidden"
        forbidden_dir.mkdir()

        # Try to access file outside allowed directory using path traversal
        malicious_path = str(allowed_dir / ".." / "forbidden" / "secret.txt")

        result = validate_file_in_directory(malicious_path, str(allowed_dir))

        assert result is False

    def test_validate_file_in_directory_subdirectory(self, tmp_path):
        """Test file in subdirectory is allowed"""
        # Create nested structure
        test_dir = tmp_path / "data"
        test_dir.mkdir()
        sub_dir = test_dir / "subfolder"
        sub_dir.mkdir()
        test_file = sub_dir / "file.xlsx"
        test_file.write_text("content")

        result = validate_file_in_directory(str(test_file), str(test_dir))

        assert result is True

    def test_validate_file_in_directory_outside(self, tmp_path):
        """Test file outside allowed directory is blocked"""
        allowed_dir = tmp_path / "allowed"
        allowed_dir.mkdir()
        outside_dir = tmp_path / "outside"
        outside_dir.mkdir()
        outside_file = outside_dir / "file.xlsx"
        outside_file.write_text("content")

        result = validate_file_in_directory(str(outside_file), str(allowed_dir))

        assert result is False
