"""
Database Manager
資料庫管理器

Following Linus philosophy:
- Simple: Just provide connection, no ORM complexity
- Practical: SQLite is enough for 10K tickets
- Thread-safe: Use threading.local for connections
"""

import sqlite3
import threading
from pathlib import Path
from contextlib import contextmanager
from typing import Optional

from core.config_loader import get_config_loader, load_config


# ==================== Configuration Constants ====================

# Database timeout in seconds (Phase 12 Emergent Fix)
DB_TIMEOUT = 30  # Wait up to 30 seconds for locks

# Busy timeout in milliseconds
BUSY_TIMEOUT_MS = 30000  # 30 seconds


# ==================== Thread-Local Storage ====================

_thread_local = threading.local()


# ==================== Database Schema ====================

CREATE_METADATA_TABLE = """
CREATE TABLE IF NOT EXISTS metadata (
    id INTEGER PRIMARY KEY,
    text TEXT,
    subcategory TEXT,
    component TEXT,
    affected_entity TEXT,
    location TEXT,
    opened TEXT,
    analysisTime TEXT,
    problemSummary TEXT,
    solution TEXT,
    riskScore REAL,
    riskLevel TEXT
)
"""

CREATE_SENTENCES_TABLE = """
CREATE TABLE IF NOT EXISTS high_risk_sentences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sentence TEXT NOT NULL,
    category TEXT,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
"""


# ==================== Connection Management ====================

def get_db_connection(db_path: Optional[str] = None):
    """
    Get thread-local database connection

    Args:
        db_path: Path to SQLite database (default: resultDB.db)

    Returns:
        sqlite3.Connection object

    Following Linus: Simple, predictable, thread-safe

    Phase 12 Emergent Fix:
    - Enable WAL mode for better concurrent reads
    - Set busy_timeout for lock contention handling
    - Configure appropriate synchronous mode
    """
    if db_path is None:
        loader = get_config_loader()
        db_path = loader.get_flask_config()["DATABASE_PATH"]

    # Check if connection exists in thread-local storage
    if not hasattr(_thread_local, "connections"):
        _thread_local.connections = {}

    if db_path not in _thread_local.connections:
        # Create new connection with timeout
        conn = sqlite3.connect(
            db_path,
            check_same_thread=False,
            timeout=DB_TIMEOUT  # Wait for locks instead of immediate failure
        )
        conn.row_factory = sqlite3.Row  # Enable dict-like row access

        # Configure SQLite for concurrent access (Phase 12 Emergent Fix)
        cursor = conn.cursor()
        try:
            # Enable WAL mode for better concurrent reads
            cursor.execute("PRAGMA journal_mode=WAL")

            # Set busy timeout (milliseconds) - wait for locks
            cursor.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")

            # NORMAL synchronous is safe with WAL and much faster
            cursor.execute("PRAGMA synchronous=NORMAL")

            conn.commit()
        finally:
            cursor.close()

        _thread_local.connections[db_path] = conn

    return _thread_local.connections[db_path]


def close_db_connection(db_path: Optional[str] = None):
    """Close thread-local database connection"""
    if db_path is None:
        loader = get_config_loader()
        db_path = loader.get_flask_config()["DATABASE_PATH"]

    if hasattr(_thread_local, "connections") and db_path in _thread_local.connections:
        _thread_local.connections[db_path].close()
        del _thread_local.connections[db_path]


@contextmanager
def get_db_cursor(db_path=None):
    """
    Context manager for database cursor

    Example:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT * FROM metadata")
            results = cursor.fetchall()

    Automatically commits on success, rolls back on error
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    try:
        yield cursor
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cursor.close()


# ==================== Database Initialization ====================

def init_database(db_path=None):
    """
    Initialize database (create tables if not exist)

    Returns:
        Database connection
    """
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    # Create metadata table
    cursor.execute(CREATE_METADATA_TABLE)

    # Create high_risk_sentences table
    cursor.execute(CREATE_SENTENCES_TABLE)

    conn.commit()
    cursor.close()

    return conn


# ==================== Helper Functions ====================

def execute_query(query, params=None, db_path=None):
    """
    Execute a SELECT query and return results

    Args:
        query: SQL query string
        params: Query parameters (tuple or dict)
        db_path: Database path

    Returns:
        List of sqlite3.Row objects
    """
    with get_db_cursor(db_path) as cursor:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        return cursor.fetchall()


def execute_insert(query, params=None, db_path=None):
    """
    Execute an INSERT/UPDATE/DELETE query

    Args:
        query: SQL query string
        params: Query parameters (tuple or dict)
        db_path: Database path

    Returns:
        Number of affected rows
    """
    with get_db_cursor(db_path) as cursor:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        return cursor.rowcount


def execute_many(query, params_list, db_path=None):
    """
    Execute batch INSERT/UPDATE

    Args:
        query: SQL query string
        params_list: List of parameter tuples
        db_path: Database path

    Returns:
        Number of affected rows
    """
    with get_db_cursor(db_path) as cursor:
        cursor.executemany(query, params_list)
        return cursor.rowcount


# ==================== Flask Integration ====================

def init_app(app):
    """
    Initialize database for Flask app

    Registers teardown handler to close connections
    """
    config = load_config()

    # Ensure database file exists
    db_path = Path(config["DATABASE_PATH"])
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Initialize database
    init_database(str(db_path))

    # Register teardown handler
    @app.teardown_appcontext
    def close_connection(exception):
        close_db_connection(str(db_path))
