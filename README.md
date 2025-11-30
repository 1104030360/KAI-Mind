<div align="center">

# 🧠 KAI Mind

**AI-Powered Knowledge Analysis & Intelligent Management Platform**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![AutoGen](https://img.shields.io/badge/AutoGen-0.9-FF6F00?style=for-the-badge&logo=microsoft&logoColor=white)](https://github.com/microsoft/autogen)
[![FAISS](https://img.shields.io/badge/FAISS-1.11-0467DF?style=for-the-badge&logo=meta&logoColor=white)](https://github.com/facebookresearch/faiss)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

**智慧工單分析系統** — 結合 RAG 多代理架構、向量檢索與風險評估，打造企業級 IT 服務管理解決方案

[快速開始](#-快速開始) •
[功能特色](#-功能特色) •
[系統架構](#-系統架構) •
[Docker 部署](#-docker-部署) •
[API 文件](#-api-endpoints)

</div>

---

## 📖 簡介

**KAI Mind** 是一個 AI 驅動的知識分析與智慧管理平台，專為 IT 服務台與事件管理設計。系統結合 Flask 後端、RAG（Retrieval-Augmented Generation）多代理架構與 FAISS 高效向量檢索，協助團隊快速彙整歷史事件、生成智慧建議與風險評估。

### 核心技術棧

| 類別 | 技術 |
|------|------|
| **後端框架** | Flask 3.1 + Blueprint + Service/Repository 分層架構 |
| **AI/ML** | [Microsoft AutoGen](https://github.com/microsoft/autogen) 多代理協作 + [Sentence Transformers](https://sbert.net/) 語義嵌入 |
| **向量檢索** | [FAISS](https://github.com/facebookresearch/faiss)（Facebook AI Similarity Search）|
| **LLM 整合** | 三層 Fallback：AI Builder → Cloud Ollama → Local Ollama |
| **資料處理** | OpenPyXL（Excel）+ SQLite + Cross-Encoder Reranking |
| **前端** | Jinja2 + Bootstrap 5 + DataTables + vanilla JS |
| **容器化** | Docker + Docker Compose（開發/生產環境）|

---

## ✨ 功能特色

<table>
<tr>
<td width="50%">

### 📥 工單匯入與清洗
- Excel 批次上傳與欄位驗證
- 自動資料清洗與格式轉換
- 結構化輸出與報表生成

### 🔍 智慧搜尋與問答
- **RAG 多代理系統**：SQL、Semantic、Hybrid 三種查詢模式
- AutoGen 協作框架驅動的自然語言理解
- Cross-Encoder 語義重排序提升檢索精度

### 📊 智慧聚類分析
- 支援 KMeans / HDBSCAN / UMAP 演算法
- LLM 自動生成群集摘要與命名
- 互動式視覺化報表

</td>
<td width="50%">

### ⚠️ 風險評分引擎
- **SmartScoring**：多維度風險評估
- 高風險關鍵字識別與多人影響分析
- 3×3 風險矩陣與升級條件判定

### 📚 知識庫管理
- Excel ↔ SQLite ↔ FAISS 三向同步
- 增量更新與完整備份機制
- 版本控制與回滾支援

### 🔧 系統管理
- RESTful API 設定管理
- 對話歷史追蹤與分析
- 完整的錯誤處理與日誌記錄

</td>
</tr>
</table>

---

## 🏗️ 系統架構

### 分層架構概覽

| 層級 | 模組 | 說明 |
|------|------|------|
| **入口層** | `Analysis.py`, `run_analysis.py` | Flask 主程式與啟動腳本（模型預熱）|
| **API 層** | `api/*.py` | Blueprint 路由：上傳、聊天、聚類、設定、歷史 |
| **服務層** | `services/*.py` | 業務邏輯：工單、RAG、聚類、風險、KB 等服務 |
| **倉儲層** | `repositories/*.py` | 資料存取抽象（SQLite、設定檔）|
| **核心層** | `core/*.py` | 設定載入、資料庫、DI、錯誤處理、Logger |
| **工具層** | `utils/*.py` | Excel、Prompt、句向量、驗證、Ollama 客戶端 |
| **代理層** | `agents/*.py` | RAG 代理：SQL、Semantic、Hybrid 協作 |
| **前端層** | `templates/`, `static/` | Jinja2 模板 + CSS/JS 資源 |

### 架構流程圖

```mermaid
flowchart TB
    subgraph Client["🖥️ 客戶端"]
        User[("👤 使用者")]
    end

    subgraph Flask["🌐 Flask Application"]
        Entry["Analysis.py<br/>run_analysis.py"]
        
        subgraph Blueprints["API Blueprints"]
            Upload["📤 upload_routes"]
            Chat["💬 chat_routes"]
            Cluster["📊 cluster_routes"]
            Config["⚙️ config_routes"]
            History["📜 history_routes"]
        end
    end

    subgraph Services["⚙️ Services Layer"]
        TicketSvc["ticket_service"]
        RagSvc["rag_service"]
        ClusterSvc["cluster_service"]
        RiskSvc["risk_service"]
        KbSvc["kb_service"]
    end

    subgraph Agents["🤖 RAG Multi-Agent"]
        SQLAgent["SQL Agent<br/><small>結構化查詢</small>"]
        SemanticAgent["Semantic Agent<br/><small>向量檢索</small>"]
        HybridAgent["Hybrid Agent<br/><small>混合查詢</small>"]
    end

    subgraph Storage["💾 Data Storage"]
        SQLite[("SQLite<br/>resultDB.db")]
        FAISS[("FAISS<br/>向量索引")]
        Excel[("Excel<br/>原始資料")]
    end

    subgraph LLM["🧠 LLM Fallback Chain"]
        AIBuilder["AI Builder<br/><small>首選</small>"]
        CloudOllama["Cloud Ollama<br/><small>備援</small>"]
        LocalOllama["Local Ollama<br/><small>離線</small>"]
    end

    User -->|HTTP| Entry
    Entry --> Blueprints
    Blueprints --> Services
    Services --> Agents
    Agents --> Storage
    Agents --> LLM
    AIBuilder -.->|失敗| CloudOllama
    CloudOllama -.->|失敗| LocalOllama
```

---

## 📁 專案目錄結構

```
KAI-Mind/
├── 📄 Analysis.py              # Flask 主程式入口
├── 📄 run_analysis.py          # 啟動腳本（含模型預熱）
├── 📄 build_kb.py              # 知識庫建置工具
├── 📄 SmartScoring.py          # 風險評分引擎
├── 📄 gptChat.py               # AutoGen RAG 協調器
│
├── 📂 api/                     # API Blueprint 路由
│   ├── upload_routes.py        # 工單上傳 API
│   ├── chat_routes.py          # 聊天問答 API
│   ├── cluster_routes.py       # 聚類分析 API
│   ├── config_routes.py        # 系統設定 API
│   └── history_routes.py       # 歷史記錄 API
│
├── 📂 services/                # 業務邏輯服務層
│   ├── ticket_service.py       # 工單處理服務
│   ├── rag_service.py          # RAG 查詢服務
│   ├── cluster_service.py      # 聚類分析服務
│   ├── risk_service.py         # 風險評估服務
│   └── kb_service.py           # 知識庫服務
│
├── 📂 agents/                  # RAG 多代理模組
│   ├── sql_agent.py            # SQL 結構化查詢代理
│   ├── semantic_agent.py       # 語義向量搜尋代理
│   └── hybridquery_agent.py    # 混合查詢代理
│
├── 📂 core/                    # 核心基礎設施
│   ├── config_loader.py        # 設定檔載入器
│   ├── database.py             # 資料庫連接管理
│   ├── dependencies.py         # 依賴注入容器
│   └── error_handler.py        # 全域錯誤處理
│
├── 📂 utils/                   # 工具函式庫
│   ├── excel_utils.py          # Excel 處理工具
│   ├── prompt_utils.py         # Prompt 模板工具
│   ├── sentence_utils.py       # 句向量工具
│   └── ollama_client.py        # Ollama API 客戶端
│
├── 📂 templates/               # Jinja2 頁面模板
├── 📂 static/                  # 前端靜態資源
│   ├── css/                    # 樣式表
│   ├── js/                     # JavaScript
│   └── charts/                 # 圖表配置
│
├── 📂 docs/                    # 專案文件
│   ├── Architecture/           # 架構設計文件
│   └── spec/                   # 規格說明
│
├── 📂 tests/                   # 測試套件
├── 📄 Dockerfile               # Docker 映像配置
├── 📄 docker-compose.yml       # Docker Compose 配置
└── 📄 requirements.txt         # Python 依賴清單
```

---

## 🚀 快速開始

### 系統需求

| 項目 | 要求 |
|------|------|
| **Python** | 3.10+ (推薦 3.12) |
| **記憶體** | 8GB+ (嵌入模型需要約 2GB) |
| **磁碟空間** | 2GB+ (含模型與依賴) |
| **作業系統** | macOS / Linux / Windows |

### 安裝步驟

```bash
# 1. 克隆專案
git clone https://github.com/1104030360/KAI-Mind.git
cd KAI-Mind

# 2. 建立虛擬環境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. 安裝依賴
pip install -r requirements.txt

# 4. 設定環境變數
cp .env.example .env
# 編輯 .env 設定必要的 API 金鑰

# 5. 啟動服務
python run_analysis.py
```

> 📌 **首次啟動**會自動下載 Sentence Transformer 模型（約 500MB），請耐心等待。

### 本地開發

```bash
# 推薦方式：同時預熱嵌入模型
python run_analysis.py

# 或直接啟動 Flask（無預熱）
python Analysis.py

# 訪問應用程式
open http://127.0.0.1:3333
```

---

## 🐳 Docker 部署

> 詳細說明請參閱 [DOCKER.md](./DOCKER.md)

### 快速部署

```bash
# 1. 複製環境變數範例
cp .env.docker.example .env

# 2. 設定 SECRET_KEY（必要）
python -c "import secrets; print(secrets.token_hex(32))"
# 將產生的金鑰填入 .env

# 3. 建置並啟動
docker compose up -d --build

# 4. 查看日誌
docker compose logs -f kai-mind

# 5. 訪問應用
open http://localhost:3333
```

### Docker 常用指令

```bash
# 停止服務
docker compose down

# 重新建置（程式碼更新後）
docker compose build --no-cache && docker compose up -d

# 進入容器 shell
docker compose exec kai-mind bash

# 在容器內重建知識庫
docker compose exec kai-mind python build_kb.py

# 生產環境部署
docker compose -f docker-compose.prod.yml up -d

# 含本地 Ollama（離線 LLM）
docker compose -f docker-compose.yml -f docker-compose.ollama.yml up -d
```

> ⚠️ **Docker 限制**：同步路徑（Storage Address）功能在容器中無法使用，因為無法存取主機檔案系統。如需此功能，請使用本地執行方式。

---

## 📚 知識庫管理

知識庫是系統的核心資料來源，支援 Excel → SQLite → FAISS 三向同步。

### 重建知識庫

```bash
# 確保關閉所有 Excel 程式（避免檔案鎖定）
python build_kb.py
```

**執行流程：**
1. 📥 讀取 Excel 原始資料
2. 💾 匯入 SQLite（`resultDB.db`）
3. 🔍 建立 FAISS 向量索引（`kb_index.faiss`）
4. 📦 備份輸出至 `archive_storage/`

### 查詢資料庫

```bash
# 使用內建 CLI 工具
python query_sqlite.py
```

---

## 🔌 API Endpoints

| 方法 | 端點 | 說明 |
|------|------|------|
| `POST` | `/api/upload` | 上傳 Excel 工單檔案 |
| `POST` | `/api/chat` | 發送自然語言查詢 |
| `GET` | `/api/chat/history/<id>` | 取得對話歷史 |
| `POST` | `/api/cluster/analyze` | 執行聚類分析 |
| `GET` | `/api/cluster/results` | 取得聚類結果 |
| `GET` | `/api/config` | 取得系統設定 |
| `PUT` | `/api/config` | 更新系統設定 |
| `GET` | `/health` | 健康檢查端點 |

---

## 🧪 測試

```bash
# 執行所有測試
pytest

# 執行並顯示覆蓋率
pytest --cov=. --cov-report=html

# 只執行單元測試
pytest tests/unit/

# 只執行整合測試
pytest tests/integration/
```

### 測試目錄結構

```
tests/
├── unit/           # 單元測試（Agents, Utils, Services）
├── integration/    # 整合測試（RAG 流程, KB 同步）
└── e2e/            # 端對端測試（可選）
```

---

## 🎨 前端開發

- 所有模板繼承 `templates/base.html`
- 共用 JavaScript 放置於 `static/js/`
- 使用 Bootstrap 5 + jQuery + DataTables
- 圖表配置位於 `static/charts/`

---

## 📖 相關文件

| 文件 | 說明 |
|------|------|
| [DOCKER.md](./DOCKER.md) | Docker 部署詳細指南 |
| [QUICK_START.md](./QUICK_START.md) | 快速啟動完整教學 |
| [docs/Architecture/](./docs/Architecture/) | 系統架構設計文件 |
| [docs/spec/](./docs/spec/) | 功能規格說明 |

---

## ⚠️ 注意事項

- **跨平台支援**：Excel 處理已全面採用 `openpyxl` + `portalocker`，支援 macOS/Linux/Windows
- **備份管理**：運行時備份位於 `archive_storage/`（已加入 `.gitignore`）
- **環境變數**：敏感資訊（API Key、SECRET_KEY）請設定於 `.env`，勿提交至版本控制
- **外部服務**：調整 AI Builder / Ollama / FAISS 設定時，請同步更新 `.env.example`

---

## 🤝 貢獻指南

歡迎貢獻！請遵循以下步驟：

1. Fork 此專案
2. 建立功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交變更 (`git commit -m 'Add some AmazingFeature'`)
4. 推送分支 (`git push origin feature/AmazingFeature`)
5. 開啟 Pull Request

**開發前請確保：**

```bash
# 執行服務測試
python run_analysis.py

# 執行單元測試
pytest -q
```

---

## 📄 授權

本專案採用 MIT 授權條款 - 詳見 [LICENSE](LICENSE) 檔案

---

<div align="center">

**Made with ❤️ for IT Service Management**

[回到頂部](#-kai-mind)

</div>
