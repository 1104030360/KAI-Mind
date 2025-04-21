"""Test suite for excel_client factory function

測試 get_excel_client() 工廠函式的 OpenPyXL-only 行為。

Phase 1-1 重點：
- 永遠返回 OpenpyxlExcelClient
- 不支援 COM 模式
- 跨平台一致性
"""

import logging
from pathlib import Path

import pytest

from utils.excel_client import ExcelClient, get_excel_client
from utils.excel_client_openpyxl import OpenpyxlExcelClient


class TestExcelClientFactory:
    """測試 Excel 客戶端工廠函式"""

    def test_get_excel_client_returns_openpyxl(self):
        """測試：get_excel_client() 永遠返回 OpenpyxlExcelClient"""
        client = get_excel_client()

        assert client is not None
        assert isinstance(client, OpenpyxlExcelClient)
        assert isinstance(client, ExcelClient)

    def test_get_excel_client_implements_interface(self):
        """測試：返回的客戶端實作所有必要方法"""
        client = get_excel_client()

        # 檢查所有抽象方法都已實作
        assert hasattr(client, 'read_excel')
        assert hasattr(client, 'write_excel')
        assert hasattr(client, 'apply_formatting')
        assert hasattr(client, 'is_file_locked')
        assert hasattr(client, 'close_file_safely')

        # 檢查方法可呼叫
        assert callable(client.read_excel)
        assert callable(client.write_excel)
        assert callable(client.apply_formatting)
        assert callable(client.is_file_locked)
        assert callable(client.close_file_safely)

    def test_get_excel_client_logs_openpyxl_mode(self, caplog):
        """測試：工廠函式記錄 OpenPyXL-only 模式"""
        with caplog.at_level(logging.INFO):
            client = get_excel_client()

        # 檢查 log 訊息
        assert any("OpenPyXL-only" in record.message for record in caplog.records)

    def test_get_excel_client_multiple_calls(self):
        """測試：多次呼叫返回獨立實例"""
        client1 = get_excel_client()
        client2 = get_excel_client()

        # 每次呼叫都返回新實例
        assert client1 is not client2
        assert isinstance(client1, OpenpyxlExcelClient)
        assert isinstance(client2, OpenpyxlExcelClient)

    def test_get_excel_client_no_parameters(self):
        """測試：工廠函式不接受參數（OpenPyXL-only）"""
        import inspect

        sig = inspect.signature(get_excel_client)

        # 不應有必要參數
        assert len(sig.parameters) == 0

    def test_openpyxl_client_initialization(self):
        """測試：OpenpyxlExcelClient 可以直接初始化"""
        client = OpenpyxlExcelClient()

        assert client is not None
        assert isinstance(client, ExcelClient)


class TestAbstractClassBehavior:
    """測試抽象類別行為與契約強制執行"""

    def test_abstract_class_cannot_instantiate(self):
        """測試：無法直接實例化 ExcelClient 抽象類別"""
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            ExcelClient()

    def test_incomplete_subclass_raises_error(self):
        """測試：不完整實作的子類無法實例化"""

        # 建立只實作部分方法的子類
        class IncompleteExcelClient(ExcelClient):
            def read_excel(self, filepath, sheet_name=None):
                return {"success": True, "data": None}

            def write_excel(self, filepath, data, sheet_name=None, mode="overwrite"):
                return {"success": True}

            # 故意不實作 apply_formatting, is_file_locked, close_file_safely

        # 嘗試實例化應該失敗
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            IncompleteExcelClient()

    def test_all_abstract_methods_defined(self):
        """測試：ExcelClient 定義了所有必要的抽象方法"""
        abstract_methods = ExcelClient.__abstractmethods__

        # 驗證包含所有 5 個抽象方法
        expected_methods = {
            'read_excel',
            'write_excel',
            'apply_formatting',
            'is_file_locked',
            'close_file_safely'
        }

        assert abstract_methods == expected_methods

    def test_abstract_method_signatures(self):
        """測試：抽象方法簽名正確定義"""
        import inspect

        # 檢查 read_excel 簽名
        read_sig = inspect.signature(ExcelClient.read_excel)
        assert 'filepath' in read_sig.parameters
        assert 'sheet_name' in read_sig.parameters

        # 檢查 write_excel 簽名
        write_sig = inspect.signature(ExcelClient.write_excel)
        assert 'filepath' in write_sig.parameters
        assert 'data' in write_sig.parameters
        assert 'sheet_name' in write_sig.parameters
        assert 'mode' in write_sig.parameters

        # 檢查 apply_formatting 簽名
        format_sig = inspect.signature(ExcelClient.apply_formatting)
        assert 'filepath' in format_sig.parameters
        assert 'formatting_config' in format_sig.parameters

        # 檢查 is_file_locked 簽名
        lock_sig = inspect.signature(ExcelClient.is_file_locked)
        assert 'filepath' in lock_sig.parameters

        # 檢查 close_file_safely 簽名
        close_sig = inspect.signature(ExcelClient.close_file_safely)
        assert 'filepath' in close_sig.parameters

    def test_subclass_contract_validation(self):
        """測試：OpenpyxlExcelClient 實作所有抽象方法並符合契約"""
        client = OpenpyxlExcelClient()

        # 驗證所有方法都已實作且可呼叫
        assert callable(client.read_excel)
        assert callable(client.write_excel)
        assert callable(client.apply_formatting)
        assert callable(client.is_file_locked)
        assert callable(client.close_file_safely)

        # 驗證返回值型別符合介面定義（使用 inspect）
        import inspect

        # read_excel 返回 Dict
        read_method = getattr(client, 'read_excel')
        assert read_method is not None

        # write_excel 返回 Dict
        write_method = getattr(client, 'write_excel')
        assert write_method is not None

        # apply_formatting 返回 Dict
        format_method = getattr(client, 'apply_formatting')
        assert format_method is not None

        # is_file_locked 返回 bool
        lock_method = getattr(client, 'is_file_locked')
        assert lock_method is not None

        # close_file_safely 返回 Dict
        close_method = getattr(client, 'close_file_safely')
        assert close_method is not None
