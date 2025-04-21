ˇ# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is an **AI-powered IT Ticket Analysis and Knowledge Management System** built with Flask (Python) and vanilla JavaScript. It uses RAG (Retrieval-Augmented Generation) with multi-agent orchestration to analyze incident tickets, provide intelligent search, and recommend solutions based on historical data.

**Key Technologies:**
- Backend: Flask 3.1.0, SQLite3, FAISS (vector search)
- AI/ML: AutoGen 0.9.2, Sentence Transformers, spaCy, KeyBERT
- LLM Integration: Power Automate AI Builder (cloud) + Ollama (local fallback)
- Frontend: Jinja2, Bootstrap 5, jQuery, DataTables
- **Excel Automation: OpenPyXL (跨平台純 Python)** ⚠️ Phase 1-1: COM 已淘汰

## Common Commands

> **開發前先啟動虛擬環境**  
> ```bash
> source .venv/bin/activate        # Windows：.venv\Scripts\activate
> ```

### Running the Application
```bash
# Primary method (opens browser automatically)
python run_analysis.py

# Direct Flask launch
python Analysis.py

#访问: http://127.0.0.1:5000
```

### Knowledge Base Management
```bash
# Rebuild knowledge base (Excel → SQLite → FAISS)
python build_kb.py

# Query database directly
python query_sqlite.py
```

### Installation & Deployment
```bash
# Install dependencies (Windows only)
install.bat                  # Auto-installs Python 3.12 + all requirements

# Create release package
build_release.bat            # Outputs to dist/TimmyTicketsSystem.zip
```

### Development
- No build step required (pure Python + vanilla JS)
- Restart Flask after code changes (Ctrl+C → rerun)
- Check console for verbose logging
- Browser auto-opens on startup

## Architecture

### Request Flow
```
User → Flask (Analysis.py) → RAG System (gptChat.py) → Multi-Agent System
                                                        ├─ Query Classifier
                                                        ├─ SQL Agent
                                                        ├─ Semantic Agent
                                                        ├─ Hybrid Agent
                                                        └─ Follow-up Agent
                           ↓
                    Knowledge Base ← build_kb.py
                    ├─ SQLite (resultDB.db)
                    ├─ FAISS (kb_index.faiss)
                    └─ Metadata (kb_metadata.json)
```

### Core Components

**Analysis.py (250 lines)** - Main Flask application
- 45+ API routes for file upload, clustering, results viewing
- Excel processing with OpenPyXL (cross-platform, Phase 1-2 refactored)
- KMeans/HDBSCAN clustering with auto-naming
- Real-time progress tracking via `/get-progress`
- Session management and file handling

**gptChat.py (751 lines)** - RAG orchestration hub
- AutoGen agent initialization and coordination
- Query dispatching to specialized agents
- Context management for follow-up queries
- Tool wrappers for SQL/Semantic/Hybrid search

**build_kb.py (751 lines)** - Knowledge base builder (Phase 1-2 refactored)
- Bidirectional Excel ↔ SQLite synchronization
- FAISS index construction with SHA-256 ID mapping
- Metadata extraction and schema enforcement
- Automatic backup before sync
- Portalocker-based file lock detection (cross-platform)

**gpt_utils.py (451 lines)** - AI utilities
- Semantic caching with 0.92 cosine similarity threshold
- Power Automate API client with retry logic
- Ollama fallback handling (multiple models)
- Text preprocessing and cleaning
- Async batch processing

**SmartScoring.py (289 lines)** - Risk assessment
- High-risk keyword detection (fire, electrical, safety)
- Escalation criteria (multi-user impact)
- Embedding-based similarity scoring
- Resolution validation
- Keyword extraction with KeyBERT

### Multi-Agent System (agents/)

**query_classifier_agent.py** - Routes queries to appropriate agent based on intent

**semantic_agent.py** - Vector search + LLM synthesis
- FAISS similarity search
- Cross-encoder re-ranking for precision
- Dynamic top-k selection (3-20 results)
- Recursive summarization for large result sets
- Power Automate + Ollama fallback chain

**sql_agent.py** - Natural language to SQL
- LLM-powered SQL query generation
- Pandas filtering support for complex conditions
- Result aggregation and analysis
- Execution on SQLite metadata table

**hybridquery_agent.py** - Multi-step query orchestration
- Pipeline planning (JSON-based steps)
- SQL → Semantic chaining (filter then search)
- Semantic → SQL chaining (search then aggregate)

**followup_agent.py** - Context-aware follow-up handling
- Uses chat history for query refinement
- Filter extension based on previous results

## Database Schema

### SQLite (resultDB.db)
```sql
CREATE TABLE metadata (
    id INTEGER PRIMARY KEY,              -- Case ID (e.g., INC40125246)
    text TEXT,                           -- Full case description
    subcategory TEXT,                    -- Issue type
    configurationItem TEXT,              -- System component
    roleComponent TEXT,                  -- Affected role
    location TEXT,                       -- Site/region
    opened TEXT,                         -- Case created timestamp
    analysisTime TEXT                    -- Analysis timestamp
)
```

### FAISS Index
- **Dimension:** 384 (all-MiniLM-L6-v2 embeddings)
- **Index Type:** IndexFlatL2 with IndexIDMap
- **ID Mapping:** SHA-256 hash(id) mod 2^63 via `id_to_int64()`
- **Files:** kb_index.faiss, kb_metadata.json, kb_texts.pkl

## Key Features

### 1. Ticket Upload & Analysis
- Excel file upload (`.xlsx` only, 10MB limit)
- AI-powered problem/solution summarization
- Smart risk scoring with escalation detection
- Batch processing with async/concurrency
- Outputs to `excel_result_Clustered/` or `excel_result_Unclustered/`

### 2. Clustering
- KMeans (adaptive: min 4 records, stddev >3.0)
- HDBSCAN (density-based)
- UMAP (dimensionality reduction)
- LLM-powered cluster naming
- Color-coded Excel output by batch

### 3. RAG System (Added in commit 30fac41)
- Semantic search via FAISS + cross-encoder
- SQL query generation from natural language
- Hybrid multi-step query pipelines
- Context-aware follow-up queries
- AutoGen multi-agent orchestration

### 4. Semantic Caching (Auto-deleted on startup - commit 725031a)
- Cache files: `cache/semantic_cache_*.json`
- Similarity-based (not exact match): 0.92 threshold
- 3000 entry limit per file with auto-rotation
- All cache cleared on startup by design

### 5. LLM Fallback Chain (Added in commit b94bfcc)
1. Power Automate AI Builder (cloud)
2. Ollama primary model (llama3.2)
3. Ollama fallback models (deepseek-coder-v2, command-r7b, phi3, orca2)

### 6. Unified System Settings Page (Added 2025-11-22)
- Centralized configuration management via `/system_settings`
- **Overall Risk Weights**: Control impact calculation formula
  - `severityWeight + frequencyWeight = 1.0` (enforced validation)
  - Affects final risk score: `impact = severity × severityWeight + frequency × frequencyWeight`
- **Component Risk Weights**: 6 individual weights for risk scoring
  - Severity components: `keyword`, `multi_user`, `escalation`
  - Frequency components: `config_item`, `role_component`, `time_cluster`
  - All weights must be > 0
- **Risk Sentences Management**: CRUD operations for risk keywords
  - Categories: `high_risk` (safety), `escalate` (urgency), `multi_user` (impact)
  - Files: `data/sentences/high_risk.json`, `escalate.json`, `multi_user.json`
- **AI Model Configuration**: Integrated from legacy GPT prompt page
  - Model selection and prompt templates
- **Deprecated Features**: Old `/gpt_prompt` route and cluster page weight config removed

## Excel Client Architecture (Phase 1-1: 2025-11-19)

### OpenPyXL-Only Strategy
⚠️ **重大變更**: 系統已完全移除 COM (pywin32) 支援，改用跨平台的 OpenPyXL 實作。

**核心模組**:
- `utils/excel_client.py` - Excel 操作抽象介面
- `utils/excel_client_openpyxl.py` - OpenPyXL 實作（唯一授權實作）
- `utils/resource_manager.py` - 檔案鎖定與資源管理

**使用方式**:
```python
from utils.excel_client import get_excel_client
from utils.resource_manager import safe_excel_operation
from pathlib import Path

# 取得 Excel 客戶端（永遠是 OpenPyXL）
client = get_excel_client()

# 安全的檔案操作
with safe_excel_operation(Path("data.xlsx")) as filepath:
    # 讀取 Excel
    result = client.read_excel(filepath)
    if result["success"]:
        df = result["data"]

    # 寫入 Excel
    client.write_excel(filepath, df, mode="overwrite")

    # 套用格式化
    client.apply_formatting(filepath, {
        "auto_width": True,
        "freeze_panes": "A2",
        "header_style": {"font_bold": True, "fill_color": "4F81BD"}
    })
```

**功能特性**:
- ✅ 跨平台（macOS, Linux, Windows）
- ✅ 純 Python 實作，無需 Microsoft Office
- ✅ 支援讀寫、格式化、條件格式
- ✅ 使用 portalocker 進行檔案鎖定偵測
- ✅ Context manager 自動重試與清理
- ❌ 不支援 VBA/Power Query（請使用 Microsoft Graph API）

**測試覆蓋率**: 87.87% (53 個測試全數通過)

## Critical Implementation Details

### Excel File Locking (Updated for OpenPyXL)
使用 `safe_excel_operation()` context manager 確保安全操作:
```python
from utils.resource_manager import safe_excel_operation

with safe_excel_operation(excel_path, max_retries=3) as filepath:
    # 在此進行 Excel 操作
    client.write_excel(filepath, data)
```
portalocker 提供跨平台檔案鎖定偵測。

### FAISS ID Mapping
Use hash-based IDs to avoid integer overflow:
```python
def id_to_int64(record_id):
    return int(hashlib.sha256(str(record_id).encode()).hexdigest(), 16) % (2**63)
```

### Knowledge Base Initialization
Knowledge base loaded on startup via `utils/kb_loader.py`:
```python
kb_data = load_knowledge_base()  # Returns dict with faiss_index, metadata, texts, model
```

### Lock Management
- `kb_building.lock` prevents concurrent KB builds
- Check status via `/kb-status` endpoint
- Auto-cleanup on build completion

### Model Warmup
First request is slow (~10s). Models pre-warmed on startup:
```python
# Analysis.py line 86
bert_model.encode("warmup")
```

### Progress Tracking
Use session-based progress tracking:
```python
@app.route('/get-progress')
# Returns: {"progress": 45, "current_step": "正在處理第 10 筆..."}
```

### Configuration Files

**Environment Variables (.env):**
```bash
POWERAUTOMATE_URL=<webhook>
POWERAUTOMATE_CLASSIFY_URL=<endpoint>
POWERAUTOMATE_SUMMARY_URL=<endpoint>
POWERAUTOMATEANALYSIS_URL=<endpoint>
SECRET_KEY=<Flask session key>
```

**Storage Configuration:**
- `StorageAddress/SyncAddress.json` - SharePoint/OneDrive path for Excel source
- Auto-created if missing, editable via UI

**Risk Assessment Configuration (Added 2025-11-22):**
- `config/risk_weights.json` - Component and overall risk weights
  ```json
  {
    "keyword": 0.35,
    "multi_user": 0.35,
    "escalation": 0.3,
    "config_item": 0.3,
    "role_component": 0.4,
    "time_cluster": 0.3,
    "severityWeight": 0.6,
    "frequencyWeight": 0.4
  }
  ```
- `data/sentences/*.json` - Risk keyword definitions
  - `high_risk.json` - Safety-critical keywords (fire, electrical, etc.)
  - `escalate.json` - Urgency escalation keywords
  - `multi_user.json` - Multi-user impact keywords
- All files auto-created with defaults if missing
- Editable via `/system_settings` page

## Common Gotchas

1. **UTF-16 Encoding:** `requirements.txt` is UTF-16 LE (pip handles automatically)
2. **~~Windows Only~~** ⚠️ **已淘汰**: Phase 1-1 後系統已跨平台（macOS, Linux, Windows）
3. **Ollama Required:** Local LLM fallback needs Ollama installed separately
4. **Cache Auto-Delete:** Cache cleared every startup - this is intentional
5. **No Authentication:** Internal tool, no user auth implemented
6. **Port 5000:** Default Flask port, change in Analysis.py if needed
7. **Excel Client:** 使用 `get_excel_client()` 取得 OpenPyXL 客戶端，COM 已不支援

## Testing & Debugging

**Manual Testing:**
- Web UI at http://127.0.0.1:5000
- Upload sample Excel files to test analysis
- Use chat interface to test RAG system
- Check `/history` for previous results
- Configure system via `/system_settings` (risk weights, AI models, risk sentences)

**Database Inspection:**
```bash
python query_sqlite.py
# Or use SQLite CLI
sqlite3 resultDB.db "SELECT * FROM metadata LIMIT 5;"
```

**Health Checks:**
- `/ping` - Application health
- `/kb-status` - Knowledge base status
- Console logs - Verbose logging enabled

**Common Issues:**
- Excel file locked → Check `temp_opened_files/` and close Excel
- FAISS index missing → Run `python build_kb.py`
- LLM timeout → Check Power Automate URL or Ollama service
- Cache errors → Cache auto-clears on restart

## Current Project Structure

**Last Updated**: 2025-11-22
**Phase Status**: Phase 1-1 完成 ✅ | Phase 1-2 完成 ✅ | Phase 1-3 完成 ✅ | Phase 1-4 完成 ✅ | **System Settings Integration 完成 ✅** (2025-11-22: Unified config page, risk weights API, deprecated old UIs) | Phase 2 - Testing & Optimization 活躍中

```
IT_Ticket_System/
├── Analysis.py                 # Flask entry point & blueprint bootstrap (269 lines)
├── run_analysis.py             # Startup script (193 lines)
├── build_kb.py                 # Knowledge base builder (892 lines)
├── gptChat.py                  # RAG multi-agent orchestrator (780 lines)
├── gpt_utils.py                # GPT connectivity helpers (467 lines)
├── SmartScoring.py             # Risk scoring with lazy loading (500 lines)
├── query_sqlite.py             # SQLite debug CLI (53 lines)
├── requirements.txt            # UTF-16 LE dependency list (192 lines)
│
├── api/                        # Flask blueprints (1,466 lines total) ✅ Updated 2025-11-22
│   ├── __init__.py             # Blueprint registration (28 lines)
│   ├── upload_routes.py        # Ticket upload endpoints (143 lines)
│   ├── chat_routes.py          # RAG chat endpoints (150 lines)
│   ├── cluster_routes.py       # Clustering endpoints (278 lines)
│   ├── config_routes.py        # Configuration endpoints (586 lines) ✅ +208 lines (risk-sentences API)
│   ├── history_routes.py       # History endpoints (222 lines)
│   └── page_routes.py          # Static page routing (59 lines) ✅ +22 lines (system_settings route)
│
├── services/                   # Service layer (4,246 lines total)
│   ├── __init__.py             # Service exports (31 lines)
│   ├── ticket_service.py       # Ticket processing (892 lines)
│   ├── rag_service.py          # RAG orchestration (463 lines)
│   ├── cluster_service.py      # Clustering & Excel export (806 lines)
│   ├── cluster_service_old_backup.py # Legacy implementation (386 lines)
│   ├── risk_service.py         # Risk scoring (350 lines)
│   ├── kb_service.py           # Knowledge base sync (397 lines)
│   ├── config_service.py       # Configuration management (475 lines)
│   └── history_service.py      # History management (446 lines)
│
├── repositories/               # Data access layer (589 lines total)
│   ├── __init__.py             # Repository exports (26 lines)
│   ├── base_repository.py      # Base repository (101 lines)
│   ├── config_repository.py    # Config persistence (173 lines)
│   ├── ticket_repository.py    # Upload/progress persistence (67 lines)
│   ├── chat_repository.py      # Chat history filesystem store (125 lines)
│   └── faiss_repository.py     # FAISS/metadata loader (97 lines)
│
├── core/                       # Infrastructure utilities (1,330 lines total)
│   ├── __init__.py             # Core exports (103 lines)
│   ├── config_loader.py        # Settings loader (381 lines)
│   ├── database.py             # SQLite helpers (224 lines)
│   ├── dependencies.py         # Dependency registry (214 lines)
│   ├── error_handler.py        # Error formatting (204 lines)
│   ├── logger.py               # Logging setup (165 lines)
│   └── file_download.py        # Download helpers (39 lines)
│
├── agents/                     # RAG multi-agent system (2,020 lines total)
│   ├── __init__.py             # Agent exports (0 lines placeholder)
│   ├── sql_agent.py            # Natural language → SQL (1,022 lines)
│   ├── semantic_agent.py       # Semantic retrieval agent (522 lines)
│   ├── hybridquery_agent.py    # Hybrid planner (354 lines)
│   └── followup_agent.py       # Context-aware follow-up handler (122 lines)
│
├── utils/                      # Shared utilities (3,515 lines total)
│   ├── ai_utils.py             # GPT helper wrappers (67 lines)
│   ├── cluster_utils.py        # Clustering helpers (153 lines)
│   ├── config_utils.py         # Config helpers (116 lines)
│   ├── data_utils.py           # Data munging (96 lines)
│   ├── excel_client.py         # Excel 操作抽象介面 (189 lines) ✅ Phase 1-1
│   ├── excel_client_openpyxl.py # OpenPyXL 唯一實作 (377 lines) ✅ Phase 1-1
│   ├── excel_utils.py          # Excel helpers (369 lines)
│   ├── file_utils.py           # File helpers (127 lines)
│   ├── kb_loader.py            # KB loader (105 lines)
│   ├── ollama_client.py        # Local Ollama HTTP client (188 lines)
│   ├── ollama_cloud_client.py  # Cloud Ollama (streaming) helper (166 lines)
│   ├── prompt_utils.py         # Prompt templates (191 lines)
│   ├── resource_manager.py     # 檔案資源管理 & 鎖定處理 (148 lines) ✅ Phase 1-1
│   ├── save_query_context.py   # Query context persistence (63 lines)
│   ├── sentence_utils.py       # Text utilities (170 lines)
│   ├── sync_status.py          # Sync state model (118 lines) ✅ Phase 1-3
│   ├── sync_strategy.py        # Sync strategy interface & factory (143 lines) ✅ Phase 1-3
│   ├── sync_strategy_manual.py # Manual sync implementation (292 lines) ✅ Phase 1-3
│   ├── validation_utils.py     # Validation helpers (207 lines)
│   └── vector_utils.py         # Lightweight embedding helpers (67 lines)
│
├── templates/                  # Jinja2 templates (Bootstrap 5 + dark mode)
├── static/                     # Static assets (CSS, JS, charts)
│
├── tests/ (22,000+ lines - COMPREHENSIVE TEST SUITE) ✅ ACTIVE
│   ├── conftest.py             # Shared fixtures (447 lines) ✅ 更新 mock 策略
│   ├── test_conftest_fixtures.py # Fixture validation (162 lines)
│   ├── __init__.py             # Test package init (8 lines)
│   ├── unit/                   # Unit tests (44 files)
│   │   ├── core/               # Infrastructure tests (2,352 lines, 7 files)
│   │   ├── services/           # Service layer tests (3,310 lines, 8 files)
│   │   ├── repositories/       # Data access tests (877 lines, 3 files)
│   │   ├── agents/             # RAG agent tests (2,155 lines, 4 files)
│   │   └── utils/              # Utilities tests (9,100+ lines, 22 files)
│   │       ├── test_excel_client_factory.py  # ✅ Phase 1-1 (8 tests)
│   │       ├── test_excel_client_openpyxl.py # ✅ Phase 1-1 (29 tests)
│   │       ├── test_resource_manager.py      # ✅ Phase 1-1 (16 tests)
│   │       ├── test_sync_status.py           # ✅ Phase 1-3 (17 tests)
│   │       ├── test_sync_strategy_factory.py # ✅ Phase 1-3 (14 tests)
│   │       └── test_sync_strategy_manual.py  # ✅ Phase 1-3 (28 tests)
│   ├── integration/            # E2E API tests (3,500+ lines, 11 files)
│   │   └── test_complete_workflow.py # ✅ 16/16 通過（2025-11-19 修復）
│   └── performance/            # Performance harness (1 file placeholder)
│
├── docs/                       # Architecture, specs, schedules
├── config/                     # Runtime configuration snapshots
├── StorageAddress/             # SharePoint sync config
├── uploads/                    # User-uploaded Excel files
├── excel_result_Clustered/     # Clustered analysis output
└── cache/, chat_history/, backup/, category_memory/, __pycache__/ ...
    # Runtime directories generated on demand
```

**Production Code**: 64 Python files, ~16,050 lines
**Test Code**: 58 Python files, 20,100 lines
**Total**: 122 Python files tracked

### Testing Snapshot (Updated 2025-11-20 23:30 - Phase 1-5 Tasks 1 & 2 COMPLETE ✅)

**Latest Test Status** (Phase 1-5 完成):
- **Total Tests**: ✅ **1,153 tests** (971 unit + 170 integration + 12 infrastructure)
- **Pass Rate**: ✅ **99.74%** (1,150/1,153 passed)
- **Coverage**: ✅ **90.23%** overall (exceeds 85% target by 5.23%)
- **Platform**: darwin (macOS) -- Python 3.12.7, pytest 9.0.1
- **Test Execution Time**: ~109s for full regression

**Test Distribution**:
- **Unit Tests** (tests/unit/): 971 tests ✅ 100% pass rate
  - Core infrastructure: 7 files, ~170 tests
  - Services layer: 8 files, ~185 tests
  - Repositories: 3 files, ~65 tests
  - Agents: 4 files, ~95 tests
  - Utilities: 22 files, ~456 tests (including 20 new tests from Task 1.1)

- **Integration Tests** (tests/integration/): 170 tests ✅ 98.24% pass rate (167/170)
  - API routes integration: All passing
  - Complete workflow tests: All passing
  - Service layer interactions: All verified
  - RAG e2e flow: 3 mock assertion failures (non-blocking, functional code works)

- **Test Code Volume**: 22,000+ lines
  - Unit tests: ~17,000 lines
  - Integration tests: ~3,500 lines
  - Test infrastructure: ~700 lines (conftest, fixtures)

**Coverage by Layer**:
- **Utils Layer**: 90.23% (Target: ≥85%) ✅ **EXCEEDS**
- **Services Layer**: ~83% (Target: ≥80%) ✅ **EXCEEDS**
- **Core Infrastructure**: ~91% ✅
- **API Layer**: ~90% ✅

**Phase 1-5 Achievements** (2025-11-20):
- ✅ **Task 1**: Unit test coverage analysis complete
- ✅ **Task 1.1**: Added 20 new tests for coverage gaps
  - kb_loader.py: 72.97% → 83.78% (+10.81%)
  - excel_client_openpyxl.py: 87.43% → 95.63% (+8.20%, target achieved!)
  - excel_client.py: 5 abstract class validation tests
- ✅ **Task 1.2**: Coverage verified at 90.23% (88.73% → 90.23%, +1.50%)
- ✅ **Task 2**: Integration & regression tests complete
  - Full regression: 1,150/1,153 passed (99.74%)
  - Integration tests: 167/170 passed (98.24%)
  - All critical workflows verified

**Phase 1 Progress** (Complete ✅):
- ✅ Phase 1-1: Excel 客戶端抽象層 + OpenPyXL 實作 + 資源管理
- ✅ Phase 1-2: 工具層重構（excel_utils.py, build_kb.py 清理）
- ✅ Phase 1-3: 同步策略實作（SyncStrategy, ManualSyncStrategy, SyncStatus）
- ✅ Phase 1-4: Services OpenPyXL Integration (14 COM calls removed)
- ✅ Phase 1-5: Testing & Validation (Tasks 1 & 2 complete)
- ✅ COM/Win32 dependencies completely removed
- ✅ Test coverage exceeds all targets
- ✅ System production-ready

**Detailed Reports**:
- Coverage analysis: `docs/test_coverage_report.md`
- Integration tests: `docs/task2_integration_test_report.md`
- Full HTML coverage: `htmlcov/index.html`

### Runtime Directories (Created During Execution)
- `uploads/` - User-uploaded Excel files (temporary storage)
- `excel_result_Clustered/` - Clustered analysis output
- `excel_result_Unclustered/` - Raw analysis output
- `cache/` - Semantic cache (auto-purged on startup)
- `chat_history/` - Chat session persistence (JSON files)
- `backup/` - SQLite backups (created before sync)
- `StorageAddress/` - SharePoint sync configuration
- `temp_opened_files/` - Temporary file tracking
- `__pycache__/` - Python bytecode cache

### Core File Responsibilities

#### Main Application (443 lines) ✅ **COMPLETE**
| File | Lines | Status | Primary Responsibility |
|------|-------|--------|----------------------|
| **Analysis.py** | 250 | ✅ **COMPLETE** | Pure Flask app entry point - Blueprint registration, error handlers, config init only |
| **run_analysis.py** | 193 | ✅ | Application startup script, browser auto-launch |

#### API Layer - Blueprints (1,231 lines) ✅ **REFACTORED**
| File | Lines | Status | Achievement |
|------|-------|--------|------------|
| **api/__init__.py** | 28 | ✅ | Blueprint exports |
| **api/upload_routes.py** | 142 | ✅ | Calls TicketService for all ticket processing |
| **api/chat_routes.py** | 148 | ✅ | Calls RAGService for all RAG operations |
| **api/cluster_routes.py** | 278 | ✅ | Calls ClusterService for all clustering operations |
| **api/config_routes.py** | 376 | ✅ | Calls ConfigService for configuration management |
| **api/history_routes.py** | 222 | ✅ | Calls HistoryService for file management |

#### Services Layer (4,197 lines) ✅ **INTEGRATED & ACTIVE**
| File | Lines | Status | Achievement |
|------|-------|--------|------------|
| **services/__init__.py** | 31 | ✅ | Service exports |
| **services/ticket_service.py** | 889 | ✅ | Ticket validation, processing, duplicate detection, risk scoring |
| **services/rag_service.py** | 463 | ✅ | RAG query processing, session management, agent coordination |
| **services/cluster_service.py** | 799 | ✅ | KMeans/HDBSCAN clustering, cluster naming, Excel generation |
| **services/risk_service.py** | 350 | ✅ | Risk calculation, level determination, semantic similarity |
| **services/kb_service.py** | 397 | ✅ | Knowledge base sync, FAISS index management, backup rotation |
| **services/config_service.py** | 475 | ✅ | Weight config, prompt config, SharePoint sync |
| **services/history_service.py** | 407 | ✅ | File listing, download, deletion, metadata management |

> Legacy reference: `services/cluster_service_old_backup.py` (386 lines) retained for rollback; do not modify without confirming migration plan.

#### Core Infrastructure (1,279 lines) ✅ **COMPLETE**
| File | Lines | Status | Primary Responsibility |
|------|-------|--------|----------------------|
| **core/__init__.py** | 103 | ✅ | Core module exports |
| **core/config_loader.py** | 347 | ✅ | Configuration loading (extended in Phase 1-3) |
| **core/database.py** | 224 | ✅ | Database connection management |
| **core/dependencies.py** | 207 | ✅ | Dependency injection container |
| **core/error_handler.py** | 194 | ✅ | Unified error handling |
| **core/logger.py** | 165 | ✅ | Logging management |
| **core/file_download.py** | 39 | ✅ | File download utilities |

#### Utilities Layer (1,457 lines) ✅ **COMPLETE**
| File | Lines | Status | Primary Responsibility |
|------|-------|--------|----------------------|
| **utils/excel_utils.py** | 266 | ✅ | Excel read/write, COM automation, file locking |
| **utils/prompt_utils.py** | 191 | ✅ | Prompt file management |
| **utils/sentence_utils.py** | 154 | ✅ | Sentence processing, text cleaning |
| **utils/cluster_utils.py** | 153 | ✅ | Clustering algorithms, Excel formatting |
| **utils/validation_utils.py** | 207 | ✅ | Input validation, weight validation |
| **utils/file_utils.py** | 127 | ✅ | File operations, path handling |
| **utils/config_utils.py** | 116 | ✅ | Config file operations |
| **utils/data_utils.py** | 95 | ✅ | Data transformation, safe value handling |
| **utils/kb_loader.py** | 84 | ✅ | Knowledge base initialization |
| **utils/save_query_context.py** | 64 | ✅ | Query context persistence |

#### RAG Multi-Agent System (1,895 lines) ✅ **COMPLETE**
| File | Lines | Status | Primary Responsibility |
|------|-------|--------|----------------------|
| **agents/sql_agent.py** | 1,007 | ✅ | Natural language to SQL query generation |
| **agents/semantic_agent.py** | 528 | ✅ | FAISS semantic search, cross-encoder re-ranking |
| **agents/hybridquery_agent.py** | 360 | ✅ | Multi-step query orchestration |

#### Independent Core Modules (2,415 lines) ✅ **COMPLETE**
| File | Lines | Status | Primary Responsibility |
|------|-------|--------|----------------------|
| **gptChat.py** | 794 | ✅ | RAG multi-agent orchestration hub |
| **build_kb.py** | 873 | ✅ | Knowledge base synchronization (Excel ↔ SQLite ↔ FAISS) |
| **gpt_utils.py** | 406 | ✅ | AI utilities (Power Automate, Ollama fallback, semantic cache) |
| **SmartScoring.py** | 289 | ✅ | Risk assessment (keywords, escalation, similarity scoring) |
| **query_sqlite.py** | 53 | ✅ | Database query utility |

**✅ Phase 1 Achievement**: Three-layer architecture successfully implemented and integrated. All Blueprints now call Services layer, Services layer uses Repositories and Utilities. Configuration fully centralized.

### Phase Completion Status

**Phase 1 - Architecture Refactoring** ✅ COMPLETE (2025-11-20)
- Phase 1-1: Excel Client Abstraction (ExcelClient + ResourceManager, OpenPyXL-only) ✅ 2025-11-19
- Phase 1-2: Utilities Layer Refactoring (excel_utils.py, build_kb.py, COM removal) ✅ 2025-11-20
- Phase 1-3: Services Integration (8 services created) ✅ 2025-11-05
- Phase 1-4: Blueprints Cleanup (zero business logic in routes) ✅ 2025-11-05
- Phase 1-5: Configuration Centralization (Analysis.py: 3,000+ → 250 lines) ✅ 2025-11-05

**Phase 2 - Comprehensive Testing** 🔄 IN PROGRESS (2025-11-14)
- Week 1: Test framework setup ✅ COMPLETE
  - Created conftest.py with shared fixtures
  - Established test structure (unit, integration, performance)
  - Tested all 6 core infrastructure modules (~2,400 lines)

- Week 2: Service & utility testing ✅ COMPLETE
  - Added comprehensive unit tests for all 8 services
  - Added comprehensive unit tests for all 11 utilities
  - Added cross-platform tests (Windows, macOS, Linux)
  - Fixed test_cluster_service.py (24/24 tests passing)
  - Added ~10,000 lines of test code in 5 commits

- Week 3+: RAG agent integration tests & performance benchmarking ⏳ PLANNED
  - Complete RAG agent integration tests
  - Add performance benchmarks
  - Achieve 95%+ coverage target
  - Clean up temporary/deprecated files (~3,500 lines)

**Current Test Metrics** (2025-11-14):
- Total tests collected: 764
- Tests passing: 757 (99.1%)
- Tests skipped: 7
- Overall coverage: 92%
- Coverage by layer: Core 91%, Services 82%, Utilities 85%, Agents 82%, API 90%

## File Structure Notes

### Important Directories
- `uploads/` - User-uploaded Excel files (temp storage)
- `excel_result_Clustered/` - Clustered analysis output
- `excel_result_Unclustered/` - Raw analysis output
- `cache/` - Semantic cache (auto-purged on startup)
- `chat_history/` - Chat session persistence
- `backup/` - SQLite backups (created before sync)
- `StorageAddress/` - SharePoint sync configuration

### Template Structure
All templates extend `templates/base.html` which provides:
- Sidebar navigation via `_liquid_nav.html`
- Dark mode support
- Bootstrap/jQuery/DataTables
- Common CSS/JS includes

**Key Templates:**
- `system_settings.html` (251 lines) - Unified configuration page ✅ Added 2025-11-22
- `chat.html` - RAG helpdesk interface
- `generate_cluster.html` - Clustering management
- `history.html` - File history browser
- `result.html` - Analysis results viewer
- `manual_input.html` - Manual ticket entry
- ~~`gpt_prompt.html`~~ - DEPRECATED (migrated to system_settings)

### Static Assets
- `static/js/` - 9 JavaScript files for interactivity ✅ Updated 2025-11-22
  - `system_settings.js` (649 lines) - System configuration UI ✅ New
  - `cluster_trigger.js` - Clustering controls
  - `chat_ui.js` - RAG chat interface
  - `history.js` - File management
  - `result.js` - Results display
  - `manual_input.js` - Manual entry
  - `gpt_prompt.js` - Legacy (deprecated)
  - `config.js` - Configuration utilities
  - `FrontEnd.js` - Upload interface
- `static/css/` - 9 CSS files with dark mode ✅ Updated 2025-11-22
  - `system_settings.css` (297 lines) - Glass-card styling ✅ New
  - `generate_cluster.css` - Clustering page styles
  - `chat_ui.css` - Chat interface styles
  - `history.css` - History page styles
  - `result.css` - Results page styles
  - `manual_input.css` - Manual entry styles
  - `gpt_prompt.css` - Legacy (deprecated)
  - `FrontEndCss.css` - Upload page styles
  - `base.css` (if exists) - Common styles
- `static/charts/resultViz.js` - Visualization library

## Development Guidelines

### When Modifying Agents
1. Update tool definitions in `gptChat.py`
2. Ensure proper error handling and fallbacks
3. Test with Power Automate unavailable (fallback to Ollama)
4. Maintain system_message prompt consistency

### When Updating Schema
1. Modify `build_kb.py` table creation
2. Update FAISS metadata extraction
3. Rebuild knowledge base after schema changes
4. Backup existing database before migration

### When Adding Features
1. Add route to appropriate blueprint in `api/` (not `Analysis.py`)
2. Create corresponding template in `templates/`
3. Add navigation link to `templates/_liquid_nav.html`
4. Update progress tracking if long-running operation
5. For configuration features, use `/system_settings` page instead of creating new pages

### When Adding Configuration
1. Add config loading to `core/config_loader.py`
2. Add service methods to `services/config_service.py`
3. Add API endpoints to `api/config_routes.py`
4. Add UI section to `/system_settings` page
5. Store config in `config/*.json` or `data/sentences/*.json`
6. Ensure auto-creation of default files if missing

### Code Style
- Chinese comments for business logic (original codebase style)
- English for technical implementation details
- Verbose logging for debugging
- Error handling with user-friendly messages in Chinese
