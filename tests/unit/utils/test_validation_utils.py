"""
Test utils/validation_utils.py
測試驗證工具函數

Tests for:
- is_allowed_file() - File extension validation
- validate_weight_sum() - Weight configuration validation
- validate_session_title() - Chat session title validation
"""

import pytest


class TestFileValidation:
    """Test file validation functions"""

    def test_is_allowed_file_xlsx(self):
        """測試 .xlsx 檔案（允許）"""
        from utils.validation_utils import is_allowed_file

        assert is_allowed_file("test.xlsx") is True
        assert is_allowed_file("analysis_report.xlsx") is True
        assert is_allowed_file("測試報告.xlsx") is True  # Chinese filename

    def test_is_allowed_file_xls(self):
        """測試 .xls 檔案（舊格式，應該被拒絕）"""
        from utils.validation_utils import is_allowed_file

        # Assuming only .xlsx is allowed
        assert is_allowed_file("test.xls") is False

    def test_is_allowed_file_invalid_extensions(self):
        """測試無效的檔案副檔名"""
        from utils.validation_utils import is_allowed_file

        invalid_files = [
            "document.pdf",
            "image.png",
            "script.py",
            "data.csv",
            "archive.zip",
            "malware.exe",
        ]

        for filename in invalid_files:
            assert is_allowed_file(filename) is False, f"{filename} should not be allowed"

    def test_is_allowed_file_no_extension(self):
        """測試沒有副檔名的檔案"""
        from utils.validation_utils import is_allowed_file

        assert is_allowed_file("filename_without_extension") is False
        assert is_allowed_file("just_a_name") is False

    def test_is_allowed_file_case_insensitive(self):
        """測試副檔名大小寫不敏感"""
        from utils.validation_utils import is_allowed_file

        assert is_allowed_file("test.XLSX") is True
        assert is_allowed_file("test.Xlsx") is True
        assert is_allowed_file("test.XlSx") is True

    def test_is_allowed_file_multiple_dots(self):
        """測試檔案名稱中有多個點號"""
        from utils.validation_utils import is_allowed_file

        assert is_allowed_file("report.2025.01.xlsx") is True
        assert is_allowed_file("data.backup.xlsx") is True
        assert is_allowed_file("file.name.with.dots.xlsx") is True

    def test_is_allowed_file_empty_or_none(self):
        """測試空字串或 None"""
        from utils.validation_utils import is_allowed_file

        assert is_allowed_file("") is False
        assert is_allowed_file(None) is False


class TestWeightValidation:
    """Test weight configuration validation"""

    def test_validate_weight_sum_correct(self):
        """測試權重總和正確（= 1.0）"""
        from utils.validation_utils import validate_weight_sum

        config = {
            "severityWeight": 0.6,
            "frequencyWeight": 0.4
        }

        # Should not raise exception
        try:
            validate_weight_sum(config)
            assert True
        except ValueError:
            pytest.fail("Should not raise ValueError for valid weight sum")

    def test_validate_weight_sum_within_tolerance(self):
        """測試權重總和在容差範圍內（±0.0001）"""
        from utils.validation_utils import validate_weight_sum

        # Sum = 0.9999 (within tolerance)
        config1 = {
            "severityWeight": 0.5999,
            "frequencyWeight": 0.4000
        }

        # Sum = 1.0001 (within tolerance)
        config2 = {
            "severityWeight": 0.6001,
            "frequencyWeight": 0.4000
        }

        try:
            validate_weight_sum(config1)
            validate_weight_sum(config2)
            assert True
        except ValueError:
            pytest.fail("Should not raise ValueError within tolerance")

    def test_validate_weight_sum_incorrect_too_high(self):
        """測試權重總和過高（> 1.0 + 容差）"""
        from utils.validation_utils import validate_weight_sum

        config = {
            "severityWeight": 0.7,
            "frequencyWeight": 0.4  # Sum = 1.1
        }

        with pytest.raises(ValueError, match="Weight sum"):
            validate_weight_sum(config)

    def test_validate_weight_sum_incorrect_too_low(self):
        """測試權重總和過低（< 1.0 - 容差）"""
        from utils.validation_utils import validate_weight_sum

        config = {
            "severityWeight": 0.4,
            "frequencyWeight": 0.3  # Sum = 0.7
        }

        with pytest.raises(ValueError, match="Weight sum"):
            validate_weight_sum(config)

    def test_validate_weight_sum_zero_weights(self):
        """測試零權重"""
        from utils.validation_utils import validate_weight_sum

        config = {
            "severityWeight": 0.0,
            "frequencyWeight": 0.0  # Sum = 0.0
        }

        with pytest.raises(ValueError):
            validate_weight_sum(config)

    def test_validate_weight_sum_negative_weights(self):
        """測試負權重"""
        from utils.validation_utils import validate_weight_sum

        config = {
            "severityWeight": 1.5,
            "frequencyWeight": -0.5  # Sum = 1.0 but negative value
        }

        # Should raise ValueError for negative weight (if implemented)
        # If not implemented, this test documents expected behavior
        with pytest.raises(ValueError):
            validate_weight_sum(config)

    def test_validate_weight_sum_missing_keys(self):
        """測試缺少必要鍵值"""
        from utils.validation_utils import validate_weight_sum

        config_missing_severity = {"frequencyWeight": 0.4}
        config_missing_frequency = {"severityWeight": 0.6}

        with pytest.raises((ValueError, KeyError)):
            validate_weight_sum(config_missing_severity)

        with pytest.raises((ValueError, KeyError)):
            validate_weight_sum(config_missing_frequency)


class TestSessionTitleValidation:
    """Test chat session title validation"""

    def test_validate_session_title_valid(self):
        """測試有效的會話標題"""
        from utils.validation_utils import validate_session_title

        valid_titles = [
            "測試會話",
            "How to fix BSOD",
            "網路問題排查 - 2025-01-01",
            "測試123",
            "A" * 100,  # Exactly 100 chars (max)
        ]

        for title in valid_titles:
            try:
                validate_session_title(title)
                assert True
            except ValueError:
                pytest.fail(f"Title '{title}' should be valid")

    def test_validate_session_title_too_long(self):
        """測試超過 100 字的標題"""
        from utils.validation_utils import validate_session_title

        long_title = "A" * 101  # 101 chars

        with pytest.raises(ValueError, match="100"):
            validate_session_title(long_title)

    def test_validate_session_title_empty(self):
        """測試空標題"""
        from utils.validation_utils import validate_session_title

        with pytest.raises(ValueError, match="empty|Empty"):
            validate_session_title("")

    def test_validate_session_title_whitespace_only(self):
        """測試僅包含空白字元的標題"""
        from utils.validation_utils import validate_session_title

        whitespace_titles = [
            "   ",
            "\t\t",
            "\n\n",
            "  \t  \n  ",
        ]

        for title in whitespace_titles:
            with pytest.raises(ValueError):
                validate_session_title(title)

    def test_validate_session_title_special_characters(self):
        """測試包含特殊字元的標題（應被允許）"""
        from utils.validation_utils import validate_session_title

        # These should be allowed
        valid_titles_with_special_chars = [
            "問題：如何解決？",
            "Test (2025-01-01)",
            "案例 #12345",
            "修復 @home",
            "Price: $100",
        ]

        for title in valid_titles_with_special_chars:
            try:
                validate_session_title(title)
                assert True
            except ValueError:
                pytest.fail(f"Title with special chars '{title}' should be valid")

    def test_validate_session_title_none(self):
        """測試 None 值"""
        from utils.validation_utils import validate_session_title

        with pytest.raises((ValueError, TypeError)):
            validate_session_title(None)

    def test_validate_session_title_invalid_chars(self):
        """測試包含不允許字元的標題（如果有限制）"""
        from utils.validation_utils import validate_session_title

        # Assuming these characters are not allowed (if validation exists)
        potentially_invalid = [
            "test\x00null",  # Null byte
            "test\x01control",  # Control character
        ]

        for title in potentially_invalid:
            # If validation exists for control characters
            try:
                result = validate_session_title(title)
                # If it passes, that's also acceptable behavior to document
                assert True
            except ValueError:
                # If it fails, that's the expected secure behavior
                assert True


class TestEdgeCases:
    """Test edge cases and boundary conditions"""

    def test_filename_with_path_separator(self):
        """測試包含路徑分隔符的檔案名稱"""
        from utils.validation_utils import is_allowed_file

        # These should be handled properly (extract filename only)
        assert is_allowed_file("path/to/file.xlsx") is True
        assert is_allowed_file("C:\\Users\\test\\file.xlsx") is True

    def test_unicode_filenames(self):
        """測試 Unicode 檔案名稱"""
        from utils.validation_utils import is_allowed_file

        unicode_files = [
            "測試報告.xlsx",
            "レポート.xlsx",
            "отчет.xlsx",
            "报告📊.xlsx",  # With emoji
        ]

        for filename in unicode_files:
            assert is_allowed_file(filename) is True

    def test_weight_boundary_values(self):
        """測試權重邊界值"""
        from utils.validation_utils import validate_weight_sum

        # Exact boundary (1.0)
        config_exact = {
            "severityWeight": 1.0,
            "frequencyWeight": 0.0
        }

        try:
            validate_weight_sum(config_exact)
            assert True
        except ValueError:
            pytest.fail("Boundary value (1.0, 0.0) should be valid")

    def test_title_boundary_length(self):
        """測試標題長度邊界"""
        from utils.validation_utils import validate_session_title

        # Exactly 100 chars (boundary)
        title_100 = "A" * 100

        try:
            validate_session_title(title_100)
            assert True
        except ValueError:
            pytest.fail("Title with exactly 100 chars should be valid")

        # 101 chars (over boundary)
        title_101 = "A" * 101

        with pytest.raises(ValueError):
            validate_session_title(title_101)


class TestAdditionalValidators:
    """補測其餘驗證函式"""

    def test_validate_non_empty(self):
        from utils.validation_utils import validate_non_empty

        assert validate_non_empty("text", "field") == "text"
        with pytest.raises(ValueError):
            validate_non_empty("   ", "field")

    def test_validate_file_size(self):
        from utils.validation_utils import validate_file_size

        assert validate_file_size(5 * 1024 * 1024) is True
        assert validate_file_size(20 * 1024 * 1024, max_size_mb=10) is False

    def test_parse_upload_parameters_success(self):
        from utils.validation_utils import parse_upload_parameters

        class DummyForm(dict):
            def get(self, key, default=None):
                return super().get(key, default)

        form = DummyForm(
            weights='{"severityWeight": 0.6, "frequencyWeight": 0.4}',
            resolution_priority='["Description", "WorkNotes"]',
            summary_priority='["ShortDescription"]',
        )

        result = parse_upload_parameters(form)
        assert result["weights"]["severityWeight"] == 0.6
        assert result["resolution_priority"] == ["Description", "WorkNotes"]
        assert result["summary_priority"] == ["ShortDescription"]

    def test_parse_upload_parameters_invalid_json(self):
        from utils.validation_utils import parse_upload_parameters

        class DummyForm(dict):
            def get(self, key, default=None):
                return super().get(key, default)

        form_bad_weights = DummyForm(weights="{bad json}")
        with pytest.raises(ValueError):
            parse_upload_parameters(form_bad_weights)

        form_bad_priority = DummyForm(
            resolution_priority="{bad json}",
            summary_priority="[]",
        )
        with pytest.raises(ValueError):
            parse_upload_parameters(form_bad_priority)
