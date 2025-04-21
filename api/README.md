# API 層說明文件

## 📋 目錄

- [什麼是 API 層？](#什麼是-api-層)
- [什麼是 Flask Blueprint？](#什麼是-flask-blueprint)
- [API 層架構](#api-層架構)
- [檔案結構](#檔案結構)
- [檔案詳細說明](#檔案詳細說明)
  - [1. __init__.py](#1-__init__py)
  - [2. upload_routes.py](#2-upload_routespy)
  - [3. chat_routes.py](#3-chat_routespy)
  - [4. cluster_routes.py](#4-cluster_routespy)
  - [5. config_routes.py](#5-config_routespy)
  - [6. history_routes.py](#6-history_routespy)
  - [7. page_routes.py](#7-page_routespy)
- [完整 API 路由列表](#完整-api-路由列表)
- [使用範例](#使用範例)
- [常見問題](#常見問題)

---

## 什麼是 API 層？

**API 層**是系統的「對外窗口」，負責接收前端（網頁）的請求，並將請求轉交給後端的業務邏輯層（Service 層）處理。

### 簡單比喻
把整個系統想像成一家餐廳：
- **前端（網頁）** = 客人
- **API 層** = 服務生（接單、送餐）
- **Service 層** = 廚房（實際烹飪）
- **資料庫** = 食材庫

API 層的工作就是：
1. 接收客人的點餐（HTTP 請求）
2. 驗證點餐內容是否正確（參數驗證）
3. 把訂單送到廚房（呼叫 Service）
4. 把做好的菜送回給客人（回傳 JSON 回應）

---

## 什麼是 Flask Blueprint？

**Blueprint** 是 Flask 框架提供的一種「模組化」機制，讓我們可以把不同功能的路由分開管理。

### 為什麼需要 Blueprint？

假設我們有 50 個 API 路由，如果全部寫在一個檔案裡：
```python
# 這樣會很混亂！
@app.route('/upload')
@app.route('/chat')
@app.route('/cluster')
@app.route('/config')
# ... 50 個路由全擠在一起
```

使用 Blueprint 後：
```python
# upload_routes.py - 專門處理上傳
upload_bp = Blueprint('upload', __name__)
@upload_bp.route('/upload')

# chat_routes.py - 專門處理對話
chat_bp = Blueprint('chat', __name__)
@chat_bp.route('/chat')
```

**好處**：
- ✅ 程式碼更清楚、更容易維護
- ✅ 不同功能分開管理
- ✅ 團隊協作更容易（不同人負責不同 Blueprint）

---

## API 層架構

這個專案的 API 層遵循**三層式架構**：

```
前端（網頁）
    ↓
【API 層】 ← 你現在看的資料夾
    ├─ 接收 HTTP 請求
    ├─ 驗證參數
    ├─ 呼叫 Service
    └─ 回傳 JSON 回應
    ↓
【Service 層】(services/)
    ├─ 業務邏輯處理
    ├─ 資料驗證
    └─ 協調多個 Repository
    ↓
【Repository 層】(repositories/)
    ├─ 資料庫存取
    └─ 檔案操作
```

### 重要原則：API 層不做複雜的業務邏輯

❌ **錯誤範例**（API 層直接處理業務邏輯）：
```python
@upload_bp.route('/upload', methods=['POST'])
def upload_file():
    file = request.files['file']
    # ❌ 不應該在這裡做這些事情
    data = pd.read_excel(file)
    for row in data:
        risk_score = calculate_risk(row)  # 業務邏輯
        save_to_database(row)  # 資料存取
    return jsonify({"status": "success"})
```

✅ **正確範例**（API 層只負責路由）：
```python
@upload_bp.route('/upload', methods=['POST'])
def upload_file():
    file = request.files['file']
    # ✅ 把工作交給 Service
    ticket_service = get_service("ticket")
    result = ticket_service.upload_and_analyze(file)
    return jsonify(result), 200
```

---

## 檔案結構

```
api/
├── __init__.py              # Blueprint 註冊中心（28 行）
├── upload_routes.py         # 工單上傳 API（143 行）
├── chat_routes.py           # RAG 對話 API（150 行）
├── cluster_routes.py        # 聚類分析 API（278 行）
├── config_routes.py         # 系統配置 API（378 行）
├── history_routes.py        # 歷史記錄 API（222 行）
└── page_routes.py           # 靜態頁面路由（37 行）
```

**總共 7 個檔案，1,236 行程式碼**

---

## 檔案詳細說明

### 1. `__init__.py`

#### 用途
這是 **Blueprint 註冊中心**，負責把所有 Blueprint 集中匯出，讓主程式 `Analysis.py` 可以一次註冊所有路由。

#### 程式碼解析
```python
# 從各個檔案匯入 Blueprint
from api.upload_routes import upload_bp
from api.chat_routes import chat_bp
from api.cluster_routes import cluster_bp
from api.config_routes import config_bp
from api.history_routes import history_bp
from api.page_routes import page_bp

# 匯出所有 Blueprint
__all__ = [
    "upload_bp",
    "chat_bp",
    "cluster_bp",
    "config_bp",
    "history_bp",
    "page_bp",
]
```

#### 如何使用
在主程式 `Analysis.py` 中：
```python
from api import upload_bp, chat_bp, cluster_bp, config_bp, history_bp, page_bp

app.register_blueprint(upload_bp)
app.register_blueprint(chat_bp)
# ... 註冊所有 Blueprint
```

---

### 2. `upload_routes.py`

#### 用途
處理**工單檔案上傳**和**分析**相關的 API。

#### 包含的路由

| 路由 | 方法 | 功能 | 說明 |
|------|------|------|------|
| `/preview` | POST | 預覽 Excel | 顯示前 50 筆資料 |
| `/upload` | POST | 上傳並分析 | 完整的工單分析流程 |
| `/progress` | GET | 查詢進度 | 取得上傳/分析進度 |
| `/files` | GET | 列出檔案 | 顯示所有已上傳檔案 |
| `/ping` | GET | 健康檢查 | 測試 API 是否正常 |

#### 詳細說明

##### 1️⃣ `/preview` - 預覽 Excel 檔案

**功能**：上傳 Excel 後，顯示前 50 筆資料給使用者確認。

**請求範例**：
```http
POST /preview
Content-Type: multipart/form-data

file: [Excel 檔案]
```

**回應範例**：
```json
{
  "status": "success",
  "preview": [
    {
      "ID": "INC123456",
      "Summary": "電腦無法開機",
      "Resolution": "更換電源供應器"
    },
    // ... 最多 50 筆
  ],
  "total_rows": 150
}
```

**程式碼解析**：
```python
@upload_bp.route('/preview', methods=['POST'])
def preview_excel():
    try:
        # 1. 取得上傳的檔案
        file = request.files.get('file')

        # 2. 呼叫 Service 處理（不在 API 層處理業務邏輯）
        ticket_service = get_service("ticket")
        result = ticket_service.preview_file(file)

        # 3. 回傳結果
        return jsonify(result), 200

    except ValidationError as e:
        # 處理驗證錯誤
        return make_error_response(e.code, e.message, status_code=e.status_code)
```

---

##### 2️⃣ `/upload` - 上傳並分析工單

**功能**：完整的工單分析流程，包括：
- 檔案驗證
- 問題摘要生成（AI）
- 解決方案摘要（AI）
- 風險評分
- 儲存結果

**請求範例**：
```http
POST /upload
Content-Type: multipart/form-data

file: [Excel 檔案]
weights: {"severityWeight": 0.6, "frequencyWeight": 0.4}
resolution_priority: ["Resolution", "Work Notes"]
summary_priority: ["Summary", "Description"]
```

**參數說明**：
- `file`：Excel 檔案（必填）
- `weights`：風險評分權重（選填）
- `resolution_priority`：解決方案欄位優先順序（選填）
- `summary_priority`：問題摘要欄位優先順序（選填）

**回應範例**：
```json
{
  "status": "success",
  "file_path": "excel_result_Unclustered/result_20251115_143022.xlsx",
  "total_tickets": 150,
  "high_risk_count": 5,
  "processed_time": "2025-11-15 14:32:15"
}
```

---

##### 3️⃣ `/progress` - 查詢分析進度

**功能**：取得上傳/分析的即時進度（用於前端進度條）。

**請求範例**：
```http
GET /progress
```

**回應範例**：
```json
{
  "progress": "✅ 開始分析 ...\n正在處理第 45 筆...",
  "percentage": 30
}
```

**如何使用**：
前端可以每秒呼叫這個 API 來更新進度條：
```javascript
setInterval(() => {
  fetch('/progress')
    .then(res => res.json())
    .then(data => {
      progressBar.style.width = data.percentage + '%';
      statusText.innerText = data.progress;
    });
}, 1000);
```

---

### 3. `chat_routes.py`

#### 用途
處理 **RAG（檢索增強生成）對話系統**的 API。

#### 包含的路由

| 路由 | 方法 | 功能 | 說明 |
|------|------|------|------|
| `/chat_ui` | GET | 顯示對話頁面 | 渲染 chat.html |
| `/chat` | POST | 發送對話 | 向 AI 提問 |
| `/chat/query` | POST | 發送對話（別名） | 同上 |
| `/chat-history-list` | GET | 列出所有對話 | 對話記錄清單 |
| `/chat-history/<id>` | GET | 查看特定對話 | 顯示完整對話內容 |
| `/rename-chat` | POST | 重新命名對話 | 修改對話標題 |
| `/delete-chat/<id>` | DELETE | 刪除對話 | 移除對話記錄 |

#### 詳細說明

##### 1️⃣ `/chat` - 向 AI 提問

**功能**：使用 RAG 系統查詢歷史工單資料。

**什麼是 RAG？**
- **RAG = Retrieval-Augmented Generation**（檢索增強生成）
- 簡單說：AI 會先從資料庫找相關資料，再根據這些資料回答你的問題
- 比單純的 ChatGPT 更準確，因為有實際資料支持

**請求範例**：
```http
POST /chat
Content-Type: application/json

{
  "query": "最近有哪些電腦無法開機的案例？",
  "chat_id": "session_123",
  "chat_title": "電腦問題查詢"
}
```

**回應範例**：
```json
{
  "answer": "根據歷史記錄，最近 7 天有 12 個電腦無法開機的案例...",
  "sources": [
    {
      "id": "INC123456",
      "summary": "電腦無法開機",
      "resolution": "更換電源供應器",
      "similarity": 0.92
    }
  ],
  "chat_id": "session_123"
}
```

---

##### 2️⃣ `/chat-history-list` - 列出所有對話記錄

**功能**：顯示使用者所有的對話歷史。

**請求範例**：
```http
GET /chat-history-list?page=1
```

**回應範例**：
```json
{
  "sessions": [
    {
      "chat_id": "session_123",
      "title": "電腦問題查詢",
      "created_at": "2025-11-15 10:30:00",
      "message_count": 5
    },
    {
      "chat_id": "session_124",
      "title": "網路問題",
      "created_at": "2025-11-14 15:20:00",
      "message_count": 3
    }
  ],
  "total": 2,
  "page": 1
}
```

---

### 4. `cluster_routes.py`

#### 用途
處理**工單聚類分析**（把相似的工單自動分組）。

#### 包含的路由

| 路由 | 方法 | 功能 | 說明 |
|------|------|------|------|
| `/generate_cluster` | GET | 顯示聚類頁面 | 渲染 cluster.html |
| `/cluster-excel` | POST | 執行聚類分析 | 自動分群 |
| `/cluster-progress` | GET | 查詢聚類進度 | 進度追蹤 |
| `/clustered-files` | GET | 列出聚類檔案 | 顯示已完成的聚類 |
| `/download-clustered` | GET | 下載聚類檔案 | 下載 Excel |
| `/open-clustered` | GET | 開啟聚類檔案 | 用 Excel 開啟 |
| `/check-unclustered` | GET | 檢查未聚類檔案 | 是否有待處理檔案 |
| `/kb-status` | GET | 知識庫狀態 | 是否正在建立 |

#### 詳細說明

##### 什麼是聚類分析？

假設你有 100 個工單：
- 30 個是「電腦無法開機」
- 25 個是「網路連線問題」
- 20 個是「印表機故障」
- 25 個是其他問題

**聚類分析**會自動把這些工單分成 4 群，並給每群取名字。

##### 聚類方法

這個系統提供 3 種聚類方法：

1. **rule-based**（規則式）
   - 根據預設規則分類（例如：關鍵字）
   - 速度快，但可能不夠精確

2. **kmeans**（K-means 演算法）
   - 機器學習方法
   - 需要先決定要分成幾群
   - 適合大量資料

3. **hdbscan**（HDBSCAN 演算法）
   - 進階機器學習方法
   - 自動決定分群數量
   - 可以找出離群值（特殊案例）

##### 1️⃣ `/cluster-excel` - 執行聚類分析

**請求範例**：
```http
POST /cluster-excel
Content-Type: application/json

{
  "json_file_name": "result_20251115_143022.json",
  "method": "hdbscan"
}
```

**回應範例**：
```json
{
  "status": "success",
  "file_path": "excel_result_Clustered/clustered_20251115_150030.xlsx",
  "cluster_count": 5,
  "clusters": [
    {
      "id": 0,
      "name": "電腦硬體故障",
      "count": 30
    },
    {
      "id": 1,
      "name": "網路連線問題",
      "count": 25
    }
  ]
}
```

---

##### 2️⃣ `/open-clustered` - 開啟聚類檔案

**功能**：用系統預設程式（Excel）開啟檔案。

**跨平台支援**：
- Windows：使用 `os.startfile()`
- macOS：使用 `open` 指令
- Linux：使用 `xdg-open` 指令

**請求範例**：
```http
GET /open-clustered?file_name=clustered_20251115_150030.xlsx
```

**回應範例**：
```json
{
  "status": "success",
  "message": "檔案已開啟",
  "platform": "macOS",
  "file_name": "clustered_20251115_150030.xlsx"
}
```

---

### 5. `config_routes.py`

#### 用途
處理**系統配置**相關的 API（權重設定、Prompt 管理、路徑設定等）。

#### 包含的路由

**權重配置**：
- `GET /config/weight` - 取得權重配置
- `POST /config/weight` - 更新權重配置

**Prompt 配置**：
- `GET /config/prompt` - 取得 Prompt 配置
- `POST /config/prompt` - 更新 Prompt 配置

**儲存路徑**：
- `GET /storage-address` - 取得儲存路徑
- `POST /storage-address` - 更新儲存路徑
- `POST /validate-path` - 驗證路徑是否可寫

**句子資料庫**（風險關鍵字）：
- `GET /sentence-db` - 取得所有句子
- `POST /sentence-db` - 新增句子
- `DELETE /sentence-db` - 刪除句子
- `PUT /sentence-db` - 更新句子

**GPT Prompts**：
- `GET /gpt-prompts` - 取得所有 Prompts
- `POST /gpt-prompts` - 新增 Prompt
- `DELETE /gpt-prompts` - 刪除 Prompt

**資料夾管理**：
- `POST /clear-folder` - 清空資料夾

#### 詳細說明

##### 1️⃣ 權重配置 - 控制風險評分

**什麼是權重？**
風險評分由兩個因素決定：
- **嚴重性（Severity）**：問題有多嚴重？
- **頻率（Frequency）**：這類問題常發生嗎？

權重決定這兩個因素的重要性比例。

**範例**：
```json
{
  "severityWeight": 0.7,      // 嚴重性佔 70%
  "frequencyWeight": 0.3      // 頻率佔 30%
}
```

**請求範例**：
```http
POST /config/weight
Content-Type: application/json

{
  "severityWeight": 0.6,
  "frequencyWeight": 0.4
}
```

---

##### 2️⃣ 句子資料庫 - 管理風險關鍵字

**功能**：管理系統用來判斷高風險工單的關鍵字。

**新增高風險關鍵字**：
```http
POST /sentence-db
Content-Type: application/json

{
  "category": "high_risk",
  "sentence": "資料外洩"
}
```

**查詢所有高風險關鍵字**：
```http
GET /sentence-db?category=high_risk
```

**回應範例**：
```json
{
  "category": "high_risk",
  "sentences": [
    "火災",
    "觸電",
    "資料外洩",
    "系統當機"
  ]
}
```

---

### 6. `history_routes.py`

#### 用途
處理**歷史分析結果**的查詢和管理。

#### 包含的路由

| 路由 | 方法 | 功能 | 說明 |
|------|------|------|------|
| `/history` | GET | 顯示歷史頁面 | 渲染 history.html |
| `/history-list` | GET | 列出所有記錄 | 分析結果清單 |
| `/results/<uid>` | GET | 查看特定結果 | 顯示詳細內容 |
| `/delete-result/<uid>` | DELETE | 刪除結果 | 移除記錄 |
| `/clear-history` | POST | 清空所有記錄 | 全部刪除 |
| `/download-result/<uid>` | GET | 下載結果檔案 | 下載 Excel |
| `/get-json` | GET | 下載 JSON | 原始資料 |
| `/download-excel` | GET | 下載 Excel | 分析結果 |
| `/download-original` | GET | 下載原始檔案 | 上傳的檔案 |
| `/get-results` | GET | 批次查詢 | 分頁查詢 |

#### 詳細說明

##### 什麼是 UID？

**UID = Unique Identifier**（唯一識別碼）

每次分析都會產生一個唯一的 UID，格式如下：
```
result_20251115_143022
       ^^^^年月日 ^^時分秒
```

這個 UID 用來：
- 識別特定的分析結果
- 下載對應的檔案
- 刪除特定的記錄

##### 1️⃣ `/history-list` - 列出所有分析記錄

**請求範例**：
```http
GET /history-list
```

**回應範例**：
```json
{
  "results": [
    {
      "uid": "result_20251115_143022",
      "filename": "tickets_2024Q4.xlsx",
      "created_at": "2025-11-15 14:30:22",
      "total_tickets": 150,
      "high_risk_count": 5,
      "has_excel": true,
      "has_json": true,
      "has_original": true
    },
    {
      "uid": "result_20251114_102030",
      "filename": "tickets_2024Q3.xlsx",
      "created_at": "2025-11-14 10:20:30",
      "total_tickets": 200,
      "high_risk_count": 8,
      "has_excel": true,
      "has_json": true,
      "has_original": false
    }
  ],
  "total": 2
}
```

---

##### 2️⃣ `/download-result/<uid>` - 下載分析結果

**請求範例**：
```http
GET /download-result/result_20251115_143022
```

**回應**：直接下載 Excel 檔案

**前端使用範例**：
```html
<a href="/download-result/result_20251115_143022" download>
  下載分析結果
</a>
```

---

### 7. `page_routes.py`

#### 用途
處理**靜態頁面**的路由（不涉及資料處理，只顯示 HTML 頁面）。

#### 包含的路由

| 路由 | 功能 | 對應頁面 |
|------|------|----------|
| `/result` | 結果頁面 | result.html |
| `/manual_input` | 手動輸入頁面 | manual_input.html |
| `/gpt_prompt` | Prompt 配置頁面 | gpt_prompt.html |

#### 程式碼範例

```python
@page_bp.route('/result')
def result_page():
    """顯示結果頁面"""
    return render_template('result.html')
```

**非常簡單**，只是渲染 HTML 頁面，不做任何資料處理。

---

## 完整 API 路由列表

### 📤 檔案上傳（upload_routes.py）

```
POST   /preview              預覽 Excel 檔案
POST   /upload               上傳並分析工單
GET    /progress             查詢分析進度
GET    /files                列出已上傳檔案
GET    /ping                 健康檢查
```

### 💬 RAG 對話（chat_routes.py）

```
GET    /chat_ui              顯示對話頁面
POST   /chat                 發送對話
POST   /chat/query           發送對話（別名）
GET    /chat-history-list    列出所有對話
GET    /chat-history/<id>    查看特定對話
POST   /rename-chat          重新命名對話
DELETE /delete-chat/<id>     刪除對話
```

### 📊 聚類分析（cluster_routes.py）

```
GET    /generate_cluster     顯示聚類頁面
POST   /cluster-excel        執行聚類分析
GET    /cluster-progress     查詢聚類進度
GET    /clustered-files      列出聚類檔案
GET    /download-clustered   下載聚類檔案
GET    /open-clustered       開啟聚類檔案
GET    /check-unclustered    檢查未聚類檔案
GET    /download-summary     下載摘要檔案
GET    /summary-files        列出摘要檔案
GET    /kb-status            知識庫狀態
POST   /perform-action       執行動作（相容性）
```

### ⚙️ 系統配置（config_routes.py）

```
GET    /config               顯示配置頁面
GET    /config/weight        取得權重配置
POST   /config/weight        更新權重配置
GET    /config/prompt        取得 Prompt 配置
POST   /config/prompt        更新 Prompt 配置
GET    /storage-address      取得儲存路徑
POST   /storage-address      更新儲存路徑
POST   /validate-path        驗證路徑
GET    /sentence-db          取得句子
POST   /sentence-db          新增句子
DELETE /sentence-db          刪除句子
PUT    /sentence-db          更新句子
GET    /gpt-prompts          取得 Prompts
POST   /gpt-prompts          新增 Prompt
DELETE /gpt-prompts          刪除 Prompt
GET    /gpt-prompt-map       取得 Prompt 映射
POST   /gpt-prompt-map       更新 Prompt 映射
POST   /clear-folder         清空資料夾
```

### 📜 歷史記錄（history_routes.py）

```
GET    /history              顯示歷史頁面
GET    /history-list         列出所有記錄
GET    /results/<uid>        查看特定結果
DELETE /delete-result/<uid>  刪除結果
POST   /clear-history        清空所有記錄
GET    /download-result/<uid> 下載結果檔案
GET    /get-json             下載 JSON
GET    /download-excel       下載 Excel
GET    /download-original    下載原始檔案
GET    /get-results          批次查詢
```

### 📄 靜態頁面（page_routes.py）

```
GET    /result               結果頁面
GET    /manual_input         手動輸入頁面
GET    /gpt_prompt           Prompt 配置頁面
```

**總計：60+ 個 API 端點**

---

## 使用範例

### 範例 1：上傳並分析工單

```javascript
// 1. 選擇檔案
const fileInput = document.getElementById('fileInput');
const file = fileInput.files[0];

// 2. 建立表單資料
const formData = new FormData();
formData.append('file', file);
formData.append('weights', JSON.stringify({
  severityWeight: 0.6,
  frequencyWeight: 0.4
}));

// 3. 發送請求
fetch('/upload', {
  method: 'POST',
  body: formData
})
.then(response => response.json())
.then(data => {
  console.log('上傳成功！', data);
  alert(`已處理 ${data.total_tickets} 個工單`);
})
.catch(error => {
  console.error('上傳失敗', error);
});

// 4. 查詢進度（每秒更新）
const progressInterval = setInterval(() => {
  fetch('/progress')
    .then(res => res.json())
    .then(data => {
      document.getElementById('progressBar').style.width = data.percentage + '%';
      document.getElementById('statusText').innerText = data.progress;

      // 如果完成，停止查詢
      if (data.percentage === 100) {
        clearInterval(progressInterval);
      }
    });
}, 1000);
```

---

### 範例 2：使用 RAG 對話系統

```javascript
// 發送問題
fetch('/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    query: '最近有哪些網路問題的工單？',
    chat_id: 'session_' + Date.now(),
    chat_title: '網路問題查詢'
  })
})
.then(response => response.json())
.then(data => {
  console.log('AI 回答:', data.answer);
  console.log('參考來源:', data.sources);

  // 顯示回答
  document.getElementById('answer').innerText = data.answer;

  // 顯示來源
  data.sources.forEach(source => {
    console.log(`案例 ${source.id}: ${source.summary}`);
  });
});
```

---

### 範例 3：執行聚類分析

```javascript
// 執行聚類
fetch('/cluster-excel', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    json_file_name: 'result_20251115_143022.json',
    method: 'hdbscan'  // 使用 HDBSCAN 演算法
  })
})
.then(response => response.json())
.then(data => {
  console.log(`聚類完成！分成 ${data.cluster_count} 群`);

  // 顯示每一群的資訊
  data.clusters.forEach(cluster => {
    console.log(`群組 ${cluster.id}: ${cluster.name} (${cluster.count} 個工單)`);
  });

  // 下載聚類結果
  window.location.href = `/download-clustered?file_name=${data.file_path}`;
});
```

---

## 常見問題

### ❓ Q1: 為什麼 API 層不直接處理業務邏輯？

**A:** 這是**關注點分離（Separation of Concerns）**原則：

- **好維護**：修改業務邏輯不會影響 API 路由
- **好測試**：可以單獨測試 Service，不需要啟動整個 Flask
- **好重用**：Service 可以被多個 API 重複使用

**範例**：
```python
# ❌ 不好的設計
@upload_bp.route('/upload')
def upload():
    # 100 行業務邏輯寫在這裡...
    # 難以測試、難以維護

# ✅ 好的設計
@upload_bp.route('/upload')
def upload():
    service = get_service("ticket")
    return service.upload_and_analyze(file)  # 業務邏輯在 Service
```

---

### ❓ Q2: 什麼是 `get_service()`？

**A:** 這是**依賴注入（Dependency Injection）**機制。

**傳統寫法**：
```python
from services.ticket_service import TicketService
service = TicketService()  # 直接建立實例
```

**依賴注入寫法**：
```python
service = get_service("ticket")  # 從容器取得實例
```

**好處**：
- ✅ 單例模式（整個應用只有一個實例）
- ✅ 容易替換實作（例如測試時用假的 Service）
- ✅ 降低耦合度

---

### ❓ Q3: 為什麼有些路由有兩個路徑？

**A:** 這是為了**向後相容（Backward Compatibility）**。

**範例**：
```python
@chat_bp.route('/chat-history-list', methods=['GET'])
@chat_bp.route('/chat/sessions', methods=['GET'])  # 新版路徑
def chat_history_list():
    # ...
```

這樣舊的前端程式碼（使用 `/chat-history-list`）和新的程式碼（使用 `/chat/sessions`）都能正常運作。

---

### ❓ Q4: 什麼是 ValidationError？

**A:** 這是**自定義的錯誤類別**，用來處理輸入驗證錯誤。

**範例**：
```python
if not file:
    raise ValidationError("FILE_MISSING", "沒有找到檔案欄位")
```

當發生 `ValidationError` 時，系統會自動回傳標準化的錯誤訊息：
```json
{
  "error": {
    "code": "FILE_MISSING",
    "message": "沒有找到檔案欄位"
  }
}
```

---

### ❓ Q5: 如何新增一個 API 路由？

**步驟**：

1. **決定功能屬於哪個 Blueprint**
   - 工單相關 → `upload_routes.py`
   - 對話相關 → `chat_routes.py`
   - 聚類相關 → `cluster_routes.py`
   - 配置相關 → `config_routes.py`

2. **在對應的檔案中新增路由**
   ```python
   @upload_bp.route('/my-new-route', methods=['POST'])
   def my_new_route():
       try:
           data = request.json
           service = get_service("ticket")
           result = service.my_new_function(data)
           return jsonify(result), 200
       except ValidationError as e:
           return make_error_response(e.code, e.message, status_code=e.status_code)
   ```

3. **在 Service 層實作業務邏輯**
   ```python
   # services/ticket_service.py
   def my_new_function(self, data):
       # 實際的業務邏輯
       return {"status": "success"}
   ```

4. **測試**
   ```bash
   curl -X POST http://localhost:5000/my-new-route \
     -H "Content-Type: application/json" \
     -d '{"key": "value"}'
   ```

---

### ❓ Q6: 錯誤處理的最佳實踐是什麼？

**A:** 使用分層錯誤處理：

```python
@upload_bp.route('/upload', methods=['POST'])
def upload_file():
    try:
        # 業務邏輯
        service = get_service("ticket")
        result = service.upload_and_analyze(file)
        return jsonify(result), 200

    except ValidationError as e:
        # 已知的驗證錯誤（例如：檔案格式錯誤）
        return make_error_response(e.code, e.message, status_code=e.status_code)

    except Exception as e:
        # 未預期的錯誤（例如：系統錯誤）
        log_error(f"Upload error: {str(e)}", exc_info=True)
        return make_error_response(
            "INTERNAL_SERVER_ERROR",
            "上傳處理失敗",
            status_code=500
        )
```

**重點**：
- ✅ 捕捉已知錯誤（`ValidationError`）
- ✅ 記錄未預期錯誤（`log_error`）
- ✅ 回傳標準化的錯誤訊息

---

## 總結

### API 層的核心原則

1. **簡單路由**：只負責接收請求、呼叫 Service、回傳結果
2. **統一錯誤處理**：使用 `ValidationError` 和 `make_error_response`
3. **依賴注入**：使用 `get_service()` 取得 Service 實例
4. **模組化**：用 Blueprint 分類不同功能的 API

### 學習建議

如果你是新手，建議按照以下順序學習：

1. **先看 `page_routes.py`**（最簡單，只有頁面渲染）
2. **再看 `upload_routes.py`**（了解基本的檔案上傳流程）
3. **然後看 `chat_routes.py`**（了解 API 如何與 Service 互動）
4. **最後看 `config_routes.py`**（了解複雜的配置管理）

### 進階學習資源

- **Flask Blueprint 官方文件**：https://flask.palletsprojects.com/en/latest/blueprints/
- **RESTful API 設計指南**：https://restfulapi.net/
- **依賴注入模式**：參考 `core/dependencies.py`

---

## 版本資訊

- **最後更新**：2025-11-15
- **API 版本**：v1.0
- **總路由數**：60+
- **總程式碼**：1,236 行

---

## 貢獻指南

如果你要修改或新增 API：

1. ✅ 確保遵循現有的程式碼風格
2. ✅ 在對應的 Blueprint 中新增路由
3. ✅ 業務邏輯必須放在 Service 層
4. ✅ 使用統一的錯誤處理機制
5. ✅ 更新這份 README 文件

---

## 需要幫助？

如果有任何問題：

1. 查看主要文件：`/CLAUDE.md`
2. 查看 Service 層文件：`/services/README.md`
3. 查看測試範例：`/tests/integration/test_api_routes.py`

祝你學習順利！🚀
