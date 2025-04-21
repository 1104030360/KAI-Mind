"""Test suite for resource_manager

測試資源管理工具的檔案鎖定與重試機制。

涵蓋：
- safe_excel_operation() Context Manager
- wait_for_file_unlock() 函式
- FileLockedError 異常
- 重試邏輯
"""

import time
from pathlib import Path

import portalocker
import pytest

from utils.resource_manager import (
    FileLockedError,
    safe_excel_operation,
    wait_for_file_unlock
)


class TestSafeExcelOperation:
    """測試 safe_excel_operation() Context Manager"""

    def test_normal_operation(self, tmp_path):
        """測試：正常操作（無鎖定）"""
        filepath = tmp_path / "test.xlsx"
        filepath.touch()

        with safe_excel_operation(filepath, operation="write") as fp:
            assert fp == filepath
            assert filepath.exists()

        # 操作完成後鎖檔案應被清理
        lock_file = filepath.with_suffix(filepath.suffix + ".lock")
        assert not lock_file.exists()

    def test_read_operation(self, tmp_path):
        """測試：讀取操作"""
        filepath = tmp_path / "test.xlsx"
        filepath.touch()

        with safe_excel_operation(filepath, operation="read") as fp:
            assert fp == filepath

    def test_write_operation(self, tmp_path):
        """測試：寫入操作"""
        filepath = tmp_path / "test.xlsx"

        with safe_excel_operation(filepath, operation="write") as fp:
            # 在 context 內寫入檔案
            fp.write_text("test data")

        assert filepath.exists()
        assert filepath.read_text() == "test data"

    def test_auto_retry_on_lock(self, tmp_path):
        """測試：遇到鎖定時自動重試"""
        filepath = tmp_path / "locked.xlsx"
        filepath.touch()

        lock_file = filepath.with_suffix(filepath.suffix + ".lock")

        # 建立一個在短時間後釋放的鎖
        def hold_lock_briefly():
            time.sleep(0.5)
            with open(lock_file, 'w') as f:
                portalocker.lock(f, portalocker.LOCK_EX)
                time.sleep(1)  # 持有鎖 1 秒
                portalocker.unlock(f)

        import threading
        lock_thread = threading.Thread(target=hold_lock_briefly)
        lock_thread.start()

        time.sleep(0.6)  # 確保鎖已被取得

        # 這應該會重試並成功
        start_time = time.time()
        with safe_excel_operation(filepath, max_retries=3, retry_delay=0.5) as fp:
            elapsed = time.time() - start_time
            assert fp == filepath
            # 應該至少重試一次（花費至少 0.5 秒）
            assert elapsed >= 0.5

        lock_thread.join()

    def test_max_retries_exceeded(self, tmp_path, monkeypatch):
        """測試：超過最大重試次數"""
        filepath = tmp_path / "locked.xlsx"
        filepath.touch()

        # Mock portalocker.lock to always raise LockException
        def mock_lock(*args, **kwargs):
            raise portalocker.LockException("Mocked lock exception")

        monkeypatch.setattr(portalocker, "lock", mock_lock)

        # 應該拋出 FileLockedError
        with pytest.raises(FileLockedError) as exc_info:
            with safe_excel_operation(filepath, max_retries=2, retry_delay=0.1):
                pass

        assert "重試 2 次後仍失敗" in str(exc_info.value)

    def test_exception_in_operation(self, tmp_path):
        """測試：操作中發生異常"""
        filepath = tmp_path / "test.xlsx"
        filepath.touch()

        with pytest.raises(ValueError) as exc_info:
            with safe_excel_operation(filepath) as fp:
                raise ValueError("Test error")

        assert "Test error" in str(exc_info.value)

        # 鎖檔案應被清理
        lock_file = filepath.with_suffix(filepath.suffix + ".lock")
        assert not lock_file.exists()

    def test_lock_cleanup_on_success(self, tmp_path):
        """測試：成功操作後清理鎖檔案"""
        filepath = tmp_path / "test.xlsx"
        filepath.touch()

        with safe_excel_operation(filepath):
            pass

        lock_file = filepath.with_suffix(filepath.suffix + ".lock")
        assert not lock_file.exists()

    def test_lock_cleanup_on_failure(self, tmp_path):
        """測試：操作失敗後清理鎖檔案"""
        filepath = tmp_path / "test.xlsx"
        filepath.touch()

        try:
            with safe_excel_operation(filepath):
                raise RuntimeError("Forced error")
        except RuntimeError:
            pass

        lock_file = filepath.with_suffix(filepath.suffix + ".lock")
        assert not lock_file.exists()

    def test_custom_retry_params(self, tmp_path):
        """測試：自訂重試參數"""
        filepath = tmp_path / "test.xlsx"
        filepath.touch()

        # 測試自訂參數不會導致錯誤
        with safe_excel_operation(filepath, max_retries=5, retry_delay=0.1) as fp:
            assert fp == filepath

    def test_logging_on_retry(self, tmp_path, caplog, monkeypatch):
        """測試：重試時記錄 log"""
        import logging

        filepath = tmp_path / "locked.xlsx"
        filepath.touch()

        # Mock portalocker.lock to always raise LockException
        def mock_lock(*args, **kwargs):
            raise portalocker.LockException("Mocked lock exception")

        monkeypatch.setattr(portalocker, "lock", mock_lock)

        with caplog.at_level(logging.WARNING):
            with pytest.raises(FileLockedError):
                with safe_excel_operation(filepath, max_retries=2, retry_delay=0.1):
                    pass

        # 應該記錄重試警告
        assert any("被鎖定" in record.message for record in caplog.records)


class TestWaitForFileUnlock:
    """測試 wait_for_file_unlock() 函式"""

    def test_file_not_exists(self, tmp_path):
        """測試：檔案不存在（視為未鎖定）"""
        filepath = tmp_path / "nonexistent.xlsx"

        result = wait_for_file_unlock(filepath, timeout=1)

        assert result is True

    def test_unlocked_file(self, tmp_path):
        """測試：檔案未鎖定"""
        filepath = tmp_path / "unlocked.xlsx"
        filepath.touch()

        result = wait_for_file_unlock(filepath, timeout=5)

        assert result is True

    def test_file_unlocks_before_timeout(self, tmp_path):
        """測試：檔案在逾時前解鎖"""
        filepath = tmp_path / "temp_locked.xlsx"
        filepath.touch()

        def hold_lock_briefly():
            time.sleep(0.5)
            with open(filepath, 'a') as f:
                portalocker.lock(f, portalocker.LOCK_EX)
                time.sleep(1)  # 持有鎖 1 秒
                portalocker.unlock(f)

        import threading
        lock_thread = threading.Thread(target=hold_lock_briefly)
        lock_thread.start()

        time.sleep(0.6)  # 確保鎖已被取得

        # 等待應該成功（因為鎖會在 1.5 秒後釋放）
        start_time = time.time()
        result = wait_for_file_unlock(filepath, timeout=5)
        elapsed = time.time() - start_time

        assert result is True
        assert elapsed < 5  # 應該在逾時前完成

        lock_thread.join()

    def test_timeout_while_locked(self, tmp_path):
        """測試：檔案持續鎖定直到逾時"""
        filepath = tmp_path / "locked.xlsx"
        filepath.touch()

        # 持續持有鎖
        with open(filepath, 'a') as f:
            portalocker.lock(f, portalocker.LOCK_EX)

            # 等待應該逾時
            start_time = time.time()
            result = wait_for_file_unlock(filepath, timeout=2)
            elapsed = time.time() - start_time

            assert result is False
            assert elapsed >= 2  # 應該等待完整逾時時間

            portalocker.unlock(f)

    def test_custom_timeout(self, tmp_path):
        """測試：自訂逾時時間"""
        filepath = tmp_path / "unlocked.xlsx"
        filepath.touch()

        # 短逾時
        result = wait_for_file_unlock(filepath, timeout=1)
        assert result is True

        # 長逾時
        result = wait_for_file_unlock(filepath, timeout=10)
        assert result is True

    def test_permission_error_returns_false(self, tmp_path, monkeypatch):
        """測試：權限錯誤返回 False"""
        filepath = tmp_path / "test.xlsx"
        filepath.touch()

        # 模擬權限錯誤
        original_open = open

        def mock_open(*args, **kwargs):
            if args[0] == filepath:
                raise PermissionError("Access denied")
            return original_open(*args, **kwargs)

        monkeypatch.setattr("builtins.open", mock_open)

        result = wait_for_file_unlock(filepath, timeout=1)

        # 權限錯誤應返回 False
        assert result is False


class TestFileLockedError:
    """測試 FileLockedError 異常"""

    def test_exception_creation(self):
        """測試：建立異常"""
        error = FileLockedError("Test message")

        assert isinstance(error, Exception)
        assert str(error) == "Test message"

    def test_exception_raised_in_context(self, tmp_path):
        """測試：在 Context Manager 中拋出異常"""
        filepath = tmp_path / "locked.xlsx"
        filepath.touch()

        lock_file = filepath.with_suffix(filepath.suffix + ".lock")

        with open(lock_file, 'w') as lock_f:
            portalocker.lock(lock_f, portalocker.LOCK_EX)

            with pytest.raises(FileLockedError):
                with safe_excel_operation(filepath, max_retries=1, retry_delay=0.1):
                    pass

            portalocker.unlock(lock_f)

    def test_exception_message_contains_filepath(self, tmp_path):
        """測試：異常訊息包含檔案路徑"""
        filepath = tmp_path / "test.xlsx"
        filepath.touch()

        lock_file = filepath.with_suffix(filepath.suffix + ".lock")

        with open(lock_file, 'w') as lock_f:
            portalocker.lock(lock_f, portalocker.LOCK_EX)

            with pytest.raises(FileLockedError) as exc_info:
                with safe_excel_operation(filepath, max_retries=1, retry_delay=0.1):
                    pass

            assert str(filepath) in str(exc_info.value) or "test.xlsx" in str(exc_info.value)

            portalocker.unlock(lock_f)


class TestIntegrationScenarios:
    """測試整合場景"""

    def test_concurrent_write_protection(self, tmp_path):
        """測試：並發寫入保護"""
        filepath = tmp_path / "shared.xlsx"
        filepath.touch()

        results = []

        def write_with_lock(delay):
            try:
                with safe_excel_operation(filepath, max_retries=5, retry_delay=0.2) as fp:
                    time.sleep(delay)
                    fp.write_text(f"Data written at {time.time()}")
                    results.append("success")
            except FileLockedError:
                results.append("failed")

        import threading
        thread1 = threading.Thread(target=write_with_lock, args=(0.5,))
        thread2 = threading.Thread(target=write_with_lock, args=(0.1,))

        thread1.start()
        time.sleep(0.1)  # 確保 thread1 先取得鎖
        thread2.start()

        thread1.join()
        thread2.join()

        # 兩個寫入都應該成功（透過重試機制）
        assert len(results) == 2

    def test_real_excel_file_operations(self, tmp_path):
        """測試：實際 Excel 檔案操作"""
        import pandas as pd

        filepath = tmp_path / "data.xlsx"

        # 使用 safe_excel_operation 寫入
        with safe_excel_operation(filepath, operation="write") as fp:
            df = pd.DataFrame({'A': [1, 2, 3], 'B': [4, 5, 6]})
            df.to_excel(fp, index=False, engine='openpyxl')

        assert filepath.exists()

        # 使用 safe_excel_operation 讀取
        with safe_excel_operation(filepath, operation="read") as fp:
            df_read = pd.read_excel(fp, engine='openpyxl')

        assert df_read.shape == (3, 2)
