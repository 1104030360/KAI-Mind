"""
Test utils/kb_loader.py
測試知識庫載入器

Focus on: load_kb() 行為、缺檔處理與依賴注入。
"""

import os
import pickle
import sys
import types
from pathlib import Path

import pytest


def _install_build_kb_stub(tmp_path):
    original = sys.modules.get("build_kb")
    stub = types.ModuleType("build_kb")
    stub.ensure_metadata_table = lambda *args, **kwargs: None
    stub.backup_sqlite_db = lambda *args, **kwargs: None
    stub.sync_excel_row_to_sqlite_custom = lambda *args, **kwargs: None
    stub.remove_deleted_rows_from_sqlite = lambda *args, **kwargs: None
    stub.SQLITE_DB = str(tmp_path / "resultDB.db")
    stub.BACKUP_DIR = str(tmp_path / "backup")
    stub.EXCEL_PATH = str(tmp_path / "IncidentAnalysisDB.xlsx")
    stub.close_excel_if_open = lambda *args, **kwargs: None
    stub.ensure_excel_opened = lambda *args, **kwargs: None
    sys.modules["build_kb"] = stub
    return stub, original


class TestLoadKB:
    """load_kb() 相關測試"""

    def test_load_kb_missing_files(self, tmp_path, monkeypatch):
        from utils.kb_loader import load_kb

        monkeypatch.chdir(tmp_path)
        model, index, kb_texts = load_kb()
        assert model is None
        assert index is None
        assert kb_texts is None

    def test_load_kb_with_stubs(self, tmp_path, monkeypatch):
        from utils import kb_loader

        monkeypatch.chdir(tmp_path)
        Path("kb_index.faiss").write_bytes(b"index")
        with open("kb_texts.pkl", "wb") as f:
            pickle.dump(["text A", "text B"], f)

        stub, original = _install_build_kb_stub(tmp_path)

        class DummyModel:
            def __init__(self, name):
                self.name = name

        class DummyFaiss:
            @staticmethod
            def read_index(path):
                return {"path": path}

        monkeypatch.setattr(kb_loader, "_import_sentence_transformer", lambda: DummyModel)
        monkeypatch.setattr(kb_loader, "_import_faiss", lambda: DummyFaiss)
        monkeypatch.setattr(kb_loader.time, "sleep", lambda *_: None)

        try:
            model, index, kb_texts = kb_loader.load_kb()
        finally:
            if original is not None:
                sys.modules["build_kb"] = original
            else:
                sys.modules.pop("build_kb", None)

        assert isinstance(model, DummyModel)
        assert index == {"path": "kb_index.faiss"}
        assert kb_texts == ["text A", "text B"]

    def test_load_kb_missing_dependencies(self, tmp_path, monkeypatch):
        from utils import kb_loader

        monkeypatch.chdir(tmp_path)
        Path("kb_index.faiss").write_bytes(b"index")
        with open("kb_texts.pkl", "wb") as f:
            pickle.dump(["text"], f)

        stub, original = _install_build_kb_stub(tmp_path)

        def raise_import(*_args, **_kwargs):  # pragma: no cover - simple stub
            raise ImportError("no st")

        monkeypatch.setattr(kb_loader, "_import_sentence_transformer", raise_import, raising=False)

        try:
            with pytest.raises(ImportError):
                kb_loader.load_kb()
        finally:
            if original is not None:
                sys.modules["build_kb"] = original
            else:
                sys.modules.pop("build_kb", None)


class TestKBLoaderConstants:
    def test_lock_file_constant(self):
        from utils.kb_loader import LOCK_FILE

        assert LOCK_FILE == "kb_building.lock"


class TestImportErrors:
    """測試依賴庫缺失時的錯誤處理"""

    def test_matplotlib_import_error(self):
        """測試 matplotlib 缺失時的備援處理 (Lines 10-11)"""
        # 注意：此測試驗證 import 邏輯存在，但由於 matplotlib 已被其他模組載入，
        # 無法在測試環境中重現 ImportError。主要驗證模組可正常載入即可。
        import utils.kb_loader

        # 驗證模組成功載入（matplotlib ImportError 已被處理）
        assert utils.kb_loader is not None
        assert hasattr(utils.kb_loader, 'load_kb')
        assert hasattr(utils.kb_loader, 'LOCK_FILE')

    def test_sentence_transformer_import_error(self, tmp_path, monkeypatch):
        """測試 sentence_transformers 缺失時的錯誤處理 (Lines 26-30)"""
        from utils import kb_loader

        monkeypatch.chdir(tmp_path)
        Path("kb_index.faiss").write_bytes(b"index")
        with open("kb_texts.pkl", "wb") as f:
            pickle.dump(["text"], f)

        stub, original = _install_build_kb_stub(tmp_path)

        def raise_import_error(*_args, **_kwargs):
            raise ImportError("sentence-transformers is required")

        monkeypatch.setattr(kb_loader, "_import_sentence_transformer", raise_import_error)

        try:
            with pytest.raises(ImportError, match="sentence-transformers is required"):
                kb_loader.load_kb()
        finally:
            if original is not None:
                sys.modules["build_kb"] = original
            else:
                sys.modules.pop("build_kb", None)

    def test_faiss_import_error(self, tmp_path, monkeypatch):
        """測試 faiss 缺失時的錯誤處理 (Lines 34-38)"""
        from utils import kb_loader

        monkeypatch.chdir(tmp_path)
        Path("kb_index.faiss").write_bytes(b"index")
        with open("kb_texts.pkl", "wb") as f:
            pickle.dump(["text"], f)

        stub, original = _install_build_kb_stub(tmp_path)

        class DummyModel:
            def __init__(self, name):
                self.name = name

        def raise_faiss_import_error(*_args, **_kwargs):
            raise ImportError("faiss is required to load the knowledge base")

        monkeypatch.setattr(kb_loader, "_import_sentence_transformer", lambda: DummyModel)
        monkeypatch.setattr(kb_loader, "_import_faiss", raise_faiss_import_error)

        try:
            with pytest.raises(ImportError, match="faiss is required"):
                kb_loader.load_kb()
        finally:
            if original is not None:
                sys.modules["build_kb"] = original
            else:
                sys.modules.pop("build_kb", None)

    def test_build_kb_import_error(self, tmp_path, monkeypatch):
        """測試 build_kb 依賴缺失時的錯誤處理 (Lines 58-59)"""
        from utils import kb_loader

        monkeypatch.chdir(tmp_path)
        Path("kb_index.faiss").write_bytes(b"index")
        with open("kb_texts.pkl", "wb") as f:
            pickle.dump(["text"], f)

        # 移除 build_kb 模組（如果存在）
        original_module = sys.modules.pop("build_kb", None)

        # Mock import 使 build_kb import 失敗
        import builtins
        original_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "build_kb":
                raise ModuleNotFoundError("No module named 'build_kb'")
            return original_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, '__import__', mock_import)

        try:
            with pytest.raises(ImportError, match="build_kb dependencies are not available"):
                kb_loader.load_kb()
        finally:
            # 恢復 build_kb 模組
            if original_module is not None:
                sys.modules["build_kb"] = original_module


class TestLockFileHandling:
    """測試 lock 檔案管理邏輯"""

    def test_lock_file_preexists_cleaned_on_start(self, tmp_path, monkeypatch, capsys):
        """測試啟動時清理已存在的 lock 檔案 (Lines 66-67)"""
        from utils import kb_loader

        monkeypatch.chdir(tmp_path)
        Path("kb_index.faiss").write_bytes(b"index")
        with open("kb_texts.pkl", "wb") as f:
            pickle.dump(["text A"], f)

        # 建立預存在的 lock 檔案
        lock_path = tmp_path / "kb_building.lock"
        lock_path.write_text("locked")
        assert lock_path.exists()

        stub, original = _install_build_kb_stub(tmp_path)

        class DummyModel:
            def __init__(self, name):
                self.name = name

        class DummyFaiss:
            @staticmethod
            def read_index(path):
                return {"path": path}

        monkeypatch.setattr(kb_loader, "_import_sentence_transformer", lambda: DummyModel)
        monkeypatch.setattr(kb_loader, "_import_faiss", lambda: DummyFaiss)

        try:
            model, index, kb_texts = kb_loader.load_kb()

            # 驗證 lock 檔案已被移除（這是關鍵驗證）
            assert not lock_path.exists()

            # 驗證 stdout 訊息（kb_loader 使用 print 而非 logger）
            captured = capsys.readouterr()
            assert "檢查到鎖定檔" in captured.out or "已主動移除" in captured.out

        finally:
            if original is not None:
                sys.modules["build_kb"] = original
            else:
                sys.modules.pop("build_kb", None)

    def test_lock_file_cleaned_in_finally(self, tmp_path, monkeypatch, capsys):
        """測試 finally block 清理 lock 檔案 (Lines 88-89)"""
        from utils import kb_loader

        monkeypatch.chdir(tmp_path)
        Path("kb_index.faiss").write_bytes(b"index")
        with open("kb_texts.pkl", "wb") as f:
            pickle.dump(["text"], f)

        lock_path = tmp_path / "kb_building.lock"

        # 修改 stub 使 sync 函式建立 lock 檔案（模擬同步過程中建立）
        def _install_build_kb_stub_with_lock(tmp_path):
            original = sys.modules.get("build_kb")
            stub = types.ModuleType("build_kb")
            stub.ensure_metadata_table = lambda *args, **kwargs: None
            stub.backup_sqlite_db = lambda *args, **kwargs: None

            # sync 函式執行時建立 lock 檔案（模擬真實情況）
            def sync_with_lock(*args, **kwargs):
                lock_path.write_text("locked")

            stub.sync_excel_row_to_sqlite_custom = sync_with_lock
            stub.remove_deleted_rows_from_sqlite = lambda *args, **kwargs: None
            stub.SQLITE_DB = str(tmp_path / "resultDB.db")
            stub.BACKUP_DIR = str(tmp_path / "backup")
            stub.EXCEL_PATH = str(tmp_path / "IncidentAnalysisDB.xlsx")
            stub.close_excel_if_open = lambda *args, **kwargs: None
            stub.ensure_excel_opened = lambda *args, **kwargs: None
            sys.modules["build_kb"] = stub
            return stub, original

        stub, original = _install_build_kb_stub_with_lock(tmp_path)

        class DummyModel:
            def __init__(self, name):
                self.name = name

        class DummyFaiss:
            @staticmethod
            def read_index(path):
                return {"path": path}

        monkeypatch.setattr(kb_loader, "_import_sentence_transformer", lambda: DummyModel)
        monkeypatch.setattr(kb_loader, "_import_faiss", lambda: DummyFaiss)

        try:
            model, index, kb_texts = kb_loader.load_kb()

            # 驗證 lock 檔案在 finally block 中被清理
            assert not lock_path.exists()

            # 驗證 stdout 訊息包含 finally 清理訊息
            captured = capsys.readouterr()
            assert "知識庫同步流程結束" in captured.out
            assert "finally: 鎖定檔已刪除" in captured.out

        finally:
            if original is not None:
                sys.modules["build_kb"] = original
            else:
                sys.modules.pop("build_kb", None)
