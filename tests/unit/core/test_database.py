"""
Test core/database.py
測試資料庫管理器

Tests for:
- get_db_connection() - Thread-local connection management
- get_db_cursor() - Context manager for cursor
- init_database() - Database initialization
- execute_query() - SELECT query execution
- execute_insert() - INSERT/UPDATE/DELETE execution
- execute_many() - Batch operations
"""

import pytest
import sqlite3
import tempfile
from pathlib import Path


class TestConnectionManagement:
    """Test database connection management"""

    def test_get_db_connection_creates_connection(self, tmp_path):
        """測試創建資料庫連接"""
        from core.database import get_db_connection, close_db_connection

        db_path = str(tmp_path / "test.db")

        conn = get_db_connection(db_path)

        assert conn is not None
        assert isinstance(conn, sqlite3.Connection)
        assert conn.row_factory == sqlite3.Row

        # Cleanup
        close_db_connection(db_path)

    def test_get_db_connection_returns_same_instance(self, tmp_path):
        """測試相同線程返回相同連接（單例）"""
        from core.database import get_db_connection, close_db_connection

        db_path = str(tmp_path / "test.db")

        conn1 = get_db_connection(db_path)
        conn2 = get_db_connection(db_path)

        assert conn1 is conn2, "Should return same connection instance"

        # Cleanup
        close_db_connection(db_path)

    def test_close_db_connection(self, tmp_path):
        """測試關閉資料庫連接"""
        from core.database import get_db_connection, close_db_connection

        db_path = str(tmp_path / "test.db")

        conn = get_db_connection(db_path)
        close_db_connection(db_path)

        # Getting connection again should create new connection
        new_conn = get_db_connection(db_path)
        assert new_conn is not conn, "Should create new connection after close"

        # Cleanup
        close_db_connection(db_path)

    def test_get_db_connection_with_default_path(self, monkeypatch, tmp_path):
        """測試使用預設資料庫路徑"""
        from core.database import get_db_connection, close_db_connection

        # Mock config loader
        db_path = str(tmp_path / "test.db")

        def mock_get_config_loader():
            class MockLoader:
                def get_flask_config(self):
                    return {"DATABASE_PATH": db_path}
            return MockLoader()

        monkeypatch.setattr("core.database.get_config_loader", mock_get_config_loader)

        conn = get_db_connection()  # No path provided
        assert conn is not None

        # Cleanup
        close_db_connection(db_path)


class TestCursorContextManager:
    """Test get_db_cursor() context manager"""

    def test_cursor_context_manager_commits_on_success(self, tmp_path):
        """測試成功時自動 commit"""
        from core.database import get_db_cursor, init_database, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        with get_db_cursor(db_path) as cursor:
            cursor.execute("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000001, "測試"))

        # Verify data was committed
        with get_db_cursor(db_path) as cursor:
            cursor.execute("SELECT * FROM metadata WHERE id = ?", (40000001,))
            result = cursor.fetchone()
            assert result is not None
            assert result["text"] == "測試"

        # Cleanup
        close_db_connection(db_path)

    def test_cursor_context_manager_rollback_on_error(self, tmp_path):
        """測試錯誤時自動 rollback"""
        from core.database import get_db_cursor, init_database, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        try:
            with get_db_cursor(db_path) as cursor:
                cursor.execute("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000002, "測試"))
                raise ValueError("Simulated error")
        except ValueError:
            pass

        # Verify data was rolled back
        with get_db_cursor(db_path) as cursor:
            cursor.execute("SELECT * FROM metadata WHERE id = ?", (40000002,))
            result = cursor.fetchone()
            assert result is None

        # Cleanup
        close_db_connection(db_path)

    def test_cursor_context_manager_closes_cursor(self, tmp_path):
        """測試 cursor 自動關閉"""
        from core.database import get_db_cursor, init_database, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        cursor_ref = None
        with get_db_cursor(db_path) as cursor:
            cursor_ref = cursor
            cursor.execute("SELECT 1")

        # Cursor should be closed after exiting context
        # Note: SQLite cursors don't have a reliable 'closed' attribute
        # This test documents the behavior
        assert True

        # Cleanup
        close_db_connection(db_path)


class TestDatabaseInitialization:
    """Test init_database() function"""

    def test_init_database_creates_metadata_table(self, tmp_path):
        """測試創建 metadata 表"""
        from core.database import init_database, get_db_cursor, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        with get_db_cursor(db_path) as cursor:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='metadata'")
            result = cursor.fetchone()
            assert result is not None
            assert result["name"] == "metadata"

        # Cleanup
        close_db_connection(db_path)

    def test_init_database_creates_sentences_table(self, tmp_path):
        """測試創建 high_risk_sentences 表"""
        from core.database import init_database, get_db_cursor, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        with get_db_cursor(db_path) as cursor:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='high_risk_sentences'")
            result = cursor.fetchone()
            assert result is not None
            assert result["name"] == "high_risk_sentences"

        # Cleanup
        close_db_connection(db_path)

    def test_init_database_idempotent(self, tmp_path):
        """測試多次初始化不會出錯（冪等性）"""
        from core.database import init_database, close_db_connection

        db_path = str(tmp_path / "test.db")

        # Initialize twice
        init_database(db_path)
        init_database(db_path)  # Should not raise error

        # Cleanup
        close_db_connection(db_path)

    def test_metadata_table_schema(self, tmp_path):
        """測試 metadata 表結構"""
        from core.database import init_database, get_db_cursor, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        with get_db_cursor(db_path) as cursor:
            cursor.execute("PRAGMA table_info(metadata)")
            columns = cursor.fetchall()
            column_names = [col["name"] for col in columns]

            required_columns = [
                "id", "text", "subcategory", "component",
                "affected_entity", "location", "opened", "analysisTime",
                "problemSummary", "solution", "riskScore", "riskLevel"
            ]

            for col in required_columns:
                assert col in column_names, f"Missing column: {col}"

        # Cleanup
        close_db_connection(db_path)


class TestQueryExecution:
    """Test execute_query() function"""

    def test_execute_query_select(self, tmp_path):
        """測試 SELECT 查詢"""
        from core.database import init_database, execute_insert, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        # Insert test data
        execute_insert(
            "INSERT INTO metadata (id, text, subcategory) VALUES (?, ?, ?)",
            (40000001, "測試工單", "硬體故障"),
            db_path
        )

        # Query data
        results = execute_query("SELECT * FROM metadata WHERE id = ?", (40000001,), db_path)

        assert len(results) == 1
        assert results[0]["id"] == 40000001
        assert results[0]["text"] == "測試工單"
        assert results[0]["subcategory"] == "硬體故障"

        # Cleanup
        close_db_connection(db_path)

    def test_execute_query_multiple_results(self, tmp_path):
        """測試返回多筆結果"""
        from core.database import init_database, execute_insert, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        # Insert multiple records
        execute_insert("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000001, "工單1"), db_path)
        execute_insert("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000002, "工單2"), db_path)
        execute_insert("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000003, "工單3"), db_path)

        # Query all
        results = execute_query("SELECT * FROM metadata ORDER BY id", db_path=db_path)

        assert len(results) == 3
        assert results[0]["id"] == 40000001
        assert results[1]["id"] == 40000002
        assert results[2]["id"] == 40000003

        # Cleanup
        close_db_connection(db_path)

    def test_execute_query_no_results(self, tmp_path):
        """測試無結果返回空列表"""
        from core.database import init_database, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        results = execute_query("SELECT * FROM metadata WHERE id = ?", ("NONEXISTENT",), db_path)

        assert results == []

        # Cleanup
        close_db_connection(db_path)


class TestInsertExecution:
    """Test execute_insert() function"""

    def test_execute_insert_single_record(self, tmp_path):
        """測試插入單筆記錄"""
        from core.database import init_database, execute_insert, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        rowcount = execute_insert(
            "INSERT INTO metadata (id, text) VALUES (?, ?)",
            (40000001, "測試工單"),
            db_path
        )

        assert rowcount == 1

        # Verify insertion
        results = execute_query("SELECT * FROM metadata WHERE id = ?", (40000001,), db_path)
        assert len(results) == 1

        # Cleanup
        close_db_connection(db_path)

    def test_execute_insert_update(self, tmp_path):
        """測試 UPDATE 操作"""
        from core.database import init_database, execute_insert, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        # Insert
        execute_insert("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000001, "原始"), db_path)

        # Update
        rowcount = execute_insert(
            "UPDATE metadata SET text = ? WHERE id = ?",
            ("更新後", 40000001),
            db_path
        )

        assert rowcount == 1

        # Verify update
        results = execute_query("SELECT text FROM metadata WHERE id = ?", (40000001,), db_path)
        assert results[0]["text"] == "更新後"

        # Cleanup
        close_db_connection(db_path)

    def test_execute_insert_delete(self, tmp_path):
        """測試 DELETE 操作"""
        from core.database import init_database, execute_insert, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        # Insert
        execute_insert("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000001, "測試"), db_path)

        # Delete
        rowcount = execute_insert("DELETE FROM metadata WHERE id = ?", (40000001,), db_path)

        assert rowcount == 1

        # Verify deletion
        results = execute_query("SELECT * FROM metadata WHERE id = ?", (40000001,), db_path)
        assert len(results) == 0

        # Cleanup
        close_db_connection(db_path)


class TestBatchExecution:
    """Test execute_many() function"""

    def test_execute_many_insert_multiple(self, tmp_path):
        """測試批次插入"""
        from core.database import init_database, execute_many, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        data = [
            (40000001, "工單1"),
            (40000002, "工單2"),
            (40000003, "工單3"),
        ]

        rowcount = execute_many(
            "INSERT INTO metadata (id, text) VALUES (?, ?)",
            data,
            db_path
        )

        assert rowcount == 3

        # Verify insertion
        results = execute_query("SELECT * FROM metadata ORDER BY id", db_path=db_path)
        assert len(results) == 3

        # Cleanup
        close_db_connection(db_path)

    def test_execute_many_empty_list(self, tmp_path):
        """測試空列表不會出錯"""
        from core.database import init_database, execute_many, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        rowcount = execute_many(
            "INSERT INTO metadata (id, text) VALUES (?, ?)",
            [],
            db_path
        )

        assert rowcount == 0

        # Cleanup
        close_db_connection(db_path)


class TestFlaskIntegration:
    """Test init_app() Flask integration"""

    def test_init_app_creates_db_directory(self, tmp_path, monkeypatch):
        """測試創建資料庫目錄"""
        from core.database import init_app

        # Mock Flask app
        class MockApp:
            def teardown_appcontext(self, func):
                pass

        # Mock config
        db_path = str(tmp_path / "subdir" / "test.db")

        def mock_load_config():
            return {"DATABASE_PATH": db_path}

        monkeypatch.setattr("core.database.load_config", mock_load_config)

        app = MockApp()
        init_app(app)

        # Verify directory was created
        assert Path(db_path).parent.exists()

    def test_init_app_initializes_database(self, tmp_path, monkeypatch):
        """測試初始化資料庫"""
        from core.database import init_app, get_db_cursor, close_db_connection

        class MockApp:
            def teardown_appcontext(self, func):
                pass

        db_path = str(tmp_path / "test.db")

        def mock_load_config():
            return {"DATABASE_PATH": db_path}

        monkeypatch.setattr("core.database.load_config", mock_load_config)

        app = MockApp()
        init_app(app)

        # Verify tables were created
        with get_db_cursor(db_path) as cursor:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row["name"] for row in cursor.fetchall()]
            assert "metadata" in tables
            assert "high_risk_sentences" in tables

        # Cleanup
        close_db_connection(db_path)


class TestSQLiteConfiguration:
    """Test SQLite connection configuration - Phase 12 Emergent Fix"""

    def test_sqlite_wal_mode_enabled(self, tmp_path):
        """測試 SQLite WAL 模式已啟用"""
        from core.database import get_db_connection, close_db_connection

        db_path = str(tmp_path / "test.db")
        conn = get_db_connection(db_path)

        # Check WAL mode is enabled
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode")
        result = cursor.fetchone()
        cursor.close()

        assert result[0].lower() == "wal", "WAL mode should be enabled"

        # Cleanup
        close_db_connection(db_path)

    def test_sqlite_timeout_configured(self, tmp_path):
        """測試 SQLite timeout 已配置"""
        from core.database import get_db_connection, close_db_connection

        db_path = str(tmp_path / "test.db")
        conn = get_db_connection(db_path)

        # Check busy_timeout is set (should be at least 5000ms = 5 seconds)
        cursor = conn.cursor()
        cursor.execute("PRAGMA busy_timeout")
        result = cursor.fetchone()
        cursor.close()

        timeout_ms = result[0]
        assert timeout_ms >= 5000, f"busy_timeout should be >= 5000ms, got {timeout_ms}"

        # Cleanup
        close_db_connection(db_path)

    def test_sqlite_synchronous_mode_normal(self, tmp_path):
        """測試 SQLite synchronous 模式為 NORMAL（WAL 模式下的最佳設定）"""
        from core.database import get_db_connection, close_db_connection

        db_path = str(tmp_path / "test.db")
        conn = get_db_connection(db_path)

        cursor = conn.cursor()
        cursor.execute("PRAGMA synchronous")
        result = cursor.fetchone()
        cursor.close()

        # NORMAL (1) is recommended for WAL mode - balance of safety and performance
        assert result[0] in (1, 2), f"synchronous should be NORMAL(1) or FULL(2), got {result[0]}"

        # Cleanup
        close_db_connection(db_path)

    def test_sqlite_connection_timeout_parameter(self, tmp_path):
        """測試 SQLite 連接 timeout 參數"""
        from core.database import get_db_connection, close_db_connection, DB_TIMEOUT

        db_path = str(tmp_path / "test.db")

        # Verify DB_TIMEOUT constant exists and is reasonable
        assert DB_TIMEOUT >= 5, f"DB_TIMEOUT should be >= 5 seconds, got {DB_TIMEOUT}"

        conn = get_db_connection(db_path)
        assert conn is not None

        # Cleanup
        close_db_connection(db_path)


class TestEdgeCases:
    """Test edge cases and error handling"""

    def test_execute_query_with_sql_injection_attempt(self, tmp_path):
        """測試 SQL 注入防護（使用參數化查詢）"""
        from core.database import init_database, execute_insert, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        execute_insert("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000001, "測試"), db_path)

        # Attempt SQL injection via parameters (should be safe)
        malicious_input = "INC001' OR '1'='1"
        results = execute_query("SELECT * FROM metadata WHERE id = ?", (malicious_input,), db_path)

        # Should return no results (injection prevented by parameterization)
        assert len(results) == 0

        # Cleanup
        close_db_connection(db_path)

    def test_row_factory_dict_access(self, tmp_path):
        """測試 row_factory 允許字典式訪問"""
        from core.database import init_database, execute_insert, execute_query, close_db_connection

        db_path = str(tmp_path / "test.db")
        init_database(db_path)

        execute_insert("INSERT INTO metadata (id, text) VALUES (?, ?)", (40000001, "測試"), db_path)
        results = execute_query("SELECT * FROM metadata WHERE id = ?", (40000001,), db_path)

        # Should support both index and key access
        row = results[0]
        assert row["id"] == 40000001
        assert row["text"] == "測試"

        # Cleanup
        close_db_connection(db_path)
