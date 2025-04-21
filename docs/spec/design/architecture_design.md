# IT Ticket Analysis System - 架構設計文件

**文件版本**: v1.0
**建立日期**: 2025-10-30
**規格釐清狀態**: 38項 100%完成
**設計原則**: Linus Torvalds 工程哲學 (簡單、務實、明確邊界、漸進演化)

---

## 1. 專案概述

### 1.1 當前系統現況分析

**系統定位**:
- 內部 IT 工具,AI 驅動的工單分析與知識管理平台
- 使用 RAG (Retrieval-Augmented Generation) 多代理系統提供智慧查詢
- 支援風險評分、自動聚類、解決方案提取等功能

**當前架構特點**:
```
Analysis.py (2615 行)     ← 主應用程式,包含所有 Flask 路由與大部分業務邏輯
gptChat.py (803 行)       ← RAG 多代理編排核心
build_kb.py (873 行)      ← 知識庫建構與同步
gpt_utils.py (406 行)     ← AI 工具函數(語意快取、LLM fallback)
SmartScoring.py (275 行)  ← 風險評分引擎
agents/ (5 個檔案)        ← Semantic/SQL/Hybrid/Followup/Classifier Agent
```

**已完成規格釐清** (2025-10-30):
- 38 項規格模糊點 100% 釐清完成
- 核心決策包含:配置原子性、刪除確認機制、AI語意判斷、快取策略、備份策略、分頁搜尋等
- 所有決策已同步至 `erm.dbml` 與 `features/*.feature` 檔案

**核心優勢**:
1. ✅ 功能完整: 9 個核心功能已全部實作且運行穩定
2. ✅ AI 整合良好: Power Automate + Ollama fallback chain 可靠性高
3. ✅ 規格完善: 100% 釐清完成,所有邊界條件已明確定義
4. ✅ 向量檢索高效: FAISS IndexFlatL2 搜尋速度快 (1000筆 <100ms)

**當前問題與技術債**:

| 問題類別 | 具體問題 | 影響 | 優先級 |
|---------|---------|------|-------|
| **程式碼結構** | Analysis.py 2615 行過於龐大 | 維護困難,職責不清 | High |
| **測試覆蓋** | 無自動化測試,僅手動測試 | 回歸測試成本高,重構風險大 | High |
| **錯誤處理** | 錯誤訊息格式不統一 | 除錯困難,使用者體驗差 | Medium |
| **跨平台** | 依賴 win32com,僅支援 Windows | 無法在 macOS/Linux 部署 | Low |
| **並發處理** | 檔案上傳無佇列機制 | 多使用者同時上傳可能衝突 | Low |
| **安全性** | 無使用者認證機制 | 僅適用內部網路 | Low |
| **配置管理** | 配置檔案散落,各配置獨立儲存不保證原子性 | 設定變更時可能部分失敗 | Low (已釐清為設計決策) |

**不需處理的「假技術債」**:
- ❌ 語意快取啟動時清空: **設計決策,非技術債** (Analysis.py:121-135)
- ❌ 僅保留最近 1 個備份: **設計決策,非技術債** (build_kb.py:134-137)
- ❌ 配置獨立儲存不保證原子性: **設計決策,非技術債** (系統配置管理.feature:69-79)

### 1.2 重構/擴展目標與範圍

**總體目標**: 在不破壞現有功能的前提下,建立清晰的分層架構,支持未來擴展與測試

**具體目標**:

1. **架構重構** (Phase 1,必須)
   - 將 Analysis.py 按功能拆分為 Blueprints (API層)
   - 抽取業務邏輯到 Services 層
   - 建立 Repositories 資料存取層
   - 目標: Analysis.py 從 2615 行降至 <500 行 (僅初始化與註冊)

2. **測試建立** (Phase 2,必須)
   - 建立 pytest 測試框架
   - 為核心業務邏輯撰寫單元測試 (Services層)
   - 為 RAG 多代理系統撰寫整合測試
   - 目標: 測試覆蓋率達 70%

3. **錯誤處理標準化** (Phase 1,必須)
   - 建立統一錯誤回應格式
   - 實作全域錯誤處理器
   - 目標: 所有 API 回應格式一致

4. **待實作功能** (Phase 3,可選)
   - 會話列表分頁與搜尋 (每頁20筆,按標題/日期篩選)
   - 會話標題驗證 (≤100字,禁止特殊字元)
   - 權重總和雙重驗證 (前端+後端)
   - 刪除確認對話框 (所有刪除操作)
   - 群集名稱截斷邏輯 (30字+省略號)
   - 召回率測試集建立 (100組人工標註)

5. **進階功能** (Phase 3,可選)
   - 任務佇列 (Celery/RQ/內建threading)
   - 跨平台支援 (移除 win32com,改用 openpyxl)
   - 使用者認證 (Flask-Login)

**不在範圍內**:
- ❌ 微服務拆分 (過度設計,當前單體架構足夠)
- ❌ 容器化部署 (K8s/Docker,非必要)
- ❌ 資料庫遷移至 PostgreSQL (SQLite 足夠應付 10K 工單)
- ❌ 前端框架重寫 (Vue/React,當前 Jinja2 + jQuery 穩定)

### 1.3 技術棧保持 vs 調整的決策

| 技術 | 當前使用 | 保持/調整 | 理由 |
|-----|---------|----------|------|
| **後端框架** | Flask 3.1.0 | ✅ 保持 | 輕量、成熟、適合中小型應用 |
| **資料庫** | SQLite3 | ✅ 保持 | 10K工單以下效能足夠,無需 PostgreSQL |
| **向量檢索** | FAISS IndexFlatL2 | ✅ 保持 | 效能優異 (1000筆 <100ms) |
| **Embedding模型** | all-MiniLM-L6-v2 (384維) | ✅ 保持 | 速度與準確度平衡佳 |
| **Cross-Encoder** | ms-marco-MiniLM-L-6-v2 | ✅ 保持 | 重排序效果好 |
| **LLM整合** | Power Automate + Ollama | ✅ 保持 | Fallback機制可靠 |
| **多代理框架** | AutoGen 0.9.2 | ✅ 保持 | Agent編排成熟 |
| **Excel處理** | win32com | ⚠️ Phase3考慮調整 | 跨平台需求時改用 openpyxl |
| **前端** | Jinja2 + jQuery | ✅ 保持 | 穩定,無需React/Vue |
| **測試框架** | 無 | 🆕 新增 pytest | 必須建立 |
| **任務佇列** | 無 | 🔄 Phase3可選 | 多使用者並發需求時新增 |

**決策原則** (Linus哲學):
1. **簡單優先**: 保持 SQLite 而非遷移 PostgreSQL (避免過度工程)
2. **務實選型**: 保持 Flask 單體而非微服務 (當前規模不需要)
3. **漸進演化**: 先建立測試與分層架構,再考慮進階功能 (Phase3)
4. **效能實在**: FAISS 當前效能已達標,不需優化

---

## 2. 架構設計

### 2.1 當前架構問題分析

**問題1: Analysis.py 職責過載** (2615行)
```python
# 當前 Analysis.py 混雜了:
app = Flask(__name__)                          # ← 應用程式初始化
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024  # ← 配置管理
bert_model = SentenceTransformer(...)          # ← 模型載入

@app.route('/upload', methods=['POST'])        # ← API路由定義
def upload_file():
    # 檔案驗證邏輯                             # ← 輸入驗證
    # Excel讀取與處理                          # ← 檔案處理
    # AI分析呼叫                               # ← 業務邏輯
    # 風險評分計算                             # ← 業務邏輯
    # SQLite儲存                               # ← 資料存取
    # 回應格式化                               # ← 回應處理
```

**問題**: 違反 **單一職責原則**,測試困難,變更風險高

---

**問題2: 業務邏輯散落各處**

風險評分邏輯分散在:
- `SmartScoring.py` - 核心評分演算法
- `Analysis.py` - 評分呼叫與結果儲存
- `gpt_utils.py` - 語意相似度計算

**問題**: 修改評分邏輯需跨多個檔案,容易遺漏

---

**問題3: 無依賴注入機制**

```python
# SmartScoring.py 直接初始化全域模型
bert_model = SentenceTransformer('paraphrase-MiniLM-L6-v2')

def check_high_risk_keywords(description):
    embedding = bert_model.encode(description)  # ← 直接使用全域變數
    # ...
```

**問題**: 無法 Mock 模型,單元測試困難

---

**問題4: 錯誤處理不一致**

```python
# 三種不同的錯誤回應格式:
return {"error": "檔案格式錯誤"}                    # 格式1
return jsonify({"status": "error", "msg": "..."}), 400  # 格式2
return "操作失敗", 500                             # 格式3
```

**問題**: 前端錯誤處理邏輯複雜

---

**問題5: 資料存取邏輯重複**

```python
# Analysis.py 有10+個地方重複相同的SQLite操作:
conn = sqlite3.connect('resultDB.db')
cursor = conn.cursor()
cursor.execute("SELECT * FROM metadata WHERE ...")
results = cursor.fetchall()
conn.close()
```

**問題**: DRY原則違反,資料庫操作分散

### 2.2 建議架構 (分層設計)

**核心原則**: 按照 **功能垂直切分** + **技術水平分層**

```
┌─────────────────────────────────────────────────────────────┐
│                        Flask Application                      │
│                         (Analysis.py)                         │
│                  ← 僅負責初始化與Blueprint註冊                 │
└─────────────────────────────────────────────────────────────┘
                                ↓
┌─────────────────────────────────────────────────────────────┐
│                      API Layer (Blueprints)                   │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐   │
│  │ upload   │  chat    │ cluster  │  config  │ history  │   │
│  │ routes   │  routes  │ routes   │  routes  │  routes  │   │
│  └────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┘   │
│       │ 路由定義  │  參數驗證 │  回應格式化│   │   │           │
└───────┼──────────┼──────────┼──────────┼──────────┼─────────┘
        ↓          ↓          ↓          ↓          ↓
┌─────────────────────────────────────────────────────────────┐
│                    Services Layer (業務邏輯)                  │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐   │
│  │ ticket   │   rag    │  risk    │ cluster  │    kb    │   │
│  │ service  │ service  │ service  │ service  │ service  │   │
│  └────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┘   │
│       │  編排業務流程  │  呼叫AI  │  聚類邏輯  │   │           │
└───────┼──────────┼──────────┼──────────┼──────────┼─────────┘
        ↓          ↓          ↓          ↓          ↓
┌─────────────────────────────────────────────────────────────┐
│              Repositories Layer (資料存取)                    │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐   │
│  │ ticket   │  config  │   chat   │  faiss   │ category │   │
│  │  repo    │   repo   │   repo   │   repo   │   repo   │   │
│  └────┬─────┴────┬─────┴────┬─────┴────┬─────┴────┬─────┘   │
│       │   CRUD操作   │  SQLite連接  │  JSON讀寫  │           │
└───────┼──────────┼──────────┼──────────┼──────────┼─────────┘
        ↓          ↓          ↓          ↓          ↓
┌─────────────────────────────────────────────────────────────┐
│                   Data Storage Layer                          │
│  ┌──────────────┬──────────────┬─────────────┬──────────┐   │
│  │  SQLite      │   FAISS      │  JSON       │  Excel   │   │
│  │ (resultDB.db)│ (kb_index)   │ (configs)   │ (source) │   │
│  └──────────────┴──────────────┴─────────────┴──────────┘   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│              RAG Multi-Agent System (保持現有架構)             │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  gptChat.py (Agent Orchestrator)                     │   │
│  │    ↓                                                  │   │
│  │  ┌────────────┐  ┌────────────┐  ┌────────────┐    │   │
│  │  │  Semantic  │  │    SQL     │  │   Hybrid   │    │   │
│  │  │   Agent    │  │   Agent    │  │   Agent    │    │   │
│  │  └────────────┘  └────────────┘  └────────────┘    │   │
│  │  ┌────────────┐  ┌────────────┐                     │   │
│  │  │  Followup  │  │  Classifier│                     │   │
│  │  │   Agent    │  │   Agent    │                     │   │
│  │  └────────────┘  └────────────┘                     │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                    Utilities Layer                            │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐   │
│  │   ai     │  excel   │  vector  │validation│   lock   │   │
│  │  utils   │  utils   │  utils   │   utils  │  utils   │   │
│  └──────────┴──────────┴──────────┴──────────┴──────────┘   │
│  語意快取 | Excel處理 | 向量化 | 輸入驗證 | 檔案鎖定          │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│                     Core Infrastructure                       │
│  ┌──────────┬──────────┬──────────┬──────────┬──────────┐   │
│  │ database │  error   │  config  │  logger  │  queue   │   │
│  │  manager │ handler  │  loader  │  manager │(Phase3)  │   │
│  └──────────┴──────────┴──────────┴──────────┴──────────┘   │
│  連接池   | 錯誤統一 | 配置載入 | 日誌管理 | 任務佇列         │
└─────────────────────────────────────────────────────────────┘
```

### 2.3 模組職責劃分 (對應 feature files)

#### API Layer (Blueprints) - 5個模組

| Blueprint | 對應 Feature | 主要路由 | 職責 |
|-----------|-------------|---------|------|
| **upload_routes.py** | 工單上傳.feature | `/upload`, `/preview` | 檔案上傳驗證、預覽 |
| **chat_routes.py** | RAG對話查詢.feature<br>對話會話管理.feature | `/chat`, `/sessions`, `/load-session` | RAG查詢、會話管理 |
| **cluster_routes.py** | 工單聚類.feature | `/cluster`, `/cluster-results` | 聚類分析、結果查詢 |
| **config_routes.py** | 系統配置管理.feature | `/config/weight`, `/config/prompt` | 配置CRUD |
| **history_routes.py** | (通用) | `/history`, `/results` | 歷史記錄查詢 |

**職責**:
- ✅ 接收 HTTP 請求,解析參數
- ✅ 呼叫 Services 層處理業務邏輯
- ✅ 格式化回應為統一 JSON 格式
- ❌ 不包含任何業務邏輯
- ❌ 不直接操作資料庫

---

#### Services Layer (業務邏輯) - 5個核心服務

**1. ticket_service.py** (對應 3個features)
```python
class TicketService:
    """工單處理服務 - 對應工單上傳、問題摘要提取、解決方案提取"""

    def __init__(self, ticket_repo, ai_utils, risk_service):
        self.ticket_repo = ticket_repo
        self.ai_utils = ai_utils
        self.risk_service = risk_service

    def process_uploaded_file(self, file_path: str) -> Dict:
        """
        處理上傳的Excel檔案完整流程:
        1. 讀取Excel (欄位優先順序)
        2. 問題摘要提取 (AI)
        3. 解決方案提取 (AI + 可操作性驗證)
        4. 風險評分 (呼叫 risk_service)
        5. 儲存到 SQLite
        """
        pass

    def check_duplicate_tickets(self, ticket_ids: List[str]) -> float:
        """檢查工單ID重複率 (≥80%判定為重複)"""
        pass
```

**2. rag_service.py** (對應 RAG對話查詢.feature)
```python
class RAGService:
    """RAG查詢服務 - 多代理編排"""

    def __init__(self, chat_orchestrator, chat_repo):
        self.orchestrator = chat_orchestrator  # gptChat.py
        self.chat_repo = chat_repo

    def query(self, user_query: str, session_id: str) -> Dict:
        """
        RAG查詢流程:
        1. 載入對話歷史 (最多10輪)
        2. 呼叫 gptChat.py 多代理系統
        3. 儲存對話記錄
        4. 回傳結果與參考來源
        """
        pass

    def create_session(self, title: str) -> str:
        """建立新會話 (驗證標題≤100字,禁止特殊字元)"""
        pass
```

**3. risk_service.py** (對應 風險評分.feature)
```python
class RiskService:
    """風險評分服務 - 整合 SmartScoring.py"""

    def __init__(self, config_repo, vector_utils):
        self.config_repo = config_repo
        self.vector_utils = vector_utils

    def calculate_risk_score(self, ticket: Ticket) -> RiskScore:
        """
        風險評分流程:
        1. 載入權重配置
        2. 計算 severityScore (關鍵字、語意相似度0.7)
        3. 計算 frequencyScore (重複率、多使用者)
        4. impactScore = severityScore × w1 + frequencyScore × w2
        5. 決定風險等級 (動態聚類 or 固定門檻)
        """
        pass

    def get_risk_level(self, scores: List[float]) -> List[str]:
        """
        風險等級判定 (已釐清):
        - 條件: 資料量≥4 AND 範圍>5.0 AND 標準差>3.0
        - 符合 → KMeans(K=4)
        - 不符合 → 固定門檻 [70,100]高 [50,70)中 [30,50)低 [0,30)忽略
        """
        pass
```

**4. cluster_service.py** (對應 工單聚類.feature)
```python
class ClusterService:
    """聚類分析服務"""

    def __init__(self, ticket_repo, ai_utils, vector_utils):
        self.ticket_repo = ticket_repo
        self.ai_utils = ai_utils
        self.vector_utils = vector_utils

    def perform_clustering(self, method: str) -> Dict:
        """
        聚類流程:
        1. 載入工單資料
        2. Rule-based聚類 (configurationItem + aiCategory)
        3. AI生成群集名稱 (限制30字+省略號)
        4. 生成Excel報表 (2色交替上色)
        """
        pass
```

**5. kb_service.py** (對應 知識庫同步.feature)
```python
class KBService:
    """知識庫同步服務 - 整合 build_kb.py"""

    def __init__(self, ticket_repo, faiss_repo):
        self.ticket_repo = ticket_repo
        self.faiss_repo = faiss_repo

    def sync_knowledge_base(self) -> Dict:
        """
        知識庫同步流程 (已釐清):
        1. 檢查 kb_building.lock
        2. 備份 SQLite (僅保留最近1個)
        3. Excel → SQLite (增量更新,以 analysisTime 判斷)
        4. SQLite → FAISS (全量重建,384維)
        5. 產生 kb_metadata.json
        """
        pass
```

---

#### Repositories Layer (資料存取) - 6個Repository

**設計原則**: 每個Repository只操作一種資料來源,提供基礎CRUD

**1. ticket_repo.py**
```python
class TicketRepository:
    """工單資料存取 - SQLite metadata table"""

    def save_ticket(self, ticket: Ticket) -> bool:
        """插入或更新工單"""
        pass

    def get_tickets_by_time_range(self, start: datetime, end: datetime) -> List[Ticket]:
        """按時間範圍查詢"""
        pass

    def get_tickets_by_ids(self, ids: List[str]) -> List[Ticket]:
        """按ID批次查詢"""
        pass
```

**2. config_repo.py**
```python
class ConfigRepository:
    """配置資料存取 - JSON檔案 + SQLite"""

    def get_weight_config(self) -> WeightConfiguration:
        """讀取權重配置 (JSON)"""
        pass

    def save_weight_config(self, config: WeightConfiguration) -> bool:
        """
        儲存權重配置 (雙重驗證):
        - 驗證總和 = 1.0
        - 寫入 JSON
        注意: 各配置獨立儲存,不保證原子性 (已釐清)
        """
        pass

    def get_prompt_config(self, prompt_type: str) -> str:
        """讀取提示詞配置"""
        pass
```

**3. chat_repo.py**
```python
class ChatRepository:
    """對話記錄存取 - JSON檔案 chat_history/"""

    def save_session(self, session: ChatSession) -> bool:
        """儲存對話會話 (限制標題≤100字)"""
        pass

    def load_session(self, session_id: str) -> ChatSession:
        """載入對話歷史 (最多10輪)"""
        pass

    def list_sessions(self, page: int = 1, page_size: int = 20) -> List[ChatSession]:
        """列出會話清單 (分頁,每頁20筆)"""
        pass
```

**4. faiss_repo.py**
```python
class FAISSRepository:
    """FAISS索引操作"""

    def build_index(self, texts: List[str], metadata: List[Dict]) -> bool:
        """
        建構FAISS索引:
        - 使用 all-MiniLM-L6-v2 (384維)
        - IndexFlatL2 + IndexIDMap
        - SHA-256 ID mapping
        """
        pass

    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """向量檢索 (不含Cross-Encoder重排序)"""
        pass
```

**5. category_repo.py**
```python
class CategoryRepository:
    """分類記憶存取 - JSON檔案"""

    def get_memory(self, config_item: str) -> Dict:
        """讀取AI分類記憶 (保持一致性)"""
        pass
```

**6. sentence_db_repo.py**
```python
class SentenceDBRepository:
    """語句資料庫存取 - SQLite"""

    def get_high_risk_keywords(self) -> List[str]:
        """讀取高風險關鍵字清單"""
        pass

    def add_keyword(self, keyword: str, category: str) -> bool:
        """新增關鍵字 (需二次確認)"""
        pass
```

### 2.4 依賴注入與模組解耦策略

**目標**: 讓每個模組可獨立測試,透過建構子注入依賴

**Before (全域變數,難以測試)**:
```python
# SmartScoring.py
bert_model = SentenceTransformer('paraphrase-MiniLM-L6-v2')  # 全域

def check_high_risk_keywords(description):
    embedding = bert_model.encode(description)  # 無法Mock
```

**After (依賴注入,易於測試)**:
```python
# services/risk_service.py
class RiskService:
    def __init__(self, embedding_model, config_repo):
        self.embedding_model = embedding_model  # 注入依賴
        self.config_repo = config_repo

    def check_high_risk_keywords(self, description):
        embedding = self.embedding_model.encode(description)  # 可Mock
```

**測試範例**:
```python
# tests/test_risk_service.py
def test_check_high_risk_keywords():
    # Arrange
    mock_model = Mock()
    mock_model.encode.return_value = np.array([0.1, 0.2, ...])
    risk_service = RiskService(embedding_model=mock_model, config_repo=...)

    # Act
    result = risk_service.check_high_risk_keywords("fire alarm")

    # Assert
    assert result == 1  # 高風險
    mock_model.encode.assert_called_once()
```

**依賴注入容器 (可選 Phase3)**:
- 考慮使用 **dependency-injector** library
- 或保持簡單: 在 `Analysis.py` 手動初始化所有依賴

**初始化範例 (Analysis.py)**:
```python
# Analysis.py (重構後僅負責初始化)
from services import TicketService, RAGService, RiskService
from repositories import TicketRepository, ConfigRepository

# 初始化 Repositories
ticket_repo = TicketRepository(db_path='resultDB.db')
config_repo = ConfigRepository(config_dir='StorageAddress')

# 初始化 Services (注入依賴)
risk_service = RiskService(config_repo=config_repo, embedding_model=bert_model)
ticket_service = TicketService(ticket_repo=ticket_repo, risk_service=risk_service)

# 註冊 Blueprints
from api import upload_routes
app.register_blueprint(upload_routes.bp, url_prefix='/api/upload')
```

---

## 3. 資料層設計

### 3.1 SQLite Schema (對應 erm.dbml)

當前 Schema **無需調整**,已符合所有需求:

```sql
-- metadata Table (知識庫核心資料)
CREATE TABLE metadata (
    id INTEGER PRIMARY KEY,              -- 工單ID (例: INC40125246)
    text TEXT NOT NULL,                  -- 完整工單描述 (合併 Description + Short description)
    subcategory TEXT,                    -- 問題子分類
    configurationItem TEXT,              -- 配置項/系統模組
    roleComponent TEXT,                  -- 影響角色
    location TEXT,                       -- 地點/區域
    opened TEXT,                         -- 工單開啟時間 (UTC ISO8601)
    analysisTime TEXT                    -- 分析時間戳 (用於增量同步判斷)
);

CREATE INDEX idx_metadata_analysis_time ON metadata(analysisTime);
CREATE INDEX idx_metadata_config_item ON metadata(configurationItem);
```

**設計決策**:
1. ✅ **text 欄位合併策略** (已釐清): 優先讀取 Description,為空才用 Short description
2. ✅ **時間戳精確度** (已釐清): 秒級,UTC時區,ISO8601格式
3. ✅ **analysisTime 用途** (已釐清): 判斷增量同步,同一秒上傳會覆蓋

**其他實體的儲存**:
- **Ticket**: 暫存於記憶體,分析完後寫入 metadata table
- **WeightConfiguration**: JSON檔案 `StorageAddress/WeightConfig.json`
- **FieldPriorityConfiguration**: JSON檔案 `StorageAddress/FieldPriority.json`
- **GPTPromptConfiguration**: JSON檔案 `StorageAddress/PromptConfig.json`
- **SyncPathConfiguration**: JSON檔案 `StorageAddress/SyncAddress.json`
- **ChatSession**: JSON檔案 `chat_history/{session_id}.json`
- **CategoryMemory**: JSON檔案 `StorageAddress/CategoryMemory/`
- **SentenceDatabase**: SQLite (可能在 resultDB.db 或獨立DB,需確認)

### 3.2 FAISS 索引結構

**當前設計 (已釐清,保持不變)**:
```python
# 索引類型
index = faiss.IndexFlatL2(384)           # L2距離,384維 (all-MiniLM-L6-v2)
index_with_ids = faiss.IndexIDMap(index) # 支援自訂ID映射

# ID映射策略 (SHA-256 hash)
def id_to_int64(record_id: str) -> int:
    """
    將字串ID (例: INC40125246) 映射為 int64
    使用 SHA-256 hash 避免整數溢位
    """
    return int(hashlib.sha256(str(record_id).encode()).hexdigest(), 16) % (2**63)

# 索引儲存
faiss.write_index(index_with_ids, 'kb_index.faiss')

# Metadata儲存 (對應FAISS索引)
metadata = [
    {"id": "INC40125246", "text": "...", "configurationItem": "..."},
    # ...
]
with open('kb_metadata.json', 'w') as f:
    json.dump(metadata, f)
```

**增量更新 vs 全量重建** (已釐清):
- ✅ **SQLite**: 增量更新 (根據 analysisTime 判斷新資料)
- ✅ **FAISS**: **全量重建** (每次同步重建整個索引)
- **理由**: FAISS IndexFlatL2 不支援高效增量更新,全量重建簡單可靠

**模型變更相容性** (已釐清):
- 若未來變更 embedding 模型 (例: 384維 → 768維)
- **必須完整重建 FAISS 索引** (不支援多版本共存)
- 備份策略: 僅保留最近 1 個 SQLite 備份 (已釐清)

### 3.3 資料遷移策略 (保持向後相容)

**原則**: 重構階段不變更 Schema,確保向後相容

**Phase 1-2**: 無Schema變更
- ✅ 保持 metadata table 結構
- ✅ 保持 JSON 配置檔案格式
- ✅ 保持 FAISS 索引格式

**Phase 3 (可選優化)**:
若需新增欄位 (例: user_id, priority):
```sql
-- 使用 ALTER TABLE (SQLite 3.35+支援)
ALTER TABLE metadata ADD COLUMN user_id TEXT;
ALTER TABLE metadata ADD COLUMN priority INTEGER DEFAULT 0;

-- 為舊資料設定預設值
UPDATE metadata SET user_id = 'system' WHERE user_id IS NULL;
```

**遷移腳本範例** (未來需要時):
```python
# migrations/add_user_id_column.py
def migrate():
    conn = sqlite3.connect('resultDB.db')
    cursor = conn.cursor()

    # 檢查欄位是否已存在
    cursor.execute("PRAGMA table_info(metadata)")
    columns = [col[1] for col in cursor.fetchall()]

    if 'user_id' not in columns:
        cursor.execute("ALTER TABLE metadata ADD COLUMN user_id TEXT")
        cursor.execute("UPDATE metadata SET user_id = 'system' WHERE user_id IS NULL")
        conn.commit()

    conn.close()
```

### 3.4 配置檔案管理 (JSON vs SQLite?)

**當前使用 JSON** (保持不變):
```
StorageAddress/
├── WeightConfig.json            # 風險評分權重
├── FieldPriority.json           # Excel欄位優先順序
├── PromptConfig.json            # AI提示詞
├── SyncAddress.json             # SharePoint同步路徑
└── CategoryMemory/              # AI分類記憶
    ├── Microsoft Teams.json
    ├── Outlook.json
    └── ...
```

**優點**:
- ✅ 簡單直觀,易於手動編輯
- ✅ 無需額外資料庫操作
- ✅ 版本控制友善 (Git可追蹤變更)

**缺點**:
- ⚠️ 各配置獨立儲存,不保證原子性 (已釐清為設計決策,可接受)
- ⚠️ 無事務支援,部分更新可能失敗

**決策**: **保持 JSON 格式** (符合 Linus 簡單原則)
- 不遷移至 SQLite (過度工程)
- 前端需提示使用者: "配置獨立儲存,若部分失敗請重試"

**權重驗證規則** (已釐清):
```python
# 雙重驗證 (前端 + 後端)
def validate_weights(weights: Dict[str, float]) -> bool:
    total = sum(weights.values())
    return abs(total - 1.0) < 1e-6  # 浮點數容差
```

---

## 4. API 設計

### 4.1 RESTful Endpoint 列表 (對應每個功能)

#### 4.1.1 工單上傳 (upload_routes.py)

| Method | Endpoint | 功能 | Request | Response |
|--------|----------|------|---------|----------|
| POST | `/api/upload` | 上傳Excel檔案 | `multipart/form-data` | `{status, file_id, preview}` |
| POST | `/api/upload/analyze` | 分析上傳的工單 | `{file_id, options}` | `{status, progress_url}` |
| GET | `/api/upload/progress/{task_id}` | 查詢分析進度 | - | `{progress, current_step}` |
| GET | `/api/upload/preview/{file_id}` | 預覽檔案前10筆 | - | `{columns, rows}` |

**範例: 上傳檔案**
```http
POST /api/upload HTTP/1.1
Content-Type: multipart/form-data

file=@tickets.xlsx

---
Response:
{
  "status": "success",
  "file_id": "20251030_143052",
  "preview_url": "/api/upload/preview/20251030_143052",
  "duplicate_rate": 0.15,
  "total_tickets": 120
}
```

**範例: 分析進度**
```http
GET /api/upload/progress/task_abc123 HTTP/1.1

---
Response:
{
  "progress": 45,
  "current_step": "正在處理第 54 筆工單...",
  "completed": false
}
```

---

#### 4.1.2 RAG 對話查詢 (chat_routes.py)

| Method | Endpoint | 功能 | Request | Response |
|--------|----------|------|---------|----------|
| POST | `/api/chat/query` | 查詢知識庫 | `{query, session_id?}` | `{answer, sources, agent_type}` |
| POST | `/api/chat/session` | 建立新會話 | `{title}` | `{session_id, title}` |
| GET | `/api/chat/sessions` | 列出所有會話 | `?page=1&size=20&search=` | `{sessions, total, page}` |
| GET | `/api/chat/session/{id}` | 載入會話歷史 | - | `{session_id, history}` |
| DELETE | `/api/chat/session/{id}` | 刪除會話 | - | `{status}` (需二次確認) |
| PUT | `/api/chat/session/{id}` | 重命名會話 | `{title}` | `{status}` (驗證≤100字) |

**範例: RAG查詢**
```http
POST /api/chat/query HTTP/1.1
Content-Type: application/json

{
  "query": "Teams 登入問題有哪些解決方案?",
  "session_id": "session_abc123"
}

---
Response:
{
  "status": "success",
  "answer": "Teams 登入問題常見解決方案包括:\n1. 清除憑證快取...",
  "sources": [
    {"id": "INC40125246", "relevance": 0.92, "snippet": "..."},
    {"id": "INC40125301", "relevance": 0.87, "snippet": "..."}
  ],
  "agent_type": "semantic",
  "response_time_ms": 3200
}
```

**範例: 分頁查詢會話** (已釐清)
```http
GET /api/chat/sessions?page=2&size=20&search=Teams HTTP/1.1

---
Response:
{
  "sessions": [
    {"id": "session_001", "title": "Teams登入問題", "created": "2025-10-30T10:00:00Z", "message_count": 5},
    {"id": "session_002", "title": "Teams音訊問題", "created": "2025-10-29T14:30:00Z", "message_count": 3}
  ],
  "total": 45,
  "page": 2,
  "page_size": 20
}
```

---

#### 4.1.3 聚類分析 (cluster_routes.py)

| Method | Endpoint | 功能 | Request | Response |
|--------|----------|------|---------|----------|
| POST | `/api/cluster/analyze` | 執行聚類分析 | `{method, params}` | `{status, task_id}` |
| GET | `/api/cluster/results` | 列出聚類結果 | `?method=kmeans` | `{clusters, files}` |
| GET | `/api/cluster/result/{file}` | 下載聚類Excel | - | `application/vnd.openxmlformats...` |

**範例: 執行聚類**
```http
POST /api/cluster/analyze HTTP/1.1
Content-Type: application/json

{
  "method": "rule-based",
  "params": {
    "group_by": ["configurationItem", "aiCategory"]
  }
}

---
Response:
{
  "status": "success",
  "task_id": "cluster_xyz789",
  "message": "聚類分析已啟動,共 120 筆工單"
}
```

---

#### 4.1.4 系統配置管理 (config_routes.py)

| Method | Endpoint | 功能 | Request | Response |
|--------|----------|------|---------|----------|
| GET | `/api/config/weight` | 讀取權重配置 | - | `{keyword: 0.2, ...}` |
| PUT | `/api/config/weight` | 更新權重配置 | `{keyword: 0.3, ...}` | `{status}` (驗證總和=1.0) |
| GET | `/api/config/prompt/{type}` | 讀取提示詞 | - | `{prompt: "..."}` |
| PUT | `/api/config/prompt/{type}` | 更新提示詞 | `{prompt: "..."}` | `{status}` |
| GET | `/api/config/field-priority` | 讀取欄位優先順序 | - | `{summary_priority: [...]}` |
| PUT | `/api/config/field-priority` | 更新欄位優先順序 | `{summary_priority: [...]}` | `{status}` |
| GET | `/api/config/sync-path` | 讀取同步路徑 | - | `{path: "..."}` |
| PUT | `/api/config/sync-path` | 更新同步路徑 | `{path: "..."}` | `{status}` (驗證可寫入) |

**範例: 更新權重配置** (已釐清: 雙重驗證)
```http
PUT /api/config/weight HTTP/1.1
Content-Type: application/json

{
  "keyword": 0.3,
  "multi_user": 0.1,
  "recurrence": 0.15,
  "resolution_score": 0.15,
  "actionability": 0.3
}

---
Response (成功):
{
  "status": "success",
  "message": "權重配置已更新,下次分析生效"
}

---
Response (失敗):
{
  "status": "error",
  "error": {
    "code": "WEIGHT_VALIDATION_FAILED",
    "message": "權重總和必須等於 1.0",
    "details": {"total": 1.05}
  }
}
```

---

#### 4.1.5 歷史記錄 (history_routes.py)

| Method | Endpoint | 功能 | Request | Response |
|--------|----------|------|---------|----------|
| GET | `/api/history` | 列出分析歷史 | `?page=1&size=20` | `{files, total}` |
| GET | `/api/history/result/{file}` | 下載結果Excel | - | `application/vnd.openxmlformats...` |
| DELETE | `/api/history/{file}` | 刪除歷史檔案 | - | `{status}` (需二次確認) |

---

### 4.2 Request/Response 格式標準化

**統一成功回應格式**:
```json
{
  "status": "success",
  "data": { /* 實際資料 */ },
  "meta": {
    "timestamp": "2025-10-30T14:30:52Z",
    "request_id": "req_abc123"
  }
}
```

**統一錯誤回應格式**:
```json
{
  "status": "error",
  "error": {
    "code": "TICKET_UPLOAD_FAILED",
    "message": "檔案格式不正確,僅支援 .xlsx",
    "details": {
      "file_type": "text/csv",
      "allowed_types": ["application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"]
    }
  },
  "meta": {
    "timestamp": "2025-10-30T14:30:52Z",
    "request_id": "req_abc123"
  }
}
```

### 4.3 錯誤碼定義 (統一錯誤回應格式)

| HTTP Status | 錯誤碼 | 說明 | 範例訊息 |
|-------------|--------|------|---------|
| 400 | `INVALID_REQUEST` | 請求參數錯誤 | "缺少必要參數: query" |
| 400 | `FILE_TOO_LARGE` | 檔案超過10MiB限制 | "檔案大小 15MB 超過限制 10MiB" |
| 400 | `UNSUPPORTED_FILE_TYPE` | 檔案格式不支援 | "僅支援 .xlsx 格式" |
| 400 | `DUPLICATE_TICKETS` | 工單重複率≥80% | "重複率 85%,無需重新上傳" |
| 400 | `WEIGHT_VALIDATION_FAILED` | 權重總和 ≠ 1.0 | "權重總和必須等於 1.0" |
| 400 | `TITLE_TOO_LONG` | 會話標題超過100字 | "標題長度 120 字超過限制" |
| 400 | `TITLE_INVALID_CHARS` | 標題包含禁止字元 | "標題不可包含 / \\ : * ? \" < > |" |
| 404 | `SESSION_NOT_FOUND` | 會話不存在 | "會話 session_abc123 不存在" |
| 404 | `FILE_NOT_FOUND` | 檔案不存在 | "檔案 20251030_143052 不存在" |
| 409 | `KB_BUILDING_IN_PROGRESS` | 知識庫正在建構中 | "知識庫同步中,請稍後再試" |
| 409 | `FILE_LOCKED` | Excel檔案被鎖定 | "檔案已開啟,請關閉後再試" |
| 500 | `AI_SERVICE_UNAVAILABLE` | AI服務不可用 | "Power Automate 與 Ollama 均無回應" |
| 500 | `DATABASE_ERROR` | 資料庫操作失敗 | "SQLite 連接失敗" |
| 500 | `FAISS_INDEX_ERROR` | FAISS索引錯誤 | "向量檢索失敗,請重建知識庫" |

### 4.4 API 版本控制策略

**Phase 1-2**: 無版本控制
- 理由: 內部工具,無需複雜版本管理
- URL格式: `/api/chat/query` (無版本號)

**Phase 3 (可選)**: 引入版本控制
- URL格式: `/api/v1/chat/query`, `/api/v2/chat/query`
- 當 API 有 **Breaking Changes** 時才引入新版本
- 同時維護 v1 與 v2,逐步遷移

---

## 5. 核心流程設計

### 5.1 工單上傳流程

**序列圖 (文字描述)**:
```
User → upload_routes → ticket_service → risk_service → ticket_repo → SQLite
                     ↓                  ↓
                   ai_utils         config_repo
                     ↓                  ↓
              Power Automate      WeightConfig.json
```

**詳細步驟**:
```python
# 1. 使用者上傳檔案
POST /api/upload (tickets.xlsx, 5MB)

# 2. upload_routes.py 驗證檔案
- 檢查檔案大小 ≤ 10MiB (10485760 bytes,已釐清)
- 檢查檔案格式 = .xlsx
- 儲存至 uploads/ 目錄

# 3. ticket_service.process_uploaded_file()
# 3.1 Excel讀取 (使用欄位優先順序)
from repositories import ConfigRepository
field_priority = config_repo.get_field_priority()
# summary_priority: ["Short description", "Description"]
# solution_priority: ["Resolution notes", "Worknotes"]

# 3.2 讀取工單資料
import win32com.client  # 或 openpyxl (Phase3跨平台)
excel = win32com.client.Dispatch("Excel.Application")
workbook = excel.Workbooks.Open(file_path)
worksheet = workbook.Sheets(1)

tickets = []
for row in worksheet.UsedRange.Rows[2:]:  # 跳過標題列
    ticket = {
        "id": row.Cells(1).Value,
        "problem": row.Cells(col_index_by_priority).Value,  # 使用優先順序
        "solution": row.Cells(col_index_by_priority).Value,
        "configurationItem": row.Cells(...).Value,
        # ...
    }
    tickets.append(ticket)

# 3.3 檢查重複 (重複率≥80%判定為重複,已釐清)
duplicate_rate = ticket_service.check_duplicate_tickets([t["id"] for t in tickets])
if duplicate_rate >= 0.8:
    return {"status": "error", "error": {"code": "DUPLICATE_TICKETS", ...}}

# 3.4 批次AI分析 (並發50,已釐清)
from utils import ai_utils
results = []
for batch in chunked(tickets, batch_size=50):  # PA_MAX_CONCURRENCY=50
    # 問題摘要提取
    summaries = ai_utils.batch_summarize(
        [t["problem"] for t in batch],
        prompt=config_repo.get_prompt("ai_summary")
    )

    # 解決方案提取 + 可操作性驗證 (AI語意相似度0.5,已釐清)
    solutions = []
    for t in batch:
        solution = ai_utils.extract_solution(t["solution"])
        is_actionable = ai_utils.check_actionability(solution)  # 與25個樣板比對
        if not is_actionable:
            solution = "無有效解決方案"
        solutions.append(solution)

    # 風險評分 (呼叫 risk_service)
    for i, ticket in enumerate(batch):
        ticket["aiSummary"] = summaries[i]
        ticket["aiSolution"] = solutions[i]

        risk_score = risk_service.calculate_risk_score(ticket)
        ticket["impactScore"] = risk_score.impact_score
        ticket["riskLevel"] = risk_score.risk_level

        results.append(ticket)

# 3.5 儲存到 SQLite
for ticket in results:
    ticket_repo.save_ticket(ticket)

# 3.6 產生Excel結果檔案
output_path = f"excel_result_Unclustered/{file_id}_Analyzed.xlsx"
generate_excel_output(tickets=results, output_path=output_path)

# 4. 回傳結果
return {
    "status": "success",
    "file_id": file_id,
    "total_tickets": len(results),
    "high_risk_count": sum(1 for t in results if t["riskLevel"] == "高風險")
}
```

**錯誤處理**:
```python
try:
    # ... 主流程 ...
except FileNotFoundError:
    return {"status": "error", "error": {"code": "FILE_NOT_FOUND", ...}}, 404
except FileSizeExceeded:
    return {"status": "error", "error": {"code": "FILE_TOO_LARGE", ...}}, 400
except AIServiceUnavailable:
    # Power Automate 失敗,自動 fallback Ollama
    logger.warning("Power Automate unavailable, using Ollama fallback")
    results = ai_utils.batch_summarize_with_ollama(...)
except Exception as e:
    logger.error(f"Unexpected error: {e}", exc_info=True)
    return {"status": "error", "error": {"code": "INTERNAL_ERROR", ...}}, 500
```

**邊界條件**:
- Excel 無資料列 → 回傳 `INVALID_REQUEST: "檔案無有效資料"`
- Excel 缺少必要欄位 (Number) → 回傳 `INVALID_REQUEST: "缺少必要欄位: Number"`
- 單筆處理超過 5 秒 (已釐清) → 記錄 warning log,繼續處理
- Power Automate 與 Ollama 均失敗 → 回傳 `AI_SERVICE_UNAVAILABLE`

---

### 5.2 RAG 查詢流程

**序列圖 (文字描述)**:
```
User → chat_routes → rag_service → gptChat.py (Orchestrator)
                                      ↓
                          ┌───────────┴───────────┐
                          ↓                       ↓
                    query_classifier        chat_repo
                          ↓                       ↓
            ┌─────────────┼─────────────┐   load_session()
            ↓             ↓             ↓
      semantic_agent  sql_agent   hybrid_agent
            ↓             ↓             ↓
      FAISS search   SQL query    Multi-step
            ↓             ↓             ↓
      Cross-Encoder  Pandas filter   Synthesis
            ↓             ↓             ↓
            └─────────────┴─────────────┘
                          ↓
                    Result synthesis
                          ↓
                    chat_repo.save()
                          ↓
                    Response to user
```

**詳細步驟**:
```python
# 1. 使用者提問
POST /api/chat/query
{
  "query": "過去一個月 Teams 登入問題有多少筆?",
  "session_id": "session_abc123"
}

# 2. chat_routes.py 接收請求
from services import RAGService
response = rag_service.query(
    user_query=request.json["query"],
    session_id=request.json.get("session_id")
)

# 3. rag_service.query()
# 3.1 載入對話歷史 (最多10輪,已釐清)
session = chat_repo.load_session(session_id)
history = session.history[-10:]  # 取最近10輪

# 3.2 呼叫 gptChat.py 多代理編排
from gptChat import chat_with_agents
result = chat_with_agents(
    user_query=query,
    chat_history=history
)

# gptChat.py 內部流程:
# Step 1: Query Classifier 判斷查詢類型
classifier_agent = QueryClassifierAgent()
query_type = classifier_agent.classify(query)
# 可能結果: "sql", "semantic", "hybrid", "followup"

# Step 2: 根據類型分派
if query_type == "sql":
    # SQL Agent: 自然語言 → SQL
    sql_agent = SQLAgent()
    sql_query = sql_agent.generate_sql(query)  # "SELECT COUNT(*) FROM metadata WHERE ..."

    # 執行SQL (最多重試5次,所有錯誤類型均重試,已釐清)
    results = execute_sql_with_retry(sql_query, max_retries=5)

    # LLM合成答案
    answer = sql_agent.synthesize_answer(query, results)

elif query_type == "semantic":
    # Semantic Agent: 向量檢索
    semantic_agent = SemanticAgent()

    # Top-k動態調整 (已釐清)
    # 具體查詢:30, 模糊查詢:40, 摘要查詢:50
    top_k = semantic_agent.determine_top_k(query)  # AI Builder判斷

    # FAISS檢索
    from repositories import FAISSRepository
    candidates = faiss_repo.search(query, top_k=top_k)

    # Cross-Encoder重排序 (已釐清: ms-marco-MiniLM-L-6-v2)
    from sentence_transformers import CrossEncoder
    cross_encoder = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
    pairs = [[query, c["text"]] for c in candidates]
    scores = cross_encoder.predict(pairs)

    # 取前5筆作為最終結果
    top_candidates = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)[:5]

    # LLM合成答案 (Power Automate + Ollama fallback)
    answer = semantic_agent.synthesize_answer(query, top_candidates)

elif query_type == "hybrid":
    # Hybrid Agent: 多步驟查詢
    hybrid_agent = HybridAgent()

    # 規劃查詢步驟 (JSON)
    plan = hybrid_agent.plan_query(query)
    # {"steps": [
    #   {"type": "sql", "query": "SELECT id FROM metadata WHERE opened > '2025-09-30'"},
    #   {"type": "semantic", "query": "Teams 登入問題解決方案", "filter_ids": "${step1.ids}"}
    # ]}

    # 依序執行
    results = hybrid_agent.execute_plan(plan)
    answer = hybrid_agent.synthesize_answer(query, results)

elif query_type == "followup":
    # Followup Agent: 使用對話歷史精煉查詢
    followup_agent = FollowupAgent()
    refined_query = followup_agent.refine_query(query, history)
    # 例: "它們" → "Teams 登入問題" (從歷史推斷)

    # 重新分類並執行
    # ...

# 3.3 儲存對話記錄
chat_repo.save_message(
    session_id=session_id,
    role="user",
    content=query
)
chat_repo.save_message(
    session_id=session_id,
    role="assistant",
    content=answer
)

# 4. 回傳結果
return {
    "status": "success",
    "answer": answer,
    "sources": top_candidates,  # 參考來源
    "agent_type": query_type,
    "response_time_ms": 3200
}
```

**錯誤處理**:
```python
# gptChat.py 內部錯誤處理
try:
    result = chat_with_agents(query, history)
except FAISSIndexNotFound:
    return {"error": {"code": "FAISS_INDEX_ERROR", "message": "請先建構知識庫"}}
except SQLExecutionError as e:
    # SQL重試5次後仍失敗
    logger.error(f"SQL execution failed: {e}")
    return {"error": {"code": "SQL_EXECUTION_FAILED", "message": "查詢失敗,請檢查資料庫"}}
except AIServiceUnavailable:
    # Power Automate與Ollama均失敗
    return {"error": {"code": "AI_SERVICE_UNAVAILABLE", "message": "AI服務暫時不可用"}}
```

**邊界條件**:
- 知識庫為空 (0筆資料) → Semantic Agent 回傳 "知識庫無資料,請先上傳工單"
- 查詢超過 10 秒 (已釐清:僅AI推理時間) → 記錄 warning,但不中斷
- 對話歷史超過 10 輪 → 自動截斷,僅保留最近 10 輪
- FAISS 檢索回傳 0 筆 → LLM 回答 "找不到相關工單"
- SQL生成錯誤語法 → 重試最多 5 次,仍失敗則回傳錯誤

**效能目標** (已釐清):
- 端到端回應時間 <10 秒 (僅AI推理時間,不含FAISS檢索)
- FAISS 檢索 1000 筆 <100ms
- Cross-Encoder 重排序 50 筆 <500ms

---

### 5.3 知識庫同步流程

**序列圖 (文字描述)**:
```
User → kb_routes → kb_service → build_kb.py
                                    ↓
                              Check lock
                                    ↓
                              Backup SQLite (僅保留最近1個,已釐清)
                                    ↓
                    ┌───────────────┴───────────────┐
                    ↓                               ↓
              Excel → SQLite                  SQLite → FAISS
              (增量更新)                       (全量重建)
                    ↓                               ↓
              判斷 analysisTime                向量化 (all-MiniLM-L6-v2)
                    ↓                               ↓
              僅插入新資料                      IndexFlatL2 + IndexIDMap
                    ↓                               ↓
                    └───────────────┬───────────────┘
                                    ↓
                              產生 kb_metadata.json
                                    ↓
                              Release lock
```

**詳細步驟**:
```python
# 1. 使用者觸發同步
POST /api/kb/sync

# 2. kb_routes.py 檢查鎖定狀態
if os.path.exists('kb_building.lock'):
    return {"status": "error", "error": {"code": "KB_BUILDING_IN_PROGRESS", ...}}, 409

# 3. kb_service.sync_knowledge_base()
# 3.1 建立鎖定檔案
with open('kb_building.lock', 'w') as f:
    f.write(str(os.getpid()))

try:
    # 3.2 備份 SQLite (僅保留最近1個,已釐清)
    backup_path = f"backup/resultDB_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"

    # 刪除舊備份 (build_kb.py:134-137)
    for old_backup in glob.glob("backup/resultDB_*.db"):
        if old_backup != backup_path:
            os.remove(old_backup)

    shutil.copy2('resultDB.db', backup_path)

    # 3.3 關閉 Excel 檔案 (避免鎖定)
    from utils import excel_utils
    excel_utils.close_excel_if_open(sync_path)

    # 3.4 Excel → SQLite (增量更新,已釐清)
    import pandas as pd
    df = pd.read_excel(sync_path)

    conn = sqlite3.connect('resultDB.db')
    cursor = conn.cursor()

    # 取得 SQLite 中最新的 analysisTime
    cursor.execute("SELECT MAX(analysisTime) FROM metadata")
    last_sync_time = cursor.fetchone()[0] or '1970-01-01T00:00:00Z'

    # 僅插入新資料
    new_records = df[df['Analysis Time'] > last_sync_time]
    for _, row in new_records.iterrows():
        # text 欄位合併策略 (已釐清)
        text = row['Description'] if pd.notna(row['Description']) else row['Short description']

        cursor.execute("""
            INSERT OR REPLACE INTO metadata (id, text, subcategory, configurationItem, ...)
            VALUES (?, ?, ?, ?, ...)
        """, (row['Number'], text, row['Subcategory'], row['Configuration item'], ...))

    conn.commit()
    conn.close()

    logger.info(f"Inserted {len(new_records)} new records into SQLite")

    # 3.5 SQLite → FAISS (全量重建,已釐清)
    conn = sqlite3.connect('resultDB.db')
    cursor = conn.cursor()
    cursor.execute("SELECT id, text, subcategory, configurationItem, ... FROM metadata")
    all_records = cursor.fetchall()
    conn.close()

    # 向量化 (all-MiniLM-L6-v2, 384維)
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

    texts = [rec[1] for rec in all_records]  # text欄位
    embeddings = model.encode(texts, show_progress_bar=True)

    # 建構 FAISS 索引
    import faiss
    dimension = 384
    index = faiss.IndexFlatL2(dimension)
    index_with_ids = faiss.IndexIDMap(index)

    # ID映射 (SHA-256 hash)
    ids = np.array([id_to_int64(rec[0]) for rec in all_records], dtype='int64')
    index_with_ids.add_with_ids(embeddings, ids)

    # 儲存索引
    faiss.write_index(index_with_ids, 'kb_index.faiss')

    # 3.6 產生 metadata.json
    metadata = []
    for rec in all_records:
        metadata.append({
            "id": rec[0],
            "text": rec[1],
            "subcategory": rec[2],
            "configurationItem": rec[3],
            # ...
        })

    with open('kb_metadata.json', 'w', encoding='utf-8') as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    logger.info(f"FAISS index built with {len(all_records)} records")

finally:
    # 3.7 移除鎖定檔案
    if os.path.exists('kb_building.lock'):
        os.remove('kb_building.lock')

# 4. 回傳結果
return {
    "status": "success",
    "records_added": len(new_records),
    "total_records": len(all_records),
    "index_size_mb": os.path.getsize('kb_index.faiss') / (1024 * 1024)
}
```

**錯誤處理**:
```python
try:
    # ... 主流程 ...
except FileNotFoundError:
    return {"error": {"code": "FILE_NOT_FOUND", "message": "同步路徑的Excel不存在"}}
except PermissionError:
    return {"error": {"code": "FILE_LOCKED", "message": "Excel檔案被鎖定,請關閉後再試"}}
except sqlite3.DatabaseError as e:
    # 還原備份
    shutil.copy2(backup_path, 'resultDB.db')
    logger.error(f"SQLite error, restored from backup: {e}")
    return {"error": {"code": "DATABASE_ERROR", "message": "資料庫操作失敗,已還原備份"}}
except Exception as e:
    # 嚴重錯誤,移除鎖定檔案
    if os.path.exists('kb_building.lock'):
        os.remove('kb_building.lock')
    logger.error(f"KB sync failed: {e}", exc_info=True)
    return {"error": {"code": "KB_SYNC_FAILED", "message": str(e)}}
```

**邊界條件**:
- Excel 檔案大小 >100MB → 記錄 warning,但繼續處理
- SQLite 資料庫已有 10K+ 筆 → FAISS 重建時間約 1-2 分鐘
- 模型變更 (例: 384維 → 768維,已釐清) → 必須完整重建 FAISS 索引
- 備份磁碟空間不足 → 回傳錯誤,中止同步

**效能目標** (需驗證):
- 1000 筆工單同步時間 <1 分鐘
- FAISS 索引重建 1000 筆 <30 秒

---

### 5.4 聚類分析流程

**序列圖 (文字描述)**:
```
User → cluster_routes → cluster_service
                            ↓
                     Load tickets from SQLite
                            ↓
              ┌─────────────┴─────────────┐
              ↓                           ↓
        Rule-based clustering       (可選) KMeans/HDBSCAN
        (configurationItem + aiCategory)
              ↓                           ↓
        Group by key                 Vectorize + Cluster
              ↓                           ↓
              └─────────────┬─────────────┘
                            ↓
                  AI生成群集名稱 (限制30字+省略號,已釐清)
                            ↓
                  產生Excel報表 (2色交替上色,已釐清)
                            ↓
                  儲存至 excel_result_Clustered/
```

**詳細步驟**:
```python
# 1. 使用者觸發聚類
POST /api/cluster/analyze
{
  "method": "rule-based",  # 或 "kmeans", "hdbscan"
  "params": {
    "group_by": ["configurationItem", "aiCategory"]
  }
}

# 2. cluster_routes.py 接收請求
from services import ClusterService
result = cluster_service.perform_clustering(
    method=request.json["method"],
    params=request.json["params"]
)

# 3. cluster_service.perform_clustering()
# 3.1 載入工單資料
tickets = ticket_repo.get_all_tickets()  # 從 SQLite

# 3.2 Rule-based 聚類 (預設方法)
if method == "rule-based":
    # 按 configurationItem + aiCategory 分組
    from itertools import groupby
    tickets_sorted = sorted(tickets, key=lambda t: (t.configurationItem, t.aiCategory))

    clusters = {}
    for key, group in groupby(tickets_sorted, key=lambda t: (t.configurationItem, t.aiCategory)):
        cluster_id = f"{key[0]}_{key[1]}"
        clusters[cluster_id] = list(group)

# 3.3 (可選) KMeans 聚類
elif method == "kmeans":
    # 向量化
    texts = [t.aiSummary for t in tickets]
    embeddings = vector_utils.vectorize(texts)

    # KMeans (K=4,已釐清:用於風險等級,非聚類)
    from sklearn.cluster import KMeans
    kmeans = KMeans(n_clusters=4, random_state=42)
    labels = kmeans.fit_predict(embeddings)

    clusters = {}
    for i, label in enumerate(labels):
        clusters.setdefault(f"cluster_{label}", []).append(tickets[i])

# 3.4 AI 生成群集名稱 (限制30字+省略號,已釐清)
for cluster_id, cluster_tickets in clusters.items():
    # 取前5筆工單的 aiSummary
    sample_summaries = [t.aiSummary for t in cluster_tickets[:5]]

    # 呼叫 AI 生成名稱
    cluster_name = ai_utils.generate_cluster_name(sample_summaries)

    # 截斷至30字
    if len(cluster_name) > 30:
        cluster_name = cluster_name[:30] + "..."

    clusters[cluster_id]["name"] = cluster_name

# 3.5 產生 Excel 報表
for cluster_id, cluster_data in clusters.items():
    cluster_name = cluster_data["name"]
    cluster_tickets = cluster_data["tickets"]

    # 建立 Excel
    output_path = f"excel_result_Clustered/{cluster_name}_Clustered.xlsx"
    workbook = openpyxl.Workbook()
    worksheet = workbook.active

    # 寫入標題列
    headers = ["Number", "Problem", "Solution", "Risk Level", "Analysis Time", ...]
    worksheet.append(headers)

    # 寫入資料 (批次上色,2色交替,已釐清)
    from collections import defaultdict
    batch_colors = defaultdict(int)
    color_index = 0

    # 固定2種顏色 (Analysis.py:611-614)
    fills = [
        PatternFill(start_color='d9ffd9', end_color='d9ffd9', fill_type='solid'),  # 淺綠
        PatternFill(start_color='DAEBFF', end_color='DAEBFF', fill_type='solid'),  # 淺藍
    ]

    last_analysis_time = None
    for ticket in cluster_tickets:
        # 判斷是否切換批次
        if ticket.analysisTime != last_analysis_time:
            color_index = (color_index + 1) % 2
            last_analysis_time = ticket.analysisTime

        # 寫入資料
        row_data = [ticket.id, ticket.problem, ticket.solution, ticket.riskLevel, ticket.analysisTime, ...]
        worksheet.append(row_data)

        # 套用背景色
        for cell in worksheet[worksheet.max_row]:
            cell.fill = fills[color_index]

    # 套用表格格式 (TableStyleMedium9)
    from openpyxl.worksheet.table import Table, TableStyleInfo
    tab = Table(displayName="ClusterTable", ref=f"A1:{chr(65+len(headers))}{worksheet.max_row}")
    style = TableStyleInfo(name="TableStyleMedium9", showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
    tab.tableStyleInfo = style
    worksheet.add_table(tab)

    # 自動調整欄寬 (最大20字元)
    for col in worksheet.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            if len(str(cell.value)) > max_length:
                max_length = len(str(cell.value))
        adjusted_width = min(max_length + 2, 20)
        worksheet.column_dimensions[column].width = adjusted_width

    # 儲存檔案
    workbook.save(output_path)

# 4. 回傳結果
return {
    "status": "success",
    "clusters_count": len(clusters),
    "total_tickets": len(tickets),
    "output_files": [f"{c['name']}_Clustered.xlsx" for c in clusters.values()]
}
```

**錯誤處理**:
```python
try:
    # ... 主流程 ...
except ValueError as e:
    # 例: K-Means 要求至少 4 筆資料
    return {"error": {"code": "INSUFFICIENT_DATA", "message": "資料量不足,無法聚類"}}
except AIServiceUnavailable:
    # AI 生成群集名稱失敗
    logger.warning("AI service unavailable, using default cluster names")
    # 使用預設名稱: "群集1", "群集2"
```

**邊界條件**:
- 工單數量 <4 → 無法執行 KMeans,僅支援 Rule-based
- 群集數量 >100 → 記錄 warning,但繼續處理
- AI 生成名稱失敗 → 使用預設名稱 "configurationItem_aiCategory"
- Excel 檔名包含特殊字元 → 自動替換為底線

---

## 6. RAG 多代理系統設計

### 6.1 Query Classifier 分類邏輯優化

**當前實作** (query_classifier_agent.py):
```python
def classify_query(user_query: str, chat_history: List[Dict]) -> str:
    """
    使用 Power Automate AI Builder 分類查詢類型
    可能回傳: "sql", "semantic", "hybrid", "followup"
    """
    prompt = f"""
    你是查詢分類專家,判斷使用者查詢應該使用哪種Agent處理:

    - SQL: 需要數值統計、計數、時間範圍篩選 (例: "過去一週有多少筆?", "Teams問題數量")
    - Semantic: 需要語意搜尋、相關工單檢索 (例: "Teams登入問題的解決方案", "類似的故障案例")
    - Hybrid: 需要多步驟查詢 (先篩選再搜尋,例: "找出高風險的Teams問題並列出解決方案")
    - Followup: 追問前一個問題 (例: "它們的解決方案是什麼?", "更多細節")

    使用者查詢: {user_query}
    對話歷史: {chat_history[-3:]}  # 僅用最近3輪

    請回傳JSON格式: {{"query_type": "sql|semantic|hybrid|followup", "reasoning": "..."}}
    """

    response = ai_utils.call_power_automate(prompt)
    result = json.loads(response)
    return result["query_type"]
```

**優化方向** (Phase 2):
1. **新增規則優先判斷** (減少 LLM 呼叫):
```python
def classify_query_optimized(user_query: str, chat_history: List[Dict]) -> str:
    # 規則1: 包含數值關鍵字 → 優先SQL
    sql_keywords = ["多少", "幾筆", "數量", "統計", "總共", "COUNT", "SUM"]
    if any(kw in user_query for kw in sql_keywords):
        return "sql"

    # 規則2: 包含時間關鍵字 → 優先SQL
    time_keywords = ["過去", "最近", "上週", "本月", "今年", "時間範圍"]
    if any(kw in user_query for kw in time_keywords):
        return "sql"

    # 規則3: 包含代詞且有歷史 → Followup
    pronouns = ["它們", "這些", "那個", "上述", "剛才"]
    if any(p in user_query for p in pronouns) and len(chat_history) > 0:
        return "followup"

    # 規則4: 其餘情況呼叫 LLM 判斷
    return classify_with_llm(user_query, chat_history)
```

2. **新增置信度閾值**:
```python
{
  "query_type": "sql",
  "confidence": 0.92,  # ≥0.9 才採用,否則降級為 semantic
  "reasoning": "..."
}
```

3. **快取常見查詢分類** (Phase 3):
```python
# 語意快取相似查詢的分類結果
cache_key = semantic_hash(user_query)
if cache_key in query_type_cache:
    return query_type_cache[cache_key]
```

### 6.2 四類 Agent 的協作機制

**Agent 協作流程**:
```
User Query → QueryClassifier
                ↓
    ┌───────────┼───────────┬───────────┐
    ↓           ↓           ↓           ↓
SQLAgent  SemanticAgent HybridAgent FollowupAgent
    ↓           ↓           ↓           ↓
Execute SQL  FAISS Search Multi-step  Refine Query
    ↓           ↓           ↓           ↓
Pandas Filter Cross-Encoder Execute Plan Re-classify
    ↓           ↓           ↓           ↓
    └───────────┴───────────┴───────────┘
                ↓
          Result Synthesis
                ↓
          Answer to User
```

**Agent 1: SQL Agent** (sql_agent.py)
```python
class SQLAgent:
    def generate_sql(self, user_query: str) -> str:
        """
        使用 LLM 生成 SQL 查詢
        限制: 僅允許 SELECT,禁止 DROP/DELETE/UPDATE (安全性)
        """
        prompt = f"""
        將自然語言轉換為SQLite查詢:

        資料庫Schema:
        CREATE TABLE metadata (
            id INTEGER PRIMARY KEY,
            text TEXT,
            subcategory TEXT,
            configurationItem TEXT,
            opened TEXT,
            analysisTime TEXT
        );

        使用者查詢: {user_query}

        規則:
        - 僅產生 SELECT 語句
        - 使用 SQLite 語法
        - opened 與 analysisTime 為 ISO8601 格式

        請回傳JSON格式: {{"sql": "SELECT ...", "explanation": "..."}}
        """

        response = ai_utils.call_power_automate(prompt)
        result = json.loads(response)
        return result["sql"]

    def execute_with_retry(self, sql_query: str, max_retries: int = 5) -> List[Dict]:
        """
        執行SQL查詢 (所有錯誤類型均重試,已釐清)
        """
        for attempt in range(max_retries):
            try:
                conn = sqlite3.connect('resultDB.db')
                cursor = conn.cursor()

                # 安全檢查
                if any(kw in sql_query.upper() for kw in ["DROP", "DELETE", "UPDATE", "INSERT"]):
                    raise ValueError("禁止的SQL操作")

                cursor.execute(sql_query)
                results = cursor.fetchall()
                conn.close()
                return results

            except sqlite3.Error as e:
                logger.warning(f"SQL execution failed (attempt {attempt+1}/{max_retries}): {e}")
                if attempt == max_retries - 1:
                    raise
                # 重新生成 SQL
                sql_query = self.generate_sql_with_error_feedback(sql_query, str(e))
```

**Agent 2: Semantic Agent** (semantic_agent.py)
```python
class SemanticAgent:
    def determine_top_k(self, user_query: str) -> int:
        """
        動態調整 top-k (已釐清)
        - 具體查詢 (例: "INC40125246"): 30
        - 模糊查詢 (例: "Teams問題"): 40
        - 摘要查詢 (例: "所有登入問題"): 50
        """
        prompt = f"""
        判斷查詢的具體程度:
        - 具體: 指定特定工單/關鍵字
        - 模糊: 一般性問題描述
        - 摘要: 需要廣泛檢索

        使用者查詢: {user_query}

        請回傳JSON: {{"specificity": "specific|vague|summary", "top_k": 30|40|50}}
        """

        response = ai_utils.call_power_automate(prompt)
        result = json.loads(response)
        return result["top_k"]

    def search_and_rerank(self, user_query: str, top_k: int) -> List[Dict]:
        """
        FAISS 檢索 + Cross-Encoder 重排序
        """
        # Step 1: FAISS 檢索
        from repositories import FAISSRepository
        candidates = faiss_repo.search(user_query, top_k=top_k)

        # Step 2: Cross-Encoder 重排序 (已釐清: ms-marco-MiniLM-L-6-v2)
        from sentence_transformers import CrossEncoder
        cross_encoder = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')

        pairs = [[user_query, c["text"]] for c in candidates]
        scores = cross_encoder.predict(pairs)

        # Step 3: 排序並取前5筆
        ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)[:5]

        return [{"doc": r[0], "score": float(r[1])} for r in ranked]
```

**Agent 3: Hybrid Agent** (hybridquery_agent.py)
```python
class HybridAgent:
    def plan_query(self, user_query: str) -> Dict:
        """
        規劃多步驟查詢
        """
        prompt = f"""
        將複雜查詢拆解為多個步驟:

        使用者查詢: {user_query}

        可用步驟:
        - sql: 執行SQL查詢
        - semantic: FAISS語意搜尋
        - filter: 根據前一步結果篩選

        請回傳JSON格式:
        {{
          "steps": [
            {{"type": "sql", "query": "...", "output_var": "step1_ids"}},
            {{"type": "semantic", "query": "...", "filter_ids": "$step1_ids"}},
          ]
        }}
        """

        response = ai_utils.call_power_automate(prompt)
        return json.loads(response)

    def execute_plan(self, plan: Dict) -> Dict:
        """
        依序執行查詢計畫
        """
        context = {}
        for step in plan["steps"]:
            if step["type"] == "sql":
                sql_agent = SQLAgent()
                results = sql_agent.execute(step["query"])
                context[step["output_var"]] = results

            elif step["type"] == "semantic":
                semantic_agent = SemanticAgent()
                # 使用前一步的 ID 列表篩選
                filter_ids = context.get(step.get("filter_ids", "").strip("$"), [])
                results = semantic_agent.search_with_filter(step["query"], filter_ids)
                context[step["output_var"]] = results

        return context
```

**Agent 4: Followup Agent** (followup_agent.py)
```python
class FollowupAgent:
    def refine_query(self, user_query: str, chat_history: List[Dict]) -> str:
        """
        使用對話歷史精煉查詢
        """
        # 取最近3輪對話
        recent_history = chat_history[-3:]

        prompt = f"""
        根據對話歷史,將追問轉換為完整查詢:

        對話歷史:
        {json.dumps(recent_history, ensure_ascii=False, indent=2)}

        使用者追問: {user_query}

        請將代詞替換為具體實體,回傳完整查詢:
        {{"refined_query": "..."}}
        """

        response = ai_utils.call_power_automate(prompt)
        result = json.loads(response)
        return result["refined_query"]
```

### 6.3 Context 管理 (對話歷史最多 10 輪,已釐清)

```python
class ChatRepository:
    def load_session(self, session_id: str) -> ChatSession:
        """
        載入對話會話 (最多10輪,已釐清)
        """
        with open(f"chat_history/{session_id}.json", 'r') as f:
            data = json.load(f)

        # 僅取最近10輪
        history = data["history"][-10:]

        return ChatSession(
            session_id=session_id,
            title=data["title"],
            history=history
        )
```

**Context 壓縮策略** (Phase 3 可選):
```python
def compress_context(history: List[Dict]) -> List[Dict]:
    """
    壓縮對話歷史 (保留關鍵資訊)
    """
    compressed = []
    for msg in history:
        if msg["role"] == "user":
            # 保留使用者查詢
            compressed.append(msg)
        elif msg["role"] == "assistant":
            # 僅保留前100字
            compressed.append({
                "role": "assistant",
                "content": msg["content"][:100] + "..." if len(msg["content"]) > 100 else msg["content"]
            })
    return compressed
```

### 6.4 LLM Fallback Chain 設計 (已釐清)

**Fallback 順序** (commit b94bfcc):
1. Power Automate AI Builder (主要服務,50並發)
2. Ollama llama3.2 (本地 fallback,優先)
3. Ollama deepseek-coder-v2
4. Ollama command-r7b
5. Ollama phi3
6. Ollama orca2 (最後手段)

**實作** (gpt_utils.py):
```python
def call_llm_with_fallback(prompt: str) -> str:
    """
    LLM Fallback Chain
    """
    # 1. Power Automate
    try:
        response = requests.post(POWERAUTOMATE_URL, json={"prompt": prompt}, timeout=10)
        if response.status_code == 200:
            return response.json()["result"]
    except Exception as e:
        logger.warning(f"Power Automate failed: {e}")

    # 2-6. Ollama fallback
    ollama_models = ["llama3.2", "deepseek-coder-v2", "command-r7b", "phi3", "orca2"]
    for model in ollama_models:
        try:
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={"model": model, "prompt": prompt, "stream": False},
                timeout=30
            )
            if response.status_code == 200:
                logger.info(f"Fallback to Ollama {model} succeeded")
                return response.json()["response"]
        except Exception as e:
            logger.warning(f"Ollama {model} failed: {e}")
            continue

    # 全部失敗
    raise AIServiceUnavailable("All LLM services unavailable")
```

### 6.5 Semantic Caching 策略 (已釐清)

**當前實作** (gpt_utils.py):
```python
CACHE_DIR = "cache/"
CACHE_THRESHOLD = 0.92  # 語意相似度閾值
MAX_CACHE_ENTRIES = 3000  # 單檔案限制

def get_cached_response(prompt: str) -> Optional[str]:
    """
    檢查語意快取 (相似度≥0.92)
    """
    # 載入快取檔案
    cache_files = glob.glob(f"{CACHE_DIR}/semantic_cache_*.json")
    if not cache_files:
        return None

    # 讀取最新快取
    with open(cache_files[-1], 'r') as f:
        cache = json.load(f)

    # 計算語意相似度
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')

    query_embedding = model.encode(prompt)
    for entry in cache:
        cached_embedding = np.array(entry["embedding"])
        similarity = cosine_similarity([query_embedding], [cached_embedding])[0][0]

        if similarity >= CACHE_THRESHOLD:
            logger.info(f"Cache hit (similarity: {similarity:.3f})")
            return entry["response"]

    return None

def save_to_cache(prompt: str, response: str):
    """
    儲存至快取 (自動清空於啟動時,已釐清)
    """
    # ... (當前實作保持不變)
```

**啟動時清空快取** (Analysis.py:121-135,已釐清):
```python
# Analysis.py 啟動邏輯
if os.path.exists(CACHE_DIR):
    for file in os.listdir(CACHE_DIR):
        if file.endswith('.json'):
            os.remove(os.path.join(CACHE_DIR, file))
    logger.info("Semantic cache cleared on startup")
```

**設計理由**: 避免快取累積過時資料,每次啟動重新建立

---

## 7. 風險評分系統設計

### 7.1 評分公式 (已釐清)

**核心公式**:
```
impactScore = severityScore × w1 + frequencyScore × w2
```

其中:
- **severityScore**: 嚴重程度評分 (0-100)
  - 關鍵字匹配 (20分): 高風險關鍵字 "fire", "electrical", "safety" 等
  - 語意相似度 (80分): 與高風險詞庫比對,閾值 0.7 (已釐清,固定不可調整)

- **frequencyScore**: 頻率/影響評分 (0-100)
  - 重複率 (50分): 相同 problem 出現次數
  - 多使用者影響 (50分): 是否涉及多人/多部門

**權重配置** (WeightConfig.json):
```json
{
  "keyword": 0.2,           // 關鍵字權重
  "multi_user": 0.15,       // 多使用者影響權重
  "recurrence": 0.15,       // 重複率權重
  "resolution_score": 0.15, // 解決方案評分權重
  "actionability": 0.3      // 可操作性權重
}
```

**驗證規則** (已釐清):
- 權重總和必須 = 1.0 (容差 1e-6)
- 雙重驗證: 前端即時驗證 + 後端 API 驗證

### 7.2 動態聚類 vs 固定門檻的切換邏輯 (已釐清)

**判斷條件** (SmartScoring.py):
```python
def determine_risk_level(scores: List[float]) -> List[str]:
    """
    決定風險等級策略 (已釐清)
    """
    # 條件檢查 (三者必須同時滿足)
    condition_1 = len(scores) >= 4           # 資料量 ≥ 4
    condition_2 = (max(scores) - min(scores)) > 5.0  # 範圍 > 5.0
    condition_3 = np.std(scores) > 3.0       # 標準差 > 3.0

    if condition_1 and condition_2 and condition_3:
        # 使用動態聚類 (KMeans K=4)
        return kmeans_clustering(scores)
    else:
        # 使用固定門檻
        return fixed_threshold_classification(scores)

def kmeans_clustering(scores: List[float]) -> List[str]:
    """
    KMeans 動態聚類 (K=4,對應4個風險等級)
    """
    from sklearn.cluster import KMeans

    X = np.array(scores).reshape(-1, 1)
    kmeans = KMeans(n_clusters=4, random_state=42)
    labels = kmeans.fit_predict(X)

    # 依群集中心點排序,分配風險等級
    centers = kmeans.cluster_centers_.flatten()
    center_order = np.argsort(centers)  # [0,1,2,3] → [忽略,低,中,高]

    level_mapping = {
        center_order[0]: "忽略",
        center_order[1]: "低風險",
        center_order[2]: "中風險",
        center_order[3]: "高風險"
    }

    return [level_mapping[label] for label in labels]

def fixed_threshold_classification(scores: List[float]) -> List[str]:
    """
    固定門檻分類 (已釐清,左閉右開)
    """
    levels = []
    for score in scores:
        if 70 <= score <= 100:       # [70, 100] 閉區間
            levels.append("高風險")
        elif 50 <= score < 70:        # [50, 70) 左閉右開
            levels.append("中風險")
        elif 30 <= score < 50:        # [30, 50) 左閉右開
            levels.append("低風險")
        else:                          # [0, 30) 左閉右開
            levels.append("忽略")
    return levels
```

**設計理由**:
- **動態聚類**: 資料分佈廣且變異大時,自動調整門檻
- **固定門檻**: 資料量少或分佈集中時,使用業務定義的固定門檻

### 7.3 權重配置管理 (動態調整,已釐清)

**ConfigRepository**:
```python
class ConfigRepository:
    def get_weight_config(self) -> WeightConfiguration:
        """讀取權重配置"""
        with open('StorageAddress/WeightConfig.json', 'r') as f:
            data = json.load(f)
        return WeightConfiguration(**data)

    def save_weight_config(self, config: WeightConfiguration) -> bool:
        """
        儲存權重配置 (雙重驗證,已釐清)
        """
        # 後端驗證
        total = sum(config.values())
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"權重總和必須等於 1.0,當前: {total}")

        # 儲存 (注意:各配置獨立儲存,不保證原子性,已釐清)
        with open('StorageAddress/WeightConfig.json', 'w') as f:
            json.dump(config.__dict__, f, indent=2)

        return True
```

**前端驗證** (JavaScript):
```javascript
// static/js/config.js
function validateWeights() {
    const weights = {
        keyword: parseFloat($('#weight_keyword').val()),
        multi_user: parseFloat($('#weight_multi_user').val()),
        recurrence: parseFloat($('#weight_recurrence').val()),
        resolution_score: parseFloat($('#weight_resolution_score').val()),
        actionability: parseFloat($('#weight_actionability').val())
    };

    const total = Object.values(weights).reduce((a, b) => a + b, 0);

    if (Math.abs(total - 1.0) > 0.0001) {
        $('#weight_warning').text(`權重總和必須等於 1.0 (當前: ${total.toFixed(4)})`);
        $('#save_button').prop('disabled', true);
        return false;
    }

    $('#weight_warning').text('');
    $('#save_button').prop('disabled', false);
    return true;
}

// 即時驗證
$('.weight-input').on('input', validateWeights);
```

### 7.4 語意相似度偵測 (已釐清)

**high_risk 詞庫檢測** (SmartScoring.py:137,154,171):
```python
def check_high_risk_keywords(description: str, keyword_list: List[str]) -> int:
    """
    檢查高風險關鍵字 (語意相似度閾值 0.7,固定不可調整)
    """
    from sentence_transformers import SentenceTransformer

    # 使用 paraphrase-MiniLM-L6-v2 (用於風險評分)
    bert_model = SentenceTransformer('paraphrase-MiniLM-L6-v2')

    # 向量化
    desc_embedding = bert_model.encode(description)
    keyword_embeddings = bert_model.encode(keyword_list)

    # 計算 cosine 相似度
    from sklearn.metrics.pairwise import cosine_similarity
    similarities = cosine_similarity([desc_embedding], keyword_embeddings)[0]

    max_score = max(similarities)

    # 硬編碼閾值 0.7 (出現在3處: line 137, 154, 171)
    if max_score > 0.7:
        return 1  # 高風險
    else:
        return 0  # 正常
```

**可操作性驗證** (SmartScoring.py:214-262,已釐清):
```python
def check_solution_actionability(solution: str) -> bool:
    """
    驗證解決方案可操作性 (使用AI語意相似度,閾值0.5)
    """
    # 25個可操作性樣板 (英文)
    actionable_templates = [
        "restart the service",
        "clear the cache",
        "update the software",
        "check the configuration",
        "reset the password",
        # ... 共25個樣板 (SmartScoring.py:219-245)
    ]

    # 使用 BERT 計算相似度
    bert_model = SentenceTransformer('paraphrase-MiniLM-L6-v2')
    solution_embedding = bert_model.encode(solution)
    template_embeddings = bert_model.encode(actionable_templates)

    from sklearn.metrics.pairwise import cosine_similarity
    similarities = cosine_similarity([solution_embedding], template_embeddings)[0]

    max_score = max(similarities)

    # 閾值 0.5 (SmartScoring.py:248-259)
    return max_score >= 0.5
```

**關鍵設計**:
- **無固定黑名單** (已釐清): 不使用硬編碼的無效描述清單
- **AI語意判斷** (已釐清): 使用語意相似度與樣板比對
- **25個英文樣板** (已釐清): 涵蓋常見可操作解決方案類型

---

## 8. 非功能性需求

### 8.1 效能目標 (部分已釐清)

| 指標 | 目標值 | 已釐清 | 備註 |
|------|--------|--------|------|
| **RAG 查詢回應時間** | <10 秒 | ✅ | 僅AI推理時間,不含FAISS檢索 (已釐清) |
| **單筆工單處理時間** | <5 秒 | ✅ | 序列處理,不含批次並行 (已釐清) |
| **100筆工單批次處理** | <2 分鐘 | ⚠️ | 需實際測量 (50並發,已釐清) |
| **FAISS 索引重建** | 1000筆 <1 分鐘 | ⚠️ | 需實際測量 |
| **FAISS 檢索速度** | 1000筆 <100ms | ⚠️ | IndexFlatL2 理論速度 |
| **Cross-Encoder 重排序** | 50筆 <500ms | ⚠️ | ms-marco-MiniLM-L-6-v2 速度 |
| **首次啟動時間** | <10 秒 | ⚠️ | 模型 warmup 時間 |
| **知識庫同步** | 1000筆 <1 分鐘 | ⚠️ | Excel→SQLite→FAISS 全流程 |

**效能瓶頸分析** (需 Phase 2 實測):
```python
# 使用 cProfile 分析效能
import cProfile
import pstats

profiler = cProfile.Profile()
profiler.enable()

# 執行待測試功能
ticket_service.process_uploaded_file(file_path)

profiler.disable()
stats = pstats.Stats(profiler)
stats.sort_stats('cumulative')
stats.print_stats(20)  # 顯示前20個最耗時函數
```

**預期瓶頸**:
1. **LLM 呼叫** (Power Automate 網路延遲 1-3 秒/次)
2. **Embedding 計算** (100筆 × 384維 ≈ 2-5 秒)
3. **Excel 讀寫** (win32com 較慢,可考慮 openpyxl)

### 8.2 可擴展性考量

**工單數量上限評估**:

| 工單數量 | SQLite 效能 | FAISS 索引大小 | 檢索速度 | 建議 |
|---------|------------|---------------|---------|------|
| 1K | ✅ 優異 | ~1.5 MB | <50ms | 當前規模 |
| 10K | ✅ 良好 | ~15 MB | <100ms | 可應付 |
| 100K | ⚠️ 可接受 | ~150 MB | <500ms | 需優化索引 |
| 1M | ❌ 困難 | ~1.5 GB | <2s | 建議遷移 PostgreSQL + Milvus |

**當前系統適用範圍**:
- ✅ 工單數量: 1K-10K (最佳)
- ⚠️ 工單數量: 10K-100K (可接受,需監控效能)
- ❌ 工單數量: >100K (不建議,需重構)

**並發使用者數評估**:

| 同時使用者 | 預期負載 | 系統表現 | 建議 |
|-----------|---------|---------|------|
| 1-5 人 | 輕量 | ✅ 優異 | 當前設計足夠 |
| 5-10 人 | 中等 | ⚠️ 可接受 | 考慮任務佇列 (Phase 3) |
| 10-20 人 | 重度 | ❌ 困難 | 需引入 Celery/RQ |
| >20 人 | 極重 | ❌ 不可行 | 需微服務架構 |

**擴展策略**:
- **Phase 1-2**: 支援 1-10 人並發 (無佇列,直接處理)
- **Phase 3**: 引入任務佇列 (Celery/RQ,支援 10-20 人)
- **未來**: 考慮微服務拆分 (超過 20 人時)

### 8.3 安全性設計

**8.3.1 SQL 注入防護** (已實作):
```python
# 方法1: 參數化查詢 (當前使用)
cursor.execute("SELECT * FROM metadata WHERE id = ?", (ticket_id,))

# 方法2: 禁止危險操作 (sql_agent.py)
FORBIDDEN_KEYWORDS = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE"]

def validate_sql(sql_query: str) -> bool:
    sql_upper = sql_query.upper()
    for keyword in FORBIDDEN_KEYWORDS:
        if keyword in sql_upper:
            raise ValueError(f"禁止的SQL操作: {keyword}")
    return True
```

**8.3.2 檔案上傳安全** (已釐清):
```python
# 檔案格式驗證
ALLOWED_EXTENSIONS = {'xlsx'}

def allowed_file(filename: str) -> bool:
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# 檔案大小限制 (10MiB,已釐清)
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10485760 bytes

# 檔名安全處理
from werkzeug.utils import secure_filename
filename = secure_filename(uploaded_file.filename)
```

**8.3.3 路徑遍歷防護**:
```python
# 防止 ../ 路徑遍歷攻擊
import os

def validate_file_path(file_id: str) -> str:
    # 僅允許英數字與底線
    if not re.match(r'^[a-zA-Z0-9_]+$', file_id):
        raise ValueError("無效的檔案ID")

    # 建構安全路徑
    safe_path = os.path.join('uploads', f"{file_id}.xlsx")

    # 確保路徑在 uploads/ 目錄內
    if not os.path.abspath(safe_path).startswith(os.path.abspath('uploads')):
        raise ValueError("路徑遍歷攻擊偵測")

    return safe_path
```

**8.3.4 使用者認證 (Phase 3 可選)**:
```python
# 使用 Flask-Login
from flask_login import LoginManager, login_required

login_manager = LoginManager()
login_manager.init_app(app)

@app.route('/api/upload', methods=['POST'])
@login_required  # 需登入才能存取
def upload_file():
    # ...
```

**8.3.5 API Rate Limiting (Phase 3 可選)**:
```python
# 使用 Flask-Limiter
from flask_limiter import Limiter

limiter = Limiter(
    app,
    key_func=lambda: request.remote_addr,
    default_limits=["200 per day", "50 per hour"]
)

@app.route('/api/chat/query', methods=['POST'])
@limiter.limit("10 per minute")  # 每分鐘最多10次查詢
def chat_query():
    # ...
```

**當前安全性狀態**:
- ✅ SQL 注入防護: 已實作
- ✅ 檔案格式驗證: 已實作
- ✅ 檔案大小限制: 已實作 (10MiB)
- ⚠️ 路徑遍歷防護: 部分實作 (建議加強)
- ❌ 使用者認證: 未實作 (內部工具暫不需要)
- ❌ API Rate Limiting: 未實作 (Phase 3 考慮)

---

## 9. 測試策略

### 9.1 單元測試範圍

**測試框架**: pytest + pytest-cov (測試覆蓋率)

**9.1.1 Services 層測試** (必須,Phase 1):

```python
# tests/services/test_risk_service.py
import pytest
from unittest.mock import Mock
from services import RiskService

@pytest.fixture
def mock_config_repo():
    repo = Mock()
    repo.get_weight_config.return_value = {
        "keyword": 0.2,
        "multi_user": 0.15,
        # ...
    }
    return repo

@pytest.fixture
def mock_embedding_model():
    model = Mock()
    model.encode.return_value = np.array([0.1, 0.2, ...])  # 384維
    return model

def test_calculate_risk_score_high_risk(mock_config_repo, mock_embedding_model):
    # Arrange
    risk_service = RiskService(
        config_repo=mock_config_repo,
        embedding_model=mock_embedding_model
    )

    ticket = Ticket(
        id="INC001",
        problem="Fire alarm system failure",
        multi_user=True,
        # ...
    )

    # Act
    result = risk_service.calculate_risk_score(ticket)

    # Assert
    assert result.impact_score >= 70
    assert result.risk_level == "高風險"
    mock_embedding_model.encode.assert_called_once()

def test_get_risk_level_dynamic_clustering():
    # Arrange
    risk_service = RiskService(...)
    scores = [10, 30, 50, 70, 90]  # 範圍80, 標準差>3

    # Act
    levels = risk_service.get_risk_level(scores)

    # Assert
    assert len(levels) == 5
    assert "高風險" in levels
    assert "低風險" in levels

def test_get_risk_level_fixed_threshold():
    # Arrange
    scores = [25, 26, 27]  # 範圍2, 標準差<3 → 使用固定門檻

    # Act
    levels = risk_service.get_risk_level(scores)

    # Assert
    assert all(level == "忽略" for level in levels)
```

**9.1.2 Utilities 層測試** (必須,Phase 1):

```python
# tests/utils/test_ai_utils.py
import pytest
import responses
from utils import ai_utils

@responses.activate
def test_call_power_automate_success():
    # Mock Power Automate API
    responses.add(
        responses.POST,
        "https://powerautomate.microsoft.com/...",
        json={"result": "這是測試回應"},
        status=200
    )

    # Act
    result = ai_utils.call_power_automate("測試提示")

    # Assert
    assert result == "這是測試回應"
    assert len(responses.calls) == 1

@responses.activate
def test_call_llm_with_fallback_to_ollama():
    # Mock Power Automate 失敗
    responses.add(
        responses.POST,
        "https://powerautomate.microsoft.com/...",
        status=500
    )

    # Mock Ollama 成功
    responses.add(
        responses.POST,
        "http://localhost:11434/api/generate",
        json={"response": "Ollama回應"},
        status=200
    )

    # Act
    result = ai_utils.call_llm_with_fallback("測試提示")

    # Assert
    assert result == "Ollama回應"
    assert len(responses.calls) == 2  # PA失敗 + Ollama成功

def test_semantic_cache_hit():
    # Arrange
    prompt1 = "Teams 登入問題"
    prompt2 = "Teams 登入故障"  # 語意相似

    ai_utils.save_to_cache(prompt1, "解決方案A")

    # Act
    cached = ai_utils.get_cached_response(prompt2)

    # Assert
    assert cached == "解決方案A"  # 語意相似度≥0.92,快取命中
```

**9.1.3 Agents 層測試** (必須,Phase 2):

```python
# tests/agents/test_sql_agent.py
import pytest
from agents import SQLAgent

def test_generate_sql_count_query():
    # Arrange
    sql_agent = SQLAgent()

    # Act
    sql = sql_agent.generate_sql("過去一週有多少筆 Teams 問題?")

    # Assert
    assert "SELECT COUNT(*)" in sql.upper()
    assert "Teams" in sql
    assert "opened" in sql.lower()  # 應該使用時間條件

def test_execute_sql_with_retry_success():
    # Arrange
    sql_agent = SQLAgent()

    # Act
    results = sql_agent.execute_with_retry("SELECT COUNT(*) FROM metadata")

    # Assert
    assert len(results) == 1
    assert isinstance(results[0][0], int)

def test_execute_sql_forbidden_operation():
    # Arrange
    sql_agent = SQLAgent()

    # Act & Assert
    with pytest.raises(ValueError, match="禁止的SQL操作"):
        sql_agent.execute_with_retry("DROP TABLE metadata")
```

### 9.2 整合測試範圍

**9.2.1 API Endpoints 測試** (必須,Phase 2):

```python
# tests/integration/test_upload_api.py
import pytest
from werkzeug.datastructures import FileStorage
from io import BytesIO

@pytest.fixture
def client():
    from Analysis import app
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

def test_upload_file_success(client):
    # Arrange
    data = {
        'file': (BytesIO(b"mock excel content"), 'test.xlsx')
    }

    # Act
    response = client.post('/api/upload', data=data, content_type='multipart/form-data')

    # Assert
    assert response.status_code == 200
    json_data = response.get_json()
    assert json_data['status'] == 'success'
    assert 'file_id' in json_data

def test_upload_file_too_large(client):
    # Arrange
    large_content = b"x" * (11 * 1024 * 1024)  # 11MB
    data = {
        'file': (BytesIO(large_content), 'large.xlsx')
    }

    # Act
    response = client.post('/api/upload', data=data, content_type='multipart/form-data')

    # Assert
    assert response.status_code == 400
    json_data = response.get_json()
    assert json_data['error']['code'] == 'FILE_TOO_LARGE'

def test_chat_query_api(client):
    # Arrange
    payload = {
        "query": "Teams 登入問題有哪些解決方案?",
        "session_id": "test_session"
    }

    # Act
    response = client.post('/api/chat/query', json=payload)

    # Assert
    assert response.status_code == 200
    json_data = response.get_json()
    assert 'answer' in json_data
    assert 'sources' in json_data
    assert json_data['agent_type'] in ['sql', 'semantic', 'hybrid', 'followup']
```

**9.2.2 RAG 多代理協作測試** (必須,Phase 2):

```python
# tests/integration/test_rag_workflow.py
def test_semantic_agent_end_to_end():
    # Arrange
    rag_service = RAGService(...)
    query = "Teams 音訊問題的解決方案"

    # Act
    result = rag_service.query(query, session_id="test")

    # Assert
    assert result['agent_type'] == 'semantic'
    assert len(result['sources']) > 0
    assert result['response_time_ms'] < 10000  # <10秒 (已釐清)

def test_hybrid_agent_multi_step_query():
    # Arrange
    query = "找出高風險的 Teams 問題並列出解決方案"

    # Act
    result = rag_service.query(query, session_id="test")

    # Assert
    assert result['agent_type'] == 'hybrid'
    # 驗證執行了 SQL + Semantic 兩步驟
```

**9.2.3 知識庫同步流程測試** (必須,Phase 2):

```python
# tests/integration/test_kb_sync.py
def test_kb_sync_end_to_end(tmp_path):
    # Arrange
    excel_path = tmp_path / "test_tickets.xlsx"
    # 建立測試 Excel 檔案
    df = pd.DataFrame({
        'Number': ['INC001', 'INC002'],
        'Description': ['Test problem 1', 'Test problem 2'],
        # ...
    })
    df.to_excel(excel_path, index=False)

    # Act
    kb_service = KBService(...)
    result = kb_service.sync_knowledge_base()

    # Assert
    assert result['status'] == 'success'
    assert result['records_added'] == 2

    # 驗證 SQLite
    conn = sqlite3.connect('resultDB.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM metadata")
    count = cursor.fetchone()[0]
    assert count >= 2

    # 驗證 FAISS
    assert os.path.exists('kb_index.faiss')
    assert os.path.exists('kb_metadata.json')
```

### 9.3 E2E 測試範圍 (Phase 2,可選)

```python
# tests/e2e/test_full_workflow.py
def test_upload_analyze_query_workflow():
    """
    完整流程測試: 上傳 → 分析 → 查詢
    """
    # Step 1: 上傳檔案
    response = client.post('/api/upload', data={'file': ...})
    file_id = response.get_json()['file_id']

    # Step 2: 分析工單
    response = client.post('/api/upload/analyze', json={'file_id': file_id})
    assert response.status_code == 200

    # 等待分析完成 (輪詢進度)
    while True:
        response = client.get(f'/api/upload/progress/{task_id}')
        progress = response.get_json()
        if progress['completed']:
            break
        time.sleep(1)

    # Step 3: 同步知識庫
    response = client.post('/api/kb/sync')
    assert response.status_code == 200

    # Step 4: RAG 查詢
    response = client.post('/api/chat/query', json={'query': 'Teams 問題有多少筆?'})
    assert response.status_code == 200
    assert 'answer' in response.get_json()
```

### 9.4 Mock 策略

**9.4.1 Power Automate API Mock**:
```python
import responses

@pytest.fixture
def mock_power_automate():
    responses.add(
        responses.POST,
        "https://powerautomate.microsoft.com/...",
        json={"result": "模擬回應"},
        status=200
    )
    yield
    responses.reset()
```

**9.4.2 Ollama API Mock**:
```python
@pytest.fixture
def mock_ollama():
    responses.add(
        responses.POST,
        "http://localhost:11434/api/generate",
        json={"response": "Ollama模擬回應"},
        status=200
    )
```

**9.4.3 FAISS 索引 Mock**:
```python
@pytest.fixture
def mock_faiss_index(tmp_path):
    # 建立臨時 in-memory FAISS 索引
    import faiss
    dimension = 384
    index = faiss.IndexFlatL2(dimension)

    # 插入測試資料
    test_embeddings = np.random.rand(10, 384).astype('float32')
    index.add(test_embeddings)

    # 儲存至臨時路徑
    index_path = tmp_path / "test_kb_index.faiss"
    faiss.write_index(index, str(index_path))

    yield index_path

    # 清理
    index_path.unlink()
```

**9.4.4 SQLite 測試資料庫**:
```python
@pytest.fixture
def test_db(tmp_path):
    db_path = tmp_path / "test_resultDB.db"

    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()

    # 建立測試 Schema
    cursor.execute("""
        CREATE TABLE metadata (
            id INTEGER PRIMARY KEY,
            text TEXT,
            subcategory TEXT,
            configurationItem TEXT,
            opened TEXT,
            analysisTime TEXT
        )
    """)

    # 插入測試資料
    cursor.execute("""
        INSERT INTO metadata (id, text, subcategory, configurationItem, opened, analysisTime)
        VALUES (?, ?, ?, ?, ?, ?)
    """, ("INC001", "Test problem", "Login", "Microsoft Teams", "2025-10-01T10:00:00Z", "2025-10-01T11:00:00Z"))

    conn.commit()
    conn.close()

    yield db_path

    # 清理
    db_path.unlink()
```

**測試覆蓋率目標**: 70% (Phase 2)

---

## 10. 實作路線圖

### Phase 1: 架構重構 (2-3 週,必須)

**目標**: 建立分層架構,不破壞現有功能

**Week 1: 建立骨架**
- [ ] 建立目錄結構 (api/, services/, repositories/, utils/, core/)
- [ ] 實作 5 個 Blueprints (upload, chat, cluster, config, history)
- [ ] 建立統一錯誤處理器 (core/error_handler.py)
- [ ] 實作 ConfigLoader (core/config_loader.py)

**Week 2: 抽取業務邏輯**
- [ ] 實作 TicketService (工單處理流程)
- [ ] 實作 RiskService (風險評分,整合 SmartScoring.py)
- [ ] 實作 RAGService (RAG 查詢,整合 gptChat.py)
- [ ] 實作 ClusterService (聚類分析)
- [ ] 實作 KBService (知識庫同步,整合 build_kb.py)

**Week 3: Repositories 層與依賴注入**
- [ ] 實作 6 個 Repositories (ticket, config, chat, faiss, category, sentence_db)
- [ ] 實作依賴注入 (Analysis.py 初始化所有依賴)
- [ ] 重構 Analysis.py (從 2615 行降至 <500 行)
- [ ] 驗證所有現有功能正常運作

**交付物**:
- ✅ 清晰的分層架構
- ✅ Analysis.py <500 行 (僅初始化與註冊)
- ✅ 所有現有功能正常運作 (手動測試)

**驗收標準**:
```bash
# 目錄結構檢查
ls -R api/ services/ repositories/ utils/ core/

# 程式碼行數檢查
wc -l Analysis.py  # 應 <500 行

# 功能驗證 (手動測試)
python run_analysis.py
# 測試: 上傳檔案 → 分析 → 聚類 → RAG 查詢 → 配置管理
```

---

### Phase 2: 測試與優化 (2-3 週,必須)

**目標**: 達成 70% 測試覆蓋率,優化關鍵流程

**Week 1: 建立測試框架**
- [ ] 安裝 pytest, pytest-cov, responses, pytest-mock
- [ ] 建立 tests/ 目錄結構 (services/, utils/, agents/, integration/, e2e/)
- [ ] 撰寫 conftest.py (共用 fixtures)
- [ ] 建立 CI/CD 配置 (GitHub Actions 或本地腳本)

**Week 2: 單元測試**
- [ ] Services 層測試 (5 個服務,每個 3-5 個測試案例)
- [ ] Utilities 層測試 (ai_utils, excel_utils, vector_utils)
- [ ] Agents 層測試 (4 個 Agent,每個 2-3 個測試案例)
- [ ] 達成 50% 覆蓋率

**Week 3: 整合測試與優化**
- [ ] API Endpoints 測試 (Flask Test Client)
- [ ] RAG 多代理協作測試
- [ ] 知識庫同步流程測試
- [ ] 達成 70% 覆蓋率

**Week 4 (可選): 效能優化**
- [ ] 使用 cProfile 分析效能瓶頸
- [ ] 優化 FAISS 索引建構流程
- [ ] 優化 LLM fallback chain (新增規則優先判斷)
- [ ] 優化 Excel 讀寫 (考慮 openpyxl 替代 win32com)

**交付物**:
- ✅ 測試覆蓋率達 70%
- ✅ 所有測試通過 (pytest)
- ✅ CI/CD 自動化測試
- ✅ 效能瓶頸識別報告

**驗收標準**:
```bash
# 執行所有測試
pytest tests/ -v --cov=. --cov-report=html

# 檢查覆蓋率
open htmlcov/index.html  # 應顯示 ≥70%

# 效能測試
pytest tests/performance/ -v --durations=10
```

---

### Phase 3: 增強功能 (1-2 週,可選)

**目標**: 實作待規格化功能與進階功能

**優先順序排序** (根據業務價值):

**P0 (高優先級,建議實作)**:
- [ ] **會話列表分頁與搜尋** (已規格化)
  - 實作分頁控制項 (每頁 20 筆)
  - 實作按標題關鍵字搜尋
  - 實作按日期範圍篩選
- [ ] **會話標題驗證** (已規格化)
  - 前端驗證標題長度 ≤100 字
  - 前端驗證禁止特殊字元 /\:*?"<>|
  - 後端 API 驗證邏輯
- [ ] **刪除確認對話框** (已規格化)
  - 所有刪除操作顯示確認對話框
  - 前端使用 Bootstrap Modal

**P1 (中優先級,視情況實作)**:
- [ ] **權重總和雙重驗證** (已規格化)
  - 前端即時驗證並顯示警告
  - 後端 API 驗證並返回錯誤
  - 禁用儲存按鈕邏輯
- [ ] **群集名稱截斷邏輯** (已規格化)
  - 實作 30 字截斷邏輯
  - 超過時自動加 "..."
  - 確保檔名系統相容性

**P2 (低優先級,可延後)**:
- [ ] **召回率測試集建立** (已規格化)
  - 建立 100 組人工標註查詢與相關工單
  - 實作召回率自動評估腳本
  - 定期監控召回率指標 (目標 ≥95%)
- [ ] **任務佇列** (進階功能)
  - 選型: Celery vs RQ vs 內建 threading
  - 實作非同步檔案處理
  - 實作進度追蹤
- [ ] **跨平台支援** (進階功能)
  - 移除 win32com 依賴
  - 改用 openpyxl + pandas
  - 測試 macOS/Linux 相容性
- [ ] **使用者認證** (進階功能)
  - 使用 Flask-Login
  - 實作登入/登出
  - 實作權限管理 (Admin/User)

**交付物** (視實作項目而定):
- ✅ 待規格化功能實作完成
- ✅ 所有新功能有測試覆蓋
- ✅ 文件更新 (README, API 文件)

**驗收標準**:
```bash
# 功能驗證 (手動測試)
# 1. 會話列表分頁 → 檢查每頁 20 筆
# 2. 會話標題驗證 → 嘗試輸入 101 字,應被阻擋
# 3. 刪除確認 → 點擊刪除,應顯示對話框
# 4. 權重驗證 → 輸入總和 ≠ 1.0,應禁用儲存

# 測試覆蓋率 (新功能應有測試)
pytest tests/features/ -v
```

---

## 11. 開放問題與決策點

### 11.1 技術債處理優先順序

| 技術債 | 優先級 | 建議處理時機 | 理由 |
|--------|--------|-------------|------|
| Analysis.py 過於龐大 | ⭐⭐⭐ 高 | Phase 1 | 阻礙維護與測試 |
| 無自動化測試 | ⭐⭐⭐ 高 | Phase 2 | 回歸測試成本高 |
| 錯誤訊息不統一 | ⭐⭐ 中 | Phase 1 | 影響除錯效率 |
| win32com 依賴 | ⭐ 低 | Phase 3 | 跨平台需求不急迫 |
| 並發上傳無佇列 | ⭐ 低 | Phase 3 | 當前使用者 <10 人 |

**決策**: Phase 1-2 專注於高優先級技術債,低優先級延後至 Phase 3

---

### 11.2 跨平台支援必要性

**當前狀況**: 依賴 win32com,僅支援 Windows

**問題**:
- 無法在 macOS/Linux 部署
- 開發環境受限於 Windows

**替代方案**:
1. **openpyxl + pandas** (推薦)
   - ✅ 跨平台支援
   - ✅ 無需 Excel 安裝
   - ⚠️ 功能較 win32com 少 (無法處理複雜格式)
   - ⚠️ 需重寫 Excel 處理邏輯

2. **保持 win32com**
   - ✅ 功能完整
   - ❌ 僅支援 Windows
   - ❌ 需安裝 Excel

**決策建議**: **Phase 3 遷移至 openpyxl**
- 理由: 當前系統僅部署於 Windows Server,短期內無跨平台需求
- 時機: Phase 3 有額外時間時再遷移

---

### 11.3 任務佇列選型

**使用情境**: 多使用者同時上傳檔案,需要佇列機制避免衝突

**選項比較**:

| 方案 | 優點 | 缺點 | 適用場景 |
|------|------|------|---------|
| **Celery** | 功能強大,支援分散式 | 需 Redis/RabbitMQ,複雜度高 | >20 並發使用者 |
| **RQ (Redis Queue)** | 簡單易用,Python 原生 | 需 Redis | 10-20 並發使用者 |
| **內建 threading** | 無額外依賴,輕量 | 無持久化,重啟丟失 | <10 並發使用者 |

**決策建議**: **Phase 3 使用 RQ**
- 理由: 當前使用者 <10 人,內建 threading 足夠
- 未來: 若使用者增至 10-20 人,遷移至 RQ

**RQ 實作範例** (Phase 3):
```python
# core/queue.py
from redis import Redis
from rq import Queue

redis_conn = Redis(host='localhost', port=6379)
task_queue = Queue('ticket_analysis', connection=redis_conn)

# api/upload_routes.py
@app.route('/api/upload/analyze', methods=['POST'])
def analyze_tickets():
    file_id = request.json['file_id']

    # 將任務加入佇列
    job = task_queue.enqueue(
        'services.ticket_service.process_uploaded_file',
        file_path=f"uploads/{file_id}.xlsx",
        timeout=600
    )

    return {"status": "success", "task_id": job.id}

# 啟動 Worker
# $ rq worker ticket_analysis
```

---

### 11.4 測試覆蓋率目標

**業界標準**:
- 60%: 基本
- 70%: 良好
- 80%: 優秀
- 90%+: 過度追求 (投入產出比低)

**建議目標**: **70%** (Phase 2)
- 理由: 平衡測試成本與品質保證
- 重點: Services 層與 Agents 層必須達 80%+,其餘達 60%+

**覆蓋率分配**:
| 模組 | 目標覆蓋率 | 理由 |
|------|-----------|------|
| Services 層 | 80% | 核心業務邏輯,必須充分測試 |
| Agents 層 | 80% | RAG 核心,錯誤影響大 |
| Repositories 層 | 70% | CRUD 邏輯較簡單 |
| Utilities 層 | 70% | 工具函數,邊界條件多 |
| API 層 | 60% | 薄層,主要測試整合 |

---

### 11.5 效能瓶頸識別

**預期瓶頸** (需 Phase 2 實測驗證):

1. **LLM 呼叫** (最大瓶頸)
   - Power Automate 網路延遲: 1-3 秒/次
   - 批次處理 100 筆 ÷ 50 並發 = 2 批次 × 3 秒 = 6 秒
   - **優化方向**:
     - 增加語意快取命中率
     - 批次合併多個查詢 (若 API 支援)

2. **Embedding 計算**
   - all-MiniLM-L6-v2: ~100 筆/秒 (CPU)
   - 1000 筆 ≈ 10 秒
   - **優化方向**:
     - 使用 GPU 加速 (需評估成本)
     - 增量更新 (僅計算新資料)

3. **Excel 讀寫** (win32com)
   - COM 自動化較慢: ~0.5 秒/筆
   - 100 筆 ≈ 50 秒
   - **優化方向**:
     - 遷移至 openpyxl (快 5-10 倍)

**效能測試計畫** (Phase 2):
```python
# tests/performance/test_bottlenecks.py
import time

def test_ticket_processing_time():
    start = time.time()
    ticket_service.process_uploaded_file("test_100_tickets.xlsx")
    duration = time.time() - start

    assert duration < 120, f"處理 100 筆工單超過 2 分鐘: {duration:.1f}s"

def test_faiss_index_build_time():
    start = time.time()
    kb_service.sync_knowledge_base()
    duration = time.time() - start

    assert duration < 60, f"FAISS 索引重建超過 1 分鐘: {duration:.1f}s"
```

---

### 11.6 潛在風險

| 風險 | 機率 | 影響 | 應對策略 |
|------|------|------|---------|
| **重構期間系統不可用** | 中 | 高 | 使用 Git 分支,主分支保持可用 |
| **測試環境資料污染** | 高 | 中 | 使用獨立測試資料庫 (tmp_path) |
| **資料遷移失敗** | 低 | 高 | 備份策略 (已釐清:僅保留最近 1 個) |
| **第三方 API 變更** (Power Automate) | 低 | 高 | Ollama fallback 機制已到位 |
| **效能不符預期** | 中 | 中 | Phase 2 實測,及早發現問題 |

**風險管理策略**:
1. **重構期間**: 使用 feature branch,每週合併一次,保持主分支穩定
2. **測試環境**: 使用 pytest fixtures 建立隔離的測試環境
3. **資料備份**: 每次重構前手動備份整個專案目錄
4. **監控機制**: 新增日誌記錄關鍵操作 (LLM 呼叫、FAISS 檢索、SQL 查詢)

---

## 附錄: Linus 原則檢查清單

在完成設計後,驗證是否符合 Linus Torvalds 工程哲學:

### ✅ 簡單性
- [X] 架構分層清晰 (API/Services/Repositories),無過度抽象
- [X] 保持 SQLite + FAISS,不引入 PostgreSQL/Milvus (當前規模不需要)
- [X] 配置管理保持 JSON 格式,不遷移至複雜的配置中心
- [X] 無微服務拆分 (單體架構足夠)

### ✅ 務實性
- [X] 技術選型務實: 保持 Flask/SQLite/FAISS (已驗證可行)
- [X] 測試覆蓋率目標 70% (平衡成本與品質)
- [X] Phase 3 功能依業務價值排序,可彈性調整
- [X] 錯誤處理實在: 統一格式,明確錯誤碼

### ✅ 明確邊界
- [X] Services 層職責清晰: 編排業務邏輯,不操作資料庫
- [X] Repositories 層職責清晰: 僅提供 CRUD,不包含業務邏輯
- [X] API 層職責清晰: 接收請求,呼叫 Services,格式化回應
- [X] RAG Agents 保持現有架構,職責劃分明確

### ✅ 可演化
- [X] 設計支持未來擴展: 任務佇列、跨平台、使用者認證 (Phase 3)
- [X] 未預先實作用不到的功能 (YAGNI 原則)
- [X] 資料庫 Schema 保持向後相容,支持增量遷移
- [X] API 版本控制策略清晰 (Phase 3 引入 v1/v2)

### ✅ 效能實在
- [X] 識別實際瓶頸: LLM 呼叫 > Embedding 計算 > Excel 讀寫
- [X] 不做無謂優化: FAISS IndexFlatL2 當前效能已達標
- [X] 效能目標具體可測: <10 秒 RAG 回應, <5 秒單筆處理
- [X] Phase 2 實測驗證,避免過早優化

### ✅ 可測性
- [X] 依賴注入設計: 所有 Services 與 Repositories 可注入 Mock
- [X] 測試分層清晰: 單元測試 / 整合測試 / E2E 測試
- [X] Mock 策略明確: Power Automate/Ollama/FAISS/SQLite 均可 Mock
- [X] 測試覆蓋率可追蹤: pytest-cov 產生報告

### ✅ 符合規格
- [X] 9 個功能模組完整覆蓋 9 個 .feature 檔案
- [X] 所有 38 項規格釐清結果已整合至設計
- [X] 待實作功能已明確列出 (Phase 3)

### ✅ 資料一致性
- [X] Excel → SQLite → FAISS 同步策略清晰 (增量 + 全量重建)
- [X] 備份策略明確 (僅保留最近 1 個,已釐清)
- [X] 配置獨立儲存不保證原子性 (已釐清為設計決策)

### ✅ 向後相容
- [X] Schema 保持不變 (Phase 1-2)
- [X] JSON 配置格式保持不變
- [X] FAISS 索引格式保持不變 (384 維)

### ✅ 可觀測性
- [X] LLM fallback chain 有日誌記錄
- [X] 關鍵操作有日誌追蹤 (上傳/分析/查詢/同步)
- [X] 錯誤處理統一格式,便於追蹤

---

## 結語

本架構設計文件基於 **Linus Torvalds 工程哲學**,遵循 **簡單、務實、明確邊界、漸進演化** 的原則,在不破壞現有功能的前提下,建立清晰的分層架構,支持未來擴展與測試。

**設計核心價值**:
1. **保持簡單**: 不引入不必要的複雜度 (微服務、K8s、PostgreSQL)
2. **務實可行**: 技術選型基於當前需求 (SQLite + FAISS 足夠)
3. **可測試性**: 依賴注入 + 分層架構,易於撰寫測試
4. **可演化性**: 支持未來擴展 (任務佇列、跨平台、認證),但不預先實作

**實作路線圖總結**:
- **Phase 1** (2-3 週): 架構重構,建立分層骨架
- **Phase 2** (2-3 週): 測試建立,達成 70% 覆蓋率
- **Phase 3** (1-2 週): 增強功能,依業務價值彈性實作

**最終目標**: 從一個功能完整但結構混亂的系統,演化為一個功能完整且結構清晰、易於維護與擴展的系統。

---

**文件版本**: v1.0
**最後更新**: 2025-10-30
**作者**: Claude (Sonnet 4.5) based on Linus Torvalds Engineering Philosophy
