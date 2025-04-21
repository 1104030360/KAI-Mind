"""
Unit Tests for FAISSRepository SQLite Record Count Feature
SQLite 資料庫記錄計數功能單元測試

BDD Feature: 首頁資料庫計數應連動 SQLite
  作為用戶，當我查看首頁「資料庫：N」時，
  我希望看到的是 SQLite (resultDB.db) 的實際記錄數，
  而不是 kb_metadata.json 的記錄數。

  Scenario: 資料庫計數來自 SQLite
    Given SQLite 資料庫有 100 筆記錄
    And kb_metadata.json 有 50 筆記錄
    When 我呼叫 get_record_count()
    Then 應該回傳 100（SQLite 的數量）

  Scenario: SQLite 資料庫不存在時回傳 0
    Given SQLite 資料庫不存在
    When 我呼叫 get_record_count()
    Then 應該回傳 0

  Scenario: 刪除 json_data 後資料庫計數更新
    Given SQLite 有 100 筆記錄
    When 刪除 json_data 中的檔案（連動刪除 SQLite 記錄）
    Then get_record_count() 應回傳更新後的數量

TDD Approach: Red -> Green -> Refactor
"""

import os
import json
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest


class TestFAISSRepositorySQLiteCount:
    """Tests for SQLite-based record count in FAISSRepository"""

    @pytest.fixture
    def temp_db_dir(self, tmp_path):
        """Create a temporary directory with test database"""
        db_path = tmp_path / "resultDB.db"
        metadata_path = tmp_path / "kb_metadata.json"

        # Create SQLite database with test data
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metadata (
                internalId INTEGER PRIMARY KEY AUTOINCREMENT,
                id TEXT UNIQUE,
                text TEXT,
                subcategory TEXT,
                component TEXT,
                affected_entity TEXT,
                location TEXT,
                opened TEXT,
                analysisTime TEXT
            )
        """)

        # Insert 100 test records into SQLite
        for i in range(100):
            cursor.execute("""
                INSERT INTO metadata (id, text, subcategory)
                VALUES (?, ?, ?)
            """, (f"INC{i:08d}", f"Test record {i}", "測試類別"))

        conn.commit()
        conn.close()

        # Create kb_metadata.json with only 50 records (different count)
        metadata = [{"id": f"INC{i:08d}", "text": f"Metadata {i}"} for i in range(50)]
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f)

        return {
            "db_path": db_path,
            "metadata_path": metadata_path,
            "sqlite_count": 100,
            "metadata_count": 50
        }

    def test_get_record_count_returns_sqlite_count(self, temp_db_dir):
        """
        Test that get_record_count returns SQLite count, not metadata count.

        BDD: Given SQLite 有 100 筆, kb_metadata 有 50 筆
             When 呼叫 get_record_count()
             Then 應回傳 100
        """
        from repositories.faiss_repository import FAISSRepository

        repo = FAISSRepository()
        # Override paths for test
        repo.db_path = temp_db_dir["db_path"]
        repo.metadata_path = temp_db_dir["metadata_path"]

        count = repo.get_record_count()

        # Should return SQLite count (100), not metadata count (50)
        assert count == temp_db_dir["sqlite_count"], \
            f"Expected SQLite count {temp_db_dir['sqlite_count']}, got {count}"

    def test_get_record_count_returns_zero_when_db_not_exists(self, tmp_path):
        """
        Test that get_record_count returns 0 when SQLite doesn't exist.

        BDD: Given SQLite 資料庫不存在
             When 呼叫 get_record_count()
             Then 應回傳 0
        """
        from repositories.faiss_repository import FAISSRepository

        repo = FAISSRepository()
        # Point to non-existent database
        repo.db_path = tmp_path / "nonexistent.db"

        count = repo.get_record_count()

        assert count == 0, f"Expected 0 when DB doesn't exist, got {count}"

    def test_get_record_count_returns_zero_when_table_not_exists(self, tmp_path):
        """
        Test that get_record_count returns 0 when metadata table doesn't exist.

        BDD: Given SQLite 存在但沒有 metadata table
             When 呼叫 get_record_count()
             Then 應回傳 0
        """
        from repositories.faiss_repository import FAISSRepository

        # Create empty database without metadata table
        db_path = tmp_path / "empty.db"
        conn = sqlite3.connect(str(db_path))
        conn.close()

        repo = FAISSRepository()
        repo.db_path = db_path

        count = repo.get_record_count()

        assert count == 0, f"Expected 0 when table doesn't exist, got {count}"

    def test_get_sqlite_record_count_method_exists(self):
        """
        Test that get_sqlite_record_count method exists in FAISSRepository.

        This is a dedicated method for SQLite count that can be used directly.
        """
        from repositories.faiss_repository import FAISSRepository

        repo = FAISSRepository()

        assert hasattr(repo, 'get_sqlite_record_count'), \
            "FAISSRepository should have get_sqlite_record_count method"

    def test_get_metadata_count_still_works(self, temp_db_dir):
        """
        Test that we can still get metadata count if needed (for backwards compatibility).

        BDD: Given kb_metadata.json 有 50 筆
             When 呼叫 get_metadata_count()
             Then 應回傳 50
        """
        from repositories.faiss_repository import FAISSRepository

        repo = FAISSRepository()
        repo.metadata_path = temp_db_dir["metadata_path"]

        # get_metadata() should still return the metadata list
        metadata = repo.get_metadata()

        assert len(metadata) == temp_db_dir["metadata_count"], \
            f"Expected metadata count {temp_db_dir['metadata_count']}, got {len(metadata)}"


class TestKBServiceWithSQLiteCount:
    """Tests for KBService using SQLite-based record count"""

    @pytest.fixture
    def temp_kb_structure(self, tmp_path):
        """Create temporary KB structure with SQLite and metadata"""
        db_path = tmp_path / "resultDB.db"
        metadata_path = tmp_path / "kb_metadata.json"
        index_path = tmp_path / "kb_index.faiss"

        # Create SQLite with 75 records
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE metadata (
                internalId INTEGER PRIMARY KEY,
                id TEXT UNIQUE,
                text TEXT
            )
        """)
        for i in range(75):
            cursor.execute("INSERT INTO metadata (id, text) VALUES (?, ?)",
                          (f"INC{i}", f"Record {i}"))
        conn.commit()
        conn.close()

        # Create metadata with 60 records (different)
        with open(metadata_path, 'w') as f:
            json.dump([{"id": f"M{i}"} for i in range(60)], f)

        # Create dummy index file
        index_path.touch()

        return {
            "tmp_path": tmp_path,
            "db_path": db_path,
            "metadata_path": metadata_path,
            "index_path": index_path,
            "sqlite_count": 75
        }

    def test_kb_status_returns_sqlite_count(self, temp_kb_structure):
        """
        Test that kb_service.get_kb_status() returns SQLite count.

        BDD: Given SQLite 有 75 筆, kb_metadata 有 60 筆
             When 呼叫 kb_service.get_kb_status()
             Then total_records 應為 75
        """
        from services.kb_service import KBService
        from repositories.faiss_repository import FAISSRepository

        # Create repository with test paths
        repo = FAISSRepository()
        repo.db_path = temp_kb_structure["db_path"]
        repo.metadata_path = temp_kb_structure["metadata_path"]
        repo.index_path = temp_kb_structure["index_path"]

        # Create service with mocked repository
        service = KBService()
        service.faiss_repo = repo

        status = service.get_kb_status()

        assert status["total_records"] == temp_kb_structure["sqlite_count"], \
            f"Expected {temp_kb_structure['sqlite_count']}, got {status['total_records']}"


class TestCascadeDeleteUpdatesCount:
    """Tests for cascade delete updating SQLite count"""

    @pytest.fixture
    def cascade_test_structure(self, tmp_path):
        """Create structure for cascade delete testing"""
        db_path = tmp_path / "resultDB.db"
        json_data_dir = tmp_path / "json_data"
        json_data_dir.mkdir()

        # Create SQLite with records
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE metadata (
                internalId INTEGER PRIMARY KEY,
                id TEXT UNIQUE,
                text TEXT
            )
        """)

        # Insert 10 records
        for i in range(10):
            cursor.execute("INSERT INTO metadata (id, text) VALUES (?, ?)",
                          (f"INC{i:04d}", f"Record {i}"))
        conn.commit()
        conn.close()

        # Create JSON file with 5 of those records
        json_file = json_data_dir / "test_result.json"
        json_data = {
            "data": [
                {"id": f"INC{i:04d}", "problem": f"Problem {i}"}
                for i in range(5)  # Only first 5 records
            ]
        }
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f)

        return {
            "tmp_path": tmp_path,
            "db_path": db_path,
            "json_file": json_file,
            "initial_count": 10,
            "json_record_count": 5,
            "expected_after_delete": 5  # 10 - 5 = 5
        }

    def test_cascade_delete_reduces_sqlite_count(self, cascade_test_structure):
        """
        Test that cascade delete reduces SQLite record count.

        BDD: Given SQLite 有 10 筆, json_data 檔案有 5 筆
             When 刪除 json_data 檔案（觸發連動刪除）
             Then SQLite 應剩 5 筆
        """
        from services.config_service import ConfigService

        service = ConfigService()
        service.base_dir = str(cascade_test_structure["tmp_path"])

        # Override SQLite path for test
        service.SQLITE_DB = str(cascade_test_structure["db_path"])

        # Verify initial count
        conn = sqlite3.connect(str(cascade_test_structure["db_path"]))
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM metadata")
        initial = cursor.fetchone()[0]
        conn.close()

        assert initial == cascade_test_structure["initial_count"], \
            f"Initial count should be {cascade_test_structure['initial_count']}"

        # Perform cascade delete
        result = service._cascade_delete_json_data(
            str(cascade_test_structure["json_file"])
        )

        # Verify records were deleted from SQLite
        assert result["sqlite_deleted"] == cascade_test_structure["json_record_count"], \
            f"Should delete {cascade_test_structure['json_record_count']} records"

        # Verify final count
        conn = sqlite3.connect(str(cascade_test_structure["db_path"]))
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM metadata")
        final = cursor.fetchone()[0]
        conn.close()

        assert final == cascade_test_structure["expected_after_delete"], \
            f"Final count should be {cascade_test_structure['expected_after_delete']}, got {final}"
