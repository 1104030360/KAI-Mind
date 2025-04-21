"""
Unit Tests for utils/excel_utils.py (Phase 1-2 Refactored)

Tests the OpenPyXL-only implementation that replaced COM automation.
All functions now use Phase 1-1's ExcelClient and ResourceManager.
"""

from pathlib import Path
from unittest.mock import MagicMock, patch, call
import warnings

import pandas as pd
import pytest
from openpyxl import load_workbook

import utils.excel_utils as excel_utils


# ========== Test is_file_locked() ==========

def test_is_file_locked_nonexistent_file():
    """測試不存在的檔案應回傳 False"""
    assert excel_utils.is_file_locked("/nonexistent/path/file.xlsx") is False


def test_is_file_locked_unlocked_file(tmp_path):
    """測試未被鎖定的檔案應回傳 False"""
    test_file = tmp_path / "unlocked.txt"
    test_file.write_text("demo content")

    assert excel_utils.is_file_locked(str(test_file)) is False


def test_is_file_locked_with_portalocker(tmp_path, monkeypatch):
    """測試使用 portalocker 偵測檔案鎖定"""
    test_file = tmp_path / "locked.txt"
    test_file.write_text("demo")

    # Create a mock LockException
    import portalocker

    # Mock portalocker.Lock to raise LockException (simulating locked file)
    def mock_lock_raises(*args, **kwargs):
        raise portalocker.exceptions.LockException("File is locked")

    with patch('utils.excel_utils.HAS_PORTALOCKER', True):
        with patch('utils.excel_utils.portalocker.Lock', side_effect=mock_lock_raises):
            result = excel_utils.is_file_locked(str(test_file))
            # The implementation should catch the exception and return True
            assert result is True


def test_is_file_locked_fallback_permission_error(tmp_path, monkeypatch):
    """測試 fallback 模式下的 PermissionError"""
    test_file = tmp_path / "locked.txt"
    test_file.write_text("demo")

    # Mock no portalocker
    with patch('utils.excel_utils.HAS_PORTALOCKER', False):
        # Mock open to raise PermissionError
        def mock_open_raise(*args, **kwargs):
            raise PermissionError("File is locked")

        monkeypatch.setattr("builtins.open", mock_open_raise)
        assert excel_utils.is_file_locked(str(test_file)) is True


def test_is_file_locked_fallback_os_error(tmp_path, monkeypatch):
    """測試 fallback 模式下的 OSError"""
    test_file = tmp_path / "locked.txt"
    test_file.write_text("demo")

    with patch('utils.excel_utils.HAS_PORTALOCKER', False):
        def mock_open_raise(*args, **kwargs):
            raise OSError("File in use")

        monkeypatch.setattr("builtins.open", mock_open_raise)
        assert excel_utils.is_file_locked(str(test_file)) is True


# ========== Test save_and_close_excel() ==========

def test_save_and_close_excel_file_not_exists(capsys):
    """測試關閉不存在的檔案"""
    result = excel_utils.save_and_close_excel("/nonexistent/file.xlsx")
    assert result is False

    captured = capsys.readouterr()
    assert "檔案不存在" in captured.out


def test_save_and_close_excel_unlocked_file(tmp_path, capsys):
    """測試關閉未被鎖定的檔案"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with patch.object(excel_utils, 'is_file_locked', return_value=False):
        result = excel_utils.save_and_close_excel(str(test_file))
        assert result is True

    captured = capsys.readouterr()
    assert "檔案未被鎖定" in captured.out


def test_save_and_close_excel_locked_then_unlocked(tmp_path, capsys):
    """測試關閉被鎖定的檔案（等待後解鎖成功）"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with patch.object(excel_utils, 'is_file_locked', return_value=True):
        with patch('utils.excel_utils.wait_for_file_unlock', return_value=True):
            result = excel_utils.save_and_close_excel(str(test_file))
            assert result is True

    captured = capsys.readouterr()
    assert "檔案被鎖定" in captured.out
    assert "檔案已解鎖" in captured.out


def test_save_and_close_excel_locked_timeout(tmp_path, capsys):
    """測試關閉被鎖定的檔案（等待後仍未解鎖）"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with patch.object(excel_utils, 'is_file_locked', return_value=True):
        with patch('utils.excel_utils.wait_for_file_unlock', return_value=False):
            result = excel_utils.save_and_close_excel(str(test_file))
            assert result is False

    captured = capsys.readouterr()
    assert "檔案仍被鎖定" in captured.out


# ========== Test close_excel_if_open() ==========

def test_close_excel_if_open_file_not_exists(capsys):
    """測試檢查不存在的檔案"""
    result = excel_utils.close_excel_if_open("/nonexistent/file.xlsx")
    assert result is True  # Non-existent file = no need to close

    captured = capsys.readouterr()
    assert "檔案不存在" in captured.out


def test_close_excel_if_open_unlocked_file(tmp_path, capsys):
    """測試檢查未被鎖定的檔案"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with patch.object(excel_utils, 'is_file_locked', return_value=False):
        result = excel_utils.close_excel_if_open(str(test_file))
        assert result is True

    captured = capsys.readouterr()
    assert "檔案未被鎖定" in captured.out


def test_close_excel_if_open_locked_then_unlocked(tmp_path, capsys):
    """測試檢查被鎖定的檔案（等待後解鎖成功）"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with patch.object(excel_utils, 'is_file_locked', return_value=True):
        with patch('utils.excel_utils.wait_for_file_unlock', return_value=True):
            result = excel_utils.close_excel_if_open(str(test_file))
            assert result is True

    captured = capsys.readouterr()
    assert "檔案目前被鎖定" in captured.out
    assert "檔案已解鎖" in captured.out


def test_close_excel_if_open_locked_timeout(tmp_path, capsys):
    """測試檢查被鎖定的檔案（等待後仍未解鎖）"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with patch.object(excel_utils, 'is_file_locked', return_value=True):
        with patch('utils.excel_utils.wait_for_file_unlock', return_value=False):
            result = excel_utils.close_excel_if_open(str(test_file))
            assert result is False

    captured = capsys.readouterr()
    assert "檔案仍被鎖定" in captured.out
    assert "請執行以下步驟" in captured.out


# ========== Test ensure_excel_opened() - Deprecated ==========

def test_ensure_excel_opened_deprecation_warning(tmp_path):
    """測試 ensure_excel_opened() 拋出 DeprecationWarning"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        excel_utils.ensure_excel_opened(str(test_file))

        assert len(w) == 1
        assert issubclass(w[0].category, DeprecationWarning)
        assert "deprecated" in str(w[0].message).lower()
        assert "OpenPyXL" in str(w[0].message)


def test_ensure_excel_opened_with_refresh_returns_false(tmp_path, capsys):
    """測試 ensure_excel_opened() 要求刷新時回傳 False"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        result = excel_utils.ensure_excel_opened(str(test_file), refresh_all=True)
        assert result is False

    captured = capsys.readouterr()
    assert "OpenPyXL 無法刷新外部連結" in captured.out
    assert "建議替代方案" in captured.out


def test_ensure_excel_opened_with_update_links_returns_false(tmp_path, capsys):
    """測試 ensure_excel_opened() 要求更新連結時回傳 False"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        result = excel_utils.ensure_excel_opened(str(test_file), update_links=1)
        assert result is False

    captured = capsys.readouterr()
    assert "OpenPyXL 無法刷新外部連結" in captured.out


def test_ensure_excel_opened_file_exists_no_refresh(tmp_path, capsys):
    """測試 ensure_excel_opened() 不刷新時檢查檔案存在"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        result = excel_utils.ensure_excel_opened(
            str(test_file),
            refresh_all=False,
            update_links=0
        )
        assert result is True

    captured = capsys.readouterr()
    assert "檔案存在" in captured.out


def test_ensure_excel_opened_file_not_exists(tmp_path, capsys):
    """測試 ensure_excel_opened() 檔案不存在時回傳 False"""
    test_file = tmp_path / "nonexistent.xlsx"

    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        result = excel_utils.ensure_excel_opened(
            str(test_file),
            refresh_all=False,
            update_links=0
        )
        assert result is False

    captured = capsys.readouterr()
    assert "檔案不存在" in captured.out


# ========== Test apply_excel_formatting_local() ==========

def test_apply_excel_formatting_basic(tmp_path, capsys):
    """測試基本 Excel 格式化功能"""
    excel_path = tmp_path / "format.xlsx"

    # 建立測試 Excel
    df = pd.DataFrame([
        {"id": "1", "analysisTime": "2024-01-01", "value": "A"},
        {"id": "2", "analysisTime": "2024-01-02", "value": "B"},
    ])
    df.to_excel(excel_path, index=False, engine='openpyxl')

    # Mock safe_excel_operation to return the same path
    with patch('utils.excel_utils.safe_excel_operation') as mock_context:
        mock_context.return_value.__enter__ = MagicMock(return_value=excel_path)
        mock_context.return_value.__exit__ = MagicMock(return_value=False)

        excel_utils.apply_excel_formatting_local(str(excel_path))

    # 驗證格式化結果
    wb = load_workbook(str(excel_path))
    ws = wb["Sheet1"]

    # 檢查表格樣式
    assert len(ws.tables) > 0, "應建立 Excel Table"

    # 檢查欄寬調整
    assert ws.column_dimensions["A"].width > 0

    captured = capsys.readouterr()
    assert "表格樣式與欄寬已自動調整" in captured.out


def test_apply_excel_formatting_without_analysistime(tmp_path, capsys):
    """測試缺少 analysisTime 欄位時的格式化"""
    excel_path = tmp_path / "format.xlsx"

    df = pd.DataFrame([
        {"id": "1", "value": "A"},
        {"id": "2", "value": "B"},
    ])
    df.to_excel(excel_path, index=False, engine='openpyxl')

    with patch('utils.excel_utils.safe_excel_operation') as mock_context:
        mock_context.return_value.__enter__ = MagicMock(return_value=excel_path)
        mock_context.return_value.__exit__ = MagicMock(return_value=False)

        excel_utils.apply_excel_formatting_local(str(excel_path))

    wb = load_workbook(str(excel_path))
    ws = wb["Sheet1"]

    # 應該仍完成表格樣式設定
    assert len(ws.tables) > 0

    captured = capsys.readouterr()
    assert "沒有找到 analysisTime 欄位" in captured.out


def test_apply_excel_formatting_with_numeric_values(tmp_path, capsys):
    """測試處理數值型欄位"""
    excel_path = tmp_path / "format.xlsx"

    df = pd.DataFrame([
        {"id": 1, "value": 1000.5, "analysisTime": "2024-01-01"},
        {"id": 2, "value": 2000.75, "analysisTime": "2024-01-02"},
    ])
    df.to_excel(excel_path, index=False, engine='openpyxl')

    with patch('utils.excel_utils.safe_excel_operation') as mock_context:
        mock_context.return_value.__enter__ = MagicMock(return_value=excel_path)
        mock_context.return_value.__exit__ = MagicMock(return_value=False)

        excel_utils.apply_excel_formatting_local(str(excel_path))

    wb = load_workbook(str(excel_path))
    ws = wb["Sheet1"]

    # 驗證數值欄位的欄寬調整
    assert ws.column_dimensions["B"].width > 0

    captured = capsys.readouterr()
    assert "表格樣式與欄寬已自動調整" in captured.out


def test_apply_excel_formatting_batch_coloring(tmp_path, capsys):
    """測試依 analysisTime 批次上色"""
    excel_path = tmp_path / "format.xlsx"

    df = pd.DataFrame([
        {"id": "1", "value": "A", "analysisTime": "2024-01-01"},
        {"id": "2", "value": "B", "analysisTime": "2024-01-01"},
        {"id": "3", "value": "C", "analysisTime": "2024-01-02"},
        {"id": "4", "value": "D", "analysisTime": "2024-01-02"},
    ])
    df.to_excel(excel_path, index=False, engine='openpyxl')

    with patch('utils.excel_utils.safe_excel_operation') as mock_context:
        mock_context.return_value.__enter__ = MagicMock(return_value=excel_path)
        mock_context.return_value.__exit__ = MagicMock(return_value=False)

        excel_utils.apply_excel_formatting_local(str(excel_path))

    wb = load_workbook(str(excel_path))
    ws = wb["Sheet1"]

    # 驗證批次上色
    fill_row2 = ws.cell(row=2, column=1).fill
    fill_row3 = ws.cell(row=3, column=1).fill
    fill_row4 = ws.cell(row=4, column=1).fill

    # Row 2 和 Row 3 應該同色（同一 analysisTime）
    assert fill_row2.start_color == fill_row3.start_color

    # Row 4 應該不同色（不同 analysisTime）
    assert fill_row3.start_color != fill_row4.start_color

    captured = capsys.readouterr()
    assert "依批次上色" in captured.out


def test_apply_excel_formatting_pathlib_path(tmp_path, capsys):
    """測試使用 Path 物件"""
    excel_path = tmp_path / "format.xlsx"

    df = pd.DataFrame([
        {"id": "1", "analysisTime": "2024-01-01", "value": "A"},
    ])
    df.to_excel(excel_path, index=False, engine='openpyxl')

    with patch('utils.excel_utils.safe_excel_operation') as mock_context:
        mock_context.return_value.__enter__ = MagicMock(return_value=excel_path)
        mock_context.return_value.__exit__ = MagicMock(return_value=False)

        # 傳入 Path 物件
        excel_utils.apply_excel_formatting_local(excel_path)

    wb = load_workbook(str(excel_path))
    ws = wb["Sheet1"]
    assert len(ws.tables) > 0


# ========== Test Excel Client Initialization ==========

def test_excel_client_initialization():
    """測試 Excel 客戶端初始化"""
    assert excel_utils._excel_client is not None
    assert hasattr(excel_utils._excel_client, 'read_excel')
    assert hasattr(excel_utils._excel_client, 'write_excel')


def test_module_has_portalocker_flag():
    """測試模組包含 HAS_PORTALOCKER flag"""
    assert hasattr(excel_utils, 'HAS_PORTALOCKER')
    assert isinstance(excel_utils.HAS_PORTALOCKER, bool)


def test_safe_excel_operation_imported():
    """測試 safe_excel_operation 已正確匯入"""
    assert hasattr(excel_utils, 'safe_excel_operation')


def test_wait_for_file_unlock_imported():
    """測試 wait_for_file_unlock 已正確匯入"""
    assert hasattr(excel_utils, 'wait_for_file_unlock')


# ========== Integration Tests ==========

def test_save_and_close_excel_uses_path(tmp_path):
    """測試 save_and_close_excel 正確處理 Path 物件"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with patch.object(excel_utils, 'is_file_locked', return_value=False):
        # 測試字串路徑
        result1 = excel_utils.save_and_close_excel(str(test_file))
        assert result1 is True

        # 測試 Path 物件
        result2 = excel_utils.save_and_close_excel(test_file)
        assert result2 is True


def test_close_excel_if_open_uses_path(tmp_path):
    """測試 close_excel_if_open 正確處理 Path 物件"""
    test_file = tmp_path / "test.xlsx"
    test_file.write_text("demo")

    with patch.object(excel_utils, 'is_file_locked', return_value=False):
        # 測試字串路徑
        result1 = excel_utils.close_excel_if_open(str(test_file))
        assert result1 is True

        # 測試 Path 物件
        result2 = excel_utils.close_excel_if_open(test_file)
        assert result2 is True


def test_no_com_imports():
    """驗證模組中無 COM 相關 import"""
    import inspect
    source = inspect.getsource(excel_utils)

    # 確保沒有 COM 相關 import
    assert "win32com" not in source
    assert "pythoncom" not in source
    assert "HAS_WIN32" not in source


def test_phase_1_1_imports_present():
    """驗證 Phase 1-1 imports 存在"""
    import inspect
    source = inspect.getsource(excel_utils)

    assert "from utils.excel_client import get_excel_client" in source
    assert "from utils.resource_manager import safe_excel_operation" in source
    assert "from utils.resource_manager import" in source and "wait_for_file_unlock" in source
