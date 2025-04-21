# Services Layer - 業務邏輯層

## 📚 目錄 Table of Contents

1. [什麼是 Services Layer？](#what-is-services)
2. [整體架構圖](#architecture)
3. [檔案清單](#file-list)
4. [各檔案詳細說明](#file-details)
5. [服務之間的關係](#relationships)
6. [如何使用這些服務](#how-to-use)
7. [常見問題](#faq)

---

## <a name="what-is-services"></a>🎯 什麼是 Services Layer？

### 新手必讀：三層式架構

這個專案採用「**三層式架構**」（Three-tier Architecture），就像蓋房子一樣分成三層：

```
┌──────────────────────────────────────┐
│   API Layer (api/)                   │  ← 第一層：接收使用者請求
│   「櫃台人員」                         │     (像是餐廳的櫃台)
└──────────────────────────────────────┘
              ↓ 呼叫
┌──────────────────────────────────────┐
│   Services Layer (services/) ← 你在這 │  ← 第二層：處理業務邏輯
│   「廚師」                             │     (像是餐廳的廚房)
└──────────────────────────────────────┘
              ↓ 呼叫
┌──────────────────────────────────────┐
│   Repositories/Utils Layer           │  ← 第三層：資料存取與工具
│   「食材庫」                           │     (像是餐廳的倉庫)
└──────────────────────────────────────┘
```

### Services Layer 的角色

**Services Layer（業務邏輯層）** 是系統的「大腦」，負責：

- ✅ **處理複雜的業務邏輯**：例如計算風險分數、分群分析
- ✅ **協調多個模組**：例如同時呼叫 AI、資料庫、Excel
- ✅ **驗證資料**：確保輸入的資料正確
- ✅ **錯誤處理**：當出錯時提供友善的錯誤訊息

**不負責的事情：**
- ❌ 不直接接收 HTTP 請求（那是 API Layer 的工作）
- ❌ 不直接操作資料庫（那是 Repositories 的工作）
- ❌ 不直接讀寫檔案（那是 Utils 的工作）

---

## <a name="architecture"></a>🏗️ 整體架構圖

```
services/
├── __init__.py              ← 套件初始化（匯出所有服務）
│
├── ticket_service.py        ← 工單處理服務（上傳、分析、去重）
├── risk_service.py          ← 風險評估服務（計算分數、判定等級）
├── rag_service.py           ← RAG 查詢服務（AI 對話、知識庫查詢）
├── cluster_service.py       ← 分群分析服務（AI 分類、Excel 匯出）
├── kb_service.py            ← 知識庫管理服務（同步、建索引）
├── config_service.py        ← 配置管理服務（權重、提示詞、設定）
└── history_service.py       ← 歷史紀錄服務（查看、刪除過往分析）
```

**總程式碼量：** 4,246 行（7 個核心服務）

---

## <a name="file-list"></a>📋 檔案清單

| 檔案名稱 | 行數 | 主要功能 | 新手重要度 |
|---------|------|---------|----------|
| `__init__.py` | 31 | 套件初始化 | ⭐ |
| `ticket_service.py` | 892 | 工單上傳與分析 | ⭐⭐⭐⭐⭐ |
| `risk_service.py` | 350 | 風險分數計算 | ⭐⭐⭐⭐ |
| `rag_service.py` | 463 | AI 對話與查詢 | ⭐⭐⭐⭐⭐ |
| `cluster_service.py` | 806 | 分群與分類 | ⭐⭐⭐⭐ |
| `kb_service.py` | 397 | 知識庫同步 | ⭐⭐⭐ |
| `config_service.py` | 475 | 系統配置管理 | ⭐⭐⭐ |
| `history_service.py` | 446 | 歷史紀錄管理 | ⭐⭐ |

---

## <a name="file-details"></a>📖 各檔案詳細說明

### 1️⃣ `__init__.py` - 套件初始化（31 行）

#### 🎯 這個檔案在幹嘛？

這是一個「**進出口管制站**」，負責：
- 匯入所有的服務類別
- 定義哪些東西可以被外部使用（`__all__`）

#### 📝 程式碼結構

```python
# 從各個檔案匯入服務類別
from services.ticket_service import TicketService
from services.risk_service import RiskService
from services.rag_service import RAGService
# ... 其他服務

# 定義可以被外部使用的類別
__all__ = [
    "TicketService",
    "RiskService",
    # ...
]
```

#### 🔍 新手重點

- **為什麼需要這個檔案？** 讓你可以用簡潔的方式匯入服務：
  ```python
  # ✅ 好的寫法（因為有 __init__.py）
  from services import TicketService

  # ❌ 不好的寫法（沒有 __init__.py 時需要這樣）
  from services.ticket_service import TicketService
  ```

- **`__all__` 是什麼？** 當別人用 `from services import *` 時，只會匯入 `__all__` 裡列出的東西

---

### 2️⃣ `ticket_service.py` - 工單處理服務（892 行）⭐⭐⭐⭐⭐

#### 🎯 這個檔案在幹嘛？

這是系統的「**核心引擎**」，負責處理使用者上傳的 Excel 工單檔案。

#### 🔑 核心功能

1. **檔案驗證**（File Validation）
   - 檢查檔案是否存在
   - 檢查檔案格式（只接受 `.xlsx`）
   - 檢查檔案大小（最大 10MB）
   - 檢查檔案是否被 Excel 鎖定

2. **Excel 處理**（Excel Processing）
   - 讀取 Excel 檔案
   - 去除重複資料
   - 計算風險分數
   - 生成問題與解決方案的摘要

3. **批次處理**（Batch Processing）
   - 支援同時處理多筆工單
   - 即時更新進度
   - 錯誤時可以繼續處理其他工單

#### 📋 主要方法（Methods）

```python
class TicketService:

    # 1. 驗證上傳的檔案
    def validate_uploaded_file(file_path: str) -> Dict

    # 2. 處理上傳的 Excel 檔案（完整流程）
    def process_upload(file_path: str, session_id: str) -> Dict

    # 3. 檢查重複資料
    def check_duplicates(records: List[Dict]) -> Tuple[List[Dict], int]

    # 4. 分析單一工單（AI 摘要 + 風險評分）
    async def analyze_ticket(record: Dict, config: Dict) -> Dict

    # 5. 批次分析多筆工單
    async def analyze_tickets_batch(records: List[Dict]) -> List[Dict]

    # 6. 儲存分析結果到 JSON 和 Excel
    def save_analysis_results(records: List[Dict], uid: str, filename: str) -> Dict
```

#### 🌊 處理流程（Workflow）

```
使用者上傳 Excel
       ↓
   驗證檔案 ✓
       ↓
   讀取資料 → 去除重複
       ↓
   批次分析（呼叫 AI）
       ├─ 生成問題摘要
       ├─ 生成解決方案摘要
       └─ 計算風險分數 ← 呼叫 RiskService
       ↓
   儲存結果（JSON + Excel）
       ↓
   回傳成功訊息
```

#### 💡 使用範例

```python
from services import TicketService

# 初始化服務
ticket_service = TicketService()

# 驗證檔案
result = ticket_service.validate_uploaded_file("uploads/tickets.xlsx")
if result["valid"]:
    # 處理檔案
    result = ticket_service.process_upload(
        file_path="uploads/tickets.xlsx",
        session_id="session_123"
    )
    print(f"處理完成！共 {result['record_count']} 筆工單")
```

#### 🔍 新手重點

- **依賴注入（Dependency Injection）**：
  ```python
  def __init__(self, ticket_repo=None, ai_utils=None, risk_service=None):
      self.ticket_repo = ticket_repo or TicketRepository()
      self.risk_service = risk_service or RiskService()
  ```
  這樣寫的好處：方便測試、可以替換不同的實作

- **錯誤處理**：使用自訂的 `ValidationError` 提供友善的錯誤訊息
  ```python
  raise ValidationError("FILE_TOO_LARGE", "檔案超過 10MB 限制")
  ```

- **非同步處理（Async）**：使用 `async/await` 加快 AI 分析速度
  ```python
  async def analyze_ticket(record):
      # 可以同時處理多筆工單，不用一筆一筆等
      ...
  ```

---

### 3️⃣ `risk_service.py` - 風險評估服務（350 行）⭐⭐⭐⭐

#### 🎯 這個檔案在幹嘛？

這是「**風險計算機**」，負責評估每個工單的風險程度。

#### 🔑 核心功能

1. **計算嚴重性分數**（Severity Score）
   - 高風險關鍵字偵測（火災、觸電、安全問題）
   - 多人影響評估（影響 5 人 = 高風險）
   - 升級偵測（主管介入）

2. **計算發生頻率分數**（Frequency Score）
   - 配置項目重複次數
   - 角色/元件重複次數
   - 時間群集評分

3. **計算影響分數**（Impact Score）
   - 公式：`sqrt(嚴重性² + 頻率²)`
   - 就像物理學的「向量合成」

4. **判定風險等級**（Risk Level）
   - 使用 KMeans 演算法自動分群
   - 或使用固定閾值（fallback）

#### 📊 風險計算公式

```
嚴重性分數 = 關鍵字分數 × 5.0 + 多人影響 × 3.0 + 升級分數 × 2.0
頻率分數   = 配置項目 × 5.0 + 角色元件 × 3.0 + 時間群集 × 2.0
影響分數   = √(嚴重性² + 頻率²)

風險等級判定：
  - 高風險：影響分數 > 20.0
  - 中風險：影響分數 10.0 ~ 20.0
  - 低風險：影響分數 < 10.0
```

#### 📋 主要方法

```python
class RiskService:

    # 1. 計算風險分數（三種分數）
    def calculate_risk_scores(
        keyword_score, user_impact_score, escalation_score,
        configuration_item_freq, role_component_freq, time_cluster_score,
        weights
    ) -> Tuple[float, float, float]  # 回傳 (嚴重性, 頻率, 影響)

    # 2. 判定風險等級
    def determine_risk_level(impact_scores: List[float]) -> List[str]

    # 3. 偵測高風險關鍵字
    def detect_high_risk_keywords(text: str) -> Tuple[bool, List[str]]

    # 4. 評估多人影響
    def assess_multi_user_impact(text: str) -> Tuple[bool, int]

    # 5. 偵測升級事件
    def detect_escalation(text: str) -> bool
```

#### 🌊 評估流程

```
接收工單資料
       ↓
  偵測高風險關鍵字 → "火災" → 關鍵字分數 = 10
       ↓
  評估多人影響 → "5人無法登入" → 多人影響分數 = 5
       ↓
  偵測升級事件 → "已通知主管" → 升級分數 = 8
       ↓
  計算嚴重性分數 = 10×5 + 5×3 + 8×2 = 81
       ↓
  計算頻率分數（同理）
       ↓
  計算影響分數 = √(81² + 30²) = 86.4
       ↓
  判定風險等級 = "高風險"
```

#### 💡 使用範例

```python
from services import RiskService

risk_service = RiskService()

# 計算風險分數
severity, frequency, impact = risk_service.calculate_risk_scores(
    keyword_score=10.0,          # 偵測到「火災」關鍵字
    user_impact_score=5.0,       # 影響 5 人
    escalation_score=8.0,        # 已升級
    configuration_item_freq=0.3, # 該設備故障頻率 30%
    role_component_freq=2.0,     # 該角色常出問題
    time_cluster_score=3.0       # 集中在某時段
)

print(f"嚴重性: {severity}, 頻率: {frequency}, 影響: {impact}")
# 輸出: 嚴重性: 81.0, 頻率: 30.0, 影響: 86.4

# 批次判定風險等級
impact_scores = [5.2, 15.8, 86.4, 8.1, 22.3]
levels = risk_service.determine_risk_level(impact_scores)
print(levels)
# 輸出: ['低風險', '中風險', '高風險', '低風險', '高風險']
```

#### 🔍 新手重點

- **KMeans 分群**：當資料量夠大時，自動學習最佳的風險等級劃分
  ```python
  if len(impact_scores) >= 4:  # 至少 4 筆資料才分群
      kmeans = KMeans(n_clusters=3)  # 分成 3 群（高/中/低）
      labels = kmeans.fit_predict(scores)
  ```

- **權重配置（Weights）**：可以調整各項因素的重要性
  ```python
  weights = {
      'keyword': 5.0,      # 關鍵字最重要
      'multi_user': 3.0,   # 多人影響次之
      'escalation': 2.0    # 升級較次要
  }
  ```

- **正規表達式（Regex）**：用於偵測關鍵字
  ```python
  HIGH_RISK_PATTERNS = [
      r'火[災警]',           # 匹配「火災」「火警」
      r'觸電|漏電',          # 匹配「觸電」或「漏電」
  ]
  ```

---

### 4️⃣ `rag_service.py` - RAG 查詢服務（463 行）⭐⭐⭐⭐⭐

#### 🎯 這個檔案在幹嘛？

這是「**AI 對話大腦**」，實作 **RAG（Retrieval-Augmented Generation）** 技術，讓 AI 可以根據知識庫回答問題。

#### 🤖 什麼是 RAG？

```
傳統 AI 對話：
  使用者：「如何解決網路問題？」
  AI：「我猜測可能是...」（憑空捏造答案）

RAG 對話：
  使用者：「如何解決網路問題？」
  AI：先查詢知識庫 → 找到 5 筆類似案例
      「根據過往案例 INC123456，建議先檢查...」（有憑有據）
```

#### 🔑 核心功能

1. **RAG 查詢處理**
   - 語義搜尋（Semantic Search）：找出相似的歷史案例
   - SQL 查詢（SQL Agent）：用自然語言查詢資料庫
   - 混合查詢（Hybrid Query）：結合語義 + SQL

2. **對話管理**
   - 建立新對話（Chat Session）
   - 載入歷史對話記錄
   - 重新命名對話
   - 刪除對話

3. **上下文追蹤**
   - 記住對話歷史（最多 10 輪）
   - 追蹤查詢（Follow-up Query）
   - 儲存查詢上下文

#### 📋 主要方法

```python
class RAGService:

    # 1. 處理 RAG 查詢（核心方法）
    def query(query_text: str, chat_id: str, model: str) -> Dict

    # 2. 列出所有對話
    def list_sessions() -> List[Dict]

    # 3. 建立新對話
    def create_session(title: str) -> Dict

    # 4. 重新命名對話
    def rename_session(chat_id: str, new_title: str) -> Dict

    # 5. 刪除對話
    def delete_session(chat_id: str) -> Dict

    # 6. 載入對話歷史
    def _load_chat_history(chat_id: str) -> List[Dict]

    # 7. 儲存對話訊息
    def _save_chat_message(chat_id: str, query: str, answer: str) -> None
```

#### 🌊 RAG 查詢流程

```
使用者輸入問題
       ↓
   載入對話歷史（最多 10 輪）
       ↓
   呼叫 gptChat.run_offline_gpt()
       ├─ Query Classifier（判斷問題類型）
       │   ├─ 語義查詢？ → Semantic Agent
       │   ├─ SQL 查詢？ → SQL Agent
       │   └─ 混合查詢？ → Hybrid Agent
       ↓
   取得 AI 回答 + 參考來源
       ↓
   儲存對話記錄
       ↓
   回傳答案給使用者
```

#### 💡 使用範例

```python
from services import RAGService

rag_service = RAGService()

# 建立新對話
session = rag_service.create_session(title="網路問題諮詢")
chat_id = session["chat_id"]

# 發送第一個問題
result = rag_service.query(
    query_text="如何解決員工無法連線 VPN 的問題？",
    chat_id=chat_id,
    model="orca2:13b"
)

print(f"AI 回答: {result['answer']}")
print(f"參考來源: {result['sources']}")

# 追蹤問題（AI 會記得上一輪對話）
result2 = rag_service.query(
    query_text="這個問題通常多久會修好？",  # 「這個問題」指的是 VPN
    chat_id=chat_id
)

# 列出所有對話
sessions = rag_service.list_sessions()
for s in sessions:
    print(f"{s['title']} - {s['message_count']} 則訊息")
```

#### 🔍 新手重點

- **非同步處理（Asyncio）**：
  ```python
  answer = asyncio.run(run_offline_gpt(message, model, history))
  ```
  AI 處理很耗時，用非同步可以避免程式卡住

- **歷史記錄限制**：
  ```python
  self.MAX_HISTORY_ROUNDS = 10  # 只保留最近 10 輪對話
  ```
  太多歷史會讓 AI 混亂，適當截斷很重要

- **ChatRepository**：負責檔案讀寫
  ```python
  self.chat_repo = ChatRepository()  # 處理 chat_history/ 資料夾
  ```

- **多模型支援**：可以切換不同的 LLM
  ```python
  model="orca2:13b"      # Ollama 本地模型
  model="llama3.2"       # 另一個本地模型
  # Power Automate 雲端模型（自動 fallback）
  ```

---

### 5️⃣ `cluster_service.py` - 分群分析服務（806 行）⭐⭐⭐⭐

#### 🎯 這個檔案在幹嘛？

這是「**智慧分類器**」，負責把大量工單自動分組，方便管理者一次處理同類問題。

#### 🔑 核心功能

1. **AI 自動分類**
   - 使用 Power Automate AI 判斷問題類別
   - 記憶學習（Category Memory）：同樣的問題記住答案
   - 批次分類：一次處理多筆資料

2. **多層分群**
   - 第一層：按「配置項目」分群（例如：VPN、印表機）
   - 第二層：按「AI 類別」分群（例如：連線問題、權限問題）

3. **Excel 匯出**
   - 每個群組匯出獨立檔案
   - 自動套用顏色格式
   - 生成群組摘要檔

#### 📋 主要方法

```python
class ClusterService:

    # 1. 執行分群分析（主入口）
    def perform_clustering(file_uid: str) -> Dict

    # 2. 核心分群邏輯
    def cluster_excel() -> Dict

    # 3. 呼叫 AI 分類單一工單
    def classify_ticket_with_ai(text: str) -> str

    # 4. 批次分類多筆工單
    def classify_tickets_batch(records: List[Dict]) -> List[Dict]

    # 5. 匯出分群結果到 Excel
    def export_clusters_to_excel(clusters: Dict, uid: str) -> List[str]

    # 6. 生成群組摘要
    def generate_cluster_summary(cluster_data: Dict) -> pd.DataFrame

    # 7. 讀取/儲存分類記憶
    def _load_category_memory() -> Dict
    def _save_category_memory(memory: Dict) -> None
```

#### 🌊 分群流程

```
讀取 Unclustered Excel 檔案
       ↓
   批次 AI 分類（呼叫 Power Automate）
       ├─ 檢查記憶庫：已分類過？
       ├─ 是 → 直接使用記憶
       └─ 否 → 呼叫 AI → 儲存記憶
       ↓
   兩層分群：
       第一層：配置項目（VPN, 印表機, 網路...）
       第二層：AI 類別（連線問題, 權限問題...）
       ↓
   匯出 Excel（每個群組一個檔案）
       ├─ excel_result_Clustered/VPN_連線問題.xlsx
       ├─ excel_result_Clustered/印表機_權限問題.xlsx
       └─ excel_result_Clustered/摘要檔.xlsx
       ↓
   移動原始檔案到 Details/ 資料夾
       ↓
   回傳成功訊息
```

#### 💡 使用範例

```python
from services import ClusterService

cluster_service = ClusterService()

# 執行分群（處理所有 Unclustered 檔案）
result = cluster_service.perform_clustering()

print(f"處理完成！")
print(f"處理檔案數: {result['processed_files']}")
print(f"產生群組數: {result['cluster_count']}")
print(f"匯出檔案: {result['exported_files']}")

# 輸出範例：
# 處理完成！
# 處理檔案數: 3
# 產生群組數: 8
# 匯出檔案: ['VPN_連線問題.xlsx', '印表機_權限問題.xlsx', ...]
```

#### 🔍 新手重點

- **分類記憶（Category Memory）**：
  ```python
  # 第一次分類
  category = self.classify_ticket_with_ai("VPN 連線失敗")
  # → 呼叫 AI（耗時 2 秒） → "連線問題"

  # 第二次遇到相同問題
  category = self.classify_ticket_with_ai("VPN 連線失敗")
  # → 直接從記憶讀取（0.001 秒） → "連線問題"
  ```
  儲存在 `category_memory/` 資料夾，重啟程式也保留

- **批次處理（Batch Processing）**：
  ```python
  # ❌ 慢速做法（逐筆處理）
  for record in records:
      category = classify_ticket_with_ai(record)  # 100 筆 = 200 秒

  # ✅ 快速做法（批次處理）
  records = classify_tickets_batch(records)  # 100 筆 = 20 秒
  ```

- **檔案命名規則**：
  ```python
  filename = f"{config_item}_{category}.xlsx"
  # 例如：VPN_連線問題.xlsx

  # 特殊字元處理
  filename = clean_filename(filename)  # 移除 : / \ 等非法字元
  ```

- **Excel 格式化**：
  ```python
  apply_excel_formatting_cluster(file_path, batch_color="#FFE699")
  # 自動套用顏色、凍結窗格、調整欄寬
  ```

---

### 6️⃣ `kb_service.py` - 知識庫管理服務（397 行）⭐⭐⭐

#### 🎯 這個檔案在幹嘛？

這是「**知識庫管理員**」，負責維護 AI 對話所需的知識庫（FAISS 向量索引 + SQLite 資料庫）。

#### 🔑 核心功能

1. **知識庫同步**
   - 從 Excel 讀取歷史案例
   - 同步到 SQLite 資料庫
   - 建立 FAISS 向量索引（用於語義搜尋）

2. **鎖定管理**
   - 防止多人同時建立知識庫（會衝突）
   - 使用鎖定檔（lock file）機制

3. **備份管理**
   - 同步前自動備份舊版知識庫
   - 保留最新 1 份備份（節省空間）

4. **狀態追蹤**
   - 查詢知識庫建立狀態
   - 記錄最後同步時間

#### 📋 主要方法

```python
class KBService:

    # 1. 同步知識庫（核心方法）
    def sync_knowledge_base(force: bool) -> Dict

    # 2. 檢查知識庫狀態
    def get_kb_status() -> Dict

    # 3. 檢查是否鎖定
    def _is_kb_locked() -> bool

    # 4. 建立鎖定
    def _create_lock() -> None

    # 5. 移除鎖定
    def _remove_lock() -> None

    # 6. 備份知識庫
    def _backup_kb() -> None

    # 7. 輪替備份（保留最新 N 份）
    def _rotate_backups() -> None
```

#### 🌊 同步流程

```
開始同步
       ↓
   檢查鎖定檔
       ├─ 已鎖定 → 拋出錯誤「正在建置中」
       └─ 未鎖定 → 繼續
       ↓
   建立鎖定檔（kb_building.lock）
       ↓
   備份舊知識庫
       ├─ kb_index.faiss → backup/kb_index_20250115.faiss
       ├─ kb_metadata.json → backup/kb_metadata_20250115.json
       └─ resultDB.db → backup/resultDB_20250115.db
       ↓
   呼叫 build_kb.py
       ├─ 讀取 Excel（或 JSON）
       ├─ 寫入 SQLite
       └─ 建立 FAISS 索引
       ↓
   移除鎖定檔
       ↓
   回傳成功訊息
       {
           "status": "success",
           "processed_files": 5,
           "total_records": 1250,
           "duration_seconds": 45.2
       }
```

#### 💡 使用範例

```python
from services import KBService

kb_service = KBService()

# 檢查知識庫狀態
status = kb_service.get_kb_status()
print(f"知識庫狀態: {status['status']}")
print(f"最後同步時間: {status['last_sync_time']}")
print(f"總記錄數: {status['total_records']}")

# 同步知識庫
try:
    result = kb_service.sync_knowledge_base(force=False)
    print(f"同步完成！處理了 {result['total_records']} 筆資料")
except ValidationError as e:
    if e.code == "KB_LOCKED":
        print("知識庫正在建置中，請稍後再試")
```

#### 🔍 新手重點

- **鎖定檔機制（Lock File）**：
  ```python
  # 情境：兩個人同時點「同步知識庫」

  # 使用者 A（先到）
  self._create_lock()  # 建立 kb_building.lock
  # ... 開始同步（需要 60 秒）

  # 使用者 B（後到）
  if self._is_kb_locked():  # 檢測到鎖定檔存在
      raise ValidationError("KB_LOCKED", "正在建置中")  # 拒絕
  ```

- **FAISS 是什麼？**：
  Facebook AI 開發的向量搜尋引擎，用於「語義搜尋」
  ```
  傳統搜尋：
    查詢「網路斷線」 → 只找到包含「網路」「斷線」的案例

  FAISS 語義搜尋：
    查詢「網路斷線」 → 找到：
      - 網路斷線（精確匹配）
      - 無法上網（同義詞）
      - VPN 連線失敗（相關問題）
      - 乙太網路卡故障（相關硬體）
  ```

- **為什麼需要備份？**：
  ```python
  # 同步可能失敗（例如：Excel 格式錯誤）
  # 如果沒有備份，知識庫可能損毀無法復原

  self._backup_kb()  # 先備份
  try:
      build_kb()     # 再同步
  except:
      # 可以從備份還原
  ```

---

### 7️⃣ `config_service.py` - 配置管理服務（475 行）⭐⭐⭐

#### 🎯 這個檔案在幹嘛？

這是「**設定管家**」，負責管理系統的各種配置（權重、提示詞、路徑等）。

#### 🔑 核心功能

1. **權重配置管理**
   - 風險評估權重（嚴重性 vs 頻率）
   - 驗證權重總和必須 = 1.0

2. **提示詞管理**
   - GPT 提示詞 CRUD（新增、編輯、刪除）
   - 提示詞對應表（Prompt Map）

3. **句子資料庫管理**
   - 管理常用句子模板
   - 支援多語言

4. **儲存路徑配置**
   - SharePoint 同步路徑
   - 本地儲存路徑

5. **資料夾清理**
   - 清空上傳資料夾
   - 清空結果資料夾

#### 📋 主要方法

```python
class ConfigService:

    # ===== 權重配置 =====
    def get_weight_config() -> Dict
    def update_weight_config(severity: float, frequency: float) -> Dict

    # ===== 提示詞管理 =====
    def get_prompt_config() -> Dict
    def update_prompt(prompt_key: str, content: str) -> Dict
    def delete_prompt(prompt_key: str) -> Dict
    def get_prompt_map() -> Dict
    def update_prompt_map(mapping: Dict) -> Dict

    # ===== 句子資料庫 =====
    def get_sentences() -> List[Dict]
    def add_sentence(text: str, category: str) -> Dict
    def update_sentence(sentence_id: int, text: str, category: str) -> Dict
    def delete_sentence(sentence_id: int) -> Dict

    # ===== 儲存路徑 =====
    def get_sync_path() -> Dict
    def update_sync_path(path: str) -> Dict

    # ===== 資料夾清理 =====
    def cleanup_folders(folder_type: str) -> Dict
```

#### 💡 使用範例

```python
from services import ConfigService

config_service = ConfigService()

# ===== 1. 權重配置 =====
# 取得目前權重
weights = config_service.get_weight_config()
print(f"嚴重性權重: {weights['severityWeight']}")
print(f"頻率權重: {weights['frequencyWeight']}")

# 更新權重（必須總和 = 1.0）
config_service.update_weight_config(
    severity_weight=0.7,   # 提高嚴重性比重
    frequency_weight=0.3   # 降低頻率比重
)

# ===== 2. 提示詞管理 =====
# 取得所有提示詞
prompts = config_service.get_prompt_config()
for key, content in prompts.items():
    print(f"{key}: {content[:50]}...")

# 更新提示詞
config_service.update_prompt(
    prompt_key="system_message",
    content="你是一個專業的 IT 支援助理..."
)

# ===== 3. 句子資料庫 =====
# 新增常用句子
config_service.add_sentence(
    text="請提供錯誤訊息截圖",
    category="troubleshooting"
)

# 取得所有句子
sentences = config_service.get_sentences()
for s in sentences:
    print(f"{s['category']}: {s['text']}")

# ===== 4. 儲存路徑 =====
# 取得同步路徑
sync_path = config_service.get_sync_path()
print(f"SharePoint 路徑: {sync_path['path']}")

# 更新同步路徑
config_service.update_sync_path(
    path="C:/SharePoint/IT_Tickets/"
)

# ===== 5. 清理資料夾 =====
# 清空上傳資料夾
config_service.cleanup_folders(folder_type="uploads")

# 清空結果資料夾
config_service.cleanup_folders(folder_type="results")
```

#### 🔍 新手重點

- **權重驗證（Weight Validation）**：
  ```python
  def update_weight_config(severity, frequency):
      total = severity + frequency
      if abs(total - 1.0) > 0.0001:  # 容許浮點數誤差
          raise ValidationError("權重總和必須 = 1.0")
  ```
  為什麼要 = 1.0？因為權重是「比例」，總和必須 100%

- **提示詞對應表（Prompt Map）**：
  ```json
  {
      "greeting": "system_message",
      "analysis": "analysis_prompt",
      "summary": "summary_prompt"
  }
  ```
  用途：不同場景使用不同提示詞

- **路徑驗證**：
  ```python
  def update_sync_path(path):
      if not validate_path_writable(path):  # 檢查是否可寫入
          raise ValidationError("路徑無法寫入")
  ```

- **安全刪除**：
  ```python
  def cleanup_folders(folder_type):
      if folder_type == "uploads":
          folder = "uploads/"

      # 逐一刪除檔案（不直接刪資料夾）
      for file in os.listdir(folder):
          os.remove(os.path.join(folder, file))
  ```
  避免誤刪重要資料

---

### 8️⃣ `history_service.py` - 歷史紀錄服務（446 行）⭐⭐

#### 🎯 這個檔案在幹嘛？

這是「**檔案管理員**」，負責管理過往的分析結果（查看、下載、刪除）。

#### 🔑 核心功能

1. **列出歷史記錄**
   - 掃描 `json_data/` 資料夾
   - 解析檔案元資料
   - 按時間排序

2. **取得單筆記錄**
   - 讀取 JSON 詳細內容
   - 提供下載路徑

3. **刪除記錄**
   - 刪除 JSON 檔案
   - 刪除對應的 Excel 檔案（Unclustered / Clustered）

4. **清空所有歷史**
   - 批次刪除所有記錄

#### 📋 主要方法

```python
class HistoryService:

    # 1. 列出所有歷史記錄
    def list_history() -> List[Dict]

    # 2. 取得單筆記錄詳細內容
    def get_history(uid: str) -> Dict

    # 3. 刪除單筆記錄
    def delete_history(uid: str) -> Dict

    # 4. 清空所有歷史記錄
    def clear_all_history() -> Dict

    # 5. 取得 Excel 檔案路徑（用於下載）
    def get_excel_path(uid: str, file_type: str) -> str
```

#### 🌊 列出歷史流程

```
掃描 json_data/ 資料夾
       ↓
   讀取每個 .json 檔案
       ├─ 解析 analysisTime
       ├─ 解析 record_count
       └─ 解析 file_name
       ↓
   按時間排序（新 → 舊）
       ↓
   回傳清單
       [
           {
               "uid": "result_20250115_143022",
               "file_name": "tickets_Jan.xlsx",
               "created_at": "2025-01-15 14:30:22",
               "record_count": 150
           },
           ...
       ]
```

#### 💡 使用範例

```python
from services import HistoryService

history_service = HistoryService()

# ===== 1. 列出所有歷史記錄 =====
history_list = history_service.list_history()
for item in history_list:
    print(f"{item['created_at']} - {item['file_name']} ({item['record_count']} 筆)")

# 輸出：
# 2025-01-15 14:30:22 - tickets_Jan.xlsx (150 筆)
# 2025-01-14 10:15:33 - tickets_Dec.xlsx (98 筆)

# ===== 2. 取得詳細內容 =====
detail = history_service.get_history(uid="result_20250115_143022")
print(f"檔案名稱: {detail['file_name']}")
print(f"分析時間: {detail['analysis_time']}")
print(f"資料筆數: {len(detail['data'])}")

# 查看第一筆資料
first_record = detail['data'][0]
print(f"問題摘要: {first_record['summary']}")
print(f"風險等級: {first_record['risk_level']}")

# ===== 3. 取得 Excel 下載路徑 =====
unclustered_path = history_service.get_excel_path(
    uid="result_20250115_143022",
    file_type="unclustered"
)
print(f"Unclustered Excel: {unclustered_path}")

clustered_path = history_service.get_excel_path(
    uid="result_20250115_143022",
    file_type="clustered"
)
print(f"Clustered Excel: {clustered_path}")

# ===== 4. 刪除記錄 =====
result = history_service.delete_history(uid="result_20250115_143022")
print(f"刪除成功: {result['message']}")

# ===== 5. 清空所有歷史 =====
result = history_service.clear_all_history()
print(f"已刪除 {result['deleted_count']} 筆記錄")
```

#### 🔍 新手重點

- **時間解析（Time Parsing）**：
  ```python
  # 支援多種時間格式
  formats = [
      "%Y-%m-%d %H:%M:%S",    # 2025-01-15 14:30:22
      "%Y-%m-%dT%H:%M:%S"     # 2025-01-15T14:30:22
  ]

  for fmt in formats:
      try:
          dt = datetime.strptime(value, fmt)
          return dt
      except ValueError:
          continue  # 嘗試下一個格式
  ```

- **Fallback 排序**：
  ```python
  # 如果 JSON 沒有 analysisTime，用檔名解析
  if not analysis_dt:
      uid = "result_20250115_143022"
      analysis_dt = datetime.strptime(uid.replace("result_", ""), "%Y%m%d_%H%M%S")
  ```

- **關聯檔案刪除**：
  ```python
  def delete_history(uid):
      # 刪除 JSON
      os.remove(f"json_data/{uid}.json")

      # 刪除 Excel（可能有多個）
      unclustered = f"excel_result_Unclustered/{uid}.xlsx"
      if os.path.exists(unclustered):
          os.remove(unclustered)

      clustered = f"excel_result_Clustered/{uid}/"
      if os.path.exists(clustered):
          shutil.rmtree(clustered)  # 刪除整個資料夾
  ```

- **FileDownload 輔助**：
  ```python
  from core import FileDownload

  # Flask 中使用（在 API Layer）
  return FileDownload.send_file(
      path=excel_path,
      filename="result.xlsx",
      as_attachment=True
  )
  ```

---

## <a name="relationships"></a>🔗 服務之間的關係

### 依賴關係圖

```
┌─────────────────────────────────────────────────────────────┐
│                      API Layer (api/)                       │
│  接收 HTTP 請求，呼叫 Services Layer                         │
└─────────────────────────────────────────────────────────────┘
                            ↓ 呼叫
┌─────────────────────────────────────────────────────────────┐
│                   Services Layer (services/)                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │TicketService │→ │ RiskService  │  │ RAGService   │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         ↓                                    ↓               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │ClusterService│  │ConfigService │  │HistoryService│      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
│         ↓                                    ↓               │
│  ┌──────────────┐                                           │
│  │  KBService   │                                           │
│  └──────────────┘                                           │
└─────────────────────────────────────────────────────────────┘
                            ↓ 呼叫
┌─────────────────────────────────────────────────────────────┐
│              Repositories + Utils + Core                    │
│  資料存取、工具函式、基礎設施                                 │
└─────────────────────────────────────────────────────────────┘
```

### 服務呼叫關係

#### 1️⃣ TicketService → RiskService

```python
# TicketService 需要計算風險分數
class TicketService:
    def __init__(self):
        self.risk_service = RiskService()  # 依賴注入

    async def analyze_ticket(self, record):
        # ... 省略其他邏輯

        # 呼叫 RiskService 計算風險
        severity, frequency, impact = self.risk_service.calculate_risk_scores(
            keyword_score=keyword_score,
            user_impact_score=user_impact_score,
            # ...
        )

        record['risk_score'] = impact
        return record
```

#### 2️⃣ RAGService ↔ KBService

```python
# RAGService 查詢前，確認知識庫已建立
class RAGService:
    def query(self, query_text):
        # 檢查知識庫狀態
        kb_service = KBService()
        status = kb_service.get_kb_status()

        if not status['is_ready']:
            raise ValidationError("知識庫尚未建立")

        # 執行查詢...
```

#### 3️⃣ ClusterService → ConfigService

```python
# ClusterService 需要讀取 AI 端點配置
class ClusterService:
    def classify_ticket_with_ai(self, text):
        config_service = ConfigService()
        prompts = config_service.get_prompt_config()

        # 使用配置的提示詞
        classify_prompt = prompts['classify_prompt']

        # 呼叫 AI...
```

### 實際應用範例

#### 完整工單處理流程

```python
# api/upload_routes.py (API Layer)
@upload_bp.route('/upload', methods=['POST'])
def upload_file():
    # 1. 接收檔案
    file = request.files['file']

    # 2. 呼叫 TicketService（Services Layer）
    ticket_service = TicketService()
    result = ticket_service.process_upload(file_path, session_id)

    return jsonify(result)


# services/ticket_service.py (Services Layer)
class TicketService:
    def process_upload(self, file_path, session_id):
        # 3. 驗證檔案
        self.validate_uploaded_file(file_path)

        # 4. 讀取 Excel（呼叫 Utils）
        from utils.excel_utils import read_excel_file
        records = read_excel_file(file_path)

        # 5. 去除重複
        records, dup_count = self.check_duplicates(records)

        # 6. 批次分析
        records = await self.analyze_tickets_batch(records)

        # 7. 儲存結果
        self.save_analysis_results(records, uid, filename)

        return {"status": "success", "record_count": len(records)}

    async def analyze_ticket(self, record):
        # 8. 呼叫 RiskService 計算風險
        severity, frequency, impact = self.risk_service.calculate_risk_scores(...)

        record['risk_score'] = impact
        return record
```

---

## <a name="how-to-use"></a>🛠️ 如何使用這些服務

### 方法 1：在 API Layer 使用（推薦）

```python
# api/upload_routes.py
from services import TicketService

@upload_bp.route('/upload', methods=['POST'])
def upload_file():
    ticket_service = TicketService()
    result = ticket_service.process_upload(file_path, session_id)
    return jsonify(result)
```

### 方法 2：在腳本中使用

```python
# my_script.py
from services import TicketService, RiskService

# 初始化服務
ticket_service = TicketService()

# 驗證檔案
result = ticket_service.validate_uploaded_file("uploads/test.xlsx")
if result["valid"]:
    print("檔案有效！")
```

### 方法 3：在 Python Console 互動使用

```bash
$ python
>>> from services import RAGService
>>> rag = RAGService()
>>> result = rag.query("如何解決 VPN 問題？", chat_id="test_123")
>>> print(result['answer'])
根據歷史案例，建議先檢查網路設定...
```

### 依賴注入範例（進階）

```python
# 方便測試：可以替換 Repository
from services import TicketService
from repositories import TicketRepository

# 使用 Mock Repository（測試時）
mock_repo = MockTicketRepository()
ticket_service = TicketService(ticket_repo=mock_repo)

# 使用真實 Repository（正式環境）
real_repo = TicketRepository()
ticket_service = TicketService(ticket_repo=real_repo)
```

---

## <a name="faq"></a>❓ 常見問題

### Q1: Services 和 Utils 有什麼不同？

**A:**
- **Services（服務）**：處理「業務邏輯」，例如計算風險、分群分析
  - 有狀態（Stateful）：可以儲存資料（例如 `self.risk_service`）
  - 複雜邏輯：可以呼叫多個其他服務或工具
  - 範例：`TicketService.process_upload()` 包含驗證、去重、分析、儲存等多步驟

- **Utils（工具）**：提供「通用函式」，例如讀取 Excel、驗證路徑
  - 無狀態（Stateless）：純函式，不儲存資料
  - 簡單邏輯：專注單一功能
  - 範例：`excel_utils.read_excel_file()` 只負責讀取 Excel

### Q2: 為什麼要分這麼多檔案？

**A:** 遵循「**單一職責原則**」（Single Responsibility Principle）
- 每個服務只負責一件事
- 容易維護：改風險計算邏輯只需修改 `risk_service.py`
- 容易測試：可以單獨測試 `RiskService`
- 容易重用：其他專案也可以用 `RiskService`

### Q3: 如何新增一個服務？

**A:** 四步驟：

1. **建立檔案**：`services/my_service.py`
   ```python
   class MyService:
       def __init__(self):
           pass

       def my_method(self):
           pass
   ```

2. **匯入到 `__init__.py`**：
   ```python
   from services.my_service import MyService
   __all__ = [..., "MyService"]
   ```

3. **在 API Layer 使用**：
   ```python
   from services import MyService

   my_service = MyService()
   result = my_service.my_method()
   ```

4. **撰寫測試**：`tests/unit/services/test_my_service.py`

### Q4: 服務之間可以互相呼叫嗎？

**A:** 可以，但要避免「循環依賴」：

✅ **好的設計**：
```
TicketService → RiskService  ✓
RAGService → KBService       ✓
```

❌ **壞的設計**：
```
TicketService → RiskService → TicketService  ✗ (循環)
```

解決方法：
- 提取共用邏輯到 Utils
- 使用「事件驅動」架構（進階）

### Q5: 為什麼有些方法標註 `# pragma: no cover`？

**A:** 這是測試覆蓋率（Code Coverage）的標註：
- 標註的原因：該方法需要「重度 IO」或「外部服務」，難以自動化測試
  - 例如：呼叫 Power Automate AI
  - 例如：寫入 Excel 並套用格式
- 建議：這些方法應該用「手動測試」或「整合測試」

### Q6: async/await 是什麼？

**A:** Python 的「**非同步程式設計**」：

**同步（Synchronous）**：
```python
# 每筆工單要等 2 秒（AI 處理）
for record in records:  # 100 筆
    analyze_ticket(record)  # 等待 2 秒
# 總時間：200 秒
```

**非同步（Asynchronous）**：
```python
# 同時處理多筆工單
async def analyze_ticket(record):
    ...

# 併發執行
tasks = [analyze_ticket(r) for r in records]
await asyncio.gather(*tasks)
# 總時間：20 秒（假設同時處理 10 筆）
```

關鍵字：
- `async def`：定義非同步函式
- `await`：等待非同步操作完成
- `asyncio.gather()`：併發執行多個任務

### Q7: ValidationError 是什麼？

**A:** 自訂的錯誤類別（定義在 `core/error_handler.py`）：

```python
raise ValidationError(
    code="FILE_TOO_LARGE",           # 錯誤代碼（程式用）
    message="檔案超過 10MB 限制",     # 錯誤訊息（使用者看）
    details={"size": 15.2, "max": 10}  # 詳細資訊（除錯用）
)
```

好處：
- 統一的錯誤格式
- 容易國際化（i18n）
- 方便前端顯示友善訊息

### Q8: 如何除錯（Debug）Services？

**A:** 三種方法：

1. **使用日誌（Logging）**：
   ```python
   from core import log_info, log_error

   log_info(f"開始處理 {len(records)} 筆工單")
   log_error(f"處理失敗: {str(e)}", exc_info=True)
   ```

2. **使用 Python Debugger（pdb）**：
   ```python
   import pdb; pdb.set_trace()  # 程式會在這裡暫停
   ```

3. **使用 VS Code Debugger**：
   - 設定中斷點（Breakpoint）
   - F5 啟動偵錯
   - 逐步執行（F10）、進入函式（F11）

### Q9: 測試寫在哪裡？

**A:** `tests/unit/services/` 資料夾：

```
tests/
└── unit/
    └── services/
        ├── test_ticket_service.py
        ├── test_risk_service.py
        ├── test_rag_service.py
        ├── test_cluster_service.py
        ├── test_kb_service.py
        ├── test_config_service.py
        └── test_history_service.py
```

執行測試：
```bash
# 執行所有測試
pytest tests/unit/services/

# 執行單一檔案
pytest tests/unit/services/test_ticket_service.py

# 執行單一測試
pytest tests/unit/services/test_ticket_service.py::test_validate_file
```

### Q10: 如何提升效能？

**A:** 五個技巧：

1. **批次處理**：
   ```python
   # ❌ 慢（逐筆呼叫 AI）
   for record in records:
       category = classify_with_ai(record)

   # ✅ 快（批次呼叫 AI）
   categories = classify_batch(records)
   ```

2. **快取（Cache）**：
   ```python
   # ClusterService 的分類記憶
   if text in self.category_memory:
       return self.category_memory[text]  # 直接回傳
   ```

3. **非同步（Async）**：
   ```python
   # 併發執行多個 AI 請求
   tasks = [analyze_ticket(r) for r in records]
   results = await asyncio.gather(*tasks)
   ```

4. **分頁（Pagination）**：
   ```python
   # 不要一次載入所有歷史記錄
   def list_history(page=1, per_page=20):
       start = (page - 1) * per_page
       end = start + per_page
       return all_history[start:end]
   ```

5. **索引（Indexing）**：
   ```python
   # 使用 FAISS 向量索引加速搜尋
   # 從 O(n) 降到 O(log n)
   ```

---

## 📚 延伸閱讀

### 新手必讀文件

1. **專案總覽**：`/CLAUDE.md`
   - 整個系統的全貌
   - 各層級架構說明
   - 常用指令

2. **API 層說明**：`/api/README.md`
   - API 端點列表
   - 請求/回應格式
   - 如何呼叫 Services

3. **測試說明**：`/tests/README.md`
   - 如何撰寫測試
   - 測試覆蓋率報告
   - 測試最佳實踐

### 進階主題

- **RAG 多代理系統**：`/agents/README.md`
- **資料庫設計**：`/docs/database_schema.md`
- **部署指南**：`/docs/deployment.md`

### 外部資源

- [Flask 官方文件](https://flask.palletsprojects.com/)
- [Python Asyncio 教學](https://docs.python.org/3/library/asyncio.html)
- [FAISS 入門指南](https://github.com/facebookresearch/faiss/wiki)

---

## 🎓 學習路徑建議

### 新手（0-1 個月）

1. ✅ 閱讀本 README，理解每個服務的用途
2. ✅ 執行範例程式碼，觀察輸出
3. ✅ 修改參數，嘗試不同結果
4. ✅ 閱讀 `ticket_service.py` 和 `risk_service.py`（較簡單）

### 進階（1-3 個月）

1. ✅ 閱讀 `rag_service.py` 和 `cluster_service.py`（較複雜）
2. ✅ 撰寫測試案例
3. ✅ 修改現有服務（例如：新增風險因素）
4. ✅ 新增一個簡單的服務（例如：統計服務）

### 高級（3+ 個月）

1. ✅ 理解 RAG 多代理系統架構
2. ✅ 優化效能（快取、批次處理）
3. ✅ 重構程式碼（提取共用邏輯）
4. ✅ 貢獻新功能到專案

---

## 📮 聯絡方式

如有問題，請：
1. 查看本 README 的「常見問題」章節
2. 閱讀 `/CLAUDE.md` 的專案總覽
3. 查看相關測試案例：`/tests/unit/services/test_*.py`
4. 提交 Issue 到專案 GitHub（如有）

---

**最後更新時間**：2025-01-15
**文件版本**：v1.0
**總字數**：~15,000 字
**適合對象**：初學者到進階開發者

> 💡 **提示**：建議先閱讀「什麼是 Services Layer」和「檔案清單」章節，再根據需求深入閱讀各檔案詳細說明。祝學習愉快！🎉
