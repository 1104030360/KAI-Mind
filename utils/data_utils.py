"""
Data Utilities
通用數據處理工具函數

Functions:
- safe_value: 處理 NaN 和 None 值
- make_json_serializable: 將 pandas 對象轉換為 JSON 可序列化格式
- deduplicate_by_id_and_time: 根據 ID 和時間去重
"""

import math
import pandas as pd


def safe_value(val):
    """
    Handle NaN and None values safely

    Args:
        val: Value to check

    Returns:
        Sanitized value (0 for NaN/inf, None for None, original otherwise)
    """
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        return 0
    elif val is None:
        return None
    elif isinstance(val, str):
        return val
    else:
        return val


def make_json_serializable(obj):
    """
    Convert pandas objects to JSON serializable format

    Args:
        obj: Object to convert (can be dict, list, or pandas Timestamp)

    Returns:
        JSON serializable version of object
    """
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: make_json_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [make_json_serializable(v) for v in obj]
    return obj


def deduplicate_by_id_and_time(df: pd.DataFrame) -> pd.DataFrame:
    """
    Remove duplicate records based on ID, keeping latest by analysisTime

    Args:
        df: DataFrame with 'id' and 'analysisTime' columns

    Returns:
        Deduplicated DataFrame
    """
    if "id" not in df.columns or "analysisTime" not in df.columns:
        print("⚠️ 缺少 id 或 analysisTime 欄位，無法去重")
        return df

    df["id"] = df["id"].astype(str).str.strip()
    df["analysisTime_parsed"] = pd.to_datetime(df["analysisTime"], errors="coerce", utc=True)

    before = len(df)
    df = df.dropna(subset=["id", "analysisTime_parsed"])
    df = df.sort_values("analysisTime_parsed").drop_duplicates(subset="id", keep="last")
    df = df.sort_values("id")
    after = len(df)

    print(f"去重完成：原始 {before} 筆 ➜ 去重後 {after} 筆")
    return df.drop(columns=["analysisTime_parsed"])


# Field mapping for Excel export
FIELD_MAPPING = {
    "id": "id",
    "component": "component",
    "affected_entity": "affected_entity",
    "subcategory": "subcategory",
    "problem": "problem",
    "solution": "solution",
    "severityScoreNorm": "severityScoreNorm",
    "frequencyScoreNorm": "frequencyScoreNorm",
    "impactScoreNorm": "impactScoreNorm",
    "riskLevel": "riskLevel",
    "location": "location",
    "opened": "opened",
    "analysisTime": "analysisTime"
}
