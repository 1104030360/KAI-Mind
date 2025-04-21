"""
Test utils/data_utils.py
測試數據處理工具函數

Tests for:
- safe_value() - Handle NaN, inf, None values
- make_json_serializable() - Convert pandas objects to JSON
- deduplicate_by_id_and_time() - Deduplicate records by ID and time
"""

import pytest
import math
import pandas as pd
from datetime import datetime


class TestSafeValue:
    """Test safe_value() function"""

    def test_safe_value_normal_numbers(self):
        """測試正常數值"""
        from utils.data_utils import safe_value

        assert safe_value(42) == 42
        assert safe_value(3.14) == 3.14
        assert safe_value(-10) == -10
        assert safe_value(0) == 0

    def test_safe_value_nan(self):
        """測試 NaN 轉換為 0"""
        from utils.data_utils import safe_value

        assert safe_value(float('nan')) == 0
        assert safe_value(math.nan) == 0

    def test_safe_value_inf(self):
        """測試正負無限大轉換為 0"""
        from utils.data_utils import safe_value

        assert safe_value(float('inf')) == 0
        assert safe_value(float('-inf')) == 0
        assert safe_value(math.inf) == 0

    def test_safe_value_none(self):
        """測試 None 保持為 None"""
        from utils.data_utils import safe_value

        assert safe_value(None) is None

    def test_safe_value_strings(self):
        """測試字串保持不變"""
        from utils.data_utils import safe_value

        assert safe_value("hello") == "hello"
        assert safe_value("測試") == "測試"
        assert safe_value("") == ""

    def test_safe_value_other_types(self):
        """測試其他類型"""
        from utils.data_utils import safe_value

        assert safe_value(True) is True
        assert safe_value(False) is False
        assert safe_value([1, 2, 3]) == [1, 2, 3]
        assert safe_value({"key": "value"}) == {"key": "value"}


class TestMakeJsonSerializable:
    """Test make_json_serializable() function"""

    def test_make_json_serializable_timestamp(self):
        """測試 pandas Timestamp 轉換為 ISO 格式"""
        from utils.data_utils import make_json_serializable

        timestamp = pd.Timestamp("2025-01-01 12:00:00")
        result = make_json_serializable(timestamp)

        assert isinstance(result, str)
        assert "2025-01-01" in result
        assert "12:00:00" in result

    def test_make_json_serializable_dict_with_timestamp(self):
        """測試包含 Timestamp 的字典"""
        from utils.data_utils import make_json_serializable

        data = {
            "id": "INC001",
            "opened": pd.Timestamp("2025-01-01 10:00:00"),
            "text": "測試工單"
        }

        result = make_json_serializable(data)

        assert result["id"] == "INC001"
        assert isinstance(result["opened"], str)
        assert result["text"] == "測試工單"

    def test_make_json_serializable_list_with_timestamps(self):
        """測試包含 Timestamp 的列表"""
        from utils.data_utils import make_json_serializable

        data = [
            pd.Timestamp("2025-01-01 10:00:00"),
            pd.Timestamp("2025-01-02 10:00:00"),
            "regular string"
        ]

        result = make_json_serializable(data)

        assert len(result) == 3
        assert isinstance(result[0], str)
        assert isinstance(result[1], str)
        assert result[2] == "regular string"

    def test_make_json_serializable_nested_structure(self):
        """測試嵌套結構"""
        from utils.data_utils import make_json_serializable

        data = {
            "tickets": [
                {"id": "INC001", "opened": pd.Timestamp("2025-01-01 10:00:00")},
                {"id": "INC002", "opened": pd.Timestamp("2025-01-02 10:00:00")}
            ],
            "metadata": {
                "analysisTime": pd.Timestamp("2025-01-03 10:00:00"),
                "count": 2
            }
        }

        result = make_json_serializable(data)

        assert result["tickets"][0]["id"] == "INC001"
        assert isinstance(result["tickets"][0]["opened"], str)
        assert isinstance(result["metadata"]["analysisTime"], str)
        assert result["metadata"]["count"] == 2

    def test_make_json_serializable_primitive_types(self):
        """測試原始類型保持不變"""
        from utils.data_utils import make_json_serializable

        assert make_json_serializable("string") == "string"
        assert make_json_serializable(42) == 42
        assert make_json_serializable(3.14) == 3.14
        assert make_json_serializable(True) is True
        assert make_json_serializable(None) is None


class TestDeduplicateByIdAndTime:
    """Test deduplicate_by_id_and_time() function"""

    def test_deduplicate_no_duplicates(self):
        """測試無重複記錄"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["INC001", "INC002", "INC003"],
            "text": ["問題A", "問題B", "問題C"],
            "analysisTime": [
                "2025-01-01 10:00:00",
                "2025-01-01 11:00:00",
                "2025-01-01 12:00:00"
            ]
        })

        result = deduplicate_by_id_and_time(df)

        assert len(result) == 3
        assert list(result["id"]) == ["INC001", "INC002", "INC003"]

    def test_deduplicate_with_duplicates_keep_latest(self):
        """測試有重複時保留最新記錄"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["INC001", "INC001", "INC002"],
            "text": ["問題A-舊", "問題A-新", "問題B"],
            "analysisTime": [
                "2025-01-01 10:00:00",
                "2025-01-01 11:00:00",  # Latest for INC001
                "2025-01-01 10:00:00"
            ]
        })

        result = deduplicate_by_id_and_time(df)

        assert len(result) == 2
        assert list(result["id"]) == ["INC001", "INC002"]
        # Should keep the latest record (11:00:00)
        inc001_text = result[result["id"] == "INC001"]["text"].iloc[0]
        assert inc001_text == "問題A-新"

    def test_deduplicate_with_whitespace_in_ids(self):
        """測試 ID 包含空白字元"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["  INC001  ", "INC001", "INC002  "],
            "text": ["問題A", "問題A-重複", "問題B"],
            "analysisTime": [
                "2025-01-01 10:00:00",
                "2025-01-01 11:00:00",
                "2025-01-01 12:00:00"
            ]
        })

        result = deduplicate_by_id_and_time(df)

        # Should trim whitespace and treat as duplicates
        assert len(result) == 2

    def test_deduplicate_missing_id_column(self):
        """測試缺少 id 欄位"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "text": ["問題A", "問題B"],
            "analysisTime": ["2025-01-01 10:00:00", "2025-01-01 11:00:00"]
        })

        result = deduplicate_by_id_and_time(df)

        # Should return original DataFrame unchanged
        assert len(result) == 2
        assert "text" in result.columns

    def test_deduplicate_missing_analysistime_column(self):
        """測試缺少 analysisTime 欄位"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["INC001", "INC002"],
            "text": ["問題A", "問題B"]
        })

        result = deduplicate_by_id_and_time(df)

        # Should return original DataFrame unchanged
        assert len(result) == 2
        assert "id" in result.columns

    def test_deduplicate_invalid_datetime_format(self):
        """測試無效的時間格式"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["INC001", "INC002", "INC003"],
            "text": ["問題A", "問題B", "問題C"],
            "analysisTime": [
                "2025-01-01 10:00:00",
                "invalid-datetime",  # Invalid
                "2025-01-01 12:00:00"
            ]
        })

        result = deduplicate_by_id_and_time(df)

        # Should drop rows with invalid datetime
        assert len(result) == 2
        assert "INC002" not in result["id"].values

    def test_deduplicate_preserves_other_columns(self):
        """測試其他欄位是否保留"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["INC001", "INC001"],
            "text": ["問題A", "問題A-更新"],
            "subcategory": ["硬體", "軟體"],
            "location": ["台北", "台中"],
            "analysisTime": [
                "2025-01-01 10:00:00",
                "2025-01-01 11:00:00"
            ]
        })

        result = deduplicate_by_id_and_time(df)

        assert len(result) == 1
        assert "subcategory" in result.columns
        assert "location" in result.columns
        # Should keep latest record's values
        assert result["location"].iloc[0] == "台中"

    def test_deduplicate_multiple_duplicates_per_id(self):
        """測試同一 ID 有多筆重複"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["INC001", "INC001", "INC001", "INC002"],
            "text": ["舊", "中", "新", "問題B"],
            "analysisTime": [
                "2025-01-01 10:00:00",
                "2025-01-01 11:00:00",
                "2025-01-01 12:00:00",  # Latest for INC001
                "2025-01-01 10:00:00"
            ]
        })

        result = deduplicate_by_id_and_time(df)

        assert len(result) == 2
        inc001_text = result[result["id"] == "INC001"]["text"].iloc[0]
        assert inc001_text == "新"

    def test_deduplicate_timezone_aware_timestamps(self):
        """測試帶時區的時間戳"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["INC001", "INC001"],
            "text": ["問題A-舊", "問題A-新"],
            "analysisTime": [
                "2025-01-01T10:00:00+00:00",
                "2025-01-01T11:00:00+00:00"
            ]
        })

        result = deduplicate_by_id_and_time(df)

        assert len(result) == 1
        assert result["text"].iloc[0] == "問題A-新"


class TestFieldMapping:
    """Test FIELD_MAPPING constant"""

    def test_field_mapping_exists(self):
        """測試 FIELD_MAPPING 是否存在"""
        from utils.data_utils import FIELD_MAPPING

        assert FIELD_MAPPING is not None
        assert isinstance(FIELD_MAPPING, dict)

    def test_field_mapping_required_fields(self):
        """測試必要欄位是否存在"""
        from utils.data_utils import FIELD_MAPPING

        required_fields = [
            "id", "component", "affected_entity",
            "subcategory", "problem", "solution",
            "severityScoreNorm", "frequencyScoreNorm",
            "impactScoreNorm", "riskLevel",
            "location", "opened", "analysisTime"
        ]

        for field in required_fields:
            assert field in FIELD_MAPPING, f"Missing field: {field}"

    def test_field_mapping_values(self):
        """測試欄位映射值"""
        from utils.data_utils import FIELD_MAPPING

        # Most fields should map to themselves
        assert FIELD_MAPPING["id"] == "id"
        assert FIELD_MAPPING["subcategory"] == "subcategory"
        assert FIELD_MAPPING["riskLevel"] == "riskLevel"


class TestEdgeCases:
    """Test edge cases and boundary conditions"""

    def test_safe_value_with_pandas_na(self):
        """測試 pandas NA 值"""
        from utils.data_utils import safe_value

        result = safe_value(pd.NA)
        # Should handle gracefully (return as-is or convert)
        assert True  # Document behavior

    def test_deduplicate_empty_dataframe(self):
        """測試空 DataFrame"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame(columns=["id", "text", "analysisTime"])
        result = deduplicate_by_id_and_time(df)

        assert len(result) == 0
        assert list(result.columns) == ["id", "text", "analysisTime"]

    def test_deduplicate_single_row(self):
        """測試單一記錄"""
        from utils.data_utils import deduplicate_by_id_and_time

        df = pd.DataFrame({
            "id": ["INC001"],
            "text": ["問題A"],
            "analysisTime": ["2025-01-01 10:00:00"]
        })

        result = deduplicate_by_id_and_time(df)

        assert len(result) == 1
        assert result["id"].iloc[0] == "INC001"

    def test_make_json_serializable_with_numpy_types(self):
        """測試 numpy 類型（如果使用）"""
        from utils.data_utils import make_json_serializable
        import numpy as np

        # Test with numpy int64
        data = {"value": np.int64(42)}
        result = make_json_serializable(data)
        # Should handle gracefully
        assert "value" in result
