"""
Base Repository
基礎資料庫存取類別

Provides base class for all repositories with common database operations.

Following Linus philosophy:
- Simple: Minimal abstraction, avoid over-engineering
- Practical: Provide only what's needed
- Thread-safe: Use core.database for connection management
"""

from typing import Optional, List, Dict, Any
from contextlib import contextmanager

from core.database import get_db_cursor, get_db_connection


class BaseRepository:
    """
    Base repository class for database operations

    Provides:
    - Thread-safe database access via core.database
    - Common CRUD operation patterns
    - Transaction management via context managers
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize repository

        Args:
            db_path: Optional database path (defaults to core.database default)
        """
        self.db_path = db_path

    @contextmanager
    def cursor(self):
        """
        Get database cursor with automatic commit/rollback

        Usage:
            with repo.cursor() as cur:
                cur.execute("SELECT * FROM table")
                results = cur.fetchall()
        """
        with get_db_cursor(self.db_path) as cur:
            yield cur

    def execute_query(self, query: str, params: Optional[tuple] = None) -> List[Dict]:
        """
        Execute SELECT query and return results as list of dicts

        Args:
            query: SQL query string
            params: Optional query parameters

        Returns:
            List of result dicts
        """
        with self.cursor() as cur:
            cur.execute(query, params or ())

            # Convert rows to dicts
            columns = [desc[0] for desc in cur.description] if cur.description else []
            results = []
            for row in cur.fetchall():
                results.append(dict(zip(columns, row)))

            return results

    def execute_update(self, query: str, params: Optional[tuple] = None) -> int:
        """
        Execute INSERT/UPDATE/DELETE query

        Args:
            query: SQL query string
            params: Optional query parameters

        Returns:
            Number of affected rows
        """
        with self.cursor() as cur:
            cur.execute(query, params or ())
            return cur.rowcount

    def execute_batch(self, query: str, params_list: List[tuple]) -> int:
        """
        Execute batch INSERT/UPDATE/DELETE

        Args:
            query: SQL query string
            params_list: List of parameter tuples

        Returns:
            Total number of affected rows
        """
        with self.cursor() as cur:
            cur.executemany(query, params_list)
            return cur.rowcount
