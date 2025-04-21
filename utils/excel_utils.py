"""
Excel Utilities - Phase 1-2 Refactored (OpenPyXL-only)
Excel 檔案處理相關工具函數

本模組已完全移除 Win32/COM 依賴，改用 Phase 1-1 的 ExcelClient 與 ResourceManager。

Functions:
- is_file_locked: 檢查檔案是否被鎖定 (跨平台)
- save_and_close_excel: 安全關閉 Excel 檔案 (跨平台, 已移除 COM)
- close_excel_if_open: 等待檔案解鎖 (跨平台, 已移除 COM)
- ensure_excel_opened: @deprecated - OpenPyXL 無法刷新外部連結
- apply_excel_formatting_local: 套用 Excel 格式化 (跨平台)

Platform Support:
- All operations: Cross-platform via openpyxl + Phase 1-1 ExcelClient
- No COM/Win32 dependencies

Dependencies:
- openpyxl (required, cross-platform)
- portalocker (optional, cross-platform file locking)
- utils.excel_client (Phase 1-1)
- utils.resource_manager (Phase 1-1)
"""

import os
import warnings
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.styles import PatternFill
from openpyxl.utils import get_column_letter

# Phase 1-1 imports
from utils.excel_client import get_excel_client
from utils.resource_manager import safe_excel_operation, wait_for_file_unlock

# Optional: Cross-platform file locking (portalocker)
try:
    import portalocker
    HAS_PORTALOCKER = True
except ImportError:
    HAS_PORTALOCKER = False
    print("💡 Tip: Install 'portalocker' for better cross-platform file locking support")

# Initialize Excel client (OpenPyXL-only)
_excel_client = get_excel_client()
print("✅ Excel utils running in OpenPyXL-only mode (Phase 1-1)")


def is_file_locked(filepath):
    """
    判斷檔案是否被鎖定（已開啟）- 跨平台實現

    Uses portalocker if available for better cross-platform support,
    falls back to standard open() + PermissionError detection.

    Args:
        filepath: File path to check

    Returns:
        bool: True if file is locked, False otherwise

    Platform Support:
        - Windows: Uses portalocker or open() with PermissionError
        - macOS/Linux: Uses portalocker for advisory locking
        - Fallback: Standard open() attempt (less reliable on Unix systems)
    """
    if not os.path.exists(filepath):
        return False

    # Method 1: Use portalocker for robust cross-platform locking
    if HAS_PORTALOCKER:
        try:
            # Try to acquire an exclusive lock (non-blocking)
            with portalocker.Lock(filepath, mode='r', timeout=0.1, fail_when_locked=True):
                return False  # Lock acquired successfully = file not locked
        except portalocker.exceptions.LockException:
            return True  # Could not acquire lock = file is locked
        except (OSError, IOError):
            # File exists but cannot be opened (permissions, etc.)
            return True

    # Method 2: Fallback to standard open() attempt
    # Note: This is less reliable on Unix systems for advisory locks
    try:
        # Try to open in append mode (least destructive)
        with open(filepath, 'a'):
            return False
    except PermissionError:
        return True
    except (OSError, IOError):
        # Other OS errors (e.g., file in use, network issues)
        return True


def save_and_close_excel(filepath):
    """
    安全關閉 Excel 檔案（使用 Phase 1-1/1-2 ExcelClient + ResourceManager）

    Phase 1-2 重構：使用 _excel_client.close_file_safely() + 檔案鎖定偵測。
    OpenPyXL 為即時寫入，無需額外儲存操作。

    Args:
        filepath: Excel file path to close

    Platform Support:
        - All platforms: Uses ExcelClient + file locking detection (OpenPyXL-only)

    Note:
        1. 呼叫 _excel_client.close_file_safely() 處理關閉邏輯
        2. 檢查檔案鎖定狀態並等待解鎖
        3. OpenPyXL 寫入後會立即儲存，無需額外的 Save() 操作

    Returns:
        bool: True if file was successfully closed/unlocked, False otherwise

    Example:
        >>> save_and_close_excel("C:/data/report.xlsx")
        ✅ 檔案已安全關閉：C:/data/report.xlsx
    """
    filepath = Path(filepath)

    if not filepath.exists():
        print(f"⚠️ 檔案不存在：{filepath}")
        return False

    print(f"🔍 準備關閉 Excel 檔案：{filepath}")

    # Step 1: Use ExcelClient to close file safely (Phase 1-2)
    result = _excel_client.close_file_safely(filepath)
    if result["success"]:
        print(f"✅ {result['message']}")
    else:
        print(f"⚠️ {result.get('error', '關閉檔案時出現問題')}")

    # Step 2: Check if file is locked and wait for unlock
    if is_file_locked(str(filepath)):
        print(f"📌 檔案被鎖定，等待解鎖：{filepath}")
        print("💡 提示：請關閉所有開啟此檔案的應用程式")

        # Wait for file to be unlocked (max 30 seconds)
        unlocked = wait_for_file_unlock(filepath, max_wait=30)

        if unlocked:
            print(f"✅ 檔案已解鎖：{filepath}")
            return True
        else:
            print(f"❌ 檔案仍被鎖定，請手動關閉：{filepath}")
            return False
    else:
        print(f"✅ 檔案未被鎖定，可安全操作：{filepath}")
        return True


def close_excel_if_open(filepath):
    """
    檢查並等待 Excel 檔案解鎖（使用 Phase 1-1 ResourceManager）

    Phase 1-2 重構：移除所有 COM automation 與 Process 控制，改用檔案鎖定偵測。

    Args:
        filepath: Excel file path to check and wait for unlock

    Platform Support:
        - All platforms: Uses file locking detection (OpenPyXL-only)

    Note:
        此函式已不再嘗試強制關閉 Excel，改為偵測鎖定並提示使用者手動關閉。
        若檔案被鎖定超過 30 秒，會回傳 False 並提供處理指示。

    Returns:
        bool: True if file is unlocked, False if still locked after timeout

    Example:
        >>> close_excel_if_open("/data/report.xlsx")
        ✅ 檔案未被鎖定，可安全操作：/data/report.xlsx
    """
    filepath = Path(filepath)

    if not filepath.exists():
        print(f"⚠️ 檔案不存在，無需檢查鎖定：{filepath}")
        return True

    print(f"🔍 檢查檔案是否被鎖定：{filepath}")

    # Check if file is locked
    if is_file_locked(str(filepath)):
        print(f"📌 檔案目前被鎖定（可能被其他程式開啟）：{filepath}")
        print("💡 提示：請關閉所有開啟此檔案的應用程式（Excel, Numbers, LibreOffice 等）")

        # Wait for unlock
        unlocked = wait_for_file_unlock(filepath, max_wait=30)

        if unlocked:
            print(f"✅ 檔案已解鎖，可安全操作：{filepath}")
            return True
        else:
            print(f"❌ 檔案仍被鎖定，請執行以下步驟：")
            print(f"   1. 檢查是否有程式正在使用此檔案")
            print(f"   2. 關閉所有 Office 應用程式")
            print(f"   3. 若在雲端同步資料夾，等待同步完成")
            print(f"   4. 重試操作")
            return False
    else:
        print(f"✅ 檔案未被鎖定，可安全操作：{filepath}")
        return True


def ensure_excel_opened(filepath, refresh_all=True, visible=True, update_links=1, auto_quit=False):
    """
    @deprecated OpenPyXL 無法刷新外部連結，請改用資料來源 API 或手動流程

    Phase 1-2 重構：此函式標記為 deprecated，因 OpenPyXL 無法處理 Power Query / 外部連結刷新。

    Args:
        filepath: Excel 檔案路徑
        refresh_all: [已停用] OpenPyXL 不支援此功能
        visible: [已忽略]
        update_links: [已停用] OpenPyXL 不支援此功能
        auto_quit: [已忽略]

    Platform Support:
        - 不支援任何平台的外部連結刷新功能

    Note:
        **此函式已 deprecated！**

        OpenPyXL 無法處理以下功能：
        - Power Query 刷新
        - OLEDB 連結刷新
        - Excel Application COM 控制

        替代方案：
        1. 使用 Microsoft Graph API 下載最新資料
        2. 手動開啟 Excel 並刷新後再執行程式
        3. 改用 CSV/JSON 等中間格式
        4. Phase 1-3 將提供自動化同步策略

    Returns:
        False: 永遠回傳 False，表示此功能不可用

    Example:
        >>> ensure_excel_opened("data.xlsx", refresh_all=True)
        ⚠️ ensure_excel_opened() 已 deprecated
        ❌ OpenPyXL 無法刷新外部連結
    """
    warnings.warn(
        "ensure_excel_opened() is deprecated in Phase 1-2. "
        "OpenPyXL cannot refresh Power Query or external data links. "
        "Please use manual refresh or Graph API instead.",
        DeprecationWarning,
        stacklevel=2
    )

    filepath = Path(filepath)

    print("⚠️ ensure_excel_opened() 已 deprecated（Phase 1-2）")
    print("=" * 60)

    # If user explicitly requests refresh, provide clear guidance
    if refresh_all or update_links != 0:
        print("❌ OpenPyXL 無法刷新外部連結（Power Query, OLEDB 等）")
        print("\n建議替代方案：")
        print("  1. 手動刷新：開啟 Excel → 資料 → 全部重新整理 → 儲存")
        print("  2. 使用 API：Microsoft Graph API 下載最新資料")
        print("  3. 中間格式：改用 CSV/JSON 避免外部連結")
        print("  4. 自動同步：等待 Phase 1-3 完成（將提供 SharePoint 同步）")
        print("=" * 60)
        return False

    # If only checking file existence
    if filepath.exists():
        print(f"✅ 檔案存在：{filepath}")
        print("💡 提示：若需要最新資料，請先手動刷新 Excel 檔案")
        return True
    else:
        print(f"❌ 檔案不存在：{filepath}")
        return False


def apply_excel_formatting_local(path, sheet_name="Sheet1"):
    """
    套用 Excel 格式化：表格樣式、自動調整欄寬、批次上色

    Phase 1-2 重構：移除對 ensure_excel_opened() 的呼叫，改用純 OpenPyXL 操作。

    Args:
        path: Excel file path
        sheet_name: Sheet name to format (default: "Sheet1")

    Platform Support:
        - All platforms: Pure OpenPyXL implementation

    Note:
        此函式已不再呼叫 ensure_excel_opened()，所有操作透過 OpenPyXL 完成。
        格式化後的檔案會立即儲存，無需額外的刷新步驟。
    """
    path = Path(path)

    print(f"🎨 開始格式化 Excel 檔案：{path}")

    # Use safe_excel_operation for file handling
    with safe_excel_operation(path, operation="write") as filepath:
        wb = load_workbook(filepath)
        ws = wb[sheet_name]
        new_ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"

        # 📊 建立表格樣式
        table = Table(displayName="IncidentTable", ref=new_ref)
        style = TableStyleInfo(name="TableStyleMedium9", showRowStripes=True)
        table.tableStyleInfo = style
        ws.add_table(table)

        # 📐 自動調整欄寬
        for i in range(1, ws.max_column + 1):
            max_width = 1
            for j in range(1, ws.max_row + 1):
                val = ws.cell(row=j, column=i).value
                if isinstance(val, (int, float)):
                    width = len(str(format(val, ',')))
                else:
                    width = len(str(val or "").encode('utf-8'))
                max_width = max(max_width, width)
            ws.column_dimensions[get_column_letter(i)].width = min(max_width, 20) + 2

        # 🎨 依 analysisTime 批次上色
        # 找出 analysisTime 欄位是哪一欄
        header = [ws.cell(row=1, column=col).value for col in range(1, ws.max_column+1)]
        try:
            col_idx = header.index('analysisTime') + 1  # openpyxl is 1-based
        except ValueError:
            print("❌ 沒有找到 analysisTime 欄位，跳過分批上色")
            wb.save(filepath)
            print("🎨 表格樣式與欄寬已自動調整")
            return

        # 設定兩種顏色（可自行換色）
        fills = [
            PatternFill(start_color='d9ffd9', end_color='d9ffd9', fill_type='solid'),  # 淺色
            PatternFill(start_color='DAEBFF', end_color='DAEBFF', fill_type='solid'),  # 深色
        ]

        current_time = None
        current_fill_idx = 0

        # 從第2行開始（第1行是表頭）
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
            time_value = row[col_idx-1].value
            if time_value != current_time:
                current_fill_idx = 1 - current_fill_idx  # 換色
                current_time = time_value
            for cell in row:
                cell.fill = fills[current_fill_idx]

        wb.save(filepath)
        print("🎨 表格樣式與欄寬已自動調整，並依批次上色")
        print("✅ 格式化完成（OpenPyXL 已自動儲存）")
