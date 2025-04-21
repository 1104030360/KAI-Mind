# 🚀 KAI Mind 快速啟動指南

## 📋 前置需求

### 必備軟體
- ✅ Python 3.12+（推薦 3.12.1）
- ✅ Git（已安裝）
- ⚠️ **Windows 用戶**：需要 Excel（用於 win32com 自動化）
- ⚠️ **macOS/Linux 用戶**：系統已支援，但部分功能需要 openpyxl

### 選用軟體
- 🔹 Ollama（本地 LLM，可選）
- 🔹 Power Automate 帳號（雲端 LLM，可選）

---

## ⚡ 快速啟動（3 步驟）

### 步驟 1：啟動虛擬環境

```bash
# 進入專案目錄
cd /Users/linjunting/Desktop/IT_Ticket_System備份

# 啟動虛擬環境
source .venv/bin/activate

# ✅ 成功後會看到 (.venv) 前綴
# (.venv) linjunting@MacBook IT_Ticket_System備份 %
```

> **Windows 用戶**：使用 `.venv\Scripts\activate`

---

### 步驟 2：檢查環境變數（可選）

```bash
# 查看現有配置
cat .env

# 如果 .env 不存在，從範例建立
cp .env.example .env
```

**最基本配置**（可以先不改，使用預設值）：
```bash
# .env 檔案內容
SECRET_KEY=your-secret-key-here
DATABASE_PATH=resultDB.db
```

---

### 步驟 3：啟動應用程式

```bash
# 方法 1：自動開啟瀏覽器（推薦）
python run_analysis.py

# 方法 2：直接啟動 Flask
python Analysis.py
```

**啟動成功後會看到**：
```
 * Running on http://127.0.0.1:5000
 * Restarting with stat
 * Debugger is active!
```

**瀏覽器會自動開啟**：http://127.0.0.1:5000

---

## 🔍 完整啟動步驟（首次安裝）

如果是第一次安裝或需要重新設定，請依照以下步驟：

### 1. 檢查 Python 版本

```bash
python --version
# 應該顯示：Python 3.12.x
```

如果版本不對，請先安裝 Python 3.12：
- macOS: `brew install python@3.12`
- 官網下載：https://www.python.org/downloads/

---

### 2. 建立虛擬環境（如果不存在）

```bash
# 檢查虛擬環境是否存在
ls -la | grep .venv

# 如果不存在，建立新的虛擬環境
python3.12 -m venv .venv
```

---

### 3. 啟動虛擬環境

```bash
# macOS/Linux
source .venv/bin/activate

# Windows
.venv\Scripts\activate

# ✅ 成功後會看到 (.venv) 前綴
```

---

### 4. 安裝依賴套件

```bash
# 升級 pip
pip install --upgrade pip

# 安裝所有依賴（可能需要 5-10 分鐘）
pip install -r requirements.txt
```

**常見問題**：
- 如果遇到編碼錯誤，requirements.txt 是 UTF-16 編碼，pip 會自動處理
- 如果安裝失敗，可以逐個安裝核心套件：
  ```bash
  pip install Flask==3.1.0
  pip install sentence-transformers
  pip install faiss-cpu
  pip install autogen==0.9.2
  ```

---

### 5. 配置環境變數

```bash
# 複製環境變數範例
cp .env.example .env

# 編輯 .env（使用你喜歡的編輯器）
nano .env
# 或
code .env
```

**基本配置**（修改以下項目）：
```bash
# Flask 密鑰（改成隨機字串）
SECRET_KEY=請改成隨機字串123456

# 資料庫路徑（使用預設值即可）
DATABASE_PATH=resultDB.db
```

**進階配置**（選用，如果要使用 LLM 功能）：

```bash
# === Ollama 雲端 API（優先使用）===
OLLAMA_CLOUD_BASE_URL=https://api.ollama.com
OLLAMA_API_KEY=你的-ollama-api-key
OLLAMA_DEFAULT_MODEL=deepseek-coder-v2:latest

# === Ollama 本地（fallback）===
OLLAMA_LOCAL_BASE_URL=http://127.0.0.1:11434

# === Power Automate（次要 fallback）===
POWERAUTOMATE_URL=你的-power-automate-webhook-url
```

---

### 6. 建立知識庫（選用）

```bash
# 如果需要 RAG 功能，先建立知識庫
python build_kb.py

# ✅ 完成後會產生以下檔案：
# - kb_index.faiss（FAISS 向量索引）
# - kb_metadata.json（工單元資料）
# - kb_texts.pkl（工單文字）
```

> **注意**：需要有 `resultDB.db` 資料庫檔案，裡面要有工單資料

---

### 7. 啟動應用程式

```bash
# 自動開啟瀏覽器（推薦）
python run_analysis.py

# 或直接啟動 Flask
python Analysis.py
```

---

## 🌐 訪問應用程式

啟動成功後，在瀏覽器中訪問：

**主要頁面**：
- 🏠 首頁：http://127.0.0.1:5000
- 📤 上傳工單：http://127.0.0.1:5000（主頁面）
- 💬 RAG 對話：http://127.0.0.1:5000/chat_ui
- 📊 聚類分析：http://127.0.0.1:5000/generate_cluster
- 📜 歷史記錄：http://127.0.0.1:5000/history
- ⚙️ 系統配置：http://127.0.0.1:5000/config

**健康檢查**：
```bash
# 測試 API 是否正常
curl http://127.0.0.1:5000/ping
# 應該回傳：pong
```

---

## 🛑 停止應用程式

```bash
# 在終端機按下
Ctrl + C

# 離開虛擬環境
deactivate
```

---

## 🧪 測試是否正常運作

### 測試 1：健康檢查

```bash
# 啟動應用後，在新終端機執行
curl http://127.0.0.1:5000/ping

# 應該回傳
pong
```

### 測試 2：上傳檔案

1. 訪問 http://127.0.0.1:5000
2. 點擊「上傳 Excel 檔案」
3. 選擇一個工單 Excel 檔案
4. 點擊「開始分析」

### 測試 3：RAG 對話

1. 訪問 http://127.0.0.1:5000/chat_ui
2. 輸入問題：「最近有哪些工單？」
3. 系統應該會回覆（需要先建立知識庫）

---

## ⚠️ 常見問題排解

### 問題 1：虛擬環境無法啟動

**錯誤訊息**：
```
.venv/bin/activate: No such file or directory
```

**解決方法**：
```bash
# 重新建立虛擬環境
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

### 問題 2：Port 5000 已被佔用

**錯誤訊息**：
```
Address already in use
```

**解決方法 1**：關閉佔用的程式
```bash
# macOS/Linux：找出佔用 5000 port 的程式
lsof -i :5000

# 關閉該程式
kill -9 [PID]
```

**解決方法 2**：更改 Port
```bash
# 編輯 Analysis.py
# 找到這一行：
app.run(debug=True, port=5000)

# 改成
app.run(debug=True, port=8000)

# 然後訪問 http://127.0.0.1:8000
```

---

### 問題 3：套件安裝失敗

**錯誤訊息**：
```
ERROR: Could not install packages due to an OSError
```

**解決方法**：
```bash
# 升級 pip 和 setuptools
pip install --upgrade pip setuptools wheel

# 清除快取重新安裝
pip cache purge
pip install -r requirements.txt

# 如果還是失敗，逐個安裝核心套件
pip install Flask sentence-transformers faiss-cpu
```

---

### 問題 4：找不到 .env 檔案

**錯誤訊息**：
```
No .env file found
```

**解決方法**：
```bash
# 從範例建立
cp .env.example .env

# 或手動建立
cat > .env << 'EOF'
SECRET_KEY=your-secret-key-here
DATABASE_PATH=resultDB.db
EOF
```

---

### 問題 5：資料庫檔案不存在

**錯誤訊息**：
```
Database file not found: resultDB.db
```

**解決方法**：
```bash
# 資料庫會在第一次上傳檔案時自動建立
# 或手動建立空資料庫
sqlite3 resultDB.db "CREATE TABLE IF NOT EXISTS metadata (id INTEGER PRIMARY KEY);"
```

---

### 問題 6：FAISS 索引不存在

**錯誤訊息**：
```
FAISS index not found: kb_index.faiss
```

**解決方法**：
```bash
# 建立知識庫（需要先有工單資料）
python build_kb.py

# 如果沒有資料，RAG 功能會無法使用
# 先上傳一些工單，再執行 build_kb.py
```

---

## 📊 系統需求

### 最低需求
- **CPU**：2 核心
- **RAM**：4 GB
- **硬碟空間**：2 GB（不含虛擬環境和依賴）

### 建議需求
- **CPU**：4 核心+
- **RAM**：8 GB+（RAG 功能需要較多記憶體）
- **硬碟空間**：5 GB+

### 作業系統支援
- ✅ macOS（已測試）
- ✅ Linux（Ubuntu 20.04+）
- ✅ Windows 10/11（需要 Excel）

---

## 🔐 安全注意事項

### 1. 更改密鑰

**不要使用預設的 SECRET_KEY**！

```bash
# 產生隨機密鑰（macOS/Linux）
python -c "import secrets; print(secrets.token_hex(32))"

# 將結果複製到 .env
SECRET_KEY=產生的隨機字串
```

### 2. 不要提交 .env 到 Git

```bash
# .env 已經在 .gitignore 中
# 確認沒有被追蹤
git status

# 應該不會看到 .env
```

### 3. 本地開發環境

這是**內部工具**，只在本地執行（127.0.0.1），不對外開放。

---

## 📚 進階設定

### 設定 Ollama 本地 LLM

```bash
# 1. 安裝 Ollama
# macOS
brew install ollama

# Linux
curl https://ollama.ai/install.sh | sh

# 2. 啟動 Ollama
ollama serve

# 3. 下載模型
ollama pull llama3.2
ollama pull deepseek-coder-v2

# 4. 更新 .env
OLLAMA_LOCAL_BASE_URL=http://127.0.0.1:11434
```

### 設定 Power Automate

1. 登入 Power Automate：https://make.powerautomate.com
2. 建立新的 Flow
3. 取得 Webhook URL
4. 更新 `.env`：
   ```bash
   POWERAUTOMATE_URL=你的-webhook-url
   ```

---

## 🧪 執行測試（開發者）

```bash
# 啟動虛擬環境
source .venv/bin/activate

# 執行所有測試
pytest

# 執行特定測試
pytest tests/unit/

# 查看測試覆蓋率
pytest --cov=. --cov-report=html
open htmlcov/index.html
```

---

## 📖 相關文檔

- **專案說明**：`CLAUDE.md`
- **API 文檔**：`api/README.md`
- **Repository 文檔**：`repositories/README.md`
- **RAG 系統**：`AGENTS.md`

---

## 🆘 需要幫助？

如果遇到問題：

1. 查看 `CLAUDE.md` 的「Common Issues」段落
2. 檢查終端機的錯誤訊息
3. 查看 Flask 日誌輸出

---

## ✅ 檢查清單

啟動前確認：

- [ ] Python 3.12+ 已安裝
- [ ] 虛擬環境已啟動（看到 `.venv` 前綴）
- [ ] 依賴套件已安裝（`pip list` 可以看到 Flask）
- [ ] `.env` 檔案已建立
- [ ] Port 5000 未被佔用
- [ ] 目前在專案根目錄

全部打勾後，執行：
```bash
python run_analysis.py
```

**祝你使用順利！🚀**
