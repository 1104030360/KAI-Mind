"""
Unit tests for repositories/base_repository.py

Tests BaseRepository class for:
- Database cursor context management
- Query execution (SELECT)
- Update execution (INSERT/UPDATE/DELETE)
- Batch operations
- Error handling
"""

import pytest
import sqlite3
from unittest.mock import patch, MagicMock, call

from repositories.base_repository import BaseRepository


class TestBaseRepositoryInit:
    """Test BaseRepository initialization"""

    def test_init_default_db_path(self):
        """Test initialization with default database path"""
        repo = BaseRepository()
        assert repo.db_path is None

    def test_init_custom_db_path(self):
        """Test initialization with custom database path"""
        custom_path = "custom.db"
        repo = BaseRepository(db_path=custom_path)
        assert repo.db_path == custom_path


class TestBaseRepositoryCursor:
    """Test database cursor context manager"""

    def test_cursor_context_manager(self, tmp_path):
        """Test cursor returns valid context manager"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)")
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)

        with repo.cursor() as cur:
            assert cur is not None
            cur.execute("INSERT INTO test (name) VALUES (?)", ("Alice",))

        # Verify commit happened
        conn = sqlite3.connect(db_path)
        cur = conn.execute("SELECT name FROM test")
        result = cur.fetchone()
        assert result[0] == "Alice"
        conn.close()

    @patch('repositories.base_repository.get_db_cursor')
    def test_cursor_uses_get_db_cursor(self, mock_get_cursor):
        """Test cursor uses core.database.get_db_cursor"""
        mock_cursor = MagicMock()
        mock_get_cursor.return_value.__enter__.return_value = mock_cursor

        repo = BaseRepository(db_path="test.db")

        with repo.cursor() as cur:
            assert cur is mock_cursor

        mock_get_cursor.assert_called_once_with("test.db")


class TestBaseRepositoryExecuteQuery:
    """Test SELECT query execution"""

    def test_execute_query_select_all(self, tmp_path):
        """Test execute_query returns all rows as dicts"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
        conn.execute("INSERT INTO users (name, age) VALUES (?, ?)", ("Alice", 30))
        conn.execute("INSERT INTO users (name, age) VALUES (?, ?)", ("Bob", 25))
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        results = repo.execute_query("SELECT * FROM users ORDER BY id")

        assert len(results) == 2
        assert results[0] == {"id": 1, "name": "Alice", "age": 30}
        assert results[1] == {"id": 2, "name": "Bob", "age": 25}

    def test_execute_query_with_params(self, tmp_path):
        """Test execute_query with parameters"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
        conn.execute("INSERT INTO users (name, age) VALUES (?, ?)", ("Alice", 30))
        conn.execute("INSERT INTO users (name, age) VALUES (?, ?)", ("Bob", 25))
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        results = repo.execute_query("SELECT * FROM users WHERE age > ?", (26,))

        assert len(results) == 1
        assert results[0]["name"] == "Alice"

    def test_execute_query_empty_result(self, tmp_path):
        """Test execute_query returns empty list when no results"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        results = repo.execute_query("SELECT * FROM users")

        assert results == []

    def test_execute_query_no_params(self, tmp_path):
        """Test execute_query without parameters"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO users (name) VALUES (?)", ("Alice",))
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        results = repo.execute_query("SELECT * FROM users")

        assert len(results) == 1
        assert results[0]["name"] == "Alice"


class TestBaseRepositoryExecuteUpdate:
    """Test INSERT/UPDATE/DELETE execution"""

    def test_execute_update_insert(self, tmp_path):
        """Test execute_update for INSERT operation"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        affected = repo.execute_update("INSERT INTO users (name) VALUES (?)", ("Alice",))

        assert affected == 1

        # Verify insertion
        results = repo.execute_query("SELECT name FROM users")
        assert len(results) == 1
        assert results[0]["name"] == "Alice"

    def test_execute_update_update(self, tmp_path):
        """Test execute_update for UPDATE operation"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
        conn.execute("INSERT INTO users (name, age) VALUES (?, ?)", ("Alice", 30))
        conn.execute("INSERT INTO users (name, age) VALUES (?, ?)", ("Bob", 25))
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        affected = repo.execute_update("UPDATE users SET age = ? WHERE name = ?", (31, "Alice"))

        assert affected == 1

        # Verify update
        results = repo.execute_query("SELECT age FROM users WHERE name = ?", ("Alice",))
        assert results[0]["age"] == 31

    def test_execute_update_delete(self, tmp_path):
        """Test execute_update for DELETE operation"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO users (name) VALUES (?)", ("Alice",))
        conn.execute("INSERT INTO users (name) VALUES (?)", ("Bob",))
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        affected = repo.execute_update("DELETE FROM users WHERE name = ?", ("Alice",))

        assert affected == 1

        # Verify deletion
        results = repo.execute_query("SELECT name FROM users")
        assert len(results) == 1
        assert results[0]["name"] == "Bob"

    def test_execute_update_no_match(self, tmp_path):
        """Test execute_update returns 0 when no rows affected"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        affected = repo.execute_update("DELETE FROM users WHERE name = ?", ("NonExistent",))

        assert affected == 0

    def test_execute_update_without_params(self, tmp_path):
        """Test execute_update without parameters"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO users (name) VALUES (?)", ("Alice",))
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        affected = repo.execute_update("DELETE FROM users")

        assert affected == 1


class TestBaseRepositoryExecuteBatch:
    """Test batch operations"""

    def test_execute_batch_insert_multiple(self, tmp_path):
        """Test execute_batch for multiple INSERT operations"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        params_list = [
            ("Alice", 30),
            ("Bob", 25),
            ("Charlie", 35)
        ]
        affected = repo.execute_batch("INSERT INTO users (name, age) VALUES (?, ?)", params_list)

        assert affected == 3

        # Verify insertions
        results = repo.execute_query("SELECT name FROM users ORDER BY id")
        assert len(results) == 3
        assert results[0]["name"] == "Alice"
        assert results[1]["name"] == "Bob"
        assert results[2]["name"] == "Charlie"

    def test_execute_batch_update_multiple(self, tmp_path):
        """Test execute_batch for multiple UPDATE operations"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
        conn.execute("INSERT INTO users (name, age) VALUES (?, ?)", ("Alice", 30))
        conn.execute("INSERT INTO users (name, age) VALUES (?, ?)", ("Bob", 25))
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        params_list = [
            (31, "Alice"),
            (26, "Bob")
        ]
        affected = repo.execute_batch("UPDATE users SET age = ? WHERE name = ?", params_list)

        assert affected == 2

        # Verify updates
        results = repo.execute_query("SELECT name, age FROM users ORDER BY name")
        assert results[0]["age"] == 31
        assert results[1]["age"] == 26

    def test_execute_batch_empty_list(self, tmp_path):
        """Test execute_batch with empty parameter list"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        affected = repo.execute_batch("INSERT INTO users (name) VALUES (?)", [])

        assert affected == 0


class TestBaseRepositoryErrorHandling:
    """Test error handling"""

    def test_execute_query_invalid_sql(self, tmp_path):
        """Test execute_query with invalid SQL raises exception"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.close()

        repo = BaseRepository(db_path=db_path)

        with pytest.raises(sqlite3.OperationalError):
            repo.execute_query("SELECT * FROM nonexistent_table")

    def test_execute_update_invalid_sql(self, tmp_path):
        """Test execute_update with invalid SQL raises exception"""
        db_path = str(tmp_path / "test.db")

        repo = BaseRepository(db_path=db_path)

        with pytest.raises(sqlite3.OperationalError):
            repo.execute_update("INSERT INTO nonexistent_table VALUES (1)")

    def test_execute_batch_invalid_params(self, tmp_path):
        """Test execute_batch with mismatched parameters"""
        db_path = str(tmp_path / "test.db")
        conn = sqlite3.connect(db_path)
        conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, age INTEGER)")
        conn.commit()
        conn.close()

        repo = BaseRepository(db_path=db_path)
        params_list = [
            ("Alice", 30),
            ("Bob",)  # Missing age parameter
        ]

        with pytest.raises(sqlite3.ProgrammingError):
            repo.execute_batch("INSERT INTO users (name, age) VALUES (?, ?)", params_list)


class TestBaseRepositoryThreadSafety:
    """Test thread-safety via core.database integration"""

    @patch('repositories.base_repository.get_db_cursor')
    def test_cursor_calls_core_database(self, mock_get_cursor):
        """Test that cursor method delegates to core.database"""
        mock_cursor = MagicMock()
        mock_get_cursor.return_value.__enter__.return_value = mock_cursor
        mock_get_cursor.return_value.__exit__.return_value = None

        repo = BaseRepository(db_path="test.db")

        with repo.cursor() as cur:
            pass

        # Verify core.database.get_db_cursor was called with correct path
        mock_get_cursor.assert_called_once_with("test.db")
