# 🤖 Agents 資料夾 - 智能代理模組說明

> 💡 **給新手的話**：這個資料夾包含了 IT 工單系統的「大腦」部分，負責理解你的問題並找出答案。你可以把它想像成三位不同專長的助手，各自擅長不同類型的問題！

---

## 📚 目錄

1. [什麼是 Agent（代理）？](#什麼是-agent代理)
2. [資料夾結構](#資料夾結構)
3. [三大核心 Agent 介紹](#三大核心-agent-介紹)
4. [工作流程圖解](#工作流程圖解)
5. [技術架構](#技術架構)
6. [常見使用情境](#常見使用情境)
7. [新手入門指南](#新手入門指南)

---

## 🎯 什麼是 Agent（代理）？

想像你在一家大公司的服務台，有三位專業的客服人員：

- **📊 資料分析師（SQL Agent）**：擅長查統計數據、計算數量、找特定條件的資料
- **🧠 知識專家（Semantic Agent）**：擅長從過去的案例中找相似問題和解決方案
- **🎯 總協調員（Hybrid Agent）**：當問題很複雜時，會安排上面兩位一起合作

這些「Agent」就是程式化的智能助手，會根據你的問題自動選擇最適合的方式來回答！

---

## 📁 資料夾結構

```
agents/
├── __init__.py                 # Python 套件標記檔（通常是空的）
├── README.md                   # 你正在看的這份說明文件
├── sql_agent.py               # 📊 結構化資料查詢專家
├── semantic_agent.py          # 🧠 語義搜尋專家
├── hybridquery_agent.py       # 🎯 混合查詢協調器
└── __pycache__/               # Python 編譯快取（可忽略）
```

---

## 🤖 三大核心 Agent 介紹

### 1️⃣ SQL Agent（資料庫查詢專家）

**📄 檔案**：`sql_agent.py`

**🎯 擅長處理**：
- 「統計類」問題：有多少筆？最多/最少？平均值？
- 「篩選類」問題：找出特定地點、時間、類型的工單
- 「排行榜」問題：前三名問題、最常見的錯誤

**💡 工作原理（超簡化版）**：
```
你的問題 → 轉換成 SQL 語法 → 查詢資料庫 → 產生摘要 → 回答你
```

**🔧 核心功能**：
- ✅ 自動將自然語言轉換為 SQL 查詢語句
- ✅ 支援 Pandas DataFrame 進行複雜資料篩選
- ✅ 自動錯誤修復（如果 SQL 有問題會自動重試最多 5 次）
- ✅ 智能判斷是回傳「原始資料表」還是「文字摘要」
- ✅ 使用 AI 產生易讀的分析報告

**📌 範例問題**：
```
✅ "上個月有多少筆 Teams 相關的工單？"
✅ "列出台北辦公室最常見的三個問題"
✅ "最近一週哪個地點的工單最多？"
```

---

### 2️⃣ Semantic Agent（語義搜尋專家）

**📄 檔案**：`semantic_agent.py`

**🎯 擅長處理**：
- 「相似問題」搜尋：找過去類似的案例
- 「解決方案查詢」：這個問題以前怎麼解決的？
- 「模糊描述」問題：描述不精確但想找相關資訊

**💡 工作原理（超簡化版）**：
```
你的問題 → 轉換成向量（數字表示） → 在知識庫中找最相似的內容 → 整理摘要 → 回答你
```

**🔧 核心功能**：
- ✅ 使用 FAISS 向量資料庫進行快速相似度搜尋
- ✅ 二階段排序：先用 Bi-encoder 快篩 → 再用 Cross-encoder 精排
- ✅ 動態決定要查詢幾筆資料（30-50 筆，根據問題複雜度）
- ✅ 遞迴式摘要技術（處理大量資料時分段摘要再合併）
- ✅ 自動過濾不相關內容，只保留真正有用的資訊

**📌 範例問題**：
```
✅ "螢幕閃爍的問題以前怎麼解決的？"
✅ "找出和『無法登入會議室系統』類似的案例"
✅ "有沒有關於 AV 設備當機的解決方法？"
```

**🔬 技術補充（進階）**：
- **Bi-encoder**：把問題和文件都變成數字向量，算相似度（快速）
- **Cross-encoder**：把問題和文件一起丟給模型評分（精確但慢）
- **FAISS**：Facebook 開發的高效向量搜尋引擎

---

### 3️⃣ Hybrid Query Agent（混合查詢協調器）

**📄 檔案**：`hybridquery_agent.py`

**🎯 擅長處理**：
- 需要「多步驟」才能解決的複雜問題
- 需要「先篩選資料再搜尋」的組合查詢
- 需要「先搜尋再統計」的分析任務

**💡 工作原理（超簡化版）**：
```
複雜問題 → 拆解成多個小步驟 → 分配給 SQL/Semantic Agent → 彙整結果 → 產生最終答案
```

**🔧 核心功能**：
- ✅ 自動規劃查詢流程（用 LLM 判斷要用哪些工具）
- ✅ Pipeline 執行：一步步過濾資料直到找到答案
- ✅ 智能 Fallback：如果 SQL 查不到就自動切換 Semantic，反之亦然
- ✅ 資料累積式篩選：每一步的結果會成為下一步的輸入
- ✅ 最終結果可選擇「表格」或「AI 摘要」呈現

**📌 範例問題**：
```
✅ "找出上個月台北的 Teams 問題，並列出最常見的解決方法"
   → 步驟1：SQL 篩選出台北 + 上個月 + Teams 的工單
   → 步驟2：Semantic 搜尋這些工單中的解決方法
   → 步驟3：彙整成摘要

✅ "螢幕閃爍問題在哪些地點最常發生？有哪些解決方案？"
   → 步驟1：Semantic 找出螢幕閃爍相關案例
   → 步驟2：SQL 統計這些案例的地點分布
   → 步驟3：Semantic 搜尋解決方案
```

**⚙️ 關鍵機制**：

| 機制 | 說明 | 範例 |
|------|------|------|
| **Pipeline Planning** | 用 LLM 將複雜問題拆解成步驟 | "找台北 Teams 問題" → [步驟1: 篩選, 步驟2: 摘要] |
| **Fallback 切換** | 如果某個 Agent 查無結果，自動切換另一個 | SQL 查無 → 自動改用 Semantic |
| **FilterMetadata** | 逐步縮小搜尋範圍的 DataFrame | 全部資料 → 台北 → Teams → 上個月 |

---

## 🔄 工作流程圖解

### 📊 完整查詢流程

```
┌──────────────────┐
│   使用者輸入問題   │
└────────┬─────────┘
         │
         ▼
┌─────────────────────────┐
│  判斷問題類型（主程式）   │
│  ・統計/篩選 → SQL      │
│  ・相似案例 → Semantic  │
│  ・複雜問題 → Hybrid    │
└────────┬────────────────┘
         │
    ┌────┴────┬────────┐
    │         │        │
    ▼         ▼        ▼
┌─────┐  ┌────────┐  ┌──────┐
│ SQL │  │Semantic│  │Hybrid│
│Agent│  │ Agent  │  │Agent │
└──┬──┘  └───┬────┘  └───┬──┘
   │         │           │
   │         │           ├─► 規劃流程
   │         │           ├─► 呼叫 SQL
   │         │           └─► 呼叫 Semantic
   │         │
   └─────┬───┴────────────┘
         │
         ▼
┌─────────────────────┐
│   AI 產生最終摘要    │
│ (Power Automate /   │
│     Ollama)         │
└─────────┬───────────┘
          │
          ▼
    ┌─────────┐
    │ 回傳答案 │
    └─────────┘
```

### 🎯 Hybrid Agent 工作細節

```
問題："找出上個月台北 Teams 問題的主要類型"

1️⃣ [拆解步驟]
   ├─ 步驟1: 篩選台北地區的工單
   └─ 步驟2: 篩選 Teams 相關的工單
   └─ 步驟3: 篩選上個月的工單
   └─ 步驟4: 統計問題類型

2️⃣ [執行 Pipeline]
   FilterMetadata (初始：全部 10000 筆)
       ↓ [SQL] location == 'TAIPEI'
   FilterMetadata (過濾後：2000 筆)
       ↓ [SQL] configurationItem.contains('Teams')
   FilterMetadata (過濾後：500 筆)
       ↓ [SQL] opened >= '2025-10-14'
   FilterMetadata (過濾後：80 筆)
       ↓ [SQL] 統計 subcategory
   結果 DataFrame (彙總：5 種類型)

3️⃣ [產生摘要]
   AI 分析 → "主要問題類型為：Login (35%), Crash (28%), ..."
```

---

## 🏗️ 技術架構

### 🧠 LLM（大型語言模型）整合

系統使用**雙層 Fallback 機制**，確保高可用性：

```
Power Automate AI Builder (雲端首選)
    ↓ 失敗時
Ollama 雲端模型 (自架雲端備援)
    ├─ deepseek-coder-v2:latest (主力，16K tokens)
    ├─ orca2:13b (8K tokens)
    ├─ command-r7b:latest (4K tokens)
    └─ phi3:mini (4K tokens，最後備援)
```

### 📊 資料存取層

| 資料來源 | 用途 | 檔案位置 |
|---------|------|---------|
| **SQLite** | 結構化資料查詢 | `resultDB.db` (metadata 表) |
| **FAISS** | 向量相似度搜尋 | `archive_storage/kb_index.faiss` |
| **Metadata JSON** | 知識庫輔助資訊 | 與 FAISS 同目錄 |

### 🔧 關鍵套件

```python
# 資料處理
import pandas as pd          # 資料框架操作
import sqlite3              # SQLite 資料庫

# AI/ML 模型
from sentence_transformers import SentenceTransformer, CrossEncoder
import faiss                # 向量搜尋引擎

# HTTP 請求
import requests             # 呼叫 Power Automate

# 環境變數
from dotenv import load_dotenv
```

---

## 🎬 常見使用情境

### 情境 1：統計分析（SQL Agent）

```python
問題："最近一個月哪個辦公室的工單最多？"

流程：
1. 拆解問題 → SQL: "過濾最近一個月 + 按 location 分組計數"
2. 生成 SQL → SELECT location, COUNT(*) as count 
                FROM metadata 
                WHERE opened >= '2025-10-14' 
                GROUP BY location 
                ORDER BY count DESC
3. 執行查詢 → 得到表格
4. AI 摘要 → "台北辦公室最多（120 筆），其次是..."
```

### 情境 2：案例搜尋（Semantic Agent）

```python
問題："會議室麥克風沒聲音的解決方法"

流程：
1. 問題轉向量 → [0.234, -0.567, 0.891, ...]
2. FAISS 快篩 → 找出 100 筆相似案例
3. Cross-encoder 精排 → 重排後取前 30 筆
4. 過濾不相關內容 → 剩下 18 筆真正相關
5. 分段摘要 + 合併 → 產生完整解決方案說明
```

### 情境 3：複雜查詢（Hybrid Agent）

```python
問題："台北 AV 設備問題在最近三個月的趨勢，以及常見解決方法"

流程：
Pipeline 規劃：
  步驟1: [SQL] 篩選台北 + AV 設備 + 最近三個月
  步驟2: [SQL] 統計每週工單數量（看趨勢）
  步驟3: [Semantic] 搜尋這些工單的解決方法

執行：
  FilterMetadata (10000筆) 
    → [SQL] 過濾後 300 筆
    → [SQL] 彙總成週統計表
    → [Semantic] 從 300 筆中找解決方案
    → AI 整合 → "趨勢呈下降...常見解法有..."
```

---

## 📖 新手入門指南

### ✅ 第一步：了解你的資料

系統使用的資料表結構（`metadata` 表）：

| 欄位名稱 | 資料類型 | 說明 | 範例 |
|---------|---------|------|------|
| `id` | 整數 | 工單編號 | 40125246 |
| `text` | 文字 | 完整問題描述+解決方法 | "使用者反應螢幕閃爍..." |
| `subcategory` | 文字 | 問題類型 | "Login", "Teams" |
| `configurationItem` | 文字 | 系統模組 | "AV_Conferencing" |
| `roleComponent` | 文字 | 角色/功能 | "AV_MTR" |
| `location` | 文字 | 地點 | "TAIPEI-CLS" |
| `opened` | 日期時間 | 工單建立時間 | "2025-04-28 09:51:00" |

### ✅ 第二步：學會問對問題

**❌ 不好的問法**：
- "幫我看一下資料"（太模糊）
- "有什麼問題？"（範圍太大）

**✅ 好的問法**：
- "上個月台北有多少筆 Teams 登入問題？"（明確 + 可量化）
- "找出螢幕閃爍問題的解決方法"（明確意圖）
- "哪個地點的 AV 設備問題最多？"（明確分析目標）

### ✅ 第三步：理解哪個 Agent 會被使用

簡單判斷法：

| 你的問題包含... | 會用到... | 原因 |
|---------------|---------|------|
| 多少、統計、排名、前N名 | SQL Agent | 需要計算和聚合 |
| 類似、相關、以前、解決方法 | Semantic Agent | 需要語義理解 |
| 多個條件 + 分析 + 摘要 | Hybrid Agent | 需要組合技能 |

### ✅ 第四步：如何看懂回應

**SQL Agent 的回應**：
```
[SQL Agent 回覆]
✅ 查詢完成，找到 45 筆資料，資料如下：
location,count
TAIPEI-CLS,28
HSINCHU-RD,12
KAOHSIUNG-FAB,5

📊 GPT 整合摘要如下：
台北辦公室（28筆）佔最多數...
```

**Semantic Agent 的回應**：
```
[Semantic Agent 回覆]
根據知識庫搜尋到 15 筆相似案例：

--- Incident Entry 1 ---
ID: REC-20250101-0001
解決方法：檢查麥克風連接線...
```

---

## 🔍 常見問題（FAQ）

### Q1: 為什麼有時候回答很慢？
**A**: 可能原因：
- 複雜查詢需要多步驟處理（Hybrid Agent）
- 大量資料需要分段摘要（超過 1000 筆）
- 雲端 API 回應較慢時會自動切換本地模型

### Q2: 系統如何知道要用哪個 Agent？
**A**: 主程式（`gptChat.py`）會呼叫 `get_tool_suggestion_with_reason_sentence()` 函數，這個函數會用 LLM 分析你的問題類型，然後自動選擇最適合的 Agent。

### Q3: 如果查不到資料會怎樣？
**A**: 
- SQL Agent 查無 → 自動嘗試 Hybrid Agent
- Semantic Agent 查無 → 自動嘗試 Hybrid Agent
- Hybrid 也查無 → 回傳"查無資料，請調整條件"

### Q4: `__pycache__` 資料夾是什麼？
**A**: Python 自動產生的編譯快取，可以加速程式執行。可以安全刪除，Python 會自動重建。

### Q5: 我想修改 Agent 的行為，該怎麼做？
**A**: 
1. 找到對應的 `.py` 檔案（例如 `sql_agent.py`）
2. 搜尋關鍵函數（例如 `_build_prompt` 或 `handle`）
3. 修改 prompt 或邏輯
4. 重新執行系統測試

---

## 🚀 進階學習資源

### 延伸閱讀

1. **RAG（檢索增強生成）**：
   - [What is RAG? (中文)](https://aws.amazon.com/tw/what-is/retrieval-augmented-generation/)

2. **FAISS 向量搜尋**：
   - [FAISS 官方 GitHub](https://github.com/facebookresearch/faiss)
   - [Vector Similarity Search 介紹](https://www.pinecone.io/learn/vector-similarity/)

3. **Sentence Transformers**：
   - [官方文件](https://www.sbert.net/)
   - [中文教學](https://zhuanlan.zhihu.com/p/425115303)

4. **Pandas 資料處理**：
   - [Pandas 官方教學（中文）](https://pandas.pydata.org/docs/getting_started/intro_tutorials/index.html)

### 相關檔案

- **主控程式**：`/gptChat.py` - 接收用戶輸入並分派到對應 Agent
- **工具函數**：`/utils/` - 輔助功能（Ollama 客戶端、配置載入器等）
- **知識庫建立**：`/build_kb.py` - 產生 FAISS 索引的腳本
- **資料庫**：`/resultDB.db` - SQLite 資料庫檔案

---

## 📝 版本記錄

- **v2.0** (2025-01-14)：新增 Hybrid Agent，支援複雜多步驟查詢
- **v1.5**：新增 Cross-encoder 二階排序機制
- **v1.0**：基礎 SQL 與 Semantic Agent 實作

---

## 💬 需要幫助？

如果你在使用過程中遇到問題：
1. 檢查 `logs/` 資料夾的錯誤日誌
2. 確認 `.env` 檔案中的 `POWERAUTOMATE_URL` 設定正確
3. 檢查 `resultDB.db` 和 `kb_index.faiss` 是否存在
4. 查看主程式 `gptChat.py` 的 console 輸出

---

**🎉 恭喜！你已經了解 Agents 資料夾的運作原理了！**

記住：這些 Agent 就像你的智能助手，會自動選擇最佳方式來回答問題。放心使用，系統會處理好所有複雜的細節！
