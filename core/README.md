# Core Infrastructure Module (核心基礎設施模組)

**核心基礎設施層** - 提供應用程式運行所需的底層服務與工具

---

## 📋 目錄

- [模組概覽](#模組概覽)
- [設計哲學](#設計哲學)
- [核心組件](#核心組件)
  - [Configuration Loader (配置載入器)](#configuration-loader-配置載入器)
  - [Database Manager (資料庫管理器)](#database-manager-資料庫管理器)
  - [Error Handler (錯誤處理器)](#error-handler-錯誤處理器)
  - [Logger (日誌管理器)](#logger-日誌管理器)
  - [Dependency Injection (依賴注入)](#dependency-injection-依賴注入)
  - [File Download (文件下載)](#file-download-文件下載)
- [使用指南](#使用指南)
- [最佳實踐](#最佳實踐)
- [常見問題](#常見問題)

---

## 模組概覽

`core/` 目錄包含 **7 個核心模組**，總計 **~1,330 行程式碼**，為整個應用程式提供基礎設施支援。

| 模組 | 行數 | 用途 |
|------|------|------|
| `config_loader.py` | 381 | 統一配置管理（.env、JSON、SharePoint 路徑） |
| `database.py` | 224 | SQLite 連線管理、Schema 初始化 |
| `dependencies.py` | 214 | 依賴注入容器、Service/Repository 初始化 |
| `error_handler.py` | 204 | 統一錯誤處理、自定義異常類別 |
| `logger.py` | 165 | 日誌管理、日誌輪替 |
| `__init__.py` | 103 | 模組導出 |
| `file_download.py` | 39 | 文件下載資料類別 |

---

## 設計哲學

遵循 **Linus Torvalds** 的程式設計哲學：

### 1. **Simple (簡單)**
- 使用 Python 內建庫（logging、sqlite3、dotenv）
- 避免過度工程化，不引入複雜的 ORM 框架
- 明確的配置加載邏輯

### 2. **Practical (實用)**
- SQLite 足以處理 10,000 筆工單
- 自動重試機制與錯誤處理
- 文件輪替防止日誌過大

### 3. **No Breaking Changes (向後兼容)**
- 保持既有配置結構不變
- 安全的 Schema 遷移策略
- 配置缺失時自動生成預設值

### 4. **Security First (安全優先)**
- 絕不對外暴露內部錯誤細節
- Thread-safe 資料庫連線管理
- 敏感資訊僅在日誌文件中記錄

---

## 核心組件

### Configuration Loader (配置載入器)

**檔案**: `config_loader.py` (381 行)

#### 功能
集中管理所有應用配置，從以下來源載入：
1. `.env` 文件 - 環境變數（Power Automate URL、Secret Key）
2. `config/weight_config.json` - 風險評分權重
3. `config/prompt_config.json` - LLM Prompt 模板
4. `StorageAddress/SyncAddress.json` - SharePoint 同步路徑

#### 核心類別
```python
class ConfigLoader:
    """集中式配置載入器（Singleton 模式）"""

    def get_flask_config(self) -> dict:
        """獲取 Flask 應用配置"""

    def get_ollama_config(self) -> dict:
        """獲取 Ollama 雲端配置"""

    def get_weight_config(self) -> dict:
        """獲取風險評分權重配置"""

    def save_weight_config(self, config: dict):
        """儲存權重配置（自動驗證總和 = 1.0）"""

    def get_prompt_config(self, prompt_type: str) -> str:
        """獲取指定類型的 Prompt 模板"""

    def get_sharepoint_path(self) -> Optional[str]:
        """獲取 SharePoint 同步路徑"""
```

#### 使用範例
```python
from core import get_config_loader, load_config, initialize_app

# 方法 1: 獲取完整配置
config = load_config()
app.config.update(config)

# 方法 2: 使用 ConfigLoader 實例
loader = get_config_loader()
weights = loader.get_weight_config()
prompt = loader.get_prompt_config("summary")

# 應用啟動時初始化
initialize_app()  # 創建目錄、清理鎖文件、清空快取
```

#### 配置項目
```python
{
    # Flask 設定
    "SECRET_KEY": "...",
    "MAX_CONTENT_LENGTH": 10485760,  # 10MB

    # Power Automate 端點
    "POWERAUTOMATE_URL": "...",
    "POWERAUTOMATE_CLASSIFY_URL": "...",

    # Cloud Ollama (主要 AI 端點)
    "OLLAMA_CLOUD_BASE_URL": "...",
    "OLLAMA_API_KEY": "...",
    "OLLAMA_DEFAULT_MODEL": "deepseek-coder-v2:latest",

    # 資料庫
    "DATABASE_PATH": "resultDB.db",

    # FAISS 向量索引
    "FAISS_INDEX_PATH": "kb_index.faiss",
    "FAISS_METADATA_PATH": "kb_metadata.json",

    # 快取設定
    "CACHE_DIR": "cache/",
    "MAX_CACHE_SIZE": 3000,
    "SEMANTIC_CACHE_THRESHOLD": 0.92,

    # KMeans 聚類閾值
    "KMEANS_MIN_COUNT": 4,
    "KMEANS_MIN_RANGE": 5.0,
    "KMEANS_MIN_STDDEV": 3.0,
}
```

---

### Database Manager (資料庫管理器)

**檔案**: `database.py` (224 行)

#### 功能
- Thread-safe SQLite 連線管理（使用 `threading.local`）
- 自動 Schema 初始化
- Context Manager 支援事務處理
- Flask teardown 整合

#### 核心函數
```python
def get_db_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """獲取 Thread-local 資料庫連線"""

@contextmanager
def get_db_cursor(db_path=None):
    """Context Manager 用於資料庫操作（自動 commit/rollback）"""

def init_database(db_path=None) -> sqlite3.Connection:
    """初始化資料庫（建立表格）"""

def execute_query(query, params=None, db_path=None) -> List[sqlite3.Row]:
    """執行 SELECT 查詢"""

def execute_insert(query, params=None, db_path=None) -> int:
    """執行 INSERT/UPDATE/DELETE（返回受影響行數）"""

def execute_many(query, params_list, db_path=None) -> int:
    """批次執行 INSERT/UPDATE"""
```

#### 資料庫 Schema
```sql
-- metadata 表（工單元數據）
CREATE TABLE IF NOT EXISTS metadata (
    id INTEGER PRIMARY KEY,              -- 案件 ID (例: INC40125246)
    text TEXT,                           -- 完整案件描述
    subcategory TEXT,                    -- 問題類型
    configurationItem TEXT,              -- 系統組件
    roleComponent TEXT,                  -- 受影響角色
    location TEXT,                       -- 地點/區域
    opened TEXT,                         -- 建立時間
    analysisTime TEXT,                   -- 分析時間
    problemSummary TEXT,                 -- 問題摘要
    solution TEXT,                       -- 解決方案
    riskScore REAL,                      -- 風險分數
    riskLevel TEXT                       -- 風險等級
);

-- high_risk_sentences 表（高風險關鍵句子）
CREATE TABLE IF NOT EXISTS high_risk_sentences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sentence TEXT NOT NULL,
    category TEXT,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

#### 使用範例
```python
from core import get_db_cursor, execute_query, init_database

# 方法 1: Context Manager（推薦）
with get_db_cursor() as cursor:
    cursor.execute("SELECT * FROM metadata WHERE id = ?", (ticket_id,))
    result = cursor.fetchone()
    # 自動 commit

# 方法 2: Helper 函數
results = execute_query(
    "SELECT * FROM metadata WHERE location = ?",
    params=("台北",)
)

# 批次插入
params_list = [(1, "問題A"), (2, "問題B"), (3, "問題C")]
execute_many(
    "INSERT INTO metadata (id, text) VALUES (?, ?)",
    params_list
)

# 初始化資料庫
init_database()  # 建立所有表格
```

---

### Error Handler (錯誤處理器)

**檔案**: `error_handler.py` (204 行)

#### 功能
- 統一錯誤回應格式
- 自定義異常類別
- Flask 錯誤處理器註冊
- 中文錯誤訊息

#### 自定義異常類別
```python
class ValidationError(Exception):
    """輸入驗證錯誤 - 使用者可見"""
    def __init__(self, code, message, details=None, status_code=400):
        ...

class AIServiceError(Exception):
    """AI 服務錯誤（LLM、Embedding 等）"""
    def __init__(self, message, details=None):
        self.status_code = 500
        ...

class DatabaseError(Exception):
    """資料庫操作錯誤"""
    def __init__(self, message, details=None):
        self.status_code = 500
        ...
```

#### 錯誤代碼映射
```python
ERROR_CODES = {
    # 檔案上傳錯誤 (400)
    "FILE_TOO_LARGE": "檔案大小超過 10MB",
    "FILE_INVALID_FORMAT": "檔案格式錯誤，僅支援 .xlsx",
    "FILE_MISSING_COLUMNS": "Excel 缺少必要欄位",

    # 驗證錯誤 (400)
    "WEIGHT_SUM_INVALID": "權重總和必須等於 1.0",
    "SESSION_TITLE_TOO_LONG": "會話標題超過 100 字",

    # 資源錯誤 (404)
    "SESSION_NOT_FOUND": "找不到指定會話",
    "TICKET_NOT_FOUND": "找不到指定工單",

    # 服務錯誤 (500)
    "AI_SERVICE_ERROR": "AI 服務呼叫失敗",
    "DATABASE_ERROR": "資料庫操作失敗",

    # 知識庫錯誤 (503)
    "KB_BUILDING_IN_PROGRESS": "知識庫同步中，請稍後再試",
}
```

#### 統一錯誤回應格式
```json
{
    "status": "error",
    "code": "FILE_TOO_LARGE",
    "message": "檔案大小超過 10MB",
    "details": {
        "file_size": 15728640,
        "max_size": 10485760
    }
}
```

#### 使用範例
```python
from core import ValidationError, make_error_response, validate_and_raise, register_error_handlers

# 方法 1: 拋出自定義異常
if file_size > 10485760:
    raise ValidationError(
        code="FILE_TOO_LARGE",
        message="檔案大小超過 10MB",
        details={"file_size": file_size}
    )

# 方法 2: 驗證並拋出
validate_and_raise(
    condition=(total_weight == 1.0),
    code="WEIGHT_SUM_INVALID",
    details={"total": total_weight}
)

# 方法 3: 直接創建錯誤回應
return make_error_response(
    code="SESSION_NOT_FOUND",
    message="找不到指定會話",
    status_code=404
)

# Flask 應用註冊錯誤處理器
register_error_handlers(app)
```

---

### Logger (日誌管理器)

**檔案**: `logger.py` (165 行)

#### 功能
- 多目標日誌輸出（Console + File）
- 日誌輪替（10MB 單檔，保留 5 個備份）
- 分級錯誤日誌（error.log）
- Context Manager 支援操作追蹤

#### 日誌層級
| 層級 | Console | app.log | error.log | 用途 |
|------|---------|---------|-----------|------|
| DEBUG | ❌ | ✅ | ❌ | 詳細除錯資訊 |
| INFO | ✅ | ✅ | ❌ | 一般運行資訊 |
| WARNING | ✅ | ✅ | ❌ | 警告訊息 |
| ERROR | ✅ | ✅ | ✅ | 錯誤訊息 |

#### 核心函數
```python
def setup_logger(app=None, log_level=logging.DEBUG) -> logging.Logger:
    """初始化日誌系統（含 Flask 整合）"""

def get_logger() -> logging.Logger:
    """獲取應用日誌器"""

# 便捷函數
def log_debug(message):
    """記錄 DEBUG 級別日誌"""

def log_info(message):
    """記錄 INFO 級別日誌"""

def log_warning(message):
    """記錄 WARNING 級別日誌"""

def log_error(message, exc_info=False):
    """記錄 ERROR 級別日誌"""

def log_exception(message):
    """記錄異常（含完整 Traceback）"""

class LogContext:
    """操作追蹤 Context Manager"""
    def __init__(self, operation_name):
        ...
```

#### 使用範例
```python
from core import setup_logger, log_info, log_error, log_exception, LogContext

# 初始化（僅需一次）
setup_logger(app, log_level=logging.DEBUG)

# 方法 1: 便捷函數
log_info("應用啟動成功")
log_error("資料庫連線失敗", exc_info=True)

# 方法 2: 異常記錄
try:
    process_ticket()
except Exception:
    log_exception("工單處理失敗")  # 自動記錄 Traceback

# 方法 3: Context Manager（追蹤操作）
with LogContext("處理工單批次"):
    for ticket in tickets:
        process(ticket)
# 自動記錄 START/SUCCESS/FAILED
```

#### 日誌格式
```text
# Console 輸出（簡潔）
INFO: 應用啟動成功
ERROR: 資料庫連線失敗

# 文件輸出（詳細）
[2025-11-15 10:30:45] INFO in database (get_db_connection:78): 建立新連線
[2025-11-15 10:30:46] ERROR in ticket_service (process_ticket:123): 工單處理失敗
Traceback (most recent call last):
  ...
```

---

### Dependency Injection (依賴注入)

**檔案**: `dependencies.py` (214 行)

#### 功能
- Repository/Service 生命週期管理
- Singleton 實例註冊
- 依賴關係自動組裝
- 測試環境隔離支援

#### 核心函數
```python
def init_repositories() -> Dict:
    """初始化所有 Repository（Singleton）"""

def get_repository(name: str):
    """獲取指定 Repository 實例"""

def init_services(repositories: Optional[Dict] = None) -> Dict:
    """初始化所有 Service（自動注入依賴）"""

def get_service(name: str):
    """獲取指定 Service 實例"""

def init_all() -> Tuple[Dict, Dict]:
    """初始化所有 Repositories 和 Services"""

def reset_dependencies():
    """重置所有依賴（測試用）"""
```

#### 依賴關係圖
```
Services (服務層)
├── TicketService (requires: TicketRepository, RiskService)
├── RiskService (standalone)
├── RAGService (requires: ChatRepository)
├── ClusterService (standalone)
├── KBService (requires: FAISSRepository)
├── ConfigService (standalone)
└── HistoryService (standalone)

Repositories (數據層)
├── ConfigRepository
├── TicketRepository
├── ChatRepository
└── FAISSRepository
```

#### 使用範例
```python
from core import init_all, get_service, get_repository, reset_dependencies

# 方法 1: 完整初始化（推薦）
repositories, services = init_all()
ticket_service = services["ticket"]
rag_service = services["rag"]

# 方法 2: 獨立獲取
ticket_service = get_service("ticket")  # 自動初始化依賴
config_repo = get_repository("config")

# 方法 3: 分階段初始化
repositories = init_repositories()
services = init_services(repositories)

# 測試環境重置
def test_cleanup():
    reset_dependencies()  # 清空所有單例
```

#### 已註冊組件
```python
# Repositories
_repositories = {
    "config": ConfigRepository(),
    "ticket": TicketRepository(),
    "chat": ChatRepository(),
    "faiss": FAISSRepository(),
}

# Services
_services = {
    "ticket": TicketService(...),
    "risk": RiskService(),
    "rag": RAGService(...),
    "cluster": ClusterService(),
    "kb": KBService(...),
    "config": ConfigService(),
    "history": HistoryService(),
}
```

---

### File Download (文件下載)

**檔案**: `file_download.py` (39 行)

#### 功能
- 文件下載資料類別
- 分離檔案資訊與 HTTP 回應
- 清晰的職責分離（Service 返回數據，Blueprint 處理 HTTP）

#### 資料類別
```python
@dataclass
class FileDownload:
    """文件下載資訊容器"""
    path: str                        # 檔案絕對路徑
    filename: str                    # 下載檔名（使用者看到的）
    mimetype: Optional[str] = None   # MIME 類型（自動偵測）
    as_attachment: bool = True       # 是否強制下載
```

#### 使用範例
```python
from core import FileDownload
from flask import send_file

# Service 層返回下載資訊
def get_file_download(file_id):
    file_path = Path("uploads") / f"{file_id}.xlsx"
    return FileDownload(
        path=str(file_path),
        filename=f"分析結果_{file_id}.xlsx",
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True
    )

# Blueprint 處理 HTTP 回應
@app.route('/download/<file_id>')
def download_file(file_id):
    download = history_service.get_file_download(file_id)
    return send_file(
        download.path,
        as_attachment=download.as_attachment,
        download_name=download.filename,
        mimetype=download.mimetype
    )
```

---

## 使用指南

### 應用程式啟動流程
```python
from flask import Flask
from core import (
    load_config,
    initialize_app,
    setup_logger,
    register_error_handlers,
    init_all
)

# 1. 創建 Flask 應用
app = Flask(__name__)

# 2. 加載配置
config = load_config()
app.config.update(config)

# 3. 初始化基礎設施
initialize_app()  # 創建目錄、清理鎖文件、清空快取

# 4. 設置日誌
setup_logger(app, log_level=logging.DEBUG)

# 5. 註冊錯誤處理器
register_error_handlers(app)

# 6. 初始化依賴注入
repositories, services = init_all()

# 7. 註冊 Blueprints
from api import upload_bp, chat_bp, cluster_bp
app.register_blueprint(upload_bp)
app.register_blueprint(chat_bp)
app.register_blueprint(cluster_bp)

# 8. 啟動應用
if __name__ == '__main__':
    app.run(debug=True)
```

### 在 Service 層使用
```python
from core import (
    get_db_cursor,
    log_info,
    log_exception,
    ValidationError,
    LogContext
)

class TicketService:
    def process_ticket(self, ticket_data):
        """處理工單"""
        with LogContext("處理工單"):
            try:
                # 驗證
                if not ticket_data.get("id"):
                    raise ValidationError(
                        code="INVALID_PARAMETER",
                        message="工單 ID 不能為空"
                    )

                # 資料庫操作
                with get_db_cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO metadata (id, text) VALUES (?, ?)",
                        (ticket_data["id"], ticket_data["text"])
                    )

                log_info(f"工單 {ticket_data['id']} 處理成功")
                return {"status": "success"}

            except Exception:
                log_exception("工單處理失敗")
                raise
```

### 在 Blueprint 層使用
```python
from flask import Blueprint, request, jsonify
from core import get_service, ValidationError, log_info

upload_bp = Blueprint('upload', __name__)

@upload_bp.route('/upload', methods=['POST'])
def upload_file():
    try:
        # 獲取 Service
        ticket_service = get_service("ticket")

        # 處理請求
        file = request.files.get('file')
        result = ticket_service.process_file(file)

        log_info(f"檔案上傳成功: {file.filename}")
        return jsonify(result), 200

    except ValidationError as e:
        # 自動由錯誤處理器處理，返回統一格式
        raise
```

---

## 最佳實踐

### 1. 配置管理
```python
# ✅ 推薦: 使用 ConfigLoader
loader = get_config_loader()
config = loader.get_flask_config()

# ❌ 避免: 直接讀取環境變數
import os
url = os.getenv("POWERAUTOMATE_URL")  # 缺少預設值處理
```

### 2. 資料庫操作
```python
# ✅ 推薦: Context Manager（自動 commit/rollback）
with get_db_cursor() as cursor:
    cursor.execute("UPDATE metadata SET status = ?", ("processed",))

# ❌ 避免: 手動管理連線
conn = get_db_connection()
cursor = conn.cursor()
cursor.execute("...")
conn.commit()  # 容易忘記
cursor.close()
```

### 3. 錯誤處理
```python
# ✅ 推薦: 拋出自定義異常
if weight_sum != 1.0:
    raise ValidationError(
        code="WEIGHT_SUM_INVALID",
        message=f"權重總和 {weight_sum} 必須等於 1.0",
        details={"total": weight_sum}
    )

# ❌ 避免: 返回錯誤字典
if weight_sum != 1.0:
    return {"error": "權重錯誤"}  # 格式不統一
```

### 4. 日誌記錄
```python
# ✅ 推薦: 使用 Context Manager 追蹤操作
with LogContext("同步知識庫"):
    sync_knowledge_base()

# ✅ 推薦: 記錄異常堆疊
try:
    process()
except Exception:
    log_exception("處理失敗")  # 自動記錄 Traceback

# ❌ 避免: 使用 print
print("處理中...")  # 不會記錄到文件
```

### 5. 依賴注入
```python
# ✅ 推薦: 使用 get_service 獲取實例
ticket_service = get_service("ticket")

# ❌ 避免: 直接實例化
from services import TicketService
ticket_service = TicketService()  # 依賴未注入
```

---

## 常見問題

### Q1: 為什麼不使用 SQLAlchemy ORM？
**A**: 遵循 Linus 哲學 - "Simple is better"
- SQLite 足以處理 10K 工單
- 原生 SQL 更直觀易懂
- 避免 ORM 複雜性與效能損耗

### Q2: 日誌文件會無限增長嗎？
**A**: 不會，已啟用日誌輪替
- 單檔最大 10MB
- 保留 5 個備份文件
- 超過限制自動輪替

### Q3: 如何在測試中使用依賴注入？
**A**: 使用 `reset_dependencies()` 清空單例
```python
def setup():
    reset_dependencies()  # 每個測試獨立環境

def test_ticket_service():
    service = get_service("ticket")
    assert service is not None
```

### Q4: 配置文件缺失時會報錯嗎？
**A**: 不會，系統會自動生成預設配置
```python
# 不存在時自動創建 config/weight_config.json
weights = loader.get_weight_config()
# {"severityWeight": 0.6, "frequencyWeight": 0.4, "total": 1.0}
```

### Q5: Thread-safe 如何保證？
**A**: 使用 `threading.local` 為每個執行緒創建獨立連線
```python
_thread_local = threading.local()

def get_db_connection(db_path):
    if not hasattr(_thread_local, "connections"):
        _thread_local.connections = {}
    # 每個執行緒獨立連線池
```

### Q6: 如何擴展錯誤代碼？
**A**: 在 `error_handler.py` 的 `ERROR_CODES` 字典中新增
```python
ERROR_CODES = {
    # 新增自定義錯誤
    "CUSTOM_ERROR": "自定義錯誤訊息",
}
```

### Q7: 日誌存放在哪裡？
**A**: `logs/` 目錄下
```
logs/
├── app.log       # 所有日誌（DEBUG 級別以上）
└── error.log     # 錯誤日誌（ERROR 級別以上）
```

---

## 模組導出

`core/__init__.py` 統一導出所有公共 API：

```python
from core import (
    # 錯誤處理
    ValidationError,
    AIServiceError,
    DatabaseError,
    register_error_handlers,
    make_error_response,
    validate_and_raise,

    # 配置管理
    load_config,
    get_config_loader,
    ensure_directories,
    initialize_app,

    # 資料庫
    get_db_connection,
    get_db_cursor,
    init_database,
    execute_query,
    execute_insert,
    execute_many,

    # 日誌
    setup_logger,
    get_logger,
    log_debug,
    log_info,
    log_warning,
    log_error,
    log_exception,
    LogContext,

    # 依賴注入
    init_repositories,
    init_services,
    init_all,
    get_repository,
    get_service,
    reset_dependencies,

    # 文件下載
    FileDownload,
)
```

---

## 附錄: 完整配置範例

### .env 文件
```bash
# Flask Secret Key
SECRET_KEY=your-secret-key-here

# Power Automate Endpoints
POWERAUTOMATE_URL=https://...
POWERAUTOMATE_CLASSIFY_URL=https://...
POWERAUTOMATE_SUMMARY_URL=https://...
POWERAUTOMATEANALYSIS_URL=https://...

# Cloud Ollama Configuration
OLLAMA_CLOUD_BASE_URL=https://api.ollama.com
OLLAMA_API_KEY=your-api-key-here
OLLAMA_DEFAULT_MODEL=deepseek-coder-v2:latest
OLLAMA_TIMEOUT_SECONDS=60

# Cache Configuration
CACHE_DIR=cache
MAX_CACHE_SIZE=3000
SEMANTIC_CACHE_THRESHOLD=0.92
```

### config/weight_config.json
```json
{
  "severityWeight": 0.6,
  "frequencyWeight": 0.4,
  "total": 1.0
}
```

### config/prompt_config.json
```json
{
  "summary": "請摘要以下問題描述：",
  "solution": "請提取可操作的解決方案：",
  "cluster_name": "請為以下工單群集命名（30字以內）："
}
```

### StorageAddress/SyncAddress.json
```json
{
  "path": "C:\\Users\\username\\SharePoint\\..."
}
```

---

**維護者**: KAI Mind Team
**最後更新**: 2025-11-15
**版本**: Phase 3 - structsync

---
