"""
Unit Tests for build_kb.py (Phase 1-2 Refactored)

Tests the Excel interaction areas that now use Phase 1-1/1-2 refactored utilities.
Focus on verifying safe_excel_operation(), close_excel_if_open(), and
apply_excel_formatting_local() usage.
"""

import json
import os
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch, call, Mock

import pandas as pd
import pytest
import numpy as np

import build_kb


# ========== Test Module Initialization ==========

def test_no_com_imports():
    """驗證 build_kb.py 無 COM 相關 import"""
    import inspect
    source = inspect.getsource(build_kb)

    # 確保沒有 COM 相關 import
    assert "win32com" not in source
    assert "pythoncom" not in source
    assert "HAS_WIN32" not in source


def test_phase_1_2_imports_present():
    """驗證 Phase 1-2 imports 存在"""
    import inspect
    source = inspect.getsource(build_kb)

    # 應該從 utils.excel_utils 匯入重構後的函式
    assert "from utils.excel_utils import close_excel_if_open" in source
    assert "from utils.excel_utils import" in source and "apply_excel_formatting_local" in source

    # 應該從 utils.resource_manager 匯入 safe_excel_operation
    assert "from utils.resource_manager import safe_excel_operation" in source


def test_legacy_functions_removed():
    """驗證 legacy COM 函式已移除"""
    import inspect
    source = inspect.getsource(build_kb)

    # 確認有註解說明這些函式已移除
    assert "Legacy COM functions removed" in source
    assert "ensure_excel_opened() [deprecated" in source
    assert "kill_all_excel_processes() [removed" in source


# ========== Test Helper Functions ==========

def test_compose_text_from_excel(capsys):
    """測試從 Excel row 組合 text"""
    row = {
        "id": "INC12345",
        "subcategory": "網路問題",
        "component": "Exchange",
        "affected_entity": "Email",
        "location": "Taipei",
        "problem": "無法收信",
        "solution": "重新啟動服務",
        "opened": "2024-01-01 10:00:00",
        "analysisTime": "2024-01-01 11:00:00"
    }

    text = build_kb.compose_text_from_excel(row)

    assert "網路問題" in text
    assert "Exchange" in text
    assert "Email" in text
    assert "Taipei" in text
    assert "無法收信" in text
    assert "重新啟動服務" in text

    captured = capsys.readouterr()
    assert "INC12345" in captured.out


def test_compose_text_from_excel_with_missing_fields(capsys):
    """測試組合 text 時處理缺失欄位"""
    row = {
        "id": "INC12345",
        # Missing most fields
    }

    text = build_kb.compose_text_from_excel(row)

    # 應該使用預設值
    assert "未分類" in text
    assert "未知模組" in text
    assert "未指定元件" in text
    assert "未提供" in text


def test_get_sync_target_path():
    """測試取得同步目標路徑"""
    with patch.object(build_kb, '_read_sync_path', return_value='/test/path'):
        result = build_kb.get_sync_target_path()
        assert result == os.path.join('/test/path', 'IncidentAnalysisDB.xlsx')


# ========== Test backup_sqlite_db() ==========

def test_backup_sqlite_db_creates_backup(tmp_path):
    """測試備份 SQLite 資料庫"""
    db_path = tmp_path / "test.db"
    db_path.write_text("dummy db content")

    backup_dir = tmp_path / "backup"

    build_kb.backup_sqlite_db(str(db_path), str(backup_dir))

    # 檢查備份目錄已建立
    assert backup_dir.exists()

    # 檢查備份檔案已建立
    backup_files = list(backup_dir.glob("test_backup_*.db"))
    assert len(backup_files) == 1


def test_backup_sqlite_db_removes_old_backups(tmp_path, capsys):
    """測試備份時移除舊備份"""
    db_path = tmp_path / "test.db"
    db_path.write_text("dummy db content")

    backup_dir = tmp_path / "backup"
    backup_dir.mkdir()

    # 建立舊備份
    old_backup = backup_dir / "test_backup_20240101_000000.db"
    old_backup.write_text("old backup")

    build_kb.backup_sqlite_db(str(db_path), str(backup_dir))

    # 舊備份應該被移除
    assert not old_backup.exists()

    captured = capsys.readouterr()
    assert "已移除舊備份" in captured.out


def test_backup_sqlite_db_nonexistent_file(tmp_path, capsys):
    """測試備份不存在的資料庫"""
    db_path = tmp_path / "nonexistent.db"
    backup_dir = tmp_path / "backup"

    build_kb.backup_sqlite_db(str(db_path), str(backup_dir))

    captured = capsys.readouterr()
    assert "資料庫檔案不存在" in captured.out


# ========== Test sync_sqlite_to_excel() ==========

def test_sync_sqlite_to_excel_uses_close_excel_if_open(tmp_path):
    """測試 sync_sqlite_to_excel 使用 close_excel_if_open"""
    db_path = tmp_path / "test.db"
    excel_path = tmp_path / "test.xlsx"

    # 建立測試資料庫
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE metadata (
            id TEXT,
            text TEXT,
            subcategory TEXT,
            component TEXT,
            affected_entity TEXT,
            location TEXT,
            opened TEXT,
            analysisTime TEXT
        )
    """)
    conn.execute("""
        INSERT INTO metadata (id, text, analysisTime)
        VALUES ('INC001', 'test', '2024-01-01 10:00:00')
    """)
    conn.commit()
    conn.close()

    with patch('build_kb.close_excel_if_open') as mock_close:
        with patch('build_kb.safe_excel_operation') as mock_safe_op:
            with patch('build_kb.apply_excel_formatting_local') as mock_format:
                # Mock safe_excel_operation context manager
                mock_safe_op.return_value.__enter__ = MagicMock(return_value=excel_path)
                mock_safe_op.return_value.__exit__ = MagicMock(return_value=False)

                build_kb.sync_sqlite_to_excel(str(db_path), str(excel_path))

                # 驗證有呼叫 close_excel_if_open
                mock_close.assert_called_with(str(excel_path))


def test_sync_sqlite_to_excel_uses_safe_excel_operation(tmp_path):
    """測試 sync_sqlite_to_excel 使用 safe_excel_operation"""
    db_path = tmp_path / "test.db"
    excel_path = tmp_path / "test.xlsx"

    # 建立測試資料庫
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE metadata (
            id TEXT,
            text TEXT,
            subcategory TEXT,
            component TEXT,
            affected_entity TEXT,
            location TEXT,
            opened TEXT,
            analysisTime TEXT
        )
    """)
    conn.execute("""
        INSERT INTO metadata (id, text, analysisTime)
        VALUES ('INC001', 'test', '2024-01-01 10:00:00')
    """)
    conn.commit()
    conn.close()

    with patch('build_kb.close_excel_if_open'):
        with patch('build_kb.safe_excel_operation') as mock_safe_op:
            with patch('build_kb.apply_excel_formatting_local'):
                # Mock context manager
                mock_safe_op.return_value.__enter__ = MagicMock(return_value=excel_path)
                mock_safe_op.return_value.__exit__ = MagicMock(return_value=False)

                build_kb.sync_sqlite_to_excel(str(db_path), str(excel_path))

                # 驗證有呼叫 safe_excel_operation
                mock_safe_op.assert_called()


def test_sync_sqlite_to_excel_uses_apply_formatting(tmp_path):
    """測試 sync_sqlite_to_excel 使用 apply_excel_formatting_local"""
    db_path = tmp_path / "test.db"
    excel_path = tmp_path / "test.xlsx"

    # 建立測試資料庫
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE metadata (
            id TEXT,
            text TEXT,
            subcategory TEXT,
            component TEXT,
            affected_entity TEXT,
            location TEXT,
            opened TEXT,
            analysisTime TEXT
        )
    """)
    conn.execute("""
        INSERT INTO metadata (id, text, analysisTime)
        VALUES ('INC001', 'test', '2024-01-01 10:00:00')
    """)
    conn.commit()
    conn.close()

    with patch('build_kb.close_excel_if_open'):
        with patch('build_kb.safe_excel_operation') as mock_safe_op:
            with patch('build_kb.apply_excel_formatting_local') as mock_format:
                mock_safe_op.return_value.__enter__ = MagicMock(return_value=excel_path)
                mock_safe_op.return_value.__exit__ = MagicMock(return_value=False)

                build_kb.sync_sqlite_to_excel(str(db_path), str(excel_path))

                # 驗證有呼叫 apply_excel_formatting_local
                mock_format.assert_called_with(str(excel_path))


def test_sync_sqlite_to_excel_empty_database(tmp_path, capsys):
    """測試同步空資料庫"""
    db_path = tmp_path / "test.db"
    excel_path = tmp_path / "test.xlsx"

    # 建立空資料庫
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE metadata (
            id TEXT,
            text TEXT,
            analysisTime TEXT
        )
    """)
    conn.commit()
    conn.close()

    with patch('build_kb.close_excel_if_open'):
        build_kb.sync_sqlite_to_excel(str(db_path), str(excel_path))

    captured = capsys.readouterr()
    assert "本地 DB 資料表為空" in captured.out


def test_sync_sqlite_to_excel_nonexistent_target_dir(tmp_path, capsys):
    """測試目標目錄不存在時跳過同步"""
    db_path = tmp_path / "test.db"
    excel_path = tmp_path / "nonexistent_dir" / "test.xlsx"

    # 建立測試資料庫
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE metadata (
            id TEXT,
            text TEXT,
            analysisTime TEXT
        )
    """)
    conn.execute("""
        INSERT INTO metadata (id, text, analysisTime)
        VALUES ('INC001', 'test', '2024-01-01 10:00:00')
    """)
    conn.commit()
    conn.close()

    with patch('build_kb.close_excel_if_open'):
        build_kb.sync_sqlite_to_excel(str(db_path), str(excel_path))

    captured = capsys.readouterr()
    assert "目標 Excel 資料夾不存在" in captured.out


# ========== Test sync_excel_row_to_sqlite_custom() ==========

def test_sync_excel_row_to_sqlite_uses_close_excel_if_open(tmp_path):
    """測試 sync_excel_row_to_sqlite_custom 使用 close_excel_if_open"""
    db_path = tmp_path / "test.db"
    excel_path = tmp_path / "test.xlsx"

    # 建立測試 Excel
    df = pd.DataFrame([{
        "id": "INC001",
        "subcategory": "網路",
        "component": "Switch",
        "affected_entity": "Network",
        "location": "Taipei",
        "opened": "2024-01-01",
        "analysisTime": "2024-01-01",
        "problem": "斷線",
        "solution": "重啟"
    }])
    df.to_excel(excel_path, index=False)

    with patch('build_kb.close_excel_if_open') as mock_close:
        with patch('build_kb.sync_faiss_with_sqlite'):
            with patch('build_kb.sync_sqlite_to_excel'):
                build_kb.sync_excel_row_to_sqlite_custom(
                    str(excel_path),
                    str(db_path)
                )

                # 驗證呼叫了 close_excel_if_open (應該呼叫 2 次)
                assert mock_close.call_count >= 1


def test_sync_excel_row_to_sqlite_nonexistent_excel(tmp_path, capsys):
    """測試同步不存在的 Excel 檔案"""
    db_path = tmp_path / "test.db"
    excel_path = tmp_path / "nonexistent.xlsx"

    result = build_kb.sync_excel_row_to_sqlite_custom(
        str(excel_path),
        str(db_path)
    )

    assert result is False
    captured = capsys.readouterr()
    assert "Excel 檔案不存在" in captured.out


def test_sync_excel_row_to_sqlite_creates_table(tmp_path):
    """測試同步時建立資料表"""
    db_path = tmp_path / "test.db"
    excel_path = tmp_path / "test.xlsx"

    # 建立測試 Excel
    df = pd.DataFrame([{
        "id": "INC001",
        "subcategory": "網路",
        "component": "Switch",
        "affected_entity": "Network",
        "location": "Taipei",
        "opened": "2024-01-01",
        "analysisTime": "2024-01-01",
        "problem": "斷線",
        "solution": "重啟"
    }])
    df.to_excel(excel_path, index=False)

    with patch('build_kb.close_excel_if_open'):
        with patch('build_kb.sync_faiss_with_sqlite'):
            with patch('build_kb.sync_sqlite_to_excel'):
                build_kb.sync_excel_row_to_sqlite_custom(
                    str(excel_path),
                    str(db_path)
                )

    # 驗證資料表已建立
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()

    assert "metadata" in tables


# ========== Test sync_faiss_with_sqlite() ==========

def test_sync_faiss_with_sqlite_empty_database(tmp_path, capsys):
    """測試同步空資料庫時移除 FAISS 檔案"""
    db_path = tmp_path / "test.db"

    # 建立空資料庫
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE metadata (
            id TEXT,
            text TEXT
        )
    """)
    conn.commit()
    conn.close()

    # 建立假的 FAISS 檔案
    kb_index = Path("kb_index.faiss")
    kb_texts = Path("kb_texts.pkl")
    kb_index.touch()
    kb_texts.touch()

    try:
        build_kb.sync_faiss_with_sqlite(str(db_path))

        # 驗證檔案已移除
        assert not kb_index.exists()
        assert not kb_texts.exists()

        captured = capsys.readouterr()
        assert "SQLite 無資料" in captured.out
    finally:
        # 清理
        if kb_index.exists():
            kb_index.unlink()
        if kb_texts.exists():
            kb_texts.unlink()


@pytest.mark.slow
def test_sync_faiss_with_sqlite_builds_index(tmp_path):
    """測試同步時建立 FAISS index"""
    db_path = tmp_path / "test.db"

    # 建立測試資料庫
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE metadata (
            id TEXT,
            text TEXT
        )
    """)
    conn.execute("INSERT INTO metadata (id, text) VALUES ('INC001', 'test problem and solution')")
    conn.execute("INSERT INTO metadata (id, text) VALUES ('INC002', 'another ticket description')")
    conn.commit()
    conn.close()

    # Mock SentenceTransformer to avoid loading actual model
    with patch('build_kb.SentenceTransformer') as mock_model_class:
        mock_model = MagicMock()
        mock_model.encode.return_value = np.random.rand(2, 384).astype('float32')
        mock_model_class.return_value = mock_model

        kb_index = Path("kb_index.faiss")
        kb_texts = Path("kb_texts.pkl")

        try:
            build_kb.sync_faiss_with_sqlite(str(db_path))

            # 驗證 FAISS 檔案已建立
            assert kb_index.exists()
            assert kb_texts.exists()
        finally:
            # 清理
            if kb_index.exists():
                kb_index.unlink()
            if kb_texts.exists():
                kb_texts.unlink()


# ========== Test ensure_metadata_table() ==========

def test_ensure_metadata_table_creates_table(tmp_path):
    """測試 ensure_metadata_table 建立資料表"""
    db_path = tmp_path / "test.db"

    build_kb.ensure_metadata_table(str(db_path))

    # 驗證資料表已建立
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()

    assert "metadata" in tables


def test_ensure_metadata_table_idempotent(tmp_path):
    """測試 ensure_metadata_table 可重複執行"""
    db_path = tmp_path / "test.db"

    # 第一次建立
    build_kb.ensure_metadata_table(str(db_path))

    # 第二次建立（應該不會出錯）
    build_kb.ensure_metadata_table(str(db_path))

    # 驗證資料表仍存在
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    conn.close()

    assert "metadata" in tables


# ========== Test File Opening Records ==========

def test_mark_file_as_opened(tmp_path):
    """測試記錄檔案開啟狀態"""
    record_path = tmp_path / "temp_open_files.json"

    with patch.object(build_kb, 'TEMP_RECORD_PATH', str(record_path)):
        build_kb.mark_file_as_opened("test.xlsx")

        # 驗證記錄已寫入
        assert record_path.exists()

        import json
        with open(record_path) as f:
            data = json.load(f)

        assert data["test.xlsx"] is True


def test_unmark_file_as_opened(tmp_path):
    """測試移除檔案開啟記錄"""
    record_path = tmp_path / "temp_open_files.json"

    with patch.object(build_kb, 'TEMP_RECORD_PATH', str(record_path)):
        # 先記錄
        build_kb.mark_file_as_opened("test.xlsx")

        # 然後移除
        build_kb.unmark_file_as_opened("test.xlsx")

        import json
        with open(record_path) as f:
            data = json.load(f)

        assert "test.xlsx" not in data


def test_load_open_file_record_nonexistent(tmp_path):
    """測試讀取不存在的記錄檔案"""
    record_path = tmp_path / "nonexistent.json"

    with patch.object(build_kb, 'TEMP_RECORD_PATH', str(record_path)):
        result = build_kb.load_open_file_record()

        assert result == {}


# ========== Integration Tests ==========

def test_no_legacy_function_definitions():
    """驗證 legacy 函式已不存在於模組中"""
    # 這些函式應該已從 build_kb 移除
    assert not hasattr(build_kb, 'kill_all_excel_processes')


def test_uses_refactored_utilities():
    """驗證使用 Phase 1-2 refactored utilities"""
    # 應該從 utils.excel_utils 匯入
    assert hasattr(build_kb, 'close_excel_if_open')
    assert hasattr(build_kb, 'apply_excel_formatting_local')

    # 應該從 utils.resource_manager 匯入
    assert hasattr(build_kb, 'safe_excel_operation')


def test_module_imports_successfully():
    """測試模組可成功匯入"""
    # 這個測試本身就證明模組可以匯入
    assert build_kb is not None
    assert hasattr(build_kb, 'sync_sqlite_to_excel')
    assert hasattr(build_kb, 'sync_excel_row_to_sqlite_custom')
    assert hasattr(build_kb, 'sync_faiss_with_sqlite')


# ========== Phase 15: Sync Status Tests ==========

def test_ensure_metadata_table_has_sync_status_column(tmp_path):
    """測試 ensure_metadata_table 建立包含 sync_status 欄位的資料表"""
    db_path = tmp_path / "test.db"

    build_kb.ensure_metadata_table(str(db_path))

    # 驗證 sync_status 欄位存在
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("PRAGMA table_info(metadata)")
    columns = [row[1] for row in cursor.fetchall()]
    conn.close()

    assert "sync_status" in columns


def test_ensure_metadata_table_migrates_existing_table(tmp_path):
    """測試 ensure_metadata_table 為現有資料表新增 sync_status 欄位"""
    db_path = tmp_path / "test.db"

    # 建立沒有 sync_status 的舊資料表
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        CREATE TABLE metadata (
            id TEXT,
            text TEXT
        )
    """)
    conn.execute("INSERT INTO metadata (id, text) VALUES ('INC001', 'test')")
    conn.commit()
    conn.close()

    # 執行 migration
    build_kb.ensure_metadata_table(str(db_path))

    # 驗證 sync_status 欄位已新增
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("PRAGMA table_info(metadata)")
    columns = [row[1] for row in cursor.fetchall()]

    # 驗證舊資料仍存在
    cursor = conn.execute("SELECT id FROM metadata")
    rows = cursor.fetchall()
    conn.close()

    assert "sync_status" in columns
    assert len(rows) == 1


# ========== Phase 15: sync_json_data_to_sqlite Tests ==========

def test_sync_json_data_to_sqlite_empty_directory(tmp_path, capsys):
    """測試同步空的 json_data 目錄"""
    json_dir = tmp_path / "json_data"
    json_dir.mkdir()
    db_path = tmp_path / "test.db"

    # 直接傳入參數
    result = build_kb.sync_json_data_to_sqlite(
        json_data_dir=str(json_dir),
        sqlite_db_path=str(db_path)
    )

    assert result["total"] == 0
    assert result["inserted"] == 0


def test_sync_json_data_to_sqlite_with_json_files(tmp_path):
    """測試從 json_data 同步到 SQLite"""
    json_dir = tmp_path / "json_data"
    json_dir.mkdir()
    db_path = tmp_path / "test.db"

    # 建立測試 JSON 檔案
    test_data = {
        "uid": "test_uid_001",
        "file": "test.xlsx",
        "time": "2024-01-01 10:00:00",
        "data": [
            {
                "id": "INC001",
                "problem": "測試問題",
                "solution": "測試解決方案",
                "subcategory": "網路",
                "component": "Switch",
                "affected_entity": "Network",
                "location": "Taipei",
                "opened": "2024-01-01"
            }
        ]
    }
    json_file = json_dir / "test_uid_001.json"
    json_file.write_text(json.dumps(test_data, ensure_ascii=False), encoding='utf-8')

    # 直接傳入參數
    result = build_kb.sync_json_data_to_sqlite(
        json_data_dir=str(json_dir),
        sqlite_db_path=str(db_path)
    )

    assert result["total"] == 1
    assert result["inserted"] == 1

    # 驗證資料已寫入 SQLite
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("SELECT id, sync_status FROM metadata")
    rows = cursor.fetchall()
    conn.close()

    assert len(rows) == 1
    assert rows[0][0] == "INC001"
    assert rows[0][1] == "pending"


def test_sync_json_data_to_sqlite_skips_existing(tmp_path):
    """測試同步時跳過已存在的記錄"""
    json_dir = tmp_path / "json_data"
    json_dir.mkdir()
    db_path = tmp_path / "test.db"

    # 先建立資料庫
    build_kb.ensure_metadata_table(str(db_path))
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        INSERT INTO metadata (id, text, sync_status)
        VALUES ('INC001', 'existing', 'synced')
    """)
    conn.commit()
    conn.close()

    # 建立測試 JSON
    test_data = {
        "uid": "test_uid_001",
        "data": [{"id": "INC001", "problem": "new problem"}]
    }
    json_file = json_dir / "test_uid_001.json"
    json_file.write_text(json.dumps(test_data), encoding='utf-8')

    # 直接傳入參數
    result = build_kb.sync_json_data_to_sqlite(
        json_data_dir=str(json_dir),
        sqlite_db_path=str(db_path)
    )

    assert result["skipped"] == 1
    assert result["inserted"] == 0


# ========== Phase 15: Sync Status Query Tests ==========

def test_get_sync_status_summary(tmp_path):
    """測試取得同步狀態摘要"""
    db_path = tmp_path / "test.db"

    # 建立測試資料
    build_kb.ensure_metadata_table(str(db_path))
    conn = sqlite3.connect(str(db_path))
    conn.execute("INSERT INTO metadata (id, text, sync_status) VALUES ('INC001', 'a', 'pending')")
    conn.execute("INSERT INTO metadata (id, text, sync_status) VALUES ('INC002', 'b', 'pending')")
    conn.execute("INSERT INTO metadata (id, text, sync_status) VALUES ('INC003', 'c', 'synced')")
    conn.commit()
    conn.close()

    # 直接傳入參數
    summary = build_kb.get_sync_status_summary(sqlite_db_path=str(db_path))

    assert summary["pending"] == 2
    assert summary["synced"] == 1
    assert summary["total"] == 3


def test_get_pending_sync_count(tmp_path):
    """測試取得待同步筆數"""
    db_path = tmp_path / "test.db"

    # 建立測試資料
    build_kb.ensure_metadata_table(str(db_path))
    conn = sqlite3.connect(str(db_path))
    conn.execute("INSERT INTO metadata (id, text, sync_status) VALUES ('INC001', 'a', 'pending')")
    conn.execute("INSERT INTO metadata (id, text, sync_status) VALUES ('INC002', 'b', 'synced')")
    conn.commit()
    conn.close()

    # 直接傳入參數
    count = build_kb.get_pending_sync_count(sqlite_db_path=str(db_path))

    assert count == 1


def test_update_sync_status(tmp_path):
    """測試更新同步狀態"""
    db_path = tmp_path / "test.db"

    # 建立測試資料
    build_kb.ensure_metadata_table(str(db_path))
    conn = sqlite3.connect(str(db_path))
    conn.execute("INSERT INTO metadata (id, text, sync_status) VALUES ('INC001', 'a', 'pending')")
    conn.execute("INSERT INTO metadata (id, text, sync_status) VALUES ('INC002', 'b', 'pending')")
    conn.commit()
    conn.close()

    # 直接傳入參數
    build_kb.update_sync_status(['INC001'], 'synced', sqlite_db_path=str(db_path))

    # 驗證狀態已更新
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("SELECT id, sync_status FROM metadata ORDER BY id")
    rows = cursor.fetchall()
    conn.close()

    assert rows[0] == ('INC001', 'synced')
    assert rows[1] == ('INC002', 'pending')


# ========== Phase 15: Export to OneDrive Tests ==========

def test_export_to_onedrive_excel_creates_file(tmp_path):
    """測試匯出到 OneDrive Excel"""
    db_path = tmp_path / "test.db"
    onedrive_path = tmp_path / "OneDrive" / "IncidentAnalysisDB.xlsx"
    onedrive_path.parent.mkdir(parents=True)

    # 建立測試資料
    build_kb.ensure_metadata_table(str(db_path))
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        INSERT INTO metadata (id, text, subcategory, sync_status)
        VALUES ('INC001', 'test content', '網路', 'pending')
    """)
    conn.commit()
    conn.close()

    # 直接傳入參數
    with patch('build_kb.close_excel_if_open'):
        result = build_kb.export_to_onedrive_excel(
            sqlite_db_path=str(db_path),
            excel_path=str(onedrive_path)
        )

    assert result["success"] is True
    assert result["exported"] == 1
    assert onedrive_path.exists()


def test_export_to_onedrive_excel_updates_sync_status(tmp_path):
    """測試匯出後更新 sync_status 為 synced"""
    db_path = tmp_path / "test.db"
    onedrive_path = tmp_path / "OneDrive" / "IncidentAnalysisDB.xlsx"
    onedrive_path.parent.mkdir(parents=True)

    # 建立測試資料
    build_kb.ensure_metadata_table(str(db_path))
    conn = sqlite3.connect(str(db_path))
    conn.execute("""
        INSERT INTO metadata (id, text, sync_status)
        VALUES ('INC001', 'test', 'pending')
    """)
    conn.commit()
    conn.close()

    # 直接傳入參數
    with patch('build_kb.close_excel_if_open'):
        build_kb.export_to_onedrive_excel(
            sqlite_db_path=str(db_path),
            excel_path=str(onedrive_path)
        )

    # 驗證狀態已更新
    conn = sqlite3.connect(str(db_path))
    cursor = conn.execute("SELECT sync_status FROM metadata WHERE id='INC001'")
    status = cursor.fetchone()[0]
    conn.close()

    assert status == "synced"


def test_export_to_onedrive_excel_invalid_path(tmp_path):
    """測試匯出到不存在的路徑"""
    db_path = tmp_path / "test.db"

    # 建立測試資料
    build_kb.ensure_metadata_table(str(db_path))
    conn = sqlite3.connect(str(db_path))
    conn.execute("INSERT INTO metadata (id, text) VALUES ('INC001', 'test')")
    conn.commit()
    conn.close()

    # 直接傳入參數
    result = build_kb.export_to_onedrive_excel(
        sqlite_db_path=str(db_path),
        excel_path='/nonexistent/path/file.xlsx'
    )

    assert result["success"] is False
    assert "不存在" in result.get("message", "") or "error" in result


# ========== Phase 15: Remove Record from Excel Tests ==========

def test_remove_record_from_onedrive_excel(tmp_path):
    """測試從 OneDrive Excel 移除記錄"""
    onedrive_path = tmp_path / "OneDrive" / "IncidentAnalysisDB.xlsx"
    onedrive_path.parent.mkdir(parents=True)

    # 建立測試 Excel
    df = pd.DataFrame([
        {"id": "INC001", "text": "test1"},
        {"id": "INC002", "text": "test2"},
        {"id": "INC003", "text": "test3"}
    ])
    df.to_excel(onedrive_path, index=False)

    # 直接傳入 excel_path 參數
    with patch('build_kb.close_excel_if_open'):
        result = build_kb.remove_record_from_onedrive_excel(
            ['INC001', 'INC003'],
            excel_path=str(onedrive_path)
        )

    assert result["success"] is True
    assert result["removed"] == 2

    # 驗證記錄已移除
    df_after = pd.read_excel(onedrive_path)
    assert len(df_after) == 1
    assert df_after.iloc[0]["id"] == "INC002"


def test_remove_record_from_onedrive_excel_file_not_exists(tmp_path):
    """測試移除記錄時 Excel 不存在"""
    # 直接傳入 excel_path 參數
    result = build_kb.remove_record_from_onedrive_excel(
        ['INC001'],
        excel_path=str(tmp_path / "nonexistent.xlsx")
    )

    assert result["success"] is True
    assert result["removed"] == 0


# ========== Phase 15: compose_text_from_json Tests ==========

def test_compose_text_from_json():
    """測試從 JSON 組合 text"""
    record = {
        "id": "INC12345",
        "subcategory": "網路問題",
        "component": "Exchange",
        "affected_entity": "Email",
        "location": "Taipei",
        "problem": "無法收信",
        "solution": "重新啟動服務"
    }

    text = build_kb.compose_text_from_json(record)

    assert "網路問題" in text
    assert "Exchange" in text
    assert "Email" in text
    assert "Taipei" in text
    assert "無法收信" in text
    assert "重新啟動服務" in text


def test_compose_text_from_json_with_missing_fields():
    """測試組合 text 時處理缺失欄位"""
    record = {"id": "INC12345"}

    text = build_kb.compose_text_from_json(record)

    # 應該使用預設值
    assert "未分類" in text
    assert "未知模組" in text
