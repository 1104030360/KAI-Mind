"""
Configuration Utilities
配置檔案讀寫工具函數

Functions:
- get_sync_target_path: 取得同步目標路徑
- read_sync_path: 讀取同步路徑
- write_sync_path: 寫入同步路徑
"""

import os
import json

# Configuration constants
STORAGE_DIR = "StorageAddress"
STORAGE_FILE = os.path.join(STORAGE_DIR, "SyncAddress.json")


def read_sync_path():
    """
    Read synchronization path from storage configuration file.

    Returns:
        str: Configured sync path or empty string if not found
    """
    try:
        if os.path.exists(STORAGE_FILE):
            with open(STORAGE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                path = (data.get('path') or '').strip()
                print(f"已讀取 SyncAddress.json：{path}")
                return path
    except Exception as e:
        print(f"⚠️ 讀取 SyncAddress.json 失敗：{e}")
    return ''


def write_sync_path(path):
    """
    Write synchronization path to storage configuration file.

    Args:
        path: Directory path for synchronization

    Returns:
        bool: True if successful, False otherwise
    """
    try:
        os.makedirs(STORAGE_DIR, exist_ok=True)
        with open(STORAGE_FILE, 'w', encoding='utf-8') as f:
            json.dump({'path': path}, f, ensure_ascii=False, indent=2)
        print(f"已儲存 SyncAddress.json：{path}")
        return True
    except Exception as e:
        print(f"❌ 寫入 SyncAddress.json 失敗：{e}")
        return False


def get_sync_target_path():
    """
    Get full path to sync target Excel file

    Returns:
        str: Full path to IncidentAnalysisDB.xlsx in configured sync directory
    """
    base_path = read_sync_path()
    if not base_path:
        return os.path.join(os.path.sep, 'IncidentAnalysisDB.xlsx')
    return os.path.join(base_path, 'IncidentAnalysisDB.xlsx')


def validate_path_writable(base_path, default_subfolder="excel_result_Clustered", details_folder="Details"):
    """
    Validate that a path exists and is writable, create subdirectories if needed.

    Args:
        base_path: Base directory path to validate
        default_subfolder: Subfolder to create (default: excel_result_Clustered)
        details_folder: Details subfolder to create (default: Details)

    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        print(f"驗證路徑：{base_path}")
        if not base_path or not os.path.isdir(base_path):
            print("❌ 不是有效資料夾")
            return False, "路徑不存在或不是資料夾"
        if not os.access(base_path, os.W_OK):
            print("❌ 無寫入權限")
            return False, "沒有寫入權限"

        cluster_dir = os.path.join(base_path, default_subfolder)
        details_dir = os.path.join(cluster_dir, details_folder)

        if not os.path.exists(cluster_dir):
            print(f"建立資料夾：{cluster_dir}")
        if not os.path.exists(details_dir):
            print(f"建立資料夾：{details_dir}")

        os.makedirs(details_dir, exist_ok=True)
        return True, ""
    except Exception as e:
        print(f"❌ 驗證過程出錯：{e}")
        return False, str(e)


def get_custom_export_dir(default_subfolder="excel_result_Clustered", details_folder="Details"):
    """
    Get custom export directory path.

    Args:
        default_subfolder: Subfolder name (default: excel_result_Clustered)
        details_folder: Details subfolder name (default: Details)

    Returns:
        str: Full path to export directory
    """
    return os.path.join(read_sync_path(), default_subfolder, details_folder)
