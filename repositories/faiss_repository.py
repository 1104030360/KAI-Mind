"""
FAISSRepository
知識庫/FAISS 資源存取

Centralizes access to FAISS index, metadata, and text mappings.

Phase 14 Update: get_record_count() now returns SQLite count instead of metadata count.
This ensures homepage "資料庫：N" reflects actual database records.
"""

import json
import hashlib
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Tuple

from core import load_config, log_error
from utils.kb_loader import load_kb


class FAISSRepository:
    """Lazy-loading repository for FAISS resources and metadata."""

    def __init__(self):
        config = load_config()
        self.index_path = Path(config.get("FAISS_INDEX_PATH", "kb_index.faiss"))
        self.metadata_path = Path(config.get("FAISS_METADATA_PATH", "kb_metadata.json"))
        self.texts_path = Path(config.get("FAISS_TEXTS_PATH", "kb_texts.pkl"))
        self.db_path = Path(config.get("DATABASE_PATH", "resultDB.db"))

        self._kb_model = None
        self._kb_index = None
        self._kb_texts = None
        self._metadata_cache: Optional[List[Dict]] = None
        self._faiss_map: Optional[Dict[int, str]] = None

    # -------------------- Knowledge Base --------------------

    def load_resources(self) -> Tuple[object, object, List[str]]:
        """Return (kb_model, kb_index, kb_texts), loading on first call."""
        if self._kb_model is None or self._kb_index is None or self._kb_texts is None:
            self._kb_model, self._kb_index, self._kb_texts = load_kb()
        return self._kb_model, self._kb_index, self._kb_texts

    def refresh(self) -> Tuple[object, object, List[str]]:
        """Force reload of FAISS resources."""
        self._metadata_cache = None
        self._faiss_map = None
        self._kb_model, self._kb_index, self._kb_texts = load_kb()
        return self._kb_model, self._kb_index, self._kb_texts

    # -------------------- Metadata Utilities --------------------

    def get_metadata(self) -> List[Dict]:
        """Return KB metadata list."""
        if self._metadata_cache is None:
            if self.metadata_path.exists():
                try:
                    with self.metadata_path.open("r", encoding="utf-8") as fp:
                        self._metadata_cache = json.load(fp)
                except Exception as exc:  # pragma: no cover - fallback path
                    log_error(f"Failed to load KB metadata: {exc}")
                    self._metadata_cache = []
            else:
                self._metadata_cache = []
        return self._metadata_cache

    def get_record_count(self) -> int:
        """
        Get total record count from SQLite database.

        Phase 14 Change: Now returns SQLite count instead of metadata count.
        This ensures homepage "資料庫：N" reflects actual database records.

        Returns:
            Number of records in SQLite metadata table, or 0 if DB doesn't exist.
        """
        return self.get_sqlite_record_count()

    def get_sqlite_record_count(self) -> int:
        """
        Get record count directly from SQLite database.

        Returns:
            Number of records in metadata table, or 0 if DB/table doesn't exist.
        """
        if not self.db_path.exists():
            return 0

        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM metadata")
            count = cursor.fetchone()[0]
            conn.close()
            return count
        except sqlite3.OperationalError:
            # Table doesn't exist or other SQL error
            return 0
        except Exception as exc:
            log_error(f"Failed to get SQLite record count: {exc}")
            return 0

    def get_metadata_count(self) -> int:
        """
        Get record count from kb_metadata.json (for backwards compatibility).

        Returns:
            Number of records in metadata JSON file.
        """
        return len(self.get_metadata())

    def get_last_sync_time(self) -> str:
        if not self.metadata_path.exists():
            return ""
        timestamp = self.metadata_path.stat().st_mtime
        return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")

    def get_faiss_id_map(self) -> Dict[int, str]:
        """Return FAISS ID → text mapping."""
        if self._faiss_map is None:
            mapping: Dict[int, str] = {}
            for item in self.get_metadata():
                if "id" in item and "text" in item:
                    hashed = int(hashlib.sha256(item["id"].encode("utf-8")).hexdigest(), 16) % (1 << 63)
                    mapping[hashed] = item["text"]
            self._faiss_map = mapping
        return self._faiss_map

    # -------------------- File Stats --------------------

    @staticmethod
    def _calc_size_mb(path: Path) -> float:
        if not path.exists():
            return 0.0
        return round(path.stat().st_size / (1024 * 1024), 2)

    def get_index_size_mb(self) -> float:
        return self._calc_size_mb(self.index_path)

    def get_db_size_mb(self) -> float:
        return self._calc_size_mb(self.db_path)
