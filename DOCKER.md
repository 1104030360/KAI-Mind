# KAI Mind Docker 容器化指南

> **版本**: 1.0
> **建立日期**: 2025-11-30
> **適用環境**: macOS, Linux, Windows (Docker Desktop)

---

## 目錄

1. [概述](#1-概述)
2. [快速開始](#2-快速開始)
3. [架構說明](#3-架構說明)
4. [檔案說明](#4-檔案說明)
5. [環境配置](#5-環境配置)
6. [常用指令](#6-常用指令)
7. [資料持久化](#7-資料持久化)
8. [故障排除](#8-故障排除)
9. [進階配置](#9-進階配置)

---

## 1. 概述

### 1.1 什麼是 Docker？

Docker 是一個容器化平台，可以將應用程式及其所有依賴打包成一個獨立的「容器」。這帶來以下好處：

- **一致性**：開發、測試、正式環境完全相同
- **隔離性**：應用程式不會影響主機系統
- **可攜性**：一次建置，到處運行
- **易於部署**：一行指令即可啟動完整環境

### 1.2 KAI Mind 容器化架構

```
┌─────────────────────────────────────────────────────────────┐
│                    Docker Host (您的電腦)                    │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────┐   │
│  │            kai-mind Container                        │   │
│  │  ┌─────────────────────────────────────────────┐    │   │
│  │  │  Python 3.12 + Flask + PyTorch + FAISS      │    │   │
│  │  │  ─────────────────────────────────────────  │    │   │
│  │  │  Port 3333 ←──────────────────────────────  │────┼───┼──→ Browser
│  │  └─────────────────────────────────────────────┘    │   │
│  │                      │                               │   │
│  │                      ▼                               │   │
│  │  ┌─────────────────────────────────────────────┐    │   │
│  │  │  Named Volumes (資料持久化)                  │    │   │
│  │  │  - kai-uploads    (使用者上傳)              │    │   │
│  │  │  - kai-config     (設定檔)                  │    │   │
│  │  │  - kai-chat       (對話歷史)                │    │   │
│  │  │  - kai-output-*   (分析輸出)                │    │   │
│  │  └─────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────┘   │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │          ollama Container (可選)                     │   │
│  │  Port 11434 ←── 本地 LLM 服務                       │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

### 1.3 系統需求

| 項目 | 最低需求 | 建議配置 |
|------|----------|----------|
| Docker | 20.10+ | 24.0+ |
| Docker Compose | 2.0+ | 2.20+ |
| RAM | 4 GB | 8 GB+ |
| 磁碟空間 | 10 GB | 20 GB+ |
| CPU | 2 cores | 4 cores+ |

---

## 2. 快速開始

### 2.1 前置準備

1. **安裝 Docker Desktop**
   - macOS: https://docs.docker.com/desktop/install/mac-install/
   - Windows: https://docs.docker.com/desktop/install/windows-install/
   - Linux: https://docs.docker.com/engine/install/

2. **確認 Docker 運行中**
   ```bash
   docker --version
   docker compose version
   ```

### 2.2 五分鐘快速啟動

```bash
# 1. 進入專案目錄
cd /path/to/KAI_Mind

# 2. 複製環境變數範例檔
cp .env.docker.example .env

# 3. 編輯 .env 設定 SECRET_KEY（必要）
# 產生安全金鑰：python -c "import secrets; print(secrets.token_hex(32))"
nano .env  # 或使用任何編輯器

# 4. 建置並啟動容器（首次約需 10-15 分鐘）
docker compose up -d --build

# 5. 查看啟動日誌
docker compose logs -f kai-mind

# 6. 等待看到 "Running on http://0.0.0.0:3333" 後，開啟瀏覽器
open http://localhost:3333  # macOS
# 或手動開啟瀏覽器訪問 http://localhost:3333
```

### 2.3 停止與清理

```bash
# 停止容器（保留資料）
docker compose down

# 停止並刪除資料卷（⚠️ 會刪除所有資料！）
docker compose down -v

# 完全清理（包含 image）
docker compose down -v --rmi all
```

---

## 3. 架構說明

### 3.1 Multi-stage Build

Dockerfile 使用兩階段建置以優化 image 大小：

```
Stage 1: builder (編譯環境)
├── 安裝 build-essential、libopenblas-dev 等編譯工具
├── 建立 Python 虛擬環境
├── 安裝 PyTorch (CPU-only)
├── 安裝其他 Python 依賴
└── 下載 spaCy 模型

        │
        ▼ 只複製必要檔案

Stage 2: runtime (執行環境)
├── 最小化基礎 image (python:3.12-slim-bookworm)
├── 只安裝執行期依賴 (libsqlite3-0, libopenblas0)
├── 複製虛擬環境（不含編譯工具）
├── 建立非 root 使用者
└── 設定 healthcheck 與 entrypoint
```

**結果**：
- 單階段 build：~5 GB
- Multi-stage：~2.5-3 GB（節省約 50%）

### 3.2 容器內部結構

```
/app (WORKDIR)
├── Analysis.py              # Flask 主程式
├── run_analysis.py          # 啟動腳本
├── requirements.docker.txt  # Python 依賴
├── docker-entrypoint.sh     # 容器初始化腳本
│
├── uploads/                 # [Volume] 使用者上傳
├── excel_result_Clustered/  # [Volume] 叢集分析輸出
├── excel_result_Unclustered/# [Volume] 原始分析輸出
├── config/                  # [Volume] 設定檔
├── chat_history/            # [Volume] 對話歷史
├── backup/                  # [Volume] 資料庫備份
├── logs/                    # [Volume] 應用程式日誌
├── data/sentences/          # [Volume] 風險關鍵字
├── StorageAddress/          # [Volume] 同步設定
│
├── resultDB.db              # [Container] SQLite 資料庫
├── kb_index.faiss           # [Container] FAISS 向量索引
├── kb_texts.pkl             # [Container] 知識庫文字
└── kb_metadata.json         # [Container] 知識庫 metadata
```

### 3.3 Entrypoint 流程

`docker-entrypoint.sh` 在容器啟動時執行：

```
1. 檢查 SECRET_KEY 是否設定
       ↓
2. 建立必要目錄結構
       ↓
3. 初始化預設設定檔（如不存在）
   - config/risk_weights.json
   - config/weight_config.json
   - data/sentences/*.json
       ↓
4. 清理舊的 lock 檔案
       ↓
5. 清空語意快取（by design）
       ↓
6. 顯示環境設定
       ↓
7. 執行主程式 (gunicorn 或 flask)
```

---

## 4. 檔案說明

### 4.1 Docker 相關檔案

| 檔案 | 用途 | 何時修改 |
|------|------|----------|
| `Dockerfile` | Image 建置定義 | 新增系統依賴時 |
| `docker-compose.yml` | 開發環境配置 | 修改 port、volume 時 |
| `docker-compose.prod.yml` | 正式環境配置 | 部署正式環境時 |
| `docker-compose.ollama.yml` | 本地 LLM 服務 | 需要離線 LLM 時 |
| `docker-entrypoint.sh` | 容器初始化腳本 | 新增初始化邏輯時 |
| `.dockerignore` | 排除不需要的檔案 | 新增大型檔案時 |
| `.env.docker.example` | 環境變數範例 | 新增環境變數時 |
| `requirements.docker.txt` | Python 依賴（UTF-8） | 新增套件時 |

### 4.2 環境變數說明

**.env 檔案內容**：

```bash
# === 必要設定 ===
SECRET_KEY=your-32-char-random-string-here

# === LLM 服務設定 ===
OLLAMA_CLOUD_BASE_URL=https://api.ollama.com
OLLAMA_API_KEY=your-api-key
OLLAMA_DEFAULT_MODEL=deepseek-coder-v2:latest
OLLAMA_LOCAL_BASE_URL=http://host.docker.internal:11434

# === 可選設定 ===
FLASK_ENV=development  # 或 production
DATABASE_PATH=resultDB.db
```

---

## 5. 環境配置

### 5.1 開發環境

```bash
# 使用預設 docker-compose.yml
docker compose up -d --build

# 特點：
# - Flask debug mode 啟用
# - 熱重載（需重新建置 image）
# - 詳細錯誤訊息
```

### 5.2 正式環境

```bash
# 1. 建置 image
docker build -t kai-mind:latest .

# 2. 建立正式環境設定
cp .env.docker.example .env.prod
# 編輯 .env.prod 設定安全的 SECRET_KEY

# 3. 啟動正式環境
docker compose -f docker-compose.prod.yml up -d

# 特點：
# - Gunicorn WSGI server（4 workers）
# - 資源限制（4 CPU, 8GB RAM）
# - 自動重啟
# - 健康檢查
# - 日誌輪替
```

### 5.3 含本地 Ollama

```bash
# 啟動主應用 + Ollama 服務
docker compose -f docker-compose.yml -f docker-compose.ollama.yml up -d

# 下載模型（首次需要）
docker compose exec ollama ollama pull llama3.2:latest

# 特點：
# - 本地 LLM 服務（無需網路）
# - 模型持久化儲存
# - 自動健康檢查
```

---

## 6. 常用指令

### 6.1 基本操作

```bash
# 啟動
docker compose up -d

# 停止
docker compose down

# 重啟
docker compose restart kai-mind

# 查看狀態
docker compose ps

# 查看日誌
docker compose logs -f kai-mind

# 進入容器 shell
docker compose exec kai-mind bash
```

### 6.2 維護操作

```bash
# 重建 image（程式碼更新後）
docker compose build --no-cache
docker compose up -d

# 重建知識庫
docker compose exec kai-mind python build_kb.py

# 查看資源使用
docker stats kai-mind-dev

# 列出所有 volumes
docker volume ls | grep kai
```

### 6.3 除錯指令

```bash
# 檢查容器健康狀態
docker inspect kai-mind-dev --format='{{.State.Health.Status}}'

# 查看容器內檔案
docker compose exec kai-mind ls -la /app

# 查看環境變數
docker compose exec kai-mind env | grep OLLAMA

# 測試 API
curl http://localhost:3333/ping
```

---

## 7. 資料持久化

### 7.1 Volume 類型說明

| Volume 名稱 | 容器路徑 | 說明 | 重要性 |
|-------------|----------|------|--------|
| kai-uploads | /app/uploads | 使用者上傳檔案 | ⭐⭐⭐ |
| kai-config | /app/config | 系統設定 | ⭐⭐⭐ |
| kai-chat | /app/chat_history | 對話記錄 | ⭐⭐ |
| kai-output-* | /app/excel_result_* | 分析結果 | ⭐⭐ |
| kai-backup | /app/backup | 資料庫備份 | ⭐⭐⭐ |
| kai-sentences | /app/data/sentences | 風險關鍵字 | ⭐⭐ |

### 7.2 資料備份

```bash
# 備份所有 volumes
for vol in $(docker volume ls -q | grep kai-mind); do
  docker run --rm -v $vol:/data -v $(pwd)/backup:/backup alpine \
    tar czf /backup/$vol-$(date +%Y%m%d).tar.gz -C /data .
done

# 備份容器內的資料檔案
docker compose exec kai-mind tar czf /tmp/data-backup.tar.gz \
  resultDB.db kb_index.faiss kb_texts.pkl kb_metadata.json
docker compose cp kai-mind:/tmp/data-backup.tar.gz ./backup/
```

### 7.3 資料還原

```bash
# 還原 volume
docker run --rm -v kai-mind-uploads:/data -v $(pwd)/backup:/backup alpine \
  tar xzf /backup/kai-mind-uploads-20251130.tar.gz -C /data

# 還原容器內檔案
docker compose cp ./backup/data-backup.tar.gz kai-mind:/tmp/
docker compose exec kai-mind tar xzf /tmp/data-backup.tar.gz -C /app
```

---

## 8. 故障排除

### 8.1 常見問題

#### 問題：容器啟動失敗
```bash
# 查看詳細錯誤
docker compose logs kai-mind

# 常見原因：
# 1. .env 檔案不存在 → cp .env.docker.example .env
# 2. Port 3333 被佔用 → 修改 docker-compose.yml 的 ports
# 3. 記憶體不足 → 增加 Docker 記憶體限制
```

#### 問題：無法連接 Ollama
```bash
# 檢查 Ollama 是否運行
docker compose exec kai-mind curl http://host.docker.internal:11434/api/tags

# 如果使用 docker-compose.ollama.yml
docker compose exec kai-mind curl http://ollama:11434/api/tags
```

#### 問題：建置失敗
```bash
# 清理快取重新建置
docker builder prune -af
docker compose build --no-cache
```

#### 問題：磁碟空間不足
```bash
# 清理未使用的資源
docker system prune -af
docker volume prune -f
```

### 8.2 健康檢查

```bash
# 應用程式健康
curl http://localhost:3333/ping
# 預期回應: {"status": "ok", "message": "Server is running"}

# 完整系統檢查
curl http://localhost:3333/api/v2/health
```

---

## 9. 進階配置

### 9.1 自訂 Gunicorn 參數

在 `docker-compose.prod.yml` 中覆寫 CMD：

```yaml
services:
  kai-mind:
    command: [
      "gunicorn",
      "--bind", "0.0.0.0:3333",
      "--workers", "8",        # 增加 workers
      "--timeout", "180",      # 增加 timeout
      "--worker-class", "sync",
      "--access-logfile", "-",
      "Analysis:app"
    ]
```

### 9.2 使用外部資料庫

如果要使用 PostgreSQL 替代 SQLite：

```yaml
# docker-compose.yml
services:
  kai-mind:
    environment:
      - DATABASE_URL=postgresql://user:pass@db:5432/kaimind
    depends_on:
      - db

  db:
    image: postgres:15
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
      - POSTGRES_DB=kaimind
    volumes:
      - pg-data:/var/lib/postgresql/data
```

### 9.3 使用 Nginx 反向代理

```yaml
# docker-compose.prod.yml
services:
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - kai-mind

  kai-mind:
    expose:
      - "3333"  # 只對內部暴露
```

---

## 附錄：指令速查表

```bash
# === 建置 ===
docker build -t kai-mind:latest .              # 建置 image
docker compose build --no-cache                 # 重新建置（無快取）

# === 啟動 ===
docker compose up -d                            # 背景啟動
docker compose up -d --build                    # 建置並啟動
docker compose -f docker-compose.prod.yml up -d # 正式環境

# === 停止 ===
docker compose down                             # 停止（保留 volumes）
docker compose down -v                          # 停止並刪除 volumes

# === 日誌 ===
docker compose logs -f                          # 即時日誌
docker compose logs -f kai-mind                 # 特定服務日誌
docker compose logs --tail=100 kai-mind         # 最後 100 行

# === 維護 ===
docker compose exec kai-mind bash               # 進入容器
docker compose exec kai-mind python build_kb.py # 重建知識庫
docker stats                                    # 資源監控

# === 清理 ===
docker system prune -af                         # 清理未使用資源
docker volume prune -f                          # 清理未使用 volumes
```

---

*文件結束 - 最後更新: 2025-11-30*
