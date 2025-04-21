"""
build_kb.py - Phase 1-2 Refactored (OpenPyXL-only)
Knowledge Base Builder for KAI Mind

本模組已完全移除 Win32/COM 依賴，改用 Phase 1-1/1-2 的工具層 API。

主要功能：
- Excel ↔ SQLite 雙向同步
- FAISS 向量索引建構
- 知識庫更新與備份

Platform Support:
- All platforms: macOS, Linux, Windows (via OpenPyXL)

Dependencies:
- utils.excel_utils (Phase 1-2 refactored)
- utils.resource_manager (Phase 1-1)
"""

import subprocess
import os
import sys
import json
import faiss
import pickle
import hashlib
import pandas as pd
import shutil
import sqlite3
from tqdm import tqdm
from sentence_transformers import SentenceTransformer
import numpy as np
from datetime import datetime
from dateutil.parser import parse
import time
import openpyxl
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.utils import get_column_letter
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from pathlib import Path

# Phase 1-2 imports: Use refactored excel_utils instead of COM
from utils.excel_utils import close_excel_if_open, apply_excel_formatting_local
from utils.resource_manager import safe_excel_operation

# ========== ✅ 檢查環境與依賴 ==========


# ========== ✅ 加入 log 與鎖定檢查 ==========
LOCK_FILE = "kb_building.lock"


LOG_FILE = "kb_log.txt"
KB_INDEX = "kb_index.faiss"
KB_TEXTS = "kb_texts.pkl"
KB_METADATA = "kb_metadata.json"
PROCESSED_LOG = "processed_files.json"
DATA_DIR = "json_data"
MODEL_NAME = "all-MiniLM-L6-v2"
SQLITE_DB = "resultDB.db"
BACKUP_DIR = "./backup"
basedir = os.path.abspath(os.path.dirname(__file__))

DEFAULT_SUBFOLDER = 'IncidentAnalysis_Clustered_File'
DETAILS_FOLDER = 'Details'
STORAGE_DIR = os.path.join(basedir, 'StorageAddress')
STORAGE_FILE = os.path.join(STORAGE_DIR, 'SyncAddress.json')
os.makedirs(STORAGE_DIR, exist_ok=True)


TEMP_RECORD_PATH = "temp_opened_files/temp_open_files.json"


def sync_faiss_with_sqlite(sqlite_db_path, table_name="metadata"):
    pass

    # 讀取所有 text 與 id
    conn = sqlite3.connect(sqlite_db_path)
    df = pd.read_sql_query(f"SELECT id, text FROM {table_name}", conn)
    conn.close()

    if df.empty:
        if os.path.exists(KB_INDEX):
            os.remove(KB_INDEX)
        if os.path.exists(KB_TEXTS):
            os.remove(KB_TEXTS)
        return

    texts = df["text"].tolist()
    ids = df["id"].apply(lambda x: id_to_int64(str(x))).values.astype(np.int64)


    model = SentenceTransformer(MODEL_NAME)
    embeddings = model.encode(texts, show_progress_bar=True)

    # 重建 index
    index_flat = faiss.IndexFlatL2(embeddings.shape[1])
    index = faiss.IndexIDMap(index_flat)
    index.add_with_ids(np.array(embeddings), ids)
    faiss.write_index(index, KB_INDEX)
    with open(KB_TEXTS, "wb") as f:
        pickle.dump(texts, f)
    print(f"✅ FAISS index & texts 重建完成！")


def mark_file_as_opened(filename):
    try:
        data = {}
        if os.path.exists(TEMP_RECORD_PATH):
            with open(TEMP_RECORD_PATH, encoding='utf-8') as f:
                data = json.load(f)
        data[filename] = True
        with open(TEMP_RECORD_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        pass  # Silently ignore file recording errors


def unmark_file_as_opened(filename):
    try:
        if not os.path.exists(TEMP_RECORD_PATH):
            return
        with open(TEMP_RECORD_PATH, encoding='utf-8') as f:
            data = json.load(f)
        if filename in data:
            del data[filename]
        with open(TEMP_RECORD_PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        pass  # Silently ignore errors


def load_open_file_record():
    try:
        if os.path.exists(TEMP_RECORD_PATH):
            with open(TEMP_RECORD_PATH, encoding='utf-8') as f:
                return json.load(f)
    except BaseException:
        pass
    return {}


def backup_sqlite_db(db_path, backup_dir="./backup"):
    os.makedirs(backup_dir, exist_ok=True)
    # 先刪除舊的備份
    for f in os.listdir(backup_dir):
        if f.startswith(os.path.splitext(os.path.basename(db_path))[
                        0]) and f.endswith(".db"):
            os.remove(os.path.join(backup_dir, f))

    # 檢查 db_path 是否存在，不存在就直接跳過
    if not os.path.exists(db_path):
        return

    # 製作新備份
    now_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(
        backup_dir,
        f"{os.path.splitext(os.path.basename(db_path))[0]}_backup_{now_str}.db"
    )
    shutil.copyfile(db_path, backup_path)


def compose_text_from_excel(row):
    sub = row.get("subcategory") or "未分類"
    ci = row.get("component") or "未知模組"
    role = row.get("affected_entity") or "未指定元件"
    loc = row.get("location") or "未提供"
    summary = row.get("problem") or row.get("problemSummary") or "(AI 擷取失敗)"
    solution = row.get("solution") or "(AI 擷取失敗)"
    opened = fix_datetime(row.get("opened"))
    analysisTime = fix_datetime(row.get("analysisTime"))
    text = f"""事件類別：{sub}｜模組：{ci}｜角色：{role}
    地點：{loc}
    問題描述：{summary}
    處理方式：{solution}
    建立時間：{opened}
    分析時間：{analysisTime}"""
    return text


def _read_sync_path():
    try:
        if os.path.exists(STORAGE_FILE):
            with open(STORAGE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                path = (data.get('path') or '').strip()
                return path
    except Exception as e:
        pass  # Auto-generated
    return ''


def get_sync_target_path():
    """取得同步資料夾下 IncidentAnalysisDB.xlsx 的完整路徑"""
    return os.path.join(_read_sync_path(), 'IncidentAnalysisDB.xlsx')


EXCEL_PATH = get_sync_target_path()


# Legacy COM functions removed - Phase 1-2 Refactoring
# The following functions have been removed and imported from utils.excel_utils instead:
# - ensure_excel_opened() [deprecated in Phase 1-2]
# - kill_all_excel_processes() [removed - no longer needed]
# - close_excel_if_open() [now imported from utils.excel_utils]
# - apply_excel_formatting_local() [now imported from utils.excel_utils]


def sync_sqlite_to_excel(sqlite_db_path, excel_path, table_name="metadata"):
    pass

    # 使用 Phase 1-2 refactored close_excel_if_open
    try:
        close_excel_if_open(excel_path)
        time.sleep(3)  # 等 OS 釋放
    except Exception as e:
        pass  # Silently ignore errors

    # 1. 若本地 DB 不存在，先建立空 DB + 表
    if not os.path.exists(sqlite_db_path):
        ensure_metadata_table(sqlite_db_path, table_name)

    # 2. 確保有 metadata table
    conn = sqlite3.connect(sqlite_db_path)
    try:
        tables = pd.read_sql_query(
            "SELECT name FROM sqlite_master WHERE type='table';", conn)
        if table_name not in set(tables['name']):
            ensure_metadata_table(sqlite_db_path, table_name)
    except Exception as e:
        print(f"❌ [同步] 查詢本地資料表時發生錯誤：{e}")
        conn.close()
        return

    # ⭐⭐⭐ 查詢本地 table
    df_sql = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
    conn.close()

    # ⭐⭐⭐ 若本地資料表為空直接 return，不需同步
    if df_sql.empty:
        return

    # 2️⃣ 載入兩邊資料
    if os.path.exists(excel_path):
        df_excel = pd.read_excel(excel_path)
    else:
        df_excel = pd.DataFrame(columns=df_sql.columns)

    # 3️⃣ 建立 dict 方便比對
    db_dict = {str(row["id"]): row for _, row in df_sql.iterrows()}
    excel_dict = {str(row["id"]): row for _, row in df_excel.iterrows()}

    # 4️⃣ 找出要補寫進 Excel 的資料
    rows_to_update = []
    for rid, db_row in db_dict.items():
        db_time = db_row.get("analysisTime")
        excel_row = excel_dict.get(rid)
        excel_time = excel_row["analysisTime"] if excel_row is not None else None
        db_dt = pd.to_datetime(db_time) if pd.notnull(db_time) else None
        excel_dt = pd.to_datetime(
            excel_time) if pd.notnull(excel_time) else None
        if (excel_row is None) or (db_dt and (
                not excel_dt or db_dt > excel_dt)):
            rows_to_update.append(db_row)

    # 5️⃣ 合併 + 去重
    if rows_to_update:
        df_all = pd.concat([df_excel, pd.DataFrame(
            rows_to_update)], ignore_index=True)
        df_all["id"] = df_all["id"].astype(str).str.strip()
        df_all["analysisTime_parsed"] = pd.to_datetime(
            df_all["analysisTime"], errors="coerce", utc=True)
        before = len(df_all)
        df_all = df_all.dropna(subset=["id", "analysisTime_parsed"])
        df_all = df_all.sort_values("analysisTime_parsed").drop_duplicates(
            subset="id", keep="last")
        df_all = df_all.drop(columns=["analysisTime_parsed"])
        after = len(df_all)

        # ⭐⭐ 檢查目標路徑的資料夾是否存在，不存在就跳過
        dir_name = os.path.dirname(excel_path)
        if dir_name and not os.path.exists(dir_name):
            return

        # Phase 1-2: Use safe_excel_operation for writing
        excel_path_obj = Path(excel_path)
        with safe_excel_operation(excel_path_obj, operation="write") as filepath:
            df_all.to_excel(filepath, index=False, engine='openpyxl')

        # 格式化 - 使用 Phase 1-2 refactored apply_excel_formatting_local
        apply_excel_formatting_local(excel_path)
        print("✅ [格式化] Excel 格式化完成")
    else:
        pass



def sync_excel_row_to_sqlite_custom(
    excel_path,
    sqlite_db_path,
    table_name="metadata",
    time_col="analysisTime"
):
    ensure_metadata_table(sqlite_db_path, table_name)
    if not os.path.exists(excel_path):
        print(f"❌ Excel 檔案不存在：{excel_path}")
        return False

    # Phase 1-2: Use refactored close_excel_if_open
    close_excel_if_open(excel_path)
    time.sleep(5)  # 等待 Excel 關閉

    # 1. 讀 Excel → 只抓你要的欄位
    keep_cols = [
        "id", "subcategory", "component", "affected_entity",
        "location", "opened", "analysisTime", "problem", "solution"
    ]

    df_excel = pd.read_excel(excel_path)
    # 避免欄位缺失
    for col in keep_cols:
        if col not in df_excel.columns:
            df_excel[col] = None
    df_excel = df_excel[keep_cols]
    # 2. text 欄位自動組合
    df_excel["text"] = df_excel.apply(compose_text_from_excel, axis=1)
    # 3. 選擇本地 schema 欄位順序
    sqlite_cols = [
        "id", "text", "subcategory", "component",
        "affected_entity", "location", "opened", "analysisTime"
    ]
    df_sync = df_excel[sqlite_cols]

    # 4. 連 SQLite，抓全表做 dict（以 id 為 key）
    conn = sqlite3.connect(sqlite_db_path)
    try:
        df_sql = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
        db_dict = {str(row["id"]): row for _, row in df_sql.iterrows()}
    except Exception:
        db_dict = {}

    updates, inserts, skips = 0, 0, 0
    for idx, row in df_sync.iterrows():
        rid = str(row["id"])
        excel_time = str(row.get(time_col, ""))  # 可能是空或 NaN
        excel_dt = None
        try:
            if pd.isnull(excel_time):
                excel_dt = None
            else:
                excel_dt = pd.to_datetime(excel_time)
        except Exception:
            excel_dt = None

        db_row = db_dict.get(rid)
        db_dt = None
        if db_row is not None and db_row.get(time_col):
            try:
                db_dt = pd.to_datetime(db_row[time_col])
            except Exception:
                db_dt = None

        # 新增 or 覆蓋
        if (db_row is None) or (excel_dt and (not db_dt or excel_dt > db_dt)):
            columns = sqlite_cols
            placeholders = ','.join(['?'] * len(columns))
            col_str = ','.join(columns)
            sql = f"INSERT OR REPLACE INTO {table_name} ({col_str}) VALUES ({placeholders})"
            values = [str(row[col]) if pd.notnull(row[col])
                      else None for col in columns]
            conn.execute(sql, values)
            action = "INSERT" if db_row is None else "UPDATE"
            if db_row is None:
                inserts += 1
            else:
                updates += 1
        else:
            skips += 1

    conn.commit()
    conn.close()
    print(f"✅ Excel → SQLite 完成。新增 {inserts}、更新 {updates}、略過 {skips} 筆。")

    # --- 這裡加：同步 FAISS ---
    try:
        sync_faiss_with_sqlite(sqlite_db_path, table_name)
    except Exception as e:
        pass  # Silently ignore errors

    # Phase 1-2: Use refactored close_excel_if_open
    try:
        close_excel_if_open(excel_path)
        time.sleep(3)
        sync_sqlite_to_excel(sqlite_db_path, excel_path, table_name)
        print("✅ 同步 SQLite → Excel 完成！")
    except Exception as e:
        pass  # Auto-generated
    return True


def ensure_metadata_table(sqlite_db_path, table_name="metadata"):
    """
    確保 metadata 資料表存在，並包含 sync_status 欄位。

    Phase 15: 新增 sync_status 欄位追蹤 OneDrive 同步狀態
    - 'pending': 尚未匯出到 OneDrive
    - 'synced': 已匯出到 OneDrive
    """
    conn = sqlite3.connect(sqlite_db_path)
    conn.execute(f"""
    CREATE TABLE IF NOT EXISTS {table_name} (
        internalId INTEGER PRIMARY KEY AUTOINCREMENT,
        id TEXT UNIQUE,
        text TEXT,
        subcategory TEXT,
        component TEXT,
        affected_entity TEXT,
        location TEXT,
        opened TEXT,
        analysisTime TEXT,
        solution TEXT,
        sync_status TEXT DEFAULT 'pending'
    )
    """)

    # Phase 15: 遷移現有資料 - 確保 sync_status 欄位存在
    try:
        cursor = conn.execute(f"PRAGMA table_info({table_name})")
        columns = [row[1] for row in cursor.fetchall()]
        if 'sync_status' not in columns:
            conn.execute(f"ALTER TABLE {table_name} ADD COLUMN sync_status TEXT DEFAULT 'pending'")
            print("✅ [Schema] 已新增 sync_status 欄位")
    except Exception as e:
        print(f"⚠️ [Schema] 檢查/新增 sync_status 欄位時發生錯誤: {e}")

    conn.commit()
    conn.close()


# ========== Phase 15: json_data → SQLite 同步函數 ==========

def sync_json_data_to_sqlite(json_data_dir=DATA_DIR, sqlite_db_path=SQLITE_DB, table_name="metadata"):
    """
    Phase 15: 從 json_data/ 目錄同步資料到 SQLite。

    這是新的主要資料流：json_data/ → SQLite → FAISS
    取代原本的 Excel → SQLite 流程。

    Args:
        json_data_dir: json_data 目錄路徑
        sqlite_db_path: SQLite 資料庫路徑
        table_name: 資料表名稱

    Returns:
        dict: 包含 inserted, updated, skipped 計數
    """
    ensure_metadata_table(sqlite_db_path, table_name)

    if not os.path.exists(json_data_dir):
        print(f"⚠️ json_data 目錄不存在：{json_data_dir}")
        return {"inserted": 0, "updated": 0, "skipped": 0, "total": 0}

    json_files = [f for f in os.listdir(json_data_dir) if f.endswith(".json")]
    if not json_files:
        print("⚠️ json_data 目錄中沒有 JSON 檔案")
        return {"inserted": 0, "updated": 0, "skipped": 0, "total": 0}

    conn = sqlite3.connect(sqlite_db_path)

    # 取得現有資料的 id 和 analysisTime
    try:
        df_existing = pd.read_sql_query(f"SELECT id, analysisTime FROM {table_name}", conn)
        existing_dict = {str(row["id"]): row["analysisTime"] for _, row in df_existing.iterrows()}
    except Exception:
        existing_dict = {}

    inserted, updated, skipped = 0, 0, 0
    all_ids_in_json = set()

    for json_file in json_files:
        json_path = os.path.join(json_data_dir, json_file)
        try:
            with open(json_path, encoding="utf-8") as f:
                data = json.load(f)
                items = data.get("data", []) if isinstance(data, dict) else data
                if not isinstance(items, list):
                    items = [items]

                for item in items:
                    rid = str(item.get("id", ""))
                    if not rid or rid == "未提供":
                        continue

                    all_ids_in_json.add(rid)

                    # 組合 text 欄位
                    text = compose_text_from_json(item)

                    # 比較時間戳決定是否更新
                    new_time = item.get("analysisTime", "")
                    existing_time = existing_dict.get(rid)

                    should_update = False
                    if rid not in existing_dict:
                        should_update = True
                        action = "INSERT"
                    else:
                        try:
                            new_dt = pd.to_datetime(new_time) if new_time else None
                            existing_dt = pd.to_datetime(existing_time) if existing_time else None
                            if new_dt and (not existing_dt or new_dt > existing_dt):
                                should_update = True
                                action = "UPDATE"
                        except Exception:
                            should_update = True
                            action = "UPDATE"

                    if should_update:
                        conn.execute(f"""
                            INSERT OR REPLACE INTO {table_name}
                            (id, text, subcategory, component, affected_entity, location, opened, analysisTime, solution, sync_status)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending')
                        """, (
                            rid,
                            text,
                            item.get("subcategory", "未分類"),
                            item.get("component", "未知模組"),
                            item.get("affected_entity", "未指定元件"),
                            item.get("location", ""),
                            fix_datetime(item.get("opened", "")),
                            fix_datetime(item.get("analysisTime", "")),
                            item.get("solution", "")
                        ))
                        if action == "INSERT":
                            inserted += 1
                        else:
                            updated += 1
                    else:
                        skipped += 1

        except Exception as e:
            print(f"⚠️ 處理 {json_file} 時發生錯誤: {e}")

    conn.commit()
    conn.close()

    total = inserted + updated + skipped
    print(f"✅ json_data → SQLite 同步完成。新增 {inserted}、更新 {updated}、略過 {skipped} 筆，共 {total} 筆。")

    return {"inserted": inserted, "updated": updated, "skipped": skipped, "total": total}


def compose_text_from_json(item):
    """
    Phase 15: 從 JSON item 組合 text 欄位（用於 FAISS 索引）。
    """
    sub = item.get("subcategory") or "未分類"
    ci = item.get("component") or "未知模組"
    role = item.get("affected_entity") or "未指定元件"
    loc = item.get("location") or "未提供"
    summary = item.get("problem") or item.get("problemSummary") or "(AI 擷取失敗)"
    solution = item.get("solution") or "(AI 擷取失敗)"
    opened = fix_datetime(item.get("opened"))
    analysisTime = fix_datetime(item.get("analysisTime"))

    text = f"""事件類別：{sub}｜模組：{ci}｜角色：{role}
地點：{loc}
問題描述：{summary}
處理方式：{solution}
建立時間：{opened}
分析時間：{analysisTime}"""
    return text


def get_pending_sync_count(sqlite_db_path=SQLITE_DB, table_name="metadata"):
    """
    Phase 15: 取得待同步到 OneDrive 的記錄數量。

    Returns:
        int: 待同步記錄數
    """
    if not os.path.exists(sqlite_db_path):
        return 0

    try:
        conn = sqlite3.connect(sqlite_db_path)
        cursor = conn.execute(f"SELECT COUNT(*) FROM {table_name} WHERE sync_status = 'pending' OR sync_status IS NULL")
        count = cursor.fetchone()[0]
        conn.close()
        return count
    except Exception as e:
        print(f"⚠️ 取得待同步數量失敗: {e}")
        return 0


def get_sync_status_summary(sqlite_db_path=SQLITE_DB, table_name="metadata"):
    """
    Phase 15: 取得同步狀態摘要。

    Returns:
        dict: {"pending": N, "synced": N, "total": N}
    """
    if not os.path.exists(sqlite_db_path):
        return {"pending": 0, "synced": 0, "total": 0}

    try:
        conn = sqlite3.connect(sqlite_db_path)
        cursor = conn.execute(f"""
            SELECT
                SUM(CASE WHEN sync_status = 'pending' OR sync_status IS NULL THEN 1 ELSE 0 END) as pending,
                SUM(CASE WHEN sync_status = 'synced' THEN 1 ELSE 0 END) as synced,
                COUNT(*) as total
            FROM {table_name}
        """)
        row = cursor.fetchone()
        conn.close()
        return {
            "pending": row[0] or 0,
            "synced": row[1] or 0,
            "total": row[2] or 0
        }
    except Exception as e:
        print(f"⚠️ 取得同步狀態摘要失敗: {e}")
        return {"pending": 0, "synced": 0, "total": 0}


def update_sync_status(record_ids, status='synced', sqlite_db_path=SQLITE_DB, table_name="metadata"):
    """
    Phase 15: 更新指定記錄的同步狀態。

    Args:
        record_ids: 要更新的記錄 ID 列表
        status: 新狀態 ('pending' 或 'synced')
        sqlite_db_path: SQLite 資料庫路徑
        table_name: 資料表名稱

    Returns:
        int: 更新的記錄數
    """
    if not record_ids:
        return 0

    try:
        conn = sqlite3.connect(sqlite_db_path)
        placeholders = ','.join(['?'] * len(record_ids))
        conn.execute(f"UPDATE {table_name} SET sync_status = ? WHERE id IN ({placeholders})",
                     [status] + list(record_ids))
        updated = conn.total_changes
        conn.commit()
        conn.close()
        return updated
    except Exception as e:
        print(f"⚠️ 更新同步狀態失敗: {e}")
        return 0


def export_to_onedrive_excel(sqlite_db_path=SQLITE_DB, table_name="metadata", excel_path=None):
    """
    Phase 15: 匯出 SQLite 資料到 OneDrive Excel 檔案。

    匯出後會將所有記錄的 sync_status 更新為 'synced'。

    Args:
        sqlite_db_path: SQLite 資料庫路徑
        table_name: 資料表名稱
        excel_path: Excel 匯出路徑（預設為 OneDrive 路徑）

    Returns:
        dict: {"success": bool, "exported": int, "path": str, "message": str}
    """
    if excel_path is None:
        excel_path = get_sync_target_path()

    # 檢查 OneDrive 路徑是否有效
    excel_dir = os.path.dirname(excel_path)
    if excel_dir and not os.path.exists(excel_dir):
        return {
            "success": False,
            "exported": 0,
            "path": excel_path,
            "message": f"OneDrive 路徑不存在：{excel_dir}。請先在系統設定中設定有效的同步路徑。"
        }

    if not os.path.exists(sqlite_db_path):
        return {
            "success": False,
            "exported": 0,
            "path": excel_path,
            "message": "SQLite 資料庫不存在"
        }

    try:
        # 讀取 SQLite 資料
        conn = sqlite3.connect(sqlite_db_path)
        df = pd.read_sql_query(f"""
            SELECT id, subcategory, component, affected_entity, location, opened, analysisTime, solution
            FROM {table_name}
            ORDER BY analysisTime DESC
        """, conn)

        if df.empty:
            conn.close()
            return {
                "success": True,
                "exported": 0,
                "path": excel_path,
                "message": "資料庫中沒有資料需要匯出"
            }

        # 取得所有 ID 用於更新 sync_status
        all_ids = df['id'].tolist()

        # 重新命名欄位為更友善的名稱
        df_export = df.rename(columns={
            'id': 'ID',
            'subcategory': '事件類別',
            'component': '模組',
            'affected_entity': '影響元件',
            'location': '地點',
            'opened': '建立時間',
            'analysisTime': '分析時間',
            'solution': '解決方案'
        })

        # Phase 1-2: 使用 safe_excel_operation 寫入
        excel_path_obj = Path(excel_path)

        # 先關閉可能開啟的 Excel
        close_excel_if_open(excel_path)
        time.sleep(2)

        with safe_excel_operation(excel_path_obj, operation="write") as filepath:
            df_export.to_excel(filepath, index=False, engine='openpyxl')

        # 套用格式化
        apply_excel_formatting_local(excel_path)

        # 更新所有匯出記錄的 sync_status 為 'synced'
        placeholders = ','.join(['?'] * len(all_ids))
        conn.execute(f"UPDATE {table_name} SET sync_status = 'synced' WHERE id IN ({placeholders})", all_ids)
        conn.commit()
        conn.close()

        return {
            "success": True,
            "exported": len(df),
            "path": excel_path,
            "message": f"✅ 成功匯出 {len(df)} 筆記錄到 OneDrive"
        }

    except Exception as e:
        return {
            "success": False,
            "exported": 0,
            "path": excel_path,
            "message": f"匯出失敗：{str(e)}"
        }


def remove_record_from_onedrive_excel(record_ids, excel_path=None):
    """
    Phase 15: 從 OneDrive Excel 移除指定記錄（連動刪除用）。

    Args:
        record_ids: 要移除的記錄 ID 列表
        excel_path: Excel 檔案路徑（預設為 OneDrive 路徑）

    Returns:
        dict: {"success": bool, "removed": int, "message": str}
    """
    if excel_path is None:
        excel_path = get_sync_target_path()

    if not os.path.exists(excel_path):
        return {
            "success": True,
            "removed": 0,
            "message": "Excel 檔案不存在，無需移除"
        }

    if not record_ids:
        return {
            "success": True,
            "removed": 0,
            "message": "沒有指定要移除的記錄"
        }

    try:
        # 關閉可能開啟的 Excel
        close_excel_if_open(excel_path)
        time.sleep(2)

        # 讀取現有 Excel
        df = pd.read_excel(excel_path)

        # 找到 ID 欄位（可能是 'ID' 或 'id'）
        id_col = 'ID' if 'ID' in df.columns else 'id' if 'id' in df.columns else None
        if id_col is None:
            return {
                "success": False,
                "removed": 0,
                "message": "Excel 檔案中找不到 ID 欄位"
            }

        # 過濾掉要刪除的記錄
        original_count = len(df)
        record_ids_set = set(str(rid) for rid in record_ids)
        df_filtered = df[~df[id_col].astype(str).isin(record_ids_set)]
        removed_count = original_count - len(df_filtered)

        if removed_count == 0:
            return {
                "success": True,
                "removed": 0,
                "message": "指定的記錄不在 Excel 中"
            }

        # 寫回 Excel
        excel_path_obj = Path(excel_path)
        with safe_excel_operation(excel_path_obj, operation="write") as filepath:
            df_filtered.to_excel(filepath, index=False, engine='openpyxl')

        # 套用格式化
        apply_excel_formatting_local(excel_path)

        return {
            "success": True,
            "removed": removed_count,
            "message": f"✅ 成功從 Excel 移除 {removed_count} 筆記錄"
        }

    except Exception as e:
        return {
            "success": False,
            "removed": 0,
            "message": f"移除失敗：{str(e)}"
        }


# ========== End Phase 15 Functions ==========


def remove_deleted_rows_from_sqlite(
        excel_path, sqlite_db_path, table_name="metadata"):
    ensure_metadata_table(sqlite_db_path, table_name)   # ← 先確保表格存在

    # ...你的原本邏輯...
    if not os.path.exists(excel_path):
        conn = sqlite3.connect(sqlite_db_path)
        conn.execute(f"DELETE FROM {table_name}")
        conn.commit()
        conn.close()
        return

    import pandas as pd
    # Phase 1-2: Use refactored close_excel_if_open
    close_excel_if_open(excel_path)
    time.sleep(3)  # 給 OS 一點緩衝
    df_excel = pd.read_excel(excel_path)
    excel_ids = set(df_excel["id"].astype(str))
    conn = sqlite3.connect(sqlite_db_path)
    # Filter out None/NULL values from database IDs
    db_ids = set(str(row[0]) for row in conn.execute(
        f"SELECT id FROM {table_name}").fetchall() if row[0] is not None)
    to_delete = db_ids - excel_ids
    if to_delete:
        for did in to_delete:
            conn.execute(f"DELETE FROM {table_name} WHERE id=?", (did,))
        conn.commit()
    else:
        pass
    conn.close()


def id_to_int64(uid):
    return int(hashlib.sha256(uid.encode('utf-8')).hexdigest(), 16) % (1 << 63)


def fix_datetime(value):
    try:
        # 嘗試轉為 datetime 物件，並轉成 ISO 格式字串
        return parse(value).isoformat()
    except Exception:
        return "時間未填入"


def log(msg):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(msg + "\n")


def _acquire_lock():
    """在主流程開始前建立鎖檔，避免重複執行。回傳 True 代表成功取得鎖。"""
    log("✅ [LOG] build_kb.py 被執行！")

    if os.path.exists(LOCK_FILE):
        log("❗ [LOG] 偵測到 lock file，已中止建立")
        return False

    with open(LOCK_FILE, "w") as f:
        f.write("building")
    return True


def load_processed_files():
    if not os.path.exists(PROCESSED_LOG):
        return set()
    with open(PROCESSED_LOG, "r", encoding="utf-8") as f:
        data = json.load(f)
        return set(entry["file"] for entry in data)


def save_processed_file(file):
    now = datetime.now().isoformat()
    if os.path.exists(PROCESSED_LOG):
        with open(PROCESSED_LOG, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = []
    data.append({"file": file, "processedAt": now})
    with open(PROCESSED_LOG, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_to_sqlite(metadata_list, sync_status='pending'):
    """
    儲存 metadata 到 SQLite 資料庫。

    Phase 15: 新增 sync_status 參數，預設為 'pending'（待同步到 OneDrive）
    """
    conn = sqlite3.connect(SQLITE_DB)
    c = conn.cursor()

    # 建表（如果不存在）- Phase 15: 新增 sync_status 欄位
    c.execute("""
            CREATE TABLE IF NOT EXISTS metadata (
                internalId INTEGER PRIMARY KEY AUTOINCREMENT,
                id TEXT UNIQUE,
                text TEXT,
                subcategory TEXT,
                component TEXT,
                affected_entity TEXT,
                location TEXT,
                opened TEXT,
                analysisTime TEXT,
                sync_status TEXT DEFAULT 'pending'
            )
    """)

    # 插入資料 - Phase 15: 包含 sync_status
    for item in metadata_list:
        c.execute("""
            INSERT OR REPLACE INTO metadata (id, text, subcategory, component, affected_entity, location, opened, analysisTime, sync_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item.get("id"),
            item.get("text", ""),
            item.get("subcategory", "未分類"),
            item.get("component", "未知模組"),
            item.get("affected_entity", "未指定元件"),
            item.get("location", ""),
            item.get("opened", ""),
            item.get("analysisTime", ""),
            sync_status
        ))

    conn.commit()
    conn.close()


def extract_texts_and_metadata(json_file):
    with open(json_file, encoding="utf-8") as f:
        data = json.load(f)
        items = data["data"] if isinstance(
            data, dict) and "data" in data else data
        if not isinstance(items, list):
            items = [items]
        kb_texts = []
        metadata = []
        for item in items:
            summary = item.get("problem") or item.get(
                "problemSummary") or "(AI 擷取失敗)"
            solution = item.get("solution") or "(AI 擷取失敗)"
            ci = item.get("component") or "未知模組"
            role = item.get("affected_entity") or "未指定元件"
            sub = item.get("subcategory") or "未分類"
            loc = item.get("location") or "未提供"
            open_raw = item.get("opened") or "時間未填入"
            analysisTime_raw = item.get("analysisTime") or "時間未填入"
            uid = item.get("id") or "未提供"
            analysis_Time = fix_datetime(analysisTime_raw)
            open_time = fix_datetime(open_raw)
            text = f"""事件類別：{sub}｜模組：{ci}｜角色：{role}\n地點：{loc}\n問題描述：{summary}\n處理方式：{solution}"""
            kb_texts.append(text)
            metadata.append({
                "id": uid,
                "text": text,
                "subcategory": sub,
                "component": ci,
                "affected_entity": role,
                "location": loc,
                "opened": open_time,
                "analysisTime": analysis_Time,
            })
        return kb_texts, metadata


def build_kb():
    processed_files = load_processed_files()
    all_files = [f for f in os.listdir(DATA_DIR) if f.endswith(
        ".json") and f not in processed_files]
    if not all_files:
        return

    model = SentenceTransformer(MODEL_NAME)

    if os.path.exists(KB_INDEX) and os.path.exists(
            KB_TEXTS) and os.path.exists(KB_METADATA):
        index = faiss.read_index(KB_INDEX)
        with open(KB_TEXTS, "rb") as f:
            kb_texts = pickle.load(f)
        with open(KB_METADATA, "r", encoding="utf-8") as f:
            metadata = json.load(f)
    else:
        index = None
        kb_texts = []
        metadata = []

    for file in tqdm(all_files, desc="📥 加入新知識檔案"):
        path = os.path.join(DATA_DIR, file)
        new_texts, new_metadata = extract_texts_and_metadata(path)
        metadata.extend(new_metadata)
        save_processed_file(file)

    # 🔄 若有舊的 metadata，先載入並轉成 dict 以 id 為 key
    if os.path.exists(KB_METADATA):
        with open(KB_METADATA, "r", encoding="utf-8") as f:
            old_metadata = json.load(f)
    else:
        old_metadata = []

    metadata_dict = {item["id"]: item for item in old_metadata if "id" in item}


    # 🆕 更新或新增每一筆新 metadata（用新資料覆蓋同 id）
    for item in metadata:
        uid = item.get("id")
        if not uid or uid == "未提供":
            continue
        metadata_dict[uid] = item

    # 💾 寫回檔案（轉回 list）
    merged_metadata = list(metadata_dict.values())
    with open(KB_METADATA, "w", encoding="utf-8") as f:
        json.dump(merged_metadata, f, ensure_ascii=False, indent=2)

    # ✅ 這裡改為重建 FAISS index 和文字庫
    texts_for_embedding = [item["text"] for item in merged_metadata]

    # 檢查是否有資料需要編碼
    if not texts_for_embedding:
        print("⚠️ 沒有文本需要編碼，跳過 FAISS 索引建立")
        return

    embeddings = model.encode(texts_for_embedding, show_progress_bar=True)

    # 確保 embeddings 不為空且形狀正確
    if embeddings.size == 0 or len(embeddings.shape) < 2:
        print(f"⚠️ Embeddings 形狀不正確: {embeddings.shape}，跳過 FAISS 索引建立")
        return

    index_flat = faiss.IndexFlatL2(embeddings.shape[1])         # 建立 base index
    index = faiss.IndexIDMap(index_flat)                        # 包成 ID map
    ids = []
    for item in merged_metadata:
        uid = item["id"]
        fid = id_to_int64(uid)
        ids.append(fid)

    ids = np.array(ids, dtype=np.int64)
    index.add_with_ids(np.array(embeddings), ids)
    print("✅ 向量建立完成，準備儲存 FAISS index")

    faiss.write_index(index, KB_INDEX)
    with open(KB_TEXTS, "wb") as f:
        pickle.dump(texts_for_embedding, f)

    save_to_sqlite(merged_metadata)

    print(f"✅ 知識庫更新完成（總共 {len(texts_for_embedding)} 筆）")
    log(f"✅ [LOG] 成功建立知識庫，共 {len(texts_for_embedding)} 筆")


if __name__ == "__main__":
    lock_acquired = _acquire_lock()
    try:
        if not lock_acquired:
            sys.exit(0)

        # Phase 1-2: Use refactored close_excel_if_open
        close_excel_if_open(get_sync_target_path())
        # 🛟 先自動備份一份 SQLite
        backup_sqlite_db(SQLITE_DB, BACKUP_DIR)
        # 🟢 執行同步 Excel → SQLite
        sync_excel_row_to_sqlite_custom(
            excel_path=get_sync_target_path(),
            sqlite_db_path=SQLITE_DB,
            table_name="metadata",
            time_col="analysisTime"
        )

        remove_deleted_rows_from_sqlite(
            EXCEL_PATH, SQLITE_DB, table_name="metadata")

        # 原有建庫流程
        build_kb()
    finally:
        if lock_acquired and os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
        log("✅ [LOG] 知識庫流程結束，lock 已清除")
