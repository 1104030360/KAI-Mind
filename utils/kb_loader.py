import subprocess
import os
import sys
import pickle
import json
import numpy as np
import pandas as pd
try:
    import matplotlib.pyplot as plt  # type: ignore
except ImportError:
    plt = None  # type: ignore[assignment]
import re
import io
import base64
import sqlite3
import requests
import time
sys.path.append(os.path.dirname(os.path.dirname(__file__)))  # 讓 utils 目錄可以 import 專案根目錄

# ----------- 全域設定 -----------

LOCK_FILE = "kb_building.lock"


def _import_sentence_transformer():
    try:
        from sentence_transformers import SentenceTransformer as _ST  # type: ignore
        return _ST
    except (ImportError, OSError) as exc:
        raise ImportError("sentence-transformers is required to load the knowledge base") from exc


def _import_faiss():
    try:
        import faiss  # type: ignore
        return faiss
    except (ImportError, OSError) as exc:
        raise ImportError("faiss is required to load the knowledge base") from exc

def load_kb():
    kb_index_exists = os.path.exists("kb_index.faiss")
    kb_text_exists = os.path.exists("kb_texts.pkl")

    if not (kb_index_exists and kb_text_exists):
        print("⚠️ 找不到知識庫檔案，RAG 功能停用")
        return None, None, None

    try:
        from build_kb import (  # type: ignore import-error
            ensure_metadata_table,
            backup_sqlite_db,
            sync_excel_row_to_sqlite_custom,
            remove_deleted_rows_from_sqlite,
            SQLITE_DB,
            BACKUP_DIR,
            EXCEL_PATH,
        )
    except Exception as exc:  # noqa: BLE001
        raise ImportError("build_kb dependencies are not available") from exc

    ensure_metadata_table("resultDB.db")
    print("🔄 [步驟 0] 確保 metadata 資料表存在...")
    print("\n========== [知識庫同步流程開始] ==========")

    # Phase 12 Emergent Fix: Do NOT delete lock file during load
    # Let the KB builder manage the lock - deleting here can corrupt ongoing builds
    if os.path.exists(LOCK_FILE):
        print("⚠️ [Warning] 知識庫鎖定檔存在，可能有建置正在進行中")
        print("   如需強制同步，請先手動刪除 kb_building.lock")

    try:
        # Phase 1-4: Removed deprecated COM helpers (ensure_excel_opened/close_excel_if_open)
        # build_kb.py functions now use OpenPyXL with ResourceManager for safe file operations

        print("🛟 [步驟 1] 備份 SQLite 資料庫...")
        backup_sqlite_db(SQLITE_DB, BACKUP_DIR)

        print("🟢 [步驟 2] Excel → SQLite（逐筆同步僅更新較新資料）...")
        sync_excel_row_to_sqlite_custom(
            excel_path=EXCEL_PATH,
            sqlite_db_path=SQLITE_DB,
            table_name="metadata",
            time_col="analysisTime"
        )

        print("⚠️ [步驟 3] 移除本地多餘資料（Excel 不存在的 row）...")
        remove_deleted_rows_from_sqlite(EXCEL_PATH, SQLITE_DB, table_name="metadata")
        print("✅ [同步] Excel 資料已同步到 SQLite 資料庫")
    finally:
        # Phase 12 Emergent Fix: Do NOT delete lock file here
        # Lock management is the responsibility of the process that created it
        print("========== [知識庫同步流程結束] ==========\n")

    print("🔄 [步驟 4] 載入本地 FAISS 向量庫與知識文本...")
    SentenceTransformer = _import_sentence_transformer()
    faiss = _import_faiss()
    model = SentenceTransformer("all-MiniLM-L6-v2")  # type: ignore[operator]
    index = faiss.read_index("kb_index.faiss")
    with open("kb_texts.pkl", "rb") as f:
        kb_texts = pickle.load(f)
    print(f"✅ [完成] 已載入知識庫，共 {len(kb_texts)} 筆")

    return model, index, kb_texts
