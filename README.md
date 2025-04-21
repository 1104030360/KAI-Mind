# KAI Mind

AI 驅動的知識分析與智慧管理平台，結合 Flask、RAG 多代理與 FAISS 檢索，協助快速彙整歷史事件、生成建議與風險評估。前端採 Jinja2 模板 + Bootstrap/vanilla JS，後端以 Blueprint + Service/Repository 分層，並整合多種自動化工具（Excel OpenPyXL、三層 LLM fallback: AI Builder → Cloud Ollama → Local Ollama）。

## 功能速覽
- **工單匯入與清洗**：支援 Excel 上傳、欄位驗證、批次轉換與結果輸出。
- **智慧搜尋／問答**：RAG 多代理系統（SQL、Semantic、Hybrid）結合 AutoGen，回應自然語言查詢。
- **聚類與命名**：提供 KMeans/HDBSCAN/UMAP，並以 LLM 生成群集摘要與報表。
- **風險評分**：SmartScoring 判斷高風險關鍵字、多人影響與升級條件。
- **知識庫建置**：`build_kb.py` 自動同步 Excel/SQLite/FAISS，支援重建與備份。
- **設定與歷史管理**：Config/History Blueprint 提供 RESTful API 供前端管理。

## 系統架構
| 層級 | 主要檔案/行數 | 說明 |
| --- | --- | --- |
| 核心應用 | `Analysis.py` (250), `run_analysis.py` (193) | Flask 入口、啟動/預熱流程 |
| API Blueprints | `api/*.py` (~1,199) | 上傳、聊天、聚類、設定、歷史路由 |
| Services | `services/*.py` (~3,857) | 工單、RAG、聚類、風險、KB、設定、歷史等業務邏輯 |
| Repositories | `repositories/*.py` (294) | SQLite 與設定存取抽象 |
| Core | `core/*.py` (~1,310) | 設定載入、資料庫、DI、錯誤處理、logger、檔案工具 |
| Utils | `utils/*.py` (~1,669) | Excel、Prompt、句向量、驗證、檔案 I/O、Ollama 客戶端 |
| Agents | `agents/*.py` (~1,898) | SQL/Semantic/Hybrid RAG 代理協作 |
| 獨立模組 | `gptChat.py`, `build_kb.py`, `SmartScoring.py`, `gpt_utils.py`, `query_sqlite.py` | GPT 協調、KB 重建、風險評分、GPT 工具、SQLite CLI |
| 前端 | `templates/`, `static/css`, `static/js`, `static/charts` | Jinja 模板與靜態資源 |

更多細節請見 `docs/Architecture/backend-arch.md` 與 `docs/Architecture/frontend-arch.md`。

```mermaid
flowchart LR
    User((使用者)) -->|HTTP| Flask[Analysis.py / run_analysis.py]
    subgraph API_BPs[API Blueprints]
        upload[upload_routes]
        chat[chat_routes]
        cluster[cluster_routes]
        config[config_routes]
        history[history_routes]
    end
    Flask --> API_BPs
    API_BPs --> Services
    subgraph Services[Services Layer]
        ticket[ticket_service]
        rag[rag_service]
        clusterSvc[cluster_service]
        risk[risk_service]
        kb[kb_service]
        configSvc[config_service]
        historySvc[history_service]
    end
    Services --> Repos
    subgraph Repos[Repositories]
        configRepo[config_repository]
        baseRepo[base_repository]
    end
    Services --> Agents
    subgraph Agents[RAG Agents]
        sqlAgent[sql_agent]
        semanticAgent[semantic_agent]
        hybridAgent[hybridquery_agent]
    end
    Agents --> KB[(FAISS / SQLite / Excel)]
    Services --> Utils
    subgraph Utils[Utils & Core]
        utilsBlock[utils/*.py]
        coreBlock[core/*.py]
    end
    Flask --> Templates[templates + static]
```

## 專案目錄（摘要）
```
.
├── Analysis.py                    # Flask 主程式
├── run_analysis.py                # 啟動腳本（預熱模型）
├── api/                           # Blueprint 路由
├── services/                      # 業務邏輯
├── repositories/                  # 資料存取抽象
├── core/                          # 設定、DB、DI、Logger
├── agents/                        # SQL / Semantic / Hybrid 代理
├── utils/                         # Excel、Prompt、句向量、驗證等工具
├── templates/                     # Jinja 頁面
├── static/{css,js,charts}/        # 前端資源
├── docs/                          # 架構、排程、設計與報告
├── tests/                         # 單元/整合測試（建議新增）
├── archive_storage/               # 備份與執行期檔案（已列入 .gitignore）
└── requirements*.txt              # 依賴（`requirements.txt` 為 UTF-16 LE）
```

## 開發環境與安裝
1. **Python 版本**：建議 3.10+。
2. **建立虛擬環境**
   ```bash
   python -m venv .venv
   source .venv/bin/activate           # Windows 使用 .venv\Scripts\activate
   ```
3. **安裝依賴**
   ```bash
   pip install -r requirements.txt     # 注意該檔為 UTF-16 LE
   ```
4. **環境變數**：於 `.env` 設定 Power Automate URL、API Key、Flask `SECRET_KEY` 等敏感資訊；請勿提交到版本控制。

## 執行服務

### 方式一：本地執行（開發）
```bash
# 推薦方式：同時啟動 Flask 並預熱嵌入模型
python run_analysis.py

# 或直接啟動 Flask
python Analysis.py

# 預設網址
http://127.0.0.1:3333
```

### 方式二：Docker 容器（推薦）

> 詳細說明請參閱 [DOCKER.md](./DOCKER.md)

```bash
# 1. 複製環境變數範例
cp .env.docker.example .env

# 2. 編輯 .env 設定 SECRET_KEY（必要）
#    產生金鑰：python -c "import secrets; print(secrets.token_hex(32))"

# 3. 建置並啟動（首次約 10-15 分鐘）
docker compose up -d --build

# 4. 查看日誌
docker compose logs -f kai-mind

# 5. 訪問應用程式
open http://localhost:3333
```

**Docker 常用指令：**
```bash
# 停止服務
docker compose down

# 重新建置（程式碼更新後）
docker compose build --no-cache && docker compose up -d

# 進入容器 shell
docker compose exec kai-mind bash

# 在容器內重建知識庫
docker compose exec kai-mind python build_kb.py

# 正式環境部署
docker build -t kai-mind:latest .
docker compose -f docker-compose.prod.yml up -d

# 含本地 Ollama（離線 LLM）
docker compose -f docker-compose.yml -f docker-compose.ollama.yml up -d
```

**⚠️ Docker 功能限制：**
- **同步路徑（Storage Address）功能無法使用**：Docker 容器有獨立的檔案系統，無法存取 host 機器的路徑（如 `/Users/...` 或 `C:\Users\...`）。如需使用同步路徑功能，請改用本地執行方式（方式一）。

## 知識庫管理流程
1. 更新 Excel 原始資料前，確保關閉所有 Excel 進程（避免 COM 鎖檔）。
2. 執行 `python build_kb.py`：
   - 匯入 Excel → SQLite（`resultDB.db`）
   - 建立/更新 FAISS index（`kb_index.faiss`, `kb_texts.pkl`）
   - 備份輸出位於 `archive_storage/`
3. 查詢 SQLite 可使用 `python query_sqlite.py`。

## 測試與品質
- 建議使用 `pytest`，測試位於 `tests/`：
  - `tests/unit/`：模組單元測試（Agents、Utils、Services）。
  - `tests/integration/`：RAG 工作流程、KB 同步、工單匯入等整合測試。
  - 可另外建立 `tests/performance/`、`tests/e2e/` 以覆蓋性能與端對端流程。
- 執行指令：
  ```bash
  pytest -q
  ```
- 覆蓋率設定：調整 `.coveragerc` 以涵蓋 `ticket_service.py`、`SmartScoring.py`、`build_kb.py` 等關鍵檔案。

## 前端開發備註
- 所有模板需繼承 `templates/base.html`，避免重複結構。
- 共用 JavaScript 請放置於 `static/js/`，並避免內嵌於 HTML。
- Bootstrap 5 + jQuery + DataTables 為主要 UI 元件，靜態圖表配置於 `static/charts/`。

## 相關文件
- `CLAUDE.md` / `AGENTS.md` / `GEMINI.md`：代理開發指南與操作守則。
- `docs/schedule-mustupdate/`：計畫、TODO、report 與階段排程。
- `docs/dev-prompts/`：開發提示與自動化流程。
- `docs/Architecture/`：後端/前端詳細架構與層級說明。

## 注意事項
- 檔案備份與暫存資料均已集中在 `archive_storage/`，並加入 `.gitignore`，請勿直接修改其中內容；若需恢復備份，請將檔案複製回根目錄。
- Excel 自動化已全面改用 `openpyxl` + `portalocker`，完全跨平台（macOS/Linux/Windows），COM/pywin32 依賴已移除。
- AI Builder、Cloud Ollama、Local Ollama、FAISS 等外部服務若調整設定，請同步更新 `docs/` 內相關說明與 `.env.example`。

歡迎依既有分層擴充功能，並在提交前執行 `python run_analysis.py` 與 `pytest -q` 以確保功能及測試均通過。
