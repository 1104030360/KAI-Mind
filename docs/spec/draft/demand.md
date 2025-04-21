# IT Ticket System - 需求規格文件
**Software Requirements Specification (SRS)**

**專案名稱**: AI驅動的IT事件分析與知識管理系統  
**文件版本**: 1.0  
**撰寫日期**: 2025-10-30  
**負責團隊**: Microsoft Internal IT Support

---

## 目錄

1. [專案概述](#1-專案概述)
2. [系統目標](#2-系統目標)
3. [使用者角色與權限](#3-使用者角色與權限)
4. [功能性需求](#4-功能性需求)
5. [非功能性需求](#5-非功能性需求)
6. [技術需求](#6-技術需求)
7. [資料需求](#7-資料需求)
8. [整合需求](#8-整合需求)
9. [使用者介面需求](#9-使用者介面需求)
10. [系統限制與約束](#10-系統限制與約束)
11. [驗收標準](#11-驗收標準)

---

## 1. 專案概述

### 1.1 背景
IT支援團隊每日處理大量重複性事件工單,需要人工分析、分類、尋找解決方案。此流程耗時且效率低下,且歷史知識難以有效累積與復用。

### 1.2 目的
開發一個基於AI的自動化系統,能夠:
- 自動分析IT事件工單並提取關鍵資訊
- 使用機器學習技術進行智能分類與聚類
- 建立知識庫支援語意搜尋與智能問答
- 提供風險評估與優先級排序
- 促進知識共享與團隊協作

### 1.3 範圍
本系統涵蓋從Excel工單上傳、AI自動分析、風險評分、智能聚類、知識庫建構,到RAG對話查詢的完整工作流程。

---

## 2. 系統目標

### 2.1 業務目標
- **提升效率**: 減少80%的人工分類與分析時間
- **知識管理**: 建立可搜尋的歷史知識庫,累積團隊經驗
- **風險預警**: 自動識別高風險事件,支援快速響應
- **智能推薦**: 基於歷史案例推薦解決方案

### 2.2 技術目標
- **高準確率**: AI分類準確率 ≥ 85%
- **低延遲**: 單筆工單分析時間 < 5秒
- **高可用性**: 系統可用性 ≥ 99%
- **可擴展性**: 支援10萬+ 歷史工單檢索

---

## 3. 使用者角色與權限

### 3.1 角色定義

| 角色 | 描述 | 權限 |
|------|------|------|
| **IT人員** | IT支援團隊成員 | 完整系統存取權限,可執行所有操作 |

**權限範圍**:
- ✅ 上傳與分析Excel工單檔案
- ✅ 查看與下載分析結果
- ✅ 執行聚類分組與生成報表
- ✅ 使用RAG對話系統查詢歷史知識
- ✅ 管理知識庫(建構、同步、查詢狀態)
- ✅ 配置系統參數(權重、欄位優先順序、提示詞)
- ✅ 管理自訂語句資料庫(高風險、升級、多人影響)
- ✅ 查看與清理歷史記錄
- ✅ 設定SharePoint/OneDrive同步路徑
- ✅ 清理系統資料夾與暫存檔

**說明**: 本系統為內部IT團隊工具,無需複雜的權限管理。所有IT人員均可存取完整功能。

### 3.2 使用情境
- **情境1**: IT人員上傳每日工單Excel,系統自動分析並生成風險報告
- **情境2**: IT人員查詢「最近一個月Teams相關問題」,系統提供語意搜尋結果與相似案例
- **情境3**: IT人員遇到新問題,透過聊天介面查詢歷史解決方案
- **情境4**: IT人員調整風險評分權重,優化分析結果
- **情境5**: IT人員新增高風險關鍵字,提升風險偵測準確度

---

## 4. 功能性需求

### 4.1 工單上傳與檔案管理

#### FR-1.1 Excel檔案上傳
**優先級**: P0 (必須)

**需求描述**:
- 系統應支援使用者透過Web介面上傳`.xlsx`格式的Excel檔案
- 檔案大小限制為10MB
- 上傳前應進行檔案內容去重檢查,避免重複分析

**驗收標準**:
- ✅ 支援拖曳上傳與按鈕選擇上傳
- ✅ 上傳前顯示檔案預覽(前10筆資料)
- ✅ 自動偵測重複檔案並提示使用者
- ✅ 檔案超過10MB時顯示錯誤訊息

**技術實現**:
- 路由: `POST /upload`
- 檔案暫存位置: `uploads/`
- 檔案命名格式: `result_YYYYMMDD_HHMMSS.xlsx`

#### FR-1.2 Excel欄位映射與優先級設定
**優先級**: P0 (必須)

**需求描述**:
- 系統應允許使用者自訂Excel欄位讀取優先順序
- 支援問題摘要來源欄位配置(如: `Short description`, `Description`)
- 支援解決方案來源欄位配置(如: `Close notes`, `Work notes`)

**驗收標準**:
- ✅ 使用者可透過UI拖曳調整欄位優先順序
- ✅ 系統按優先順序合併多欄位內容
- ✅ 配置應持久化儲存

---

### 4.2 AI智能分析

#### FR-2.1 問題摘要自動提取
**優先級**: P0 (必須)

**需求描述**:
- 系統應使用AI模型從工單描述中提取簡潔的問題摘要(≤ 50字)
- 支援多語言(中文、英文)
- 使用雲端AI服務(Power Automate AI Builder) + 本地模型Fallback機制

**驗收標準**:
- ✅ 摘要準確度 ≥ 85%(基於人工抽檢)
- ✅ 處理時間 < 5秒/筆
- ✅ 當雲端服務失敗時,自動切換到本地Ollama模型
- ✅ 支援批次處理(最多50並發)

**技術實現**:
- 函式: `extract_problem_with_custom_prompt()`
- Fallback鏈: Power Automate → Ollama (llama3.2) → Ollama (command-r7b, deepseek-coder-v2, phi3, orca2)
- 快取機制: 語意相似度 ≥ 0.92 時命中快取

#### FR-2.2 解決方案自動提取
**優先級**: P0 (必須)

**需求描述**:
- 系統應從解決記錄中提取具體可執行的解決步驟
- 過濾無效內容(如「已解決」、「請聯繫XX」等)
- 驗證解決方案的可操作性

**驗收標準**:
- ✅ 提取的解決方案包含具體步驟或操作指引
- ✅ 自動過濾無效或模糊的描述
- ✅ 標記無有效解決方案的工單

**技術實現**:
- 函式: `extract_resolution_suggestion()`, `is_actionable_resolution()`
- 有效性判斷: 關鍵字檢查 + 語意完整性驗證

#### FR-2.3 AI分類與記憶學習
**優先級**: P1 (重要)

**需求描述**:
- 系統應根據問題摘要與配置項進行細緻分類
- 分類結果應儲存為「記憶」,供後續分類參考
- 相同配置項的分類應保持一致性

**驗收標準**:
- ✅ 新工單分類時,AI會參考歷史同類別案例
- ✅ 分類記憶儲存於 `data/sentences/{configurationItem}_categories.json`
- ✅ 支援人工修正分類並更新記憶

**技術實現**:
- 函式: `classify_summary_with_ai()`
- 記憶檔案格式: JSON陣列,包含 `category` 欄位

---

### 4.3 風險評估與評分

#### FR-3.1 多維度風險評分
**優先級**: P0 (必須)

**需求描述**:
- 系統應計算每個工單的風險分數,包含兩大維度:
  - **嚴重性分數 (severityScore)**: 基於關鍵字、多人影響、升級處理
  - **頻率分數 (frequencyScore)**: 基於配置項頻率、元件/角色頻率、時間群聚
- 最終計算 **影響分數 (impactScore)** = 加權平均

**驗收標準**:
- ✅ 使用者可自訂各項權重(總和=1.0)
- ✅ 分數標準化至0-100區間
- ✅ 計算邏輯透明可追溯

**權重配置**:
```json
{
  "keyword": 0.2,          // 高風險關鍵字權重
  "multi_user": 0.15,      // 多人受影響權重
  "escalated": 0.15,       // 升級處理權重
  "config_frequency": 0.2, // 配置項頻率權重
  "component_frequency": 0.15, // 元件/角色頻率權重
  "cluster_size": 0.15     // 時間群聚權重
}
```

#### FR-3.2 高風險關鍵字語意偵測
**優先級**: P1 (重要)

**需求描述**:
- 系統應使用語意相似度(而非精確匹配)偵測高風險關鍵字
- 支援自訂高風險詞庫(如: fire, electrical, safety, 斷電, 當機)
- 相似度閾值: ≥ 0.7

**驗收標準**:
- ✅ 能偵測詞庫中詞彙的近義詞(如「起火」接近「fire」)
- ✅ 使用者可透過UI新增/刪除高風險詞彙
- ✅ 詞庫變更即時生效

**技術實現**:
- 函式: `is_high_risk()`
- 模型: Sentence-Transformers (paraphrase-MiniLM-L6-v2)
- 詞庫檔案: `data/sentences/high_risk.json`

#### FR-3.3 動態風險分級
**優先級**: P0 (必須)

**需求描述**:
- 系統應使用KMeans聚類動態劃分風險等級(高/中/低/忽略)
- 聚類條件:
  - 資料量 ≥ 4筆
  - 分數最大值 - 最小值 > 5.0
  - 標準差 > 3.0
- 若不滿足條件,則使用固定門檻

**驗收標準**:
- ✅ 分級結果適應資料分布特性
- ✅ 固定門檻: 高風險(≥70), 中風險(50-70), 低風險(30-50), 忽略(<30)
- ✅ 分級邏輯可追溯(記錄聚類中心點)

**技術實現**:
- 函式: `apply_kmeans_if_conditions_met()`
- 模型: scikit-learn KMeans (n_clusters=4)

---

### 4.4 智能聚類與報表生成

#### FR-4.1 多維度聚類分組
**優先級**: P1 (重要)

**需求描述**:
- 系統應支援兩種聚類方式:
  - **Rule-based**: 按 `configurationItem` + `aiCategory` 分組
  - **ML-based**: KMeans / HDBSCAN / UMAP 降維聚類
- 聚類後使用AI自動生成群集名稱

**驗收標準**:
- ✅ Rule-based聚類準確率100%
- ✅ ML-based聚類合理性 ≥ 80%(基於Silhouette Score)
- ✅ 群集名稱具有業務可讀性(如「Teams會議音訊問題」)

**技術實現**:
- 路由: `POST /cluster-excel`
- 聚類演算法: KMeans, HDBSCAN, UMAP
- 命名生成: LLM合成(基於群集內前5筆工單摘要)

#### FR-4.2 詳細聚類報表輸出
**優先級**: P0 (必須)

**需求描述**:
- 每個聚類群組應生成獨立的Excel報表,包含:
  - 工單明細(所有欄位)
  - AI生成的群集摘要(常見問題、解決方案彙總)
  - 分析時間批次標記(不同批次不同顏色)

**驗收標準**:
- ✅ Excel檔案自動套用表格格式(TableStyleMedium9)
- ✅ 欄寬自動調整(最大20字元)
- ✅ 同一批次工單背景色相同(淺綠/淺藍交替)
- ✅ 檔案命名格式: `{configurationItem}_{aiCategory}_Clustered.xlsx`

**技術實現**:
- 輸出目錄: `excel_result_Clustered/`
- 格式化函式: `apply_excel_formatting_cluster()`
- Excel自動化: win32com.client (COM automation)

#### FR-4.3 雲端自動同步
**優先級**: P1 (重要)

**需求描述**:
- 分析結果應自動同步至SharePoint/OneDrive本機同步資料夾
- 包含主資料庫 `IncidentAnalysisDB.xlsx` 與所有聚類報表
- 同步前應關閉已開啟的Excel檔案,避免衝突

**驗收標準**:
- ✅ 使用者可透過UI設定同步路徑
- ✅ 路徑驗證(可寫入測試)
- ✅ 自動處理檔案鎖定問題
- ✅ 同步失敗時顯示明確錯誤訊息

**技術實現**:
- 配置檔: `StorageAddress/SyncAddress.json`
- 路由: `POST /storage-address`, `POST /validate-path`
- 檔案鎖定處理: `close_excel_if_open()`, `save_and_close_excel()`

---

### 4.5 知識庫建構與管理

#### FR-5.1 三向資料同步
**優先級**: P0 (必須)

**需求描述**:
- 系統應維護三種資料格式的一致性:
  1. **Excel** (`IncidentAnalysisDB.xlsx`) - 人類可讀
  2. **SQLite** (`resultDB.db`) - 結構化查詢
  3. **FAISS** (`kb_index.faiss`) - 向量語意搜尋
- 同步應雙向進行: Excel ↔ SQLite, SQLite → FAISS

**驗收標準**:
- ✅ 任一資料源變更後,其他資料源自動同步
- ✅ 同步前自動備份SQLite至 `backup/`
- ✅ 使用 `analysisTime` 欄位作為增量同步依據
- ✅ 自動去重(基於 `id` + `analysisTime`,保留最新記錄)

**技術實現**:
- 腳本: `build_kb.py`
- 函式: `sync_excel_row_to_sqlite_custom()`, `sync_sqlite_to_excel()`, `sync_faiss_with_sqlite()`
- 自動觸發: 每次分析完成後背景執行

#### FR-5.2 FAISS向量索引建構
**優先級**: P0 (必須)

**需求描述**:
- 系統應為每筆工單文本生成384維語意向量
- 使用FAISS建立高效檢索索引
- 支援ID映射(字串ID → int64)以避免溢位

**驗收標準**:
- ✅ 向量化模型: all-MiniLM-L6-v2
- ✅ 索引類型: IndexFlatL2 + IndexIDMap
- ✅ ID映射演算法: SHA-256 hash mod 2^63
- ✅ 支援10萬+ 工單檢索,查詢時間 < 100ms

**技術實現**:
- 模型載入: `utils/kb_loader.py`
- ID映射: `id_to_int64()`
- 檔案: `kb_index.faiss`, `kb_metadata.json`, `kb_texts.pkl`

#### FR-5.3 知識庫鎖定機制
**優先級**: P1 (重要)

**需求描述**:
- 系統應防止多個程序同時建構知識庫,避免資料損壞
- 使用鎖定檔案 `kb_building.lock` 控制互斥存取

**驗收標準**:
- ✅ 建構中時,其他請求應排隊等待
- ✅ 提供狀態查詢API (`/kb-status`)
- ✅ 建構完成後自動刪除鎖定檔
- ✅ 系統啟動時清除遺留的鎖定檔

**技術實現**:
- 鎖定檔: `kb_building.lock`
- 狀態查詢: `GET /kb-status`
- 自動清理: `Analysis.py` 啟動時執行

---

### 4.6 RAG對話系統

#### FR-6.1 多代理查詢編排
**優先級**: P0 (必須)

**需求描述**:
- 系統應使用AutoGen框架編排多個專業代理,根據查詢意圖自動分派:
  - **Query Classifier**: 判斷查詢類型(SQL/Semantic/Hybrid/Follow-up)
  - **SQL Agent**: 處理結構化查詢(如「統計XX數量」)
  - **Semantic Agent**: 處理語意搜尋(如「Teams音訊問題」)
  - **Hybrid Agent**: 處理複合查詢(如「最近一週的網路問題」)
  - **Follow-up Agent**: 處理追問(基於對話歷史)

**驗收標準**:
- ✅ 分類準確率 ≥ 90%
- ✅ 端到端回應時間 < 10秒
- ✅ 支援對話上下文(最多10輪歷史)
- ✅ 失敗時提供清晰錯誤提示

**技術實現**:
- 編排中樞: `gptChat.py`
- 代理目錄: `agents/`
- 工具註冊: `FunctionTool` wrapper

#### FR-6.2 語意搜尋與重排序
**優先級**: P0 (必須)

**需求描述**:
- 系統應使用FAISS進行初步向量檢索
- 使用Cross-Encoder模型進行精準重排序
- 動態調整top-k結果數量(3-50筆)

**驗收標準**:
- ✅ 檢索召回率 ≥ 95% (前20筆)
- ✅ 重排序後精準率 ≥ 85% (前5筆)
- ✅ 長查詢(>50字)時自動增加top-k
- ✅ 結果包含相關度分數

**技術實現**:
- 代理: `semantic_agent.py`
- Cross-Encoder: `cross-encoder/ms-marco-MiniLM-L-6-v2`
- 函式: `_determine_top_k()`, `rerank_with_cross_encoder()`

#### FR-6.3 自然語言轉SQL
**優先級**: P1 (重要)

**需求描述**:
- 系統應將自然語言查詢轉換為SQL語句執行
- 支援自動錯誤修復(最多5次重試)
- 支援複雜條件(日期範圍、正則匹配、聚合統計)

**驗收標準**:
- ✅ SQL生成成功率 ≥ 80%
- ✅ 語法錯誤自動修正
- ✅ 執行結果自動分析與摘要
- ✅ 防止危險操作(DROP, DELETE, UPDATE)

**技術實現**:
- 代理: `sql_agent.py`
- Schema提供: `get_schema_info()`
- 執行引擎: SQLite3 + Pandas (進階篩選)

#### FR-6.4 對話歷史管理
**優先級**: P1 (重要)

**需求描述**:
- 系統應持久化儲存每個對話會話
- 支援會話列表檢視、載入、重命名、刪除
- 會話ID格式: `chat_YYYYMMDD_HHMMSS`

**驗收標準**:
- ✅ 對話記錄自動儲存(每輪對話後)
- ✅ 支援載入歷史會話繼續對話
- ✅ 會話列表按時間倒序排列
- ✅ 刪除會話同時刪除檔案

**技術實現**:
- 儲存目錄: `chat_history/`
- 檔案格式: JSON(包含 `messages`, `timestamp`, `title`)
- 路由: `GET /chat-history-list`, `GET /chat-history/<id>`, `POST /rename-chat`, `DELETE /delete-chat/<id>`

---

### 4.7 系統管理與配置

#### FR-7.1 權重配置管理
**優先級**: P1 (重要)

**需求描述**:
- 使用者應能透過UI調整風險評分權重
- 權重變更應立即套用至新的分析任務

**驗收標準**:
- ✅ 使用拖桿或輸入框調整權重
- ✅ 顯示即時權重加總(必須=1.0)
- ✅ 提供預設值重置按鈕

#### FR-7.2 GPT提示詞管理
**優先級**: P1 (重要)

**需求描述**:
- 系統應允許使用者自訂AI模型的提示詞
- 支援多個任務類型(solution, ai_summary, ai_category)
- 支援模型選擇(Ollama模型清單)

**驗收標準**:
- ✅ 提示詞變更即時生效(下一次分析)
- ✅ 支援Markdown格式編輯
- ✅ 提供提示詞範例與最佳實踐
- ✅ 配置儲存於 `gpt_data/gpt_prompt_map.json`

**技術實現**:
- 路由: `GET /get-gpt-prompts`, `POST /save-gpt-prompt`, `GET /get-gpt-prompt-map`, `POST /save-gpt-prompt-map`

#### FR-7.3 自訂語句資料庫
**優先級**: P1 (重要)

**需求描述**:
- 使用者應能管理三種語句資料庫:
  - 高風險關鍵字 (`high_risk.json`)
  - 升級處理觸發詞 (`escalate.json`)
  - 多人影響指標 (`multi_user.json`)
- 支援新增、編輯、刪除

**驗收標準**:
- ✅ 提供表格式介面顯示所有語句
- ✅ 新增語句即時生效
- ✅ 刪除前顯示確認對話框
- ✅ 支援批次匯入(JSON/CSV)

**技術實現**:
- 路由: `GET /get-sentence-db`, `POST /save-sentence-db`, `POST /delete-sentence`, `POST /edit-sentence`
- 檔案位置: `data/sentences/`

#### FR-7.4 資料夾清理工具
**優先級**: P2 (建議)

**需求描述**:
- 提供一鍵清理功能,支援選擇性清除:
  - 上傳檔案 (`uploads/`)
  - JSON結果 (`json_data/`)
  - 未聚類報表 (`excel_result_Unclustered/`)
  - 已聚類報表 (`excel_result_Clustered/`)
  - 對話記錄 (`chat_history/`)
  - 快取檔案 (`cache/`)

**驗收標準**:
- ✅ 清理前顯示確認對話框(列出檔案數量)
- ✅ 清理後顯示成功訊息
- ✅ 提供「全部清理」快捷選項

**技術實現**:
- 路由: `POST /clear-folder`
- 參數: `folder` (資料夾名稱)

---

### 4.8 即時進度追蹤

#### FR-8.1 分析進度監控
**優先級**: P1 (重要)

**需求描述**:
- 系統應提供即時進度回饋,顯示當前分析狀態
- 包含百分比、當前步驟描述、預估剩餘時間

**驗收標準**:
- ✅ 進度更新頻率: 每秒至少1次
- ✅ 顯示格式: 「正在分析第 50/100 筆 (50%)」
- ✅ 前端透過輪詢或WebSocket即時更新

**技術實現**:
- 路由: `GET /get-progress`
- Session變數: `session['progress']`
- 全域變數: `progress_log`

#### FR-8.2 聚類進度監控
**優先級**: P1 (重要)

**需求描述**:
- 聚類過程應顯示當前處理的檔案與進度

**驗收標準**:
- ✅ 顯示格式: 「正在處理第 3/10 個檔案...」
- ✅ 顯示當前檔案名稱

**技術實現**:
- 路由: `GET /cluster-progress`
- 全域變數: `cluster_progress_log`

---

## 5. 非功能性需求

### 5.1 效能需求

#### NFR-1.1 回應時間
- **單筆工單分析**: < 5秒
- **批次分析 (100筆)**: < 10分鐘
- **語意搜尋查詢**: < 2秒
- **SQL查詢**: < 1秒
- **頁面載入**: < 3秒

#### NFR-1.2 吞吐量
- **並發上傳**: 支援5個使用者同時上傳分析
- **AI推理並發**: 50個Power Automate請求 / 10個Ollama請求
- **FAISS檢索**: 支援100 QPS

#### NFR-1.3 資源使用
- **記憶體**: 系統峰值 < 8GB (含模型載入)
- **CPU**: 多核心利用率 > 80% (分析期間)
- **硬碟**: 知識庫大小 < 5GB (10萬筆工單)

### 5.2 可靠性需求

#### NFR-2.1 系統可用性
- **正常運行時間**: ≥ 99% (工作時間)
- **故障恢復時間**: < 5分鐘 (自動重啟)

#### NFR-2.2 資料完整性
- **SQLite自動備份**: 每次同步前備份
- **檔案去重**: 防止重複分析
- **錯誤日誌**: 完整記錄所有異常

#### NFR-2.3 Fallback機制
- **AI服務**: Power Automate → Ollama (多模型鏈)
- **知識庫**: 建構失敗時使用舊版本
- **檔案鎖定**: 自動重試 + 強制關閉Excel

### 5.3 可用性需求

#### NFR-3.1 介面友善性
- **學習曲線**: 新使用者 < 30分鐘上手
- **操作步驟**: 核心功能 ≤ 3次點擊
- **錯誤提示**: 清晰的中文錯誤訊息 + 解決建議

#### NFR-3.2 無障礙性
- **鍵盤導航**: 支援Tab鍵切換
- **顏色對比**: 符合WCAG 2.1 AA標準
- **響應式設計**: 支援1280x720以上螢幕

### 5.4 可維護性需求

#### NFR-4.1 程式碼品質
- **模組化**: 核心功能獨立模組
- **註解覆蓋率**: 關鍵函式 100%
- **日誌記錄**: 所有重要操作均記錄

#### NFR-4.2 可擴展性
- **新增代理**: 透過標準介面註冊
- **新增提示詞**: 透過配置檔管理
- **新增語句庫**: 透過UI直接編輯

### 5.5 安全性需求

#### NFR-5.1 資料安全
- **檔案上傳驗證**: 禁止執行檔上傳
- **SQL注入防護**: 使用參數化查詢
- **路徑遍歷防護**: 檔案路徑白名單驗證

#### NFR-5.2 存取控制
- **Session管理**: Flask Session + Secret Key
- **檔案權限**: 上傳檔案僅當前Session可存取
- **敏感資訊**: .env環境變數儲存

---

## 6. 技術需求

### 6.1 開發環境

#### TR-1.1 作業系統
- **必須**: Windows 10/11 (因win32com依賴)
- **推薦**: Windows Server 2019+ (生產環境)

#### TR-1.2 Python環境
- **版本**: Python 3.10+ (推薦3.12)
- **套件管理**: pip
- **虛擬環境**: venv (推薦 `InternEnv/`)

#### TR-1.3 Excel環境
- **必須**: Microsoft Excel 2016+
- **COM支援**: pywin32 (win32com.client)

### 6.2 核心依賴套件

#### TR-2.1 Web框架
```python
Flask==3.1.0
Flask-SocketIO==5.5.1
python-dotenv==1.0.0
```

#### TR-2.2 AI/ML套件
```python
autogen==0.9.2
autogen-agentchat==0.6.1
sentence-transformers
faiss-cpu==1.11.0
spacy
KeyBERT
scikit-learn
```

#### TR-2.3 資料處理
```python
pandas
numpy
openpyxl==3.1.5
sqlite3 (內建)
```

### 6.3 外部服務

#### TR-3.1 Power Automate AI Builder
- **用途**: 雲端AI推理(問題摘要、解決方案提取、分類)
- **認證**: Webhook URL (環境變數)
- **Timeout**: 360秒
- **Retry**: 3次

#### TR-3.2 Ollama本地LLM
- **用途**: AI推理Fallback
- **安裝**: 獨立安裝 (`ollama serve`)
- **推薦模型**:
  - llama3.2 (主要)
  - command-r7b (備援)
  - deepseek-coder-v2 (備援)
  - phi3, orca2:13b (備援)

#### TR-3.3 SharePoint/OneDrive
- **用途**: 結果檔案雲端同步
- **實現**: 本機同步資料夾路徑
- **驗證**: 檔案寫入測試

---

## 7. 資料需求

### 7.1 輸入資料格式

#### DR-1.1 Excel工單格式
**必要欄位**:
- `Number` / `id`: 工單編號 (唯一識別)
- `Short description`: 問題簡述
- `Description`: 問題詳細描述
- `Close notes` / `Work notes`: 解決記錄
- `Configuration item`: 系統模組/配置項
- `Assignment group` / `Role/Component`: 負責團隊/角色
- `Location`: 地點/區域
- `Opened`: 建立時間 (ISO 8601)

**選用欄位**:
- `Priority`: 優先級
- `State`: 工單狀態
- `Category`: 分類

**格式要求**:
- 檔案格式: `.xlsx`
- 編碼: UTF-8
- 工作表: 預設使用第一個工作表
- 標題列: 第一列為欄位名稱

### 7.2 資料庫結構

#### DR-2.1 SQLite Schema
```sql
CREATE TABLE metadata (
    internalId INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT UNIQUE NOT NULL,              -- 工單編號
    text TEXT,                             -- 完整描述(合併多欄位)
    subcategory TEXT,                      -- 問題類型
    configurationItem TEXT,                -- 配置項
    roleComponent TEXT,                    -- 角色/元件
    location TEXT,                         -- 地點
    opened TEXT,                           -- 建立時間
    analysisTime TEXT NOT NULL,            -- 分析時間
    solution TEXT,                         -- 解決方案
    problem TEXT,                          -- 問題摘要
    aiCategory TEXT,                       -- AI分類
    severityScore REAL,                    -- 嚴重性分數
    frequencyScore REAL,                   -- 頻率分數
    impactScore REAL,                      -- 影響分數
    riskLevel TEXT                         -- 風險等級
);

CREATE INDEX idx_id ON metadata(id);
CREATE INDEX idx_opened ON metadata(opened);
CREATE INDEX idx_configItem ON metadata(configurationItem);
CREATE INDEX idx_analysisTime ON metadata(analysisTime);
```

#### DR-2.2 FAISS索引結構
- **索引類型**: IndexFlatL2 + IndexIDMap
- **維度**: 384 (all-MiniLM-L6-v2)
- **ID映射**: SHA-256(id) mod 2^63
- **元資料**: JSON格式(與SQLite同步)
- **文本語料**: Pickle格式 (`kb_texts.pkl`)

### 7.3 配置檔案格式

#### DR-3.1 GPT提示詞配置
**檔案**: `gpt_data/gpt_prompt_map.json`

```json
{
  "solution": {
    "prompt": "請從以下段落中提取具體的解決方案...",
    "model": "command-r7b:latest"
  },
  "ai_summary": {
    "prompt": "請用一句話總結問題核心...",
    "model": "orca2:13b"
  },
  "ai_category": {
    "prompt": "根據問題摘要,從以下分類中選擇...",
    "model": "llama3.2"
  }
}
```

#### DR-3.2 語句資料庫格式
**檔案**: `data/sentences/*.json`

```json
[
  {"sentence": "fire"},
  {"sentence": "electrical hazard"},
  {"sentence": "斷電"},
  {"sentence": "系統當機"}
]
```

#### DR-3.3 同步路徑配置
**檔案**: `StorageAddress/SyncAddress.json`

```json
{
  "path": "C:\Users\username\OneDrive\IT_Tickets"
}
```

---

## 8. 整合需求

### 8.1 Power Automate整合

#### IR-1.1 認證方式
- **類型**: Webhook URL (HTTP POST)
- **配置**: 環境變數 `.env`
  - `POWERAUTOMATE_URL`: 一般查詢
  - `POWERAUTOMATE_CLASSIFY_URL`: 分類服務
  - `POWERAUTOMATE_SUMMARY_URL`: 摘要服務
  - `POWERAUTOMATEANALYSIS_URL`: 分析服務

#### IR-1.2 請求格式
```json
{
  "text": "問題描述文本",
  "prompt": "提示詞",
  "context": {}
}
```

#### IR-1.3 回應格式
```json
{
  "result": "AI生成的結果",
  "status": "success"
}
```

#### IR-1.4 錯誤處理
- **Timeout**: 360秒後自動Fallback至Ollama
- **Retry**: 最多3次重試
- **Fallback**: 自動切換至本地模型

### 8.2 Ollama整合

#### IR-2.1 連線方式
- **協議**: HTTP REST API
- **端點**: `http://localhost:11434/api/generate`
- **認證**: 無(本機存取)

#### IR-2.2 請求格式
```json
{
  "model": "llama3.2",
  "prompt": "提示詞 + 問題",
  "stream": false
}
```

#### IR-2.3 模型選擇策略
1. 優先使用 `llama3.2` (平衡速度與準確度)
2. 失敗則嘗試 `command-r7b` (更強推理能力)
3. 最後嘗試 `deepseek-coder-v2`, `phi3`, `orca2:13b`

### 8.3 Excel COM整合

#### IR-3.1 功能需求
- 開啟Excel檔案 (可見/不可見)
- 刷新外部資料連結 (`RefreshAll()`)
- 儲存檔案
- 關閉檔案
- 處理檔案鎖定

#### IR-3.2 錯誤處理
- **檔案已開啟**: 嘗試獲取現有實例
- **存取被拒**: 使用 `taskkill /IM EXCEL.EXE /F`
- **COM錯誤**: 捕獲並記錄詳細錯誤訊息

---

## 9. 使用者介面需求

### 9.1 整體設計原則

#### UI-1.1 視覺風格
- **框架**: Bootstrap 5.3.2
- **主題**: 支援淺色/深色模式切換
- **色系**:
  - 主色: Bootstrap Primary (#0d6efd)
  - 成功: Green (#198754)
  - 警告: Yellow (#ffc107)
  - 危險: Red (#dc3545)

#### UI-1.2 響應式設計
- **支援解析度**: 1280x720 ~ 3840x2160
- **斷點**: Bootstrap預設斷點 (sm, md, lg, xl, xxl)
- **行動裝置**: 不強制支援(內部工具)

#### UI-1.3 導航結構
- **左側邊欄**: 固定導航選單
  - 首頁(上傳)
  - 分析結果
  - 歷史記錄
  - 聚類生成
  - RAG對話
  - 語句管理
  - GPT設定
- **頂部**: 系統標題 + 深色模式切換

### 9.2 核心頁面設計

#### UI-2.1 首頁 (FrontEnd.html)
**元件**:
- 檔案拖曳上傳區
- 檔案選擇按鈕
- Excel預覽表格
- 權重配置滑桿 (6個)
- 欄位優先順序設定 (拖曳排序)
- 開始分析按鈕
- 即時進度條 + 日誌顯示

**互動**:
- 拖曳檔案 → 自動預覽前10筆
- 調整權重 → 即時顯示總和(需=1.0)
- 點擊分析 → 禁用按鈕 + 顯示進度

#### UI-2.2 分析結果頁 (result.html)
**元件**:
- DataTables互動表格
  - 可排序、篩選、分頁
  - 風險等級色碼(紅/黃/綠)
- 下載按鈕 (Excel/JSON)
- 視覺化圖表
  - 風險分布圓餅圖
  - 配置項統計長條圖
  - 時間趨勢折線圖

#### UI-2.3 RAG對話頁 (chat.html)
**元件**:
- 左側: 對話列表
  - 新建對話按鈕
  - 歷史對話清單(可重命名/刪除)
- 右側: 對話視窗
  - 訊息氣泡(使用者/AI)
  - 輸入框 + 發送按鈕
  - 模型選擇下拉選單
  - Markdown渲染支援

**互動**:
- 點擊歷史對話 → 載入對話內容
- 發送訊息 → 顯示載入動畫
- AI回覆 → 支援程式碼高亮、表格

#### UI-2.4 聚類生成頁 (generate_cluster.html)
**元件**:
- 未聚類檔案列表
- 聚類方法選擇 (Rule-based / KMeans / HDBSCAN)
- 開始聚類按鈕
- 即時進度顯示
- 已聚類檔案清單
  - 開啟按鈕
  - 下載按鈕
  - 摘要檢視

#### UI-2.5 語句管理頁 (manual_input.html)
**元件**:
- Tab切換 (高風險/升級/多人)
- 語句表格 (DataTables)
- 新增語句輸入框 + 按鈕
- 編輯/刪除按鈕(每列)

#### UI-2.6 GPT設定頁 (gpt_prompt.html)
**元件**:
- 任務類型選擇 (solution / ai_summary / ai_category)
- 提示詞編輯器 (Textarea)
- 模型選擇下拉選單
- 儲存按鈕
- 預覽效果區域

### 9.3 互動回饋

#### UI-3.1 載入狀態
- **全頁載入**: Bootstrap Spinner覆蓋層
- **按鈕載入**: 按鈕內Spinner + 禁用
- **進度條**: 顯示百分比 + 當前步驟

#### UI-3.2 通知訊息
- **成功**: 綠色Toast (右上角, 3秒自動消失)
- **錯誤**: 紅色Alert (頁面頂部, 需手動關閉)
- **警告**: 黃色Toast
- **資訊**: 藍色Toast

#### UI-3.3 確認對話框
- **刪除操作**: SweetAlert2 確認對話框
- **清理資料夾**: 顯示檔案數量 + 二次確認
- **重置配置**: 警告提示

---

## 10. 系統限制與約束

### 10.1 技術限制

#### CON-1.1 作業系統限制
- **限制**: 僅支援Windows (win32com依賴)
- **影響**: 無法部署至Linux/macOS伺服器
- **替代方案**: 使用openpyxl替代win32com(但失去自動化功能)

#### CON-1.2 Excel版本限制
- **限制**: 需要Microsoft Excel 2016+
- **影響**: 在無Excel環境中無法使用COM自動化功能
- **替代方案**: 僅使用openpyxl進行基本讀寫

#### CON-1.3 模型記憶體限制
- **限制**: Sentence Transformer + spaCy需約2GB記憶體
- **影響**: 低記憶體環境可能無法啟動
- **建議**: 最低16GB實體記憶體

### 10.2 資料限制

#### CON-2.1 檔案大小限制
- **限制**: 上傳檔案最大10MB
- **原因**: Flask接收緩衝區限制
- **影響**: 約支援5000筆工單/檔案
- **解決方案**: 分批上傳

#### CON-2.2 向量索引規模限制
- **限制**: FAISS IndexFlatL2線性檢索
- **影響**: 10萬筆以上查詢速度下降
- **建議**: 使用IndexIVFFlat (需訓練)

#### CON-2.3 並發限制
- **限制**: Power Automate最多50並發 / Ollama最多10並發
- **影響**: 大批次分析需排隊
- **緩解**: 使用語意快取減少重複請求

### 10.3 業務限制

#### CON-3.1 語言支援
- **限制**: 主要支援中文與英文
- **原因**: 模型訓練語料限制
- **影響**: 其他語言準確度下降

#### CON-3.2 工單類型限制
- **限制**: 針對IT事件工單設計
- **影響**: 其他領域(如HR、財務)需調整提示詞與評分邏輯

#### CON-3.3 歷史資料需求
- **限制**: RAG效果依賴歷史資料量(建議≥1000筆)
- **影響**: 新系統初期推薦效果較差

---

## 11. 驗收標準

### 11.1 功能驗收

#### AC-1.1 工單分析功能
- [ ] 上傳100筆工單Excel,分析完成時間 < 10分鐘
- [ ] AI摘要準確率 ≥ 85%(人工抽檢20筆)
- [ ] 解決方案提取有效率 ≥ 80%
- [ ] 風險評分邏輯正確(手動驗證10筆)
- [ ] 輸出Excel格式正確(表格、顏色、欄寬)

#### AC-1.2 聚類功能
- [ ] Rule-based聚類準確率100%
- [ ] AI自動命名可讀性 ≥ 90%(人工評估)
- [ ] 聚類報表包含摘要工作表
- [ ] 同步至SharePoint成功

#### AC-1.3 知識庫同步
- [ ] Excel → SQLite 同步正確(無遺漏)
- [ ] SQLite → FAISS 索引建構成功
- [ ] 去重邏輯正確(保留最新記錄)
- [ ] 備份檔案自動生成

#### AC-1.4 RAG對話系統
- [ ] 語意搜尋召回率 ≥ 95%(前20筆)
- [ ] SQL生成成功率 ≥ 80%
- [ ] 回應時間 < 10秒
- [ ] 對話歷史正確儲存與載入

### 11.2 效能驗收

#### AC-2.1 回應時間
- [ ] 單筆工單分析 < 5秒
- [ ] 語意搜尋查詢 < 2秒
- [ ] 頁面載入 < 3秒

#### AC-2.2 並發測試
- [ ] 5個使用者同時上傳不衝突
- [ ] 知識庫建構中禁止重複觸發

#### AC-2.3 壓力測試
- [ ] 10萬筆工單FAISS檢索 < 100ms
- [ ] 1000筆批次分析記憶體穩定

### 11.3 可靠性驗收

#### AC-3.1 Fallback機制
- [ ] Power Automate失敗自動切換Ollama
- [ ] Ollama主模型失敗嘗試備援模型
- [ ] Excel鎖定自動處理

#### AC-3.2 錯誤處理
- [ ] 所有異常顯示清晰錯誤訊息
- [ ] 無未捕獲異常導致系統崩潰
- [ ] 日誌完整記錄錯誤堆疊

### 11.4 可用性驗收

#### AC-4.1 使用者體驗
- [ ] 新使用者30分鐘內完成首次分析
- [ ] 所有按鈕顯示載入狀態
- [ ] 錯誤訊息提供解決建議

#### AC-4.2 介面響應
- [ ] 1280x720解析度正常顯示
- [ ] 深色模式正常運作
- [ ] 表格支援排序、篩選、分頁

### 11.5 安全性驗收

#### AC-5.1 輸入驗證
- [ ] 禁止上傳非Excel檔案
- [ ] SQL查詢參數化(無注入風險)
- [ ] 檔案路徑白名單驗證

#### AC-5.2 資料保護
- [ ] Session隔離(不同使用者看不到對方檔案)
- [ ] 敏感資訊儲存於.env(不提交git)

---

## 附錄

### A. 術語表

| 術語 | 定義 |
|------|------|
| **RAG** | Retrieval-Augmented Generation,檢索增強生成 |
| **FAISS** | Facebook AI Similarity Search,向量相似度搜尋引擎 |
| **AutoGen** | Microsoft開發的多代理編排框架 |
| **Cross-Encoder** | 雙塔模型,用於精準排序 |
| **Ollama** | 本地LLM推理引擎 |
| **COM Automation** | Windows元件物件模型自動化 |
| **Embedding** | 文本向量化表示 |
| **Top-k** | 檢索前k個最相關結果 |
| **Fallback** | 備援機制 |
| **KMeans** | K均值聚類演算法 |

### B. 參考文件

- `README.md` - 系統使用手冊
- `CLAUDE.md` - 開發者指南(Claude Code專用)
- `GEMINI.md` - 專案概述(Gemini專用)
- `agents/README.md` - 多代理系統說明

### C. 版本歷史

| 版本 | 日期 | 作者 | 變更說明 |
|------|------|------|----------|
| 1.0 | 2025-10-30 | Claude Code | 初版:根據現有程式碼回推需求 |

---

**文件狀態**: ✅ 完成  
**審核狀態**: ⏳ 待審核  
**核准狀態**: ⏳ 待核准
