# Repository 層說明文件

## 📋 目錄

- [什麼是 Repository 層？](#什麼是-repository-層)
- [為什麼需要 Repository 層？](#為什麼需要-repository-層)
- [Repository 層架構](#repository-層架構)
- [檔案結構](#檔案結構)
- [檔案詳細說明](#檔案詳細說明)
  - [1. __init__.py](#1-__init__py)
  - [2. base_repository.py](#2-base_repositorypy)
  - [3. config_repository.py](#3-config_repositorypy)
  - [4. ticket_repository.py](#4-ticket_repositorypy)
  - [5. chat_repository.py](#5-chat_repositorypy)
  - [6. faiss_repository.py](#6-faiss_repositorypy)
- [使用範例](#使用範例)
- [設計模式說明](#設計模式說明)
- [常見問題](#常見問題)

---

## 什麼是 Repository 層？

**Repository 層**（資料存取層）是系統中負責**直接操作資料儲存**的部分，包括：
- 資料庫讀寫（SQLite）
- 檔案系統操作（JSON、Excel）
- 向量索引管理（FAISS）

### 簡單比喻

把整個系統想像成一家公司：
- **API 層** = 客服人員（接待客戶）
- **Service 層** = 業務部門（處理業務邏輯）
- **Repository 層** = 檔案室管理員（管理所有檔案和資料）

Repository 層的工作就是：
1. 從資料庫/檔案中取出資料
2. 將資料存入資料庫/檔案
3. 確保資料儲存的正確性和安全性

---

## 為什麼需要 Repository 層？

### 問題：如果沒有 Repository 層會怎樣？

❌ **不好的設計**（Service 直接操作資料庫）：
```python
# services/ticket_service.py
class TicketService:
    def save_ticket(self, ticket):
        # ❌ Service 直接寫 SQL
        conn = sqlite3.connect("resultDB.db")
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO tickets (id, summary) VALUES (?, ?)",
            (ticket.id, ticket.summary)
        )
        conn.commit()
        conn.close()
```

**問題**：
- 如果要換資料庫（SQLite → PostgreSQL），要改很多地方
- 每個 Service 都要自己管理資料庫連線
- 測試困難（需要真實資料庫）
- SQL 語句散落各處，難以維護

---

### ✅ 正確的設計（使用 Repository 層）

```python
# repositories/ticket_repository.py
class TicketRepository:
    def save_ticket(self, ticket):
        query = "INSERT INTO tickets (id, summary) VALUES (?, ?)"
        self.execute_update(query, (ticket.id, ticket.summary))

# services/ticket_service.py
class TicketService:
    def __init__(self):
        self.repo = TicketRepository()

    def save_ticket(self, ticket):
        # ✅ Service 只呼叫 Repository，不管資料怎麼存
        self.repo.save_ticket(ticket)
```

**好處**：
- ✅ 資料存取邏輯集中管理
- ✅ 容易替換資料來源（資料庫、檔案、API）
- ✅ 容易測試（可以用假的 Repository）
- ✅ 降低耦合度

---

## Repository 層架構

這個專案的三層架構：

```
【API 層】(api/)
    ├─ 接收 HTTP 請求
    └─ 呼叫 Service
        ↓
【Service 層】(services/)
    ├─ 業務邏輯處理
    ├─ 資料驗證
    └─ 呼叫 Repository
        ↓
【Repository 層】(repositories/) ← 你現在看的資料夾
    ├─ 資料庫操作（SQLite）
    ├─ 檔案系統操作（JSON、Excel）
    ├─ 向量索引管理（FAISS）
    └─ 資料持久化
```

### Repository 層的職責

| 負責 | 不負責 |
|------|--------|
| ✅ 資料庫 CRUD（增刪改查） | ❌ 業務邏輯（例如：計算風險分數） |
| ✅ 檔案讀寫（JSON、Excel） | ❌ 資料驗證（例如：檢查欄位格式） |
| ✅ 資料格式轉換（dict ↔ object） | ❌ 呼叫外部 API（例如：呼叫 GPT） |
| ✅ 交易管理（transaction） | ❌ 複雜的資料處理流程 |

---

## 檔案結構

```
repositories/
├── __init__.py              # Repository 匯出中心（26 行）
├── base_repository.py       # 基礎 Repository 類別（101 行）
├── config_repository.py     # 配置檔案存取（173 行）
├── ticket_repository.py     # 工單進度存取（67 行）
├── chat_repository.py       # 對話記錄存取（125 行）
└── faiss_repository.py      # FAISS 向量索引存取（97 行）
```

**總共 6 個檔案，589 行程式碼**

---

## 檔案詳細說明

### 1. `__init__.py`

#### 用途
**Repository 匯出中心**，讓其他模組可以方便地匯入所有 Repository。

#### 程式碼解析
```python
# 從各個檔案匯入 Repository
from repositories.base_repository import BaseRepository
from repositories.config_repository import ConfigRepository
from repositories.ticket_repository import TicketRepository
from repositories.chat_repository import ChatRepository
from repositories.faiss_repository import FAISSRepository

# 匯出所有 Repository
__all__ = [
    "BaseRepository",
    "ConfigRepository",
    "TicketRepository",
    "ChatRepository",
    "FAISSRepository",
]
```

#### 如何使用
在 Service 中匯入：
```python
from repositories import ConfigRepository, TicketRepository

# 建立 Repository 實例
config_repo = ConfigRepository()
ticket_repo = TicketRepository()
```

---

### 2. `base_repository.py`

#### 用途
提供**基礎的資料庫操作方法**，讓其他 Repository 可以繼承使用。

#### 核心功能

這個檔案提供了 3 個基礎方法：

##### 1️⃣ `execute_query()` - 執行查詢（SELECT）

**用途**：執行 SELECT 查詢，回傳結果列表。

**程式碼範例**：
```python
class BaseRepository:
    def execute_query(self, query: str, params: tuple = None) -> List[Dict]:
        """
        執行 SELECT 查詢

        Args:
            query: SQL 查詢語句
            params: 查詢參數（可選）

        Returns:
            結果列表（每筆資料是一個 dict）
        """
        with self.cursor() as cur:
            cur.execute(query, params or ())

            # 取得欄位名稱
            columns = [desc[0] for desc in cur.description]

            # 將每一列轉成 dict
            results = []
            for row in cur.fetchall():
                results.append(dict(zip(columns, row)))

            return results
```

**使用範例**：
```python
# 查詢所有工單
results = repo.execute_query("SELECT * FROM tickets WHERE status = ?", ("open",))

# 結果範例：
# [
#   {"id": "INC123", "summary": "電腦無法開機", "status": "open"},
#   {"id": "INC124", "summary": "網路斷線", "status": "open"}
# ]
```

---

##### 2️⃣ `execute_update()` - 執行更新（INSERT/UPDATE/DELETE）

**用途**：執行 INSERT、UPDATE、DELETE 語句。

**程式碼範例**：
```python
def execute_update(self, query: str, params: tuple = None) -> int:
    """
    執行 INSERT/UPDATE/DELETE

    Args:
        query: SQL 語句
        params: 參數

    Returns:
        受影響的行數
    """
    with self.cursor() as cur:
        cur.execute(query, params or ())
        return cur.rowcount  # 回傳影響了幾筆資料
```

**使用範例**：
```python
# 插入新工單
affected_rows = repo.execute_update(
    "INSERT INTO tickets (id, summary) VALUES (?, ?)",
    ("INC125", "印表機故障")
)
print(f"新增了 {affected_rows} 筆資料")  # 輸出：新增了 1 筆資料

# 更新工單狀態
affected_rows = repo.execute_update(
    "UPDATE tickets SET status = ? WHERE id = ?",
    ("closed", "INC123")
)
print(f"更新了 {affected_rows} 筆資料")  # 輸出：更新了 1 筆資料
```

---

##### 3️⃣ `execute_batch()` - 批次執行

**用途**：一次執行多筆 INSERT/UPDATE/DELETE（效能更好）。

**程式碼範例**：
```python
def execute_batch(self, query: str, params_list: List[tuple]) -> int:
    """
    批次執行 INSERT/UPDATE/DELETE

    Args:
        query: SQL 語句
        params_list: 參數列表

    Returns:
        總共影響的行數
    """
    with self.cursor() as cur:
        cur.executemany(query, params_list)
        return cur.rowcount
```

**使用範例**：
```python
# 一次插入 3 筆工單
tickets = [
    ("INC126", "鍵盤故障"),
    ("INC127", "螢幕閃爍"),
    ("INC128", "滑鼠失靈")
]

affected_rows = repo.execute_batch(
    "INSERT INTO tickets (id, summary) VALUES (?, ?)",
    tickets
)
print(f"批次新增了 {affected_rows} 筆資料")  # 輸出：批次新增了 3 筆資料
```

**為什麼批次執行更快？**
- 單筆插入：要開關資料庫連線 3 次
- 批次插入：只需要開關資料庫連線 1 次

---

#### 交易管理（Transaction）

**什麼是交易？**

交易是一組必須**全部成功或全部失敗**的操作。

**範例情境**：
假設你要轉帳 1000 元給朋友：
1. 從你的帳戶扣 1000 元
2. 在朋友的帳戶加 1000 元

如果步驟 1 成功，步驟 2 失敗，你的錢就憑空消失了！

**交易的作用**：確保「全部成功」或「全部回滾（rollback）」。

**程式碼範例**：
```python
with repo.cursor() as cur:
    # 開始交易（自動）
    cur.execute("UPDATE accounts SET balance = balance - 1000 WHERE user = ?", ("Alice",))
    cur.execute("UPDATE accounts SET balance = balance + 1000 WHERE user = ?", ("Bob",))
    # 如果兩個操作都成功，自動 commit
    # 如果任何一個失敗，自動 rollback
```

---

### 3. `config_repository.py`

#### 用途
管理**系統配置檔案**（JSON 格式），包括：
- 權重配置（風險評分的權重）
- Prompt 配置（AI 提示詞）

#### 核心功能

##### 1️⃣ 權重配置（Weight Configuration）

**什麼是權重配置？**

風險評分由兩個因素決定：
- **嚴重性（Severity）**：問題有多嚴重？
- **頻率（Frequency）**：這類問題常發生嗎？

權重決定這兩個因素的重要性。

**配置檔案位置**：`config/weights.json`

**配置檔案格式**：
```json
{
  "severityWeight": 0.6,
  "frequencyWeight": 0.4,
  "total": 1.0
}
```

**程式碼範例**：
```python
class ConfigRepository:
    def get_weight_config(self) -> Dict:
        """取得權重配置"""
        if not os.path.exists(self.weight_config_file):
            return self._get_default_weight_config()

        with open(self.weight_config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        return config

    def save_weight_config(self, config: Dict):
        """儲存權重配置（會驗證總和是否為 1.0）"""
        severity = config.get("severityWeight", 0)
        frequency = config.get("frequencyWeight", 0)
        total = severity + frequency

        # 驗證總和
        if abs(total - 1.0) > 0.0001:
            raise ValidationError(
                "WEIGHT_SUM_INVALID",
                f"權重總和 {total:.4f} ≠ 1.0"
            )

        # 儲存到檔案
        with open(self.weight_config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
```

**使用範例**：
```python
repo = ConfigRepository()

# 取得當前權重
config = repo.get_weight_config()
print(config)
# 輸出：{"severityWeight": 0.6, "frequencyWeight": 0.4, "total": 1.0}

# 更新權重
new_config = {
    "severityWeight": 0.7,
    "frequencyWeight": 0.3,
    "total": 1.0
}
repo.save_weight_config(new_config)
```

---

##### 2️⃣ Prompt 配置（Prompt Configuration）

**什麼是 Prompt？**

Prompt 是給 AI 的**指令範本**，告訴 AI 要怎麼處理資料。

**配置檔案位置**：`config/prompts.json`

**配置檔案格式**：
```json
{
  "summary": "請摘要以下問題描述：",
  "solution": "請提供解決方案：",
  "cluster_name": "請為此分群產生一個簡短的名稱（最多 30 字元）："
}
```

**程式碼範例**：
```python
def get_prompt_config(self, prompt_type: str) -> str:
    """取得特定類型的 Prompt"""
    if not os.path.exists(self.prompt_config_file):
        return self._get_default_prompt(prompt_type)

    with open(self.prompt_config_file, 'r', encoding='utf-8') as f:
        prompts = json.load(f)

    return prompts.get(prompt_type, self._get_default_prompt(prompt_type))

def save_prompt_config(self, prompt_type: str, content: str):
    """儲存 Prompt 配置"""
    # 載入現有的 Prompts
    if os.path.exists(self.prompt_config_file):
        with open(self.prompt_config_file, 'r', encoding='utf-8') as f:
            prompts = json.load(f)
    else:
        prompts = {}

    # 更新特定的 Prompt
    prompts[prompt_type] = content

    # 儲存
    with open(self.prompt_config_file, 'w', encoding='utf-8') as f:
        json.dump(prompts, f, indent=2, ensure_ascii=False)
```

**使用範例**：
```python
repo = ConfigRepository()

# 取得摘要 Prompt
summary_prompt = repo.get_prompt_config("summary")
print(summary_prompt)
# 輸出：請摘要以下問題描述：

# 更新 Prompt
new_prompt = "請用繁體中文摘要以下問題，最多 50 字："
repo.save_prompt_config("summary", new_prompt)
```

---

### 4. `ticket_repository.py`

#### 用途
管理**工單處理進度**的持久化（儲存到 JSON 檔案）。

#### 為什麼需要這個 Repository？

當使用者上傳 Excel 檔案進行分析時：
1. 前端會顯示進度條
2. 進度條需要知道「現在處理到第幾筆」
3. 這個資訊需要儲存在某個地方

**這個 Repository 負責**：
- 儲存上傳/分析進度到 JSON 檔案
- 讀取最新的進度資訊
- 清除進度資訊

#### 資料結構

**進度檔案位置**：`upload_progress.json`

**進度檔案格式**：
```json
{
  "message": "正在處理第 45 筆...",
  "current": 45,
  "total": 150,
  "percentage": 30.0,
  "timestamp": "2025-11-15T14:30:22.123456"
}
```

#### 核心方法

##### 1️⃣ `save_progress()` - 儲存進度

```python
def save_progress(self, message: str, current: int, total: int) -> Dict:
    """
    儲存進度

    Args:
        message: 進度訊息（例如：「正在處理第 45 筆...」）
        current: 目前處理到第幾筆
        total: 總共幾筆

    Returns:
        進度資料（dict）
    """
    progress_data = {
        "message": message,
        "current": current,
        "total": total,
        "percentage": round((current / total * 100), 2) if total > 0 else 0,
        "timestamp": datetime.now().isoformat()
    }

    # 寫入檔案
    with self.progress_path.open("w", encoding="utf-8") as fp:
        json.dump(progress_data, fp, ensure_ascii=False, indent=2)

    return progress_data
```

**使用範例**：
```python
repo = TicketRepository()

# 處理 150 筆工單
for i in range(150):
    # 處理工單...
    process_ticket(i)

    # 每 10 筆更新一次進度
    if i % 10 == 0:
        repo.save_progress(
            message=f"正在處理第 {i+1} 筆...",
            current=i+1,
            total=150
        )
```

---

##### 2️⃣ `get_progress()` - 讀取進度

```python
def get_progress(self) -> Dict:
    """
    讀取最新的進度

    Returns:
        {
            "progress": "正在處理第 45 筆...",
            "percentage": 30.0
        }
    """
    if not self.progress_path.exists():
        return {"progress": "", "percentage": 0}

    with self.progress_path.open("r", encoding="utf-8") as fp:
        data = json.load(fp)

    return {
        "progress": data.get("message", ""),
        "percentage": data.get("percentage", 0)
    }
```

**使用範例**：
```python
repo = TicketRepository()

# 取得進度（用於前端顯示）
progress = repo.get_progress()
print(f"進度：{progress['percentage']}%")
print(f"訊息：{progress['progress']}")
```

---

### 5. `chat_repository.py`

#### 用途
管理 **RAG 對話記錄**（儲存在檔案系統）。

#### 為什麼使用檔案而不是資料庫？

對話記錄的特性：
- 每個使用者的對話是獨立的（不需要跨對話查詢）
- 資料結構彈性（可能包含圖片、連結等）
- 需要長期保存（不想佔用資料庫空間）

**檔案系統更適合**：
- ✅ 容易備份（直接複製整個資料夾）
- ✅ 容易查看（用文字編輯器就能看）
- ✅ 容易擴充（JSON 格式彈性大）

#### 資料結構

**對話檔案位置**：`chat_history/session_123456.json`

**對話檔案格式**：
```json
{
  "id": "session_123456",
  "title": "電腦問題查詢",
  "edit_title": "2024Q4 電腦故障分析",
  "model": "orca2:13b",
  "timestamp": "2025-11-15T14:30:22.123456",
  "history": [
    {
      "role": "user",
      "content": "最近有哪些電腦無法開機的案例？"
    },
    {
      "role": "assistant",
      "content": "根據歷史記錄，最近 7 天有 12 個電腦無法開機的案例..."
    },
    {
      "role": "user",
      "content": "主要原因是什麼？"
    },
    {
      "role": "assistant",
      "content": "主要原因包括：1. 電源供應器故障（5 個） 2. 主機板故障（3 個）..."
    }
  ]
}
```

#### 核心方法

##### 1️⃣ `list_sessions()` - 列出所有對話

```python
def list_sessions(self) -> List[Dict]:
    """
    列出所有對話記錄（按時間排序，最新的在前面）

    Returns:
        [
            {
                "id": "session_123",
                "title": "電腦問題查詢",
                "last_message_time": "2025-11-15T14:30:22",
                "message_count": 4
            },
            ...
        ]
    """
    sessions: List[Dict] = []

    # 掃描所有 JSON 檔案
    for path in self.history_dir.glob("*.json"):
        try:
            data = self._read_json(path)
            chat_id = path.stem  # 檔名（不含 .json）

            history = data.get("history", [])
            sessions.append({
                "id": chat_id,
                "title": data.get("edit_title") or data.get("title") or chat_id,
                "last_message_time": data.get("timestamp", ""),
                "message_count": len([msg for msg in history if msg.get("role") == "user"])
            })
        except Exception as exc:
            log_error(f"Failed to load chat session {path.name}: {exc}")

    # 按時間排序（最新的在前面）
    sessions.sort(key=lambda item: item.get("last_message_time", ""), reverse=True)
    return sessions
```

**使用範例**：
```python
repo = ChatRepository()

# 取得所有對話記錄
sessions = repo.list_sessions()

for session in sessions:
    print(f"對話 ID: {session['id']}")
    print(f"標題: {session['title']}")
    print(f"訊息數: {session['message_count']}")
    print("---")
```

---

##### 2️⃣ `append_messages()` - 新增對話記錄

```python
def append_messages(
    self,
    chat_id: str,
    user_message: str,
    assistant_message: str,
    chat_title: Optional[str] = None,
    model_name: str = "orca2:13b"
):
    """
    新增一輪對話（一問一答）

    Args:
        chat_id: 對話 ID
        user_message: 使用者的問題
        assistant_message: AI 的回答
        chat_title: 對話標題（選填）
        model_name: 使用的模型名稱
    """
    # 載入現有對話（如果存在）
    session = self.get_session(chat_id)

    # 如果是新對話，建立新的 session
    if not session:
        session = {
            "id": chat_id,
            "title": chat_id,
            "edit_title": chat_title or "",
            "model": model_name,
            "timestamp": datetime.now().isoformat(),
            "history": []
        }

    # 新增問答
    session["history"].append({"role": "user", "content": user_message})
    session["history"].append({"role": "assistant", "content": assistant_message})
    session["timestamp"] = datetime.now().isoformat()

    # 儲存
    self.save_session(chat_id, session)
```

**使用範例**：
```python
repo = ChatRepository()

# 新增對話記錄
repo.append_messages(
    chat_id="session_20251115_143022",
    user_message="最近有哪些網路問題？",
    assistant_message="根據歷史記錄，最近有 15 個網路問題...",
    chat_title="網路問題查詢"
)
```

---

##### 3️⃣ `load_history()` - 載入對話歷史（用於上下文）

```python
def load_history(self, chat_id: str, max_rounds: int) -> List[Dict]:
    """
    載入最近 N 輪對話（用於 AI 的上下文）

    Args:
        chat_id: 對話 ID
        max_rounds: 最多幾輪對話（1 輪 = 1 問 + 1 答）

    Returns:
        對話歷史列表
    """
    session = self.get_session(chat_id)
    if not session:
        return []

    history = session.get("history", [])

    # 每輪對話 = 2 則訊息（1 問 + 1 答）
    max_messages = max_rounds * 2

    # 回傳最近的 N 則訊息
    return history[-max_messages:] if len(history) > max_messages else history
```

**使用範例**：
```python
repo = ChatRepository()

# 載入最近 3 輪對話（用於 AI 理解上下文）
history = repo.load_history("session_123", max_rounds=3)

# 傳給 AI
messages = [
    {"role": "system", "content": "你是 IT 工單分析助手"},
    *history,  # 加入歷史對話
    {"role": "user", "content": "那主要原因是什麼？"}  # 新問題
]
```

---

### 6. `faiss_repository.py`

#### 用途
管理 **FAISS 向量索引**和相關資源（用於語意搜尋）。

#### 什麼是 FAISS？

**FAISS**（Facebook AI Similarity Search）是一個用來進行**向量相似度搜尋**的函式庫。

**簡單比喻**：
- 傳統搜尋：找「包含關鍵字」的資料
- 向量搜尋：找「意思相似」的資料

**範例**：
```
使用者問：「電腦開不了機」

傳統搜尋：只會找到包含「電腦」、「開不了機」的工單

向量搜尋：會找到所有相關的工單，例如：
- 「電腦無法啟動」（意思相同，用字不同）
- 「主機無法開機」（意思相同，用字不同）
- 「按開機鍵沒反應」（意思相近）
```

#### FAISS 相關檔案

| 檔案 | 用途 |
|------|------|
| `kb_index.faiss` | FAISS 向量索引（二進位檔案） |
| `kb_metadata.json` | 工單元資料（ID、摘要、分類等） |
| `kb_texts.pkl` | 工單原始文字（Pickle 格式） |

#### 核心方法

##### 1️⃣ `load_resources()` - 載入 FAISS 資源（延遲載入）

```python
def load_resources(self) -> Tuple[object, object, List[str]]:
    """
    載入 FAISS 資源（第一次呼叫時才載入，之後使用快取）

    Returns:
        (kb_model, kb_index, kb_texts)
        - kb_model: 句子編碼模型
        - kb_index: FAISS 索引
        - kb_texts: 工單文字列表
    """
    # 如果還沒載入，就載入
    if self._kb_model is None or self._kb_index is None or self._kb_texts is None:
        self._kb_model, self._kb_index, self._kb_texts = load_kb()

    return self._kb_model, self._kb_index, self._kb_texts
```

**為什麼要延遲載入（Lazy Loading）？**

FAISS 索引很大（可能 100MB+），如果一啟動就載入：
- ❌ 啟動時間很長（10 秒以上）
- ❌ 佔用大量記憶體

延遲載入：
- ✅ 啟動速度快
- ✅ 只在需要時才載入

**使用範例**：
```python
repo = FAISSRepository()

# 第一次呼叫：載入資源（可能需要 5-10 秒）
model, index, texts = repo.load_resources()

# 第二次呼叫：直接回傳快取（幾乎瞬間完成）
model, index, texts = repo.load_resources()
```

---

##### 2️⃣ `get_metadata()` - 取得工單元資料

```python
def get_metadata(self) -> List[Dict]:
    """
    取得所有工單的元資料

    Returns:
        [
            {
                "id": "INC123456",
                "text": "電腦無法開機...",
                "subcategory": "硬體故障",
                "location": "台北總部"
            },
            ...
        ]
    """
    if self._metadata_cache is None:
        if self.metadata_path.exists():
            with self.metadata_path.open("r", encoding="utf-8") as fp:
                self._metadata_cache = json.load(fp)
        else:
            self._metadata_cache = []

    return self._metadata_cache
```

**使用範例**：
```python
repo = FAISSRepository()

# 取得所有元資料
metadata = repo.get_metadata()

print(f"知識庫中有 {len(metadata)} 筆工單")

# 顯示前 3 筆
for item in metadata[:3]:
    print(f"ID: {item['id']}")
    print(f"摘要: {item['text'][:50]}...")
    print("---")
```

---

##### 3️⃣ `get_faiss_id_map()` - 建立 FAISS ID 對照表

```python
def get_faiss_id_map(self) -> Dict[int, str]:
    """
    建立 FAISS ID → 工單文字的對照表

    FAISS 使用數字 ID，但我們的工單 ID 是字串（例如："INC123456"）
    這個方法建立對照表，方便查詢

    Returns:
        {
            1234567890: "電腦無法開機的完整描述...",
            9876543210: "網路斷線的完整描述...",
            ...
        }
    """
    if self._faiss_map is None:
        mapping: Dict[int, str] = {}

        for item in self.get_metadata():
            if "id" in item and "text" in item:
                # 將字串 ID 轉成數字 ID（使用 SHA-256 雜湊）
                hashed = int(
                    hashlib.sha256(item["id"].encode("utf-8")).hexdigest(),
                    16
                ) % (1 << 63)

                mapping[hashed] = item["text"]

        self._faiss_map = mapping

    return self._faiss_map
```

**為什麼需要 ID 對照表？**

FAISS 搜尋時回傳的是**數字 ID**，但我們需要知道對應的**工單內容**。

**範例流程**：
```python
repo = FAISSRepository()

# 1. 向量搜尋（FAISS 回傳數字 ID）
faiss_results = [1234567890, 9876543210, ...]

# 2. 取得 ID 對照表
id_map = repo.get_faiss_id_map()

# 3. 將數字 ID 轉成工單內容
for faiss_id in faiss_results:
    text = id_map.get(faiss_id, "未知工單")
    print(text)
```

---

## 使用範例

### 範例 1：查詢工單資料

```python
from repositories import BaseRepository

class TicketRepository(BaseRepository):
    def get_all_tickets(self):
        """查詢所有工單"""
        query = "SELECT * FROM tickets"
        return self.execute_query(query)

    def get_ticket_by_id(self, ticket_id):
        """根據 ID 查詢工單"""
        query = "SELECT * FROM tickets WHERE id = ?"
        results = self.execute_query(query, (ticket_id,))
        return results[0] if results else None

# 使用
repo = TicketRepository()

# 查詢所有工單
all_tickets = repo.get_all_tickets()
print(f"總共有 {len(all_tickets)} 個工單")

# 查詢特定工單
ticket = repo.get_ticket_by_id("INC123456")
print(f"工單摘要：{ticket['summary']}")
```

---

### 範例 2：儲存配置

```python
from repositories import ConfigRepository

repo = ConfigRepository()

# 取得當前權重
config = repo.get_weight_config()
print(f"嚴重性權重：{config['severityWeight']}")
print(f"頻率權重：{config['frequencyWeight']}")

# 更新權重
new_config = {
    "severityWeight": 0.7,
    "frequencyWeight": 0.3,
    "total": 1.0
}

try:
    repo.save_weight_config(new_config)
    print("權重更新成功！")
except ValidationError as e:
    print(f"權重驗證失敗：{e.message}")
```

---

### 範例 3：管理對話記錄

```python
from repositories import ChatRepository

repo = ChatRepository()

# 建立新對話
chat_id = f"session_{int(time.time())}"

repo.append_messages(
    chat_id=chat_id,
    user_message="最近有哪些電腦故障的案例？",
    assistant_message="根據歷史記錄，最近 7 天有 15 個電腦故障案例...",
    chat_title="電腦故障分析"
)

# 繼續對話（AI 會參考之前的對話內容）
history = repo.load_history(chat_id, max_rounds=3)

repo.append_messages(
    chat_id=chat_id,
    user_message="主要原因是什麼？",
    assistant_message="主要原因包括：1. 硬體老化（40%）2. 軟體衝突（35%）..."
)

# 列出所有對話
sessions = repo.list_sessions()
for session in sessions:
    print(f"{session['title']} ({session['message_count']} 則訊息)")
```

---

### 範例 4：FAISS 向量搜尋

```python
from repositories import FAISSRepository

repo = FAISSRepository()

# 載入 FAISS 資源
model, index, texts = repo.load_resources()

# 語意搜尋
query = "電腦無法開機"
query_vector = model.encode([query])

# 搜尋最相似的 5 筆資料
distances, indices = index.search(query_vector, k=5)

# 取得 ID 對照表
id_map = repo.get_faiss_id_map()

# 顯示結果
for i, idx in enumerate(indices[0]):
    text = id_map.get(idx, "未知")
    similarity = 1 - distances[0][i]  # 距離越小，相似度越高
    print(f"{i+1}. 相似度: {similarity:.2%}")
    print(f"   內容: {text[:100]}...")
    print("---")
```

---

## 設計模式說明

### 1. Repository 模式

**定義**：將資料存取邏輯封裝在 Repository 類別中。

**好處**：
- ✅ 業務邏輯不需要知道資料怎麼存
- ✅ 容易替換資料來源（SQLite → PostgreSQL）
- ✅ 容易測試（可以用假的 Repository）

**範例**：
```python
# Service 只需要呼叫 Repository 的方法，不用管資料存在哪裡
class TicketService:
    def __init__(self, repo):
        self.repo = repo

    def get_ticket(self, ticket_id):
        return self.repo.get_ticket_by_id(ticket_id)
```

---

### 2. 延遲載入（Lazy Loading）

**定義**：只在需要時才載入資料，而不是一開始就載入。

**好處**：
- ✅ 啟動速度快
- ✅ 節省記憶體

**範例**：
```python
class FAISSRepository:
    def __init__(self):
        self._kb_model = None  # 還沒載入

    def load_resources(self):
        # 第一次呼叫時才載入
        if self._kb_model is None:
            self._kb_model = load_model()  # 耗時操作
        return self._kb_model
```

---

### 3. 快取（Caching）

**定義**：將常用的資料暫存在記憶體中，避免重複讀取。

**好處**：
- ✅ 提升效能（不用每次都讀檔案）
- ✅ 減少 I/O 操作

**範例**：
```python
class FAISSRepository:
    def get_metadata(self):
        # 如果快取存在，直接回傳
        if self._metadata_cache is not None:
            return self._metadata_cache

        # 否則從檔案載入
        with open(self.metadata_path, "r") as f:
            self._metadata_cache = json.load(f)

        return self._metadata_cache
```

---

### 4. 依賴注入（Dependency Injection）

**定義**：不在類別內部建立依賴，而是從外部傳入。

**好處**：
- ✅ 容易測試（可以傳入假的依賴）
- ✅ 降低耦合度

**範例**：
```python
# ❌ 不好的設計（在內部建立依賴）
class TicketService:
    def __init__(self):
        self.repo = TicketRepository()  # 寫死了

# ✅ 好的設計（從外部傳入）
class TicketService:
    def __init__(self, repo):
        self.repo = repo  # 可以傳入任何 Repository

# 使用
real_repo = TicketRepository()
service = TicketService(real_repo)

# 測試時可以傳入假的 Repository
fake_repo = FakeTicketRepository()
service = TicketService(fake_repo)
```

---

## 常見問題

### ❓ Q1: Repository 和 Service 的差別是什麼？

**A:** 簡單區分：

| Repository 層 | Service 層 |
|--------------|-----------|
| **只負責資料存取** | **負責業務邏輯** |
| 存、讀、改、刪資料 | 資料驗證、流程控制、協調多個 Repository |
| 不做業務判斷 | 做業務判斷 |

**範例**：
```python
# Repository：只負責存取資料
class TicketRepository:
    def save_ticket(self, ticket):
        query = "INSERT INTO tickets VALUES (?, ?)"
        self.execute_update(query, (ticket.id, ticket.summary))

# Service：負責業務邏輯
class TicketService:
    def create_ticket(self, ticket_data):
        # 1. 驗證資料
        if not ticket_data.get("summary"):
            raise ValidationError("摘要不能為空")

        # 2. 計算風險分數（業務邏輯）
        risk_score = self.calculate_risk(ticket_data)

        # 3. 儲存資料（呼叫 Repository）
        self.repo.save_ticket(ticket_data)

        # 4. 發送通知（業務邏輯）
        if risk_score > 0.8:
            self.send_alert(ticket_data)
```

---

### ❓ Q2: 為什麼不直接在 Service 中寫 SQL？

**A:** 因為這樣會違反**單一職責原則**。

**不好的設計**：
```python
class TicketService:
    def get_ticket(self, ticket_id):
        # ❌ Service 直接操作資料庫
        conn = sqlite3.connect("resultDB.db")
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,))
        result = cursor.fetchone()
        conn.close()
        return result
```

**問題**：
- 如果要換資料庫（SQLite → PostgreSQL），要改很多地方
- Service 變得很複雜（既要處理業務邏輯，又要管理資料庫連線）

**好的設計**：
```python
# Repository 負責資料存取
class TicketRepository:
    def get_ticket_by_id(self, ticket_id):
        query = "SELECT * FROM tickets WHERE id = ?"
        return self.execute_query(query, (ticket_id,))

# Service 只負責業務邏輯
class TicketService:
    def get_ticket(self, ticket_id):
        return self.repo.get_ticket_by_id(ticket_id)
```

---

### ❓ Q3: BaseRepository 的作用是什麼？

**A:** 提供**共用的資料庫操作方法**，避免重複寫程式碼。

**如果沒有 BaseRepository**：
```python
# 每個 Repository 都要自己寫這些方法
class TicketRepository:
    def execute_query(self, query, params):
        # 100 行程式碼...

class ConfigRepository:
    def execute_query(self, query, params):
        # 100 行程式碼（重複）...
```

**有了 BaseRepository**：
```python
# 定義一次，所有 Repository 都能用
class BaseRepository:
    def execute_query(self, query, params):
        # 100 行程式碼...

# 繼承就能使用
class TicketRepository(BaseRepository):
    def get_ticket(self, ticket_id):
        return self.execute_query(...)  # 直接用

class ConfigRepository(BaseRepository):
    def get_config(self):
        return self.execute_query(...)  # 直接用
```

---

### ❓ Q4: 為什麼 ChatRepository 使用檔案而不是資料庫？

**A:** 對話記錄的特性適合用檔案儲存：

| 使用檔案 | 使用資料庫 |
|---------|----------|
| ✅ 容易備份（複製資料夾） | ❌ 需要匯出/匯入 |
| ✅ 容易查看（文字編輯器） | ❌ 需要查詢工具 |
| ✅ 資料結構彈性（JSON） | ❌ 需要定義 Schema |
| ✅ 不佔資料庫空間 | ❌ 佔用資料庫空間 |

---

### ❓ Q5: 什麼時候用 `execute_query()`，什麼時候用 `execute_update()`？

**A:** 看操作類型：

| 方法 | 用途 | SQL 類型 |
|------|------|---------|
| `execute_query()` | 查詢資料 | `SELECT` |
| `execute_update()` | 修改資料 | `INSERT`, `UPDATE`, `DELETE` |
| `execute_batch()` | 批次修改 | 多筆 `INSERT`, `UPDATE`, `DELETE` |

**範例**：
```python
# 查詢 → execute_query()
results = repo.execute_query("SELECT * FROM tickets")

# 新增 → execute_update()
repo.execute_update("INSERT INTO tickets VALUES (?, ?)", ("INC123", "故障"))

# 更新 → execute_update()
repo.execute_update("UPDATE tickets SET status = ? WHERE id = ?", ("closed", "INC123"))

# 批次新增 → execute_batch()
tickets = [("INC124", "故障"), ("INC125", "故障")]
repo.execute_batch("INSERT INTO tickets VALUES (?, ?)", tickets)
```

---

### ❓ Q6: 如何新增一個 Repository？

**步驟**：

1. **建立新檔案**：`repositories/my_repository.py`

2. **繼承 BaseRepository**：
   ```python
   from repositories.base_repository import BaseRepository

   class MyRepository(BaseRepository):
       def get_data(self):
           query = "SELECT * FROM my_table"
           return self.execute_query(query)

       def save_data(self, data):
           query = "INSERT INTO my_table VALUES (?, ?)"
           self.execute_update(query, (data.id, data.value))
   ```

3. **在 `__init__.py` 中匯出**：
   ```python
   from repositories.my_repository import MyRepository

   __all__ = [
       "BaseRepository",
       "ConfigRepository",
       "MyRepository",  # 新增
   ]
   ```

4. **在 Service 中使用**：
   ```python
   from repositories import MyRepository

   class MyService:
       def __init__(self):
           self.repo = MyRepository()

       def do_something(self):
           data = self.repo.get_data()
           # ...
   ```

---

## 總結

### Repository 層的核心原則

1. **單一職責**：只負責資料存取，不做業務邏輯
2. **封裝細節**：隱藏資料儲存的實作細節
3. **可測試性**：容易用假資料測試
4. **可維護性**：資料存取邏輯集中管理

### 學習建議

如果你是新手，建議按照以下順序學習：

1. **先看 `base_repository.py`**（了解基礎操作）
2. **再看 `config_repository.py`**（了解檔案操作）
3. **然後看 `ticket_repository.py`**（了解進度管理）
4. **最後看 `faiss_repository.py`**（了解進階功能）

### 進階學習資源

- **Repository 模式**：https://martinfowler.com/eaaCatalog/repository.html
- **依賴注入**：參考 `core/dependencies.py`
- **FAISS 官方文件**：https://github.com/facebookresearch/faiss

---

## 版本資訊

- **最後更新**：2025-11-15
- **Repository 數量**：5 個
- **總程式碼**：589 行

---

## 需要幫助？

如果有任何問題：

1. 查看主要文件：`/CLAUDE.md`
2. 查看 Service 層文件：`/services/README.md`
3. 查看 API 層文件：`/api/README.md`
4. 查看測試範例：`/tests/unit/repositories/`

祝你學習順利！🚀
