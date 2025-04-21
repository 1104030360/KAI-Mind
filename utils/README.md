# Utils 工具模組完整說明

**適合對象**：新手開發者
**目的**：完整理解每個工具檔案的功能、用途、使用方式

> 💡 **閱讀提示**：本文件從基礎到進階循序漸進，建議依序閱讀。每個模組都有實際範例，可以直接複製到 Python 中執行測試。

---

## 📁 目錄總覽

這個 `utils/` 資料夾包含了 **14 個工具模組**，負責處理系統中各種通用功能。這些工具被其他模組（如 Services、API Routes、Agents）重複使用，遵循「**不重複造輪子 (DRY - Don't Repeat Yourself)**」的原則。

### 模組分類與規模

| 分類 | 檔案 | 行數 | 用途 | 難度 |
|------|------|------|------|------|
| **Excel 處理** | excel_utils.py | 370 | Excel 檔案讀寫、格式化、鎖定檢查 | ⭐⭐⭐ |
| **AI/LLM** | ai_utils.py | 65 | AI 功能的輕量包裝器 | ⭐⭐ |
| **向量運算** | vector_utils.py | 68 | 文字向量化、相似度計算 | ⭐⭐⭐ |
| **Ollama 客戶端** | ollama_client.py | 189 | 本地 Ollama API 連線 | ⭐⭐ |
| | ollama_cloud_client.py | 167 | 雲端 Ollama API 連線（streaming） | ⭐⭐ |
| **提示詞管理** | prompt_utils.py | 192 | GPT 提示詞的儲存與讀取 | ⭐ |
| **句子資料庫** | sentence_utils.py | 155 | 風險關鍵字句子管理 | ⭐ |
| **分群工具** | cluster_utils.py | 154 | 分群分析與 Excel 格式化 | ⭐⭐ |
| **驗證工具** | validation_utils.py | 208 | 檔案、輸入、格式驗證 | ⭐ |
| **檔案操作** | file_utils.py | 128 | 跨平台檔案開啟、路徑驗證 | ⭐ |
| **設定管理** | config_utils.py | 120 | 同步路徑配置管理 | ⭐ |
| **資料處理** | data_utils.py | 97 | 資料清理、去重、序列化 | ⭐⭐ |
| **知識庫** | kb_loader.py | 106 | 知識庫初始化與同步 | ⭐⭐⭐ |
| **查詢上下文** | save_query_context.py | 64 | RAG 查詢歷史記錄 | ⭐⭐ |

**總計**：14 個檔案，約 **2,083 行程式碼**

> **難度說明**：
> ⭐ = 簡單（純函數、邏輯清晰）
> ⭐⭐ = 中等（需要理解 API 或演算法）
> ⭐⭐⭐ = 進階（涉及 COM、向量、多執行緒）

---

## 🎯 新手學習路線

建議依照以下順序學習，從簡單到複雜：

### 第一階段：基礎工具（必學）
1. **validation_utils.py** - 驗證函數（最簡單）
2. **file_utils.py** - 檔案操作
3. **config_utils.py** - 設定檔讀寫
4. **data_utils.py** - 資料處理

### 第二階段：進階工具（重要）
5. **prompt_utils.py** - 提示詞管理
6. **sentence_utils.py** - 句子資料庫
7. **cluster_utils.py** - 分群工具
8. **save_query_context.py** - 查詢上下文

### 第三階段：專業工具（選學）
9. **excel_utils.py** - Excel 自動化（需理解 COM）
10. **vector_utils.py** - 向量運算（需數學基礎）
11. **ai_utils.py** - AI 包裝器
12. **ollama_client.py** - 本地 AI 客戶端
13. **ollama_cloud_client.py** - 雲端 AI 客戶端
14. **kb_loader.py** - 知識庫載入器（最複雜）

---

## 📄 詳細說明

<details>
<summary><b>1. validation_utils.py（208 行）⭐ - 資料驗證工具</b></summary>

### 核心功能
負責檢查使用者輸入、檔案格式、權重計算等是否合法，防止錯誤資料進入系統。

### 主要函數

#### 1.1 `is_allowed_file(filename, allowed_extensions)` - 檔案類型驗證
```python
# 用途：檢查檔案副檔名是否合法
from utils.validation_utils import is_allowed_file

# 範例 1：預設只允許 .xlsx
if is_allowed_file("report.xlsx"):
    print("✅ 允許上傳")  # 會執行這行

if is_allowed_file("script.exe"):
    print("❌ 不允許上傳")  # 不會執行

# 範例 2：自訂允許的副檔名
if is_allowed_file("data.csv", {'csv', 'xlsx'}):
    print("✅ CSV 也允許")
```

**什麼時候用**：上傳檔案前先檢查，避免使用者上傳病毒或錯誤格式。

#### 1.2 `validate_weight_sum(weights, tolerance)` - 權重總和驗證
```python
# 用途：檢查權重總和是否為 1.0（100%）
from utils.validation_utils import validate_weight_sum

# 範例 1：正確的權重配置
weights = {
    "severity": 0.4,    # 嚴重程度 40%
    "frequency": 0.3,   # 發生頻率 30%
    "impact": 0.3       # 影響範圍 30%
}
validate_weight_sum(weights)  # ✅ 通過（總和=1.0）

# 範例 2：錯誤的權重配置
bad_weights = {
    "severity": 0.5,
    "frequency": 0.6    # 總和 1.1 > 1.0
}
try:
    validate_weight_sum(bad_weights)
except ValueError as e:
    print(f"❌ {e}")  # "Weight sum must equal 1.0"
```

**什麼時候用**：風險評分、加權計算前先驗證，確保數學邏輯正確。

#### 1.3 `validate_non_empty(value, field_name)` - 非空驗證
```python
# 用途：檢查欄位不為空或空字串
from utils.validation_utils import validate_non_empty

# 範例 1：有效值
name = validate_non_empty("John", "姓名")
print(name)  # "John"

# 範例 2：空值
try:
    validate_non_empty("", "姓名")
except ValueError as e:
    print(e)  # "姓名 不能為空"
```

#### 1.4 `validate_file_size(file_size, max_size_mb)` - 檔案大小驗證
```python
# 用途：檢查檔案大小是否超過限制
from utils.validation_utils import validate_file_size

# 範例：檢查 5MB 的檔案
file_size_bytes = 5 * 1024 * 1024  # 5MB
if validate_file_size(file_size_bytes, max_size_mb=10):
    print("✅ 檔案大小合法（5MB < 10MB）")
else:
    print("❌ 檔案太大")
```

#### 1.5 `validate_session_title(title, max_length)` - 對話標題驗證
```python
# 用途：檢查對話標題是否包含非法字元（避免檔案系統錯誤）
from utils.validation_utils import validate_session_title

# ✅ 正確範例
validate_session_title("客服問題分析")

# ❌ 錯誤範例
try:
    validate_session_title("檔案<名稱>")  # 包含 < >
except ValueError as e:
    print(e)  # "Session title contains invalid characters: < >"

try:
    validate_session_title("A" * 101)  # 超過 100 字元
except ValueError as e:
    print(e)  # "Session title cannot exceed 100 characters"
```

**為什麼需要**：Windows 檔名不允許 `< > : " / \ | ? *` 這些字元，避免儲存失敗。

### 新手實作練習
```python
# 練習 1：建立一個簡單的檔案上傳檢查器
def check_upload(filename, file_size):
    from utils.validation_utils import is_allowed_file, validate_file_size

    if not is_allowed_file(filename):
        return False, "只允許 .xlsx 檔案"

    if not validate_file_size(file_size, max_size_mb=10):
        return False, "檔案大小超過 10MB"

    return True, "檔案合法"

# 測試
print(check_upload("data.xlsx", 5_000_000))  # (True, "檔案合法")
print(check_upload("data.txt", 1_000))       # (False, "只允許 .xlsx 檔案")
```

</details>

<details>
<summary><b>2. file_utils.py（128 行）⭐ - 檔案操作工具</b></summary>

### 核心功能
提供跨平台的檔案開啟、路徑驗證功能，確保程式在 Windows、macOS、Linux 都能正常運作。

### 主要函數

#### 2.1 `open_file(file_path)` - 用預設應用程式開啟檔案
```python
# 用途：開啟檔案（自動選擇適合的程式）
from utils.file_utils import open_file

# Windows：用 Excel 開啟
result = open_file("C:/Users/John/report.xlsx")

# macOS：用 Numbers 或 Excel 開啟
result = open_file("/Users/john/report.xlsx")

# Linux：用 LibreOffice 開啟
result = open_file("/home/john/report.xlsx")

print(result)
# {"status": "success", "message": "檔案已開啟", "platform": "Windows"}
```

**技術實作原理**：
- **Windows**：使用 `os.startfile()`
- **macOS**：執行 shell 指令 `open file_path`
- **Linux**：執行 shell 指令 `xdg-open file_path`

**為什麼需要跨平台**：同一份程式碼在不同作業系統要能正常執行，不能寫死 Windows 專用指令。

#### 2.2 `validate_file_in_directory(file_path, allowed_dir)` - 路徑安全驗證
```python
# 用途：防止「路徑遍歷攻擊」（Path Traversal Attack）
from utils.file_utils import validate_file_in_directory

# ✅ 安全範例：檔案在允許的目錄內
is_safe = validate_file_in_directory(
    "/app/data/file.xlsx",
    "/app/data"
)
print(is_safe)  # True

# ❌ 危險範例：駭客嘗試存取系統檔案
is_safe = validate_file_in_directory(
    "/app/data/../../../etc/passwd",  # 向上跳三層到系統根目錄
    "/app/data"
)
print(is_safe)  # False - 檔案在允許目錄外
```

**什麼是路徑遍歷攻擊**：
```
正常請求：下載 /app/data/file.xlsx
駭客請求：下載 /app/data/../../etc/passwd
         （實際路徑：/etc/passwd - 系統密碼檔案！）
```

**如何防禦**：使用 `os.path.realpath()` 解析真實路徑後再檢查。

### 新手實作練習
```python
# 練習：建立一個安全的檔案下載功能
def safe_download(filename, data_dir="/app/data"):
    from utils.file_utils import validate_file_in_directory, open_file
    import os

    full_path = os.path.join(data_dir, filename)

    # 檢查是否為路徑遍歷攻擊
    if not validate_file_in_directory(full_path, data_dir):
        return "❌ 非法路徑！"

    # 檢查檔案是否存在
    if not os.path.exists(full_path):
        return "❌ 檔案不存在"

    # 開啟檔案
    result = open_file(full_path)
    return result

# 測試
print(safe_download("report.xlsx"))        # ✅ 正常開啟
print(safe_download("../../../etc/passwd")) # ❌ 非法路徑！
```

</details>

<details>
<summary><b>3. config_utils.py（120 行）⭐ - 設定檔管理工具</b></summary>

### 核心功能
管理 SharePoint/OneDrive 同步路徑配置，讓使用者可以自訂知識庫的儲存位置。

### 資料結構
```
StorageAddress/
└── SyncAddress.json    # 同步路徑設定檔
```

### 主要函數

#### 3.1 `read_sync_path()` - 讀取同步路徑
```python
# 用途：從設定檔讀取使用者設定的同步資料夾
from utils.config_utils import read_sync_path

path = read_sync_path()
print(path)  # "C:/Users/John/OneDrive/Data"
```

#### 3.2 `write_sync_path(path)` - 寫入同步路徑
```python
# 用途：儲存使用者設定的同步資料夾
from utils.config_utils import write_sync_path

success = write_sync_path("C:/Users/John/OneDrive/Data")
if success:
    print("✅ 設定已儲存")
```

#### 3.3 `get_sync_target_path()` - 取得知識庫檔案完整路徑
```python
# 用途：自動組合完整路徑
from utils.config_utils import get_sync_target_path

excel_path = get_sync_target_path()
print(excel_path)
# "C:/Users/John/OneDrive/Data/IncidentAnalysisDB.xlsx"
```

**為什麼這樣設計**：使用者可能將 Excel 放在 OneDrive、SharePoint、本地硬碟等不同位置，不能寫死路徑。

#### 3.4 `validate_path_writable(base_path)` - 驗證路徑可寫入
```python
# 用途：檢查路徑是否存在且有寫入權限
from utils.config_utils import validate_path_writable

success, msg = validate_path_writable("C:/Data")
if not success:
    print(f"路徑無效：{msg}")
else:
    print("✅ 路徑可用")
```

### 完整使用範例
```python
# 場景：使用者第一次使用系統，設定同步資料夾
from utils.config_utils import (
    write_sync_path,
    validate_path_writable,
    get_sync_target_path
)

# 步驟 1：使用者選擇資料夾
user_path = "C:/Users/John/OneDrive/ITTickets"

# 步驟 2：驗證路徑是否可用
success, msg = validate_path_writable(user_path)
if not success:
    print(f"❌ 路徑無效：{msg}")
    exit()

# 步驟 3：儲存設定
write_sync_path(user_path)

# 步驟 4：取得知識庫檔案路徑
excel_file = get_sync_target_path()
print(f"知識庫位置：{excel_file}")
# "C:/Users/John/OneDrive/ITTickets/IncidentAnalysisDB.xlsx"
```

</details>

<details>
<summary><b>4. data_utils.py（97 行）⭐⭐ - 資料處理工具</b></summary>

### 核心功能
處理資料清理、去重、JSON 序列化等常見任務。

### 主要函數

#### 4.1 `safe_value(val)` - 安全值處理
```python
# 用途：處理 NaN 和 None 值，避免 JSON 序列化錯誤
from utils.data_utils import safe_value
import math

# 範例 1：NaN（Not a Number）
print(safe_value(float('nan')))  # 0

# 範例 2：Infinity
print(safe_value(float('inf')))  # 0

# 範例 3：None
print(safe_value(None))  # None

# 範例 4：正常值
print(safe_value("正常文字"))  # "正常文字"
print(safe_value(123))  # 123
```

**為什麼需要**：Python 的 `float('nan')` 無法轉換為 JSON，會導致錯誤：
```python
import json
data = {"value": float('nan')}
json.dumps(data)  # ❌ ValueError: Out of range float values are not JSON compliant
```

#### 4.2 `make_json_serializable(obj)` - JSON 序列化
```python
# 用途：將 pandas 物件轉換為 JSON 可序列化格式
from utils.data_utils import make_json_serializable
import pandas as pd
import json

# 範例：pandas Timestamp 無法直接序列化
data = {
    "timestamp": pd.Timestamp("2024-01-01 10:30:00"),
    "value": 123
}

# ❌ 直接序列化會失敗
try:
    json.dumps(data)
except TypeError as e:
    print(f"錯誤：{e}")  # Object of type Timestamp is not JSON serializable

# ✅ 使用轉換函數
json_ready = make_json_serializable(data)
print(json.dumps(json_ready, indent=2))
# {
#   "timestamp": "2024-01-01T10:30:00",
#   "value": 123
# }
```

#### 4.3 `deduplicate_by_id_and_time(df)` - 資料去重
```python
# 用途：根據 ID 去重，保留最新的記錄
from utils.data_utils import deduplicate_by_id_and_time
import pandas as pd

# 範例：重複的案件記錄
df = pd.DataFrame({
    "id": ["INC001", "INC001", "INC002", "INC002"],
    "analysisTime": [
        "2024-01-01 09:00:00",
        "2024-01-02 14:30:00",  # 較新
        "2024-01-01 10:00:00",
        "2024-01-01 11:00:00"   # 較新
    ],
    "status": ["處理中", "已解決", "待處理", "處理中"]
})

unique_df = deduplicate_by_id_and_time(df)
print(unique_df)
#       id         analysisTime status
# 0  INC001  2024-01-02 14:30:00  已解決
# 1  INC002  2024-01-01 11:00:00  處理中
```

**使用場景**：知識庫同步時，同一案件可能被多次分析，只保留最新版本。

### 新手實作練習
```python
# 練習：建立一個安全的資料匯出功能
def export_to_json(data):
    from utils.data_utils import safe_value, make_json_serializable
    import json

    # 步驟 1：清理 NaN 值
    cleaned = {k: safe_value(v) for k, v in data.items()}

    # 步驟 2：處理特殊物件
    serializable = make_json_serializable(cleaned)

    # 步驟 3：匯出 JSON
    return json.dumps(serializable, ensure_ascii=False, indent=2)

# 測試
import pandas as pd
import math

test_data = {
    "name": "測試",
    "value": float('nan'),
    "timestamp": pd.Timestamp("2024-01-01")
}

print(export_to_json(test_data))
# {
#   "name": "測試",
#   "value": 0,
#   "timestamp": "2024-01-01T00:00:00"
# }
```

</details>

<details>
<summary><b>5. prompt_utils.py（192 行）⭐ - GPT 提示詞管理</b></summary>

### 核心功能
管理 AI 提示詞（Prompt）的儲存、讀取、刪除，讓使用者可以自訂 AI 的行為。

### 資料結構
```
gpt_data/
├── gpt_prompts.json       # 提示詞內容
└── gpt_prompt_map.json    # 提示詞映射設定
```

### 提示詞格式範例
```json
// gpt_prompts.json
{
  "solution": [
    "請用專業語氣撰寫解決方案，包含步驟說明...",
    "簡潔描述問題的解決方法..."
  ],
  "summary": [
    "請將事件摘要為 50 字以內..."
  ]
}

// gpt_prompt_map.json
{
  "solution": {
    "model": "gpt-4",
    "selectedIndex": 0
  }
}
```

### 主要函數

#### 5.1 `get_all_prompts()` - 取得所有提示詞
```python
# 用途：讀取所有已儲存的提示詞
from utils.prompt_utils import get_all_prompts

prompts = get_all_prompts()
print(prompts)
# {
#   "solution": {
#     "prompts": ["提示詞1", "提示詞2"]
#   },
#   "summary": {
#     "prompts": ["提示詞3"]
#   }
# }
```

#### 5.2 `save_prompt(task, prompt_text)` - 儲存新提示詞
```python
# 用途：新增提示詞到特定類別
from utils.prompt_utils import save_prompt

success, msg, all_prompts = save_prompt(
    task="solution",
    prompt_text="請用清楚的步驟說明如何解決問題..."
)

if success:
    print("✅ 提示詞已儲存")
else:
    print(f"❌ {msg}")
```

#### 5.3 `get_prompt_for_use(use_type)` - 取得使用中的提示詞
```python
# 用途：根據類型取得當前設定的提示詞
from utils.prompt_utils import get_prompt_for_use

config = get_prompt_for_use("solution")
print(config['prompt'])  # 提示詞文字
print(config['model'])   # 使用的模型（如 gpt-4）
```

### 完整使用範例
```python
# 場景：管理員設定 AI 的回答風格
from utils.prompt_utils import (
    save_prompt,
    get_prompt_for_use,
    delete_prompt
)

# 步驟 1：新增專業風格的提示詞
save_prompt(
    task="solution",
    prompt_text="""請以專業的 IT 工程師語氣撰寫解決方案：
    1. 問題診斷
    2. 解決步驟
    3. 預防措施
    """
)

# 步驟 2：新增簡潔風格的提示詞
save_prompt(
    task="solution",
    prompt_text="用最簡單的方式說明如何解決問題。"
)

# 步驟 3：使用提示詞
config = get_prompt_for_use("solution")
print(f"使用提示詞：{config['prompt']}")

# 步驟 4：刪除不需要的提示詞
delete_prompt(task="solution", prompt_text="用最簡單的方式...")
```

</details>

<details>
<summary><b>6. sentence_utils.py（155 行）⭐ - 風險關鍵字管理</b></summary>

### 核心功能
管理風險評估用的關鍵字資料庫，用於自動判斷事件的嚴重程度。

### 資料結構
```
data/sentences/
├── high_risk.json      # 高風險關鍵字（火災、觸電等）
├── escalate.json       # 需要升級的關鍵字（經理、主管等）
└── multi_user.json     # 影響多人的關鍵字（全公司、整層樓等）
```

### 關鍵字範例
```json
// high_risk.json
[
  {"text": "火災"},
  {"text": "觸電"},
  {"text": "停電"},
  {"text": "伺服器當機"}
]

// escalate.json
[
  {"text": "經理"},
  {"text": "董事長"},
  {"text": "VIP客戶"}
]

// multi_user.json
[
  {"text": "全公司"},
  {"text": "整層樓"},
  {"text": "所有員工"}
]
```

### 主要函數

#### 6.1 `get_all_sentences()` - 取得所有關鍵字
```python
# 用途：讀取所有風險關鍵字
from utils.sentence_utils import get_all_sentences

sentences = get_all_sentences()
print(sentences)
# [
#   {"text": "火災", "tag": "high_risk"},
#   {"text": "經理", "tag": "escalate"},
#   {"text": "全公司", "tag": "multi_user"}
# ]
```

#### 6.2 `save_sentence(text, tag)` - 新增關鍵字
```python
# 用途：新增風險關鍵字到資料庫
from utils.sentence_utils import save_sentence

success, msg, data = save_sentence(
    text="資料外洩",
    tag="high_risk"
)

if success:
    print("✅ 關鍵字已新增")
```

### 實際應用範例
```python
# 場景：自動判斷事件風險等級
from utils.sentence_utils import get_all_sentences

def calculate_risk_score(description):
    """根據描述中的關鍵字計算風險分數"""
    sentences = get_all_sentences()
    score = 0

    for item in sentences:
        if item['text'] in description:
            if item['tag'] == 'high_risk':
                score += 10  # 高風險 +10 分
            elif item['tag'] == 'escalate':
                score += 5   # 需要升級 +5 分
            elif item['tag'] == 'multi_user':
                score += 3   # 影響多人 +3 分

    return score

# 測試
desc1 = "辦公室發生火災，影響全公司作業"
print(f"風險分數：{calculate_risk_score(desc1)}")  # 13 分（高風險）

desc2 = "印表機無法列印"
print(f"風險分數：{calculate_risk_score(desc2)}")  # 0 分（低風險）
```

</details>

<details>
<summary><b>7. cluster_utils.py（154 行）⭐⭐ - 分群分析工具</b></summary>

### 核心功能
提供分群分析相關的檔名清理、進度追蹤、Excel 格式化功能。

### 主要函數

#### 7.1 `clean_filename(name)` - 清理檔名
```python
# 用途：移除 Windows 禁用的檔名字元
from utils.cluster_utils import clean_filename

# 範例：LLM 產生的檔名可能包含非法字元
dirty_name = "分群結果<2024/01/01>"
clean_name = clean_filename(dirty_name)
print(clean_name)  # "分群結果_2024_01_01_"
```

**Windows 禁用字元**：`< > : " / \ | ? *`

#### 7.2 `append_cluster_progress(msg, progress, total)` - 更新分群進度
```python
# 用途：將分群進度寫入 JSON 檔案（供前端讀取顯示進度條）
from utils.cluster_utils import append_cluster_progress

# 模擬分群過程
for i in range(100):
    append_cluster_progress(
        msg=f"正在分析第 {i+1} 筆資料...",
        progress=i+1,
        total=100
    )
    # 前端可以讀取 cluster_progress.json 顯示進度條
```

#### 7.3 `apply_excel_formatting_cluster(path)` - 格式化分群 Excel
```python
# 用途：美化分群結果的 Excel 檔案
from utils.cluster_utils import apply_excel_formatting_cluster

apply_excel_formatting_cluster(
    path="ClusterResult.xlsx",
    sheet_name="ClusterDetails"
)
# 執行後：
# ✅ 套用表格樣式（TableStyleMedium9）
# ✅ 自動調整欄寬
# ✅ 依 analysisTime 批次上色（方便視覺區分）
```

### 完整應用範例
```python
# 場景：執行分群分析並美化輸出
from utils.cluster_utils import (
    clean_filename,
    append_cluster_progress,
    apply_excel_formatting_cluster
)
import pandas as pd

def perform_clustering(data, output_dir):
    # 步驟 1：清理輸出檔名
    cluster_name = "分群結果<2024/01/01>"
    safe_name = clean_filename(cluster_name)
    output_file = f"{output_dir}/{safe_name}.xlsx"

    # 步驟 2：執行分群並更新進度
    total = len(data)
    for i in range(total):
        # 模擬分群運算
        append_cluster_progress(
            msg=f"處理第 {i+1}/{total} 筆資料",
            progress=i+1,
            total=total
        )

    # 步驟 3：儲存結果
    data.to_excel(output_file, index=False)

    # 步驟 4：美化 Excel
    apply_excel_formatting_cluster(output_file)

    return output_file
```

</details>

<details>
<summary><b>8. excel_utils.py（370 行）⭐⭐⭐ - Excel 自動化工具</b></summary>

### 核心功能
處理 Excel 檔案的讀寫、檔案鎖定檢查、COM 自動化、格式化等進階操作。

### 平台支援說明
- **基本操作（讀寫、格式化）**：跨平台（Windows, macOS, Linux）- 使用 `openpyxl`
- **COM 自動化（刷新、自動關閉）**：僅 Windows - 使用 `win32com`
- **檔案鎖定檢測**：跨平台 - 使用 `portalocker` 或降級機制

### 主要函數

#### 8.1 `is_file_locked(filepath)` - 檢查檔案鎖定
```python
# 用途：判斷 Excel 檔案是否正被開啟（避免同時寫入導致損毀）
from utils.excel_utils import is_file_locked

if is_file_locked("report.xlsx"):
    print("⚠️ 檔案被佔用，請關閉 Excel 後再試")
else:
    print("✅ 檔案可以使用")
```

**技術原理**：
1. **優先**：使用 `portalocker` 套件嘗試取得獨占鎖
2. **降級**：使用 `open()` 嘗試以 append 模式開啟
3. **判斷**：若出現 `PermissionError` 則檔案被鎖定

#### 8.2 `save_and_close_excel(filepath)` - 儲存並關閉 Excel（Windows）
```python
# 用途：透過 Windows COM 自動儲存並關閉正在開啟的 Excel
from utils.excel_utils import save_and_close_excel

save_and_close_excel("C:/data/report.xlsx")
# Windows：自動呼叫 Excel 應用程式的 Save() 和 Close() 方法
# macOS/Linux：安全地跳過（不會出錯）
```

**什麼是 COM（Component Object Model）**：
- Windows 專用的程式間通訊技術
- 可以用 Python 控制 Excel、Word、Outlook 等應用程式
- 就像「用程式碼按下 Excel 的儲存按鈕」

#### 8.3 `ensure_excel_opened(filepath, refresh_all=True)` - 開啟並刷新 Excel
```python
# 用途：開啟 Excel 並刷新外部資料連結（如 PowerQuery、外部資料庫）
from utils.excel_utils import ensure_excel_opened

ensure_excel_opened(
    filepath="data.xlsx",
    refresh_all=True,    # 刷新所有外部資料
    visible=False,       # 背景執行（不顯示 Excel 視窗）
    auto_quit=True       # 刷新完畢後自動關閉
)
```

**使用場景**：
- Excel 檔案包含 PowerQuery（從資料庫抓取資料）
- Excel 檔案連結到外部 CSV 檔案
- 需要確保資料是最新的才能進行分析

#### 8.4 `apply_excel_formatting_local(path)` - 套用 Excel 格式化
```python
# 用途：美化 Excel 表格（表格樣式、自動調整欄寬、批次上色）
from utils.excel_utils import apply_excel_formatting_local

apply_excel_formatting_local("output.xlsx", sheet_name="Sheet1")
# 執行後：
# ✅ 套用表格樣式（更專業的外觀）
# ✅ 自動調整欄寬（根據內容長度）
# ✅ 依 analysisTime 欄位分批上色（綠色/藍色交替）
```

### 完整應用範例（Windows）
```python
# 場景：處理包含外部資料連結的 Excel 檔案
from utils.excel_utils import (
    is_file_locked,
    close_excel_if_open,
    ensure_excel_opened,
    apply_excel_formatting_local
)
import time

def process_excel_with_external_data(filepath):
    # 步驟 1：檢查檔案是否被鎖定
    if is_file_locked(filepath):
        print("檔案被開啟，嘗試自動關閉...")
        close_excel_if_open(filepath)
        time.sleep(2)

    # 步驟 2：開啟並刷新外部資料
    print("刷新外部資料連結...")
    ensure_excel_opened(
        filepath=filepath,
        refresh_all=True,
        visible=False,
        auto_quit=True
    )
    time.sleep(5)  # 等待刷新完成

    # 步驟 3：套用格式化
    print("套用格式化...")
    apply_excel_formatting_local(filepath)

    print("✅ 處理完成")

# 使用
process_excel_with_external_data("C:/data/report.xlsx")
```

### 跨平台注意事項
```python
# ✅ 好的做法：檢測平台後決定是否執行 COM 操作
import platform

if platform.system() == "Windows":
    from utils.excel_utils import ensure_excel_opened
    ensure_excel_opened("data.xlsx")
else:
    print("非 Windows 系統，跳過 COM 自動化")
    # 替代方案：手動提醒使用者開啟 Excel 刷新資料
```

</details>

<details>
<summary><b>9. vector_utils.py（68 行）⭐⭐⭐ - 文字向量化工具</b></summary>

### 核心功能
將文字轉換為數字向量，用於計算文字相似度（語義搜尋的基礎）。

### 什麼是文字向量化？
```
文字：「電腦無法開機」
 ↓ 向量化（使用 AI 模型）
向量：[0.12, -0.34, 0.56, ..., 0.78]（384 個數字）

文字：「主機無法啟動」
 ↓ 向量化
向量：[0.15, -0.32, 0.58, ..., 0.76]（384 個數字）

相似度計算：
cosine_similarity(向量1, 向量2) = 0.92（92% 相似）
```

### 主要函數

#### 9.1 `text_to_embedding(text)` - 文字轉向量
```python
# 用途：將文字轉換為 384 維度的數字向量
from utils.vector_utils import text_to_embedding

vector = text_to_embedding("這是一段測試文字")
print(vector.shape)  # (384,)
print(vector[:5])    # 前 5 個數字：[0.123, -0.456, 0.789, ...]
```

**使用的模型**：`all-MiniLM-L6-v2`
- 快速（在一般電腦上也能跑）
- 輕量（模型大小約 80MB）
- 準確（支援中英文）

#### 9.2 `batch_encode(texts, batch_size=32)` - 批次轉換
```python
# 用途：一次處理多筆文字（提升效率）
from utils.vector_utils import batch_encode

texts = [
    "電腦無法開機",
    "印表機卡紙",
    "網路斷線",
    # ... 1000 筆文字
]

vectors = batch_encode(texts, batch_size=32)
print(f"處理了 {len(vectors)} 筆文字")
```

**為什麼需要批次處理**：
- 一次處理 1 筆：需要 1000 次 GPU 呼叫
- 一次處理 32 筆：只需要 32 次 GPU 呼叫（快 30 倍）

#### 9.3 `cosine_similarity(vec_a, vec_b)` - 計算相似度
```python
# 用途：計算兩個向量的相似度（0~1，越接近 1 越相似）
from utils.vector_utils import text_to_embedding, cosine_similarity

# 範例 1：非常相似的句子
vec1 = text_to_embedding("電腦無法開機")
vec2 = text_to_embedding("主機無法啟動")
similarity = cosine_similarity(vec1, vec2)
print(f"相似度：{similarity:.2%}")  # 約 92%

# 範例 2：完全不相關的句子
vec3 = text_to_embedding("電腦無法開機")
vec4 = text_to_embedding("天氣很好")
similarity = cosine_similarity(vec3, vec4)
print(f"相似度：{similarity:.2%}")  # 約 15%
```

### 實際應用：語義搜尋
```python
# 場景：在知識庫中搜尋相似問題
from utils.vector_utils import text_to_embedding, cosine_similarity

# 知識庫（歷史案例）
knowledge_base = [
    "電腦無法開機，檢查電源線是否插好",
    "印表機卡紙，開啟後蓋取出卡紙",
    "網路斷線，重啟路由器即可恢復",
    "螢幕沒有畫面，檢查 HDMI 線是否鬆脫"
]

# 使用者查詢
user_query = "主機啟動不了怎麼辦？"

# 步驟 1：將查詢轉換為向量
query_vector = text_to_embedding(user_query)

# 步驟 2：計算與每筆知識的相似度
similarities = []
for kb_text in knowledge_base:
    kb_vector = text_to_embedding(kb_text)
    similarity = cosine_similarity(query_vector, kb_vector)
    similarities.append((kb_text, similarity))

# 步驟 3：排序並取出最相似的
similarities.sort(key=lambda x: x[1], reverse=True)
best_match = similarities[0]

print(f"最相似的案例：{best_match[0]}")
print(f"相似度：{best_match[1]:.2%}")
# 輸出：電腦無法開機，檢查電源線是否插好（92% 相似）
```

### 進階概念：餘弦相似度原理
```python
# 數學公式（不用背，理解概念即可）
def cosine_similarity_explained(vec_a, vec_b):
    """
    餘弦相似度 = 向量內積 / (向量長度 A × 向量長度 B)

    範圍：-1 到 1
    - 1.0：完全相同
    - 0.0：完全不相關
    - -1.0：完全相反（文字中很少見）
    """
    import numpy as np
    dot_product = np.dot(vec_a, vec_b)
    norm_a = np.linalg.norm(vec_a)
    norm_b = np.linalg.norm(vec_b)
    return dot_product / (norm_a * norm_b)
```

</details>

<details>
<summary><b>10. ai_utils.py（65 行）⭐⭐ - AI 功能包裝器</b></summary>

### 核心功能
提供 AI 功能的統一介面，隱藏複雜的 `gpt_utils.py` 實作細節。

### 設計理念
- **封裝複雜性**：上層模組不需要知道 AI 呼叫的細節
- **快取優化**：自動使用語義快取，節省 API 費用
- **穩定介面**：即使 `gpt_utils.py` 改版，這個介面不變

### 主要函數

#### 10.1 `preprocess_text(text)` - 清理文字
```python
# 用途：標準化使用者輸入（移除多餘空白、特殊字元）
from utils.ai_utils import preprocess_text

# 範例
raw_text = "  這是測試\n\n文字  "
clean_text = preprocess_text(raw_text)
print(clean_text)  # "這是測試 文字"
```

#### 10.2 `semantic_cache_lookup(text, kind)` - 查詢快取
```python
# 用途：檢查之前是否處理過相似的文字（節省 API 費用）
from utils.ai_utils import semantic_cache_lookup

cached = semantic_cache_lookup(
    text="電腦無法開機",
    kind="resolution"
)

if cached:
    print(f"使用快取結果：{cached}")
    # 節省了一次 LLM API 呼叫（約 $0.01）
else:
    print("無快取，需要呼叫 LLM")
```

**快取原理**：
```
第 1 次查詢：「電腦無法開機」→ 呼叫 LLM → 得到答案 → 存入快取
第 2 次查詢：「主機無法啟動」→ 檢查快取 → 發現 92% 相似 → 直接回傳快取
```

#### 10.3 `semantic_cache_store(text, response, kind)` - 儲存快取
```python
# 用途：將新的 AI 回應儲存到快取
from utils.ai_utils import semantic_cache_store

semantic_cache_store(
    text="電腦無法開機",
    response="請檢查電源線是否插好...",
    kind="resolution"
)
```

#### 10.4 `summarize_with_fallback(resolution_text, summary_input)` - AI 摘要（三層 fallback）
```python
# 用途：呼叫 AI 生成問題摘要和解決方案（自動 fallback）
from utils.ai_utils import summarize_with_fallback

solution, summary = await summarize_with_fallback(
    resolution_text="使用者無法登入系統",
    summary_input="重設密碼後恢復正常",
    source_id="INC001"
)

print(f"解決方案：{solution}")
print(f"摘要：{summary}")
```

**三層 fallback 機制**：
```
1. 優先：Power Automate AI Builder（雲端）
   ↓ 失敗
2. 次選：本地 Ollama（llama3.2）
   ↓ 失敗
3. 最終：備用本地模型（deepseek-coder-v2, phi3, orca2）
```

### 完整應用範例
```python
# 場景：智慧客服系統自動產生解決方案
from utils.ai_utils import (
    preprocess_text,
    semantic_cache_lookup,
    semantic_cache_store,
    summarize_with_fallback
)

async def generate_solution(user_problem):
    # 步驟 1：清理輸入
    clean_problem = preprocess_text(user_problem)

    # 步驟 2：檢查快取
    cached = semantic_cache_lookup(
        text=clean_problem,
        kind="resolution"
    )

    if cached:
        print("✅ 使用快取結果（省下 $0.01）")
        return cached

    # 步驟 3：呼叫 AI（三層 fallback）
    print("🤖 呼叫 AI 產生新解決方案...")
    solution, summary = await summarize_with_fallback(
        resolution_text=clean_problem,
        summary_input="",
        source_id="TICKET_123"
    )

    # 步驟 4：存入快取
    semantic_cache_store(
        text=clean_problem,
        response=solution,
        kind="resolution"
    )

    return solution

# 使用
solution = await generate_solution("  電腦無法開機  ")
print(solution)
```

</details>

<details>
<summary><b>11. ollama_client.py（189 行）⭐⭐ - 本地 Ollama 客戶端</b></summary>

### 核心功能
連線到**本地** Ollama REST API（預設：http://127.0.0.1:11434），提供離線 AI 推論能力。

### 什麼是 Ollama？
- 開源的 LLM 執行引擎（類似本地版的 ChatGPT）
- 可以在自己電腦上執行各種 AI 模型
- 不需要網路連線、不需要付費 API

### 主要函數

#### 11.1 `chat(messages, model)` - 聊天 API
```python
# 用途：對話式 AI 呼叫
from utils.ollama_client import chat

response = chat(
    messages=[
        {"role": "user", "content": "你好，請幫我寫一段 Python 程式"}
    ],
    model="llama3.2"
)

print(response)
# {'message': {'content': '這是一個簡單的 Hello World 程式...'}}
```

#### 11.2 `generate_text(prompt, system)` - 文字生成
```python
# 用途：單次提示生成（適合摘要、翻譯）
from utils.ollama_client import generate_text

text = generate_text(
    prompt="請將以下內容摘要成 50 字：...",
    system="你是一個專業的技術文件摘要專家",
    model="llama3.2"
)

print(text)  # 摘要結果
```

#### 11.3 `chat_text(messages)` - 簡化版對話
```python
# 用途：只回傳純文字（不需要解析 JSON）
from utils.ollama_client import chat_text

answer = chat_text([
    {"role": "user", "content": "1+1 等於多少？"}
])

print(answer)  # "2"
```

### 完整應用範例
```python
# 場景：離線智慧問答系統
from utils.ollama_client import chat_text

def offline_qa_system(question):
    """離線問答系統（不需要網路）"""
    try:
        answer = chat_text(
            messages=[
                {
                    "role": "system",
                    "content": "你是一個 IT 技術支援專家，請用繁體中文回答"
                },
                {
                    "role": "user",
                    "content": question
                }
            ],
            model="llama3.2"
        )
        return answer
    except Exception as e:
        return f"❌ 錯誤：{e}"

# 測試
print(offline_qa_system("電腦無法開機怎麼辦？"))
# 輸出：建議先檢查電源線是否插好，確認電源燈是否亮起...
```

### 如何安裝 Ollama
```bash
# macOS
brew install ollama

# Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows
# 下載安裝程式：https://ollama.com/download

# 安裝完成後，下載模型
ollama pull llama3.2
```

</details>

<details>
<summary><b>12. ollama_cloud_client.py（167 行）⭐⭐ - 雲端 Ollama 客戶端</b></summary>

### 核心功能
連線到**雲端** Ollama（預設：https://ollama.com），支援串流回應（streaming）。

### 與本地版的差異
| 項目 | ollama_client.py | ollama_cloud_client.py |
|------|------------------|------------------------|
| 目標 | 本地主機（127.0.0.1） | 雲端服務器 |
| 套件 | `requests` | `ollama` SDK |
| Streaming | ❌ 不支援 | ✅ 支援 |
| 用途 | 第三層 fallback | 第一層主要選擇 |
| 網路 | 不需要 | 需要網路連線 |

### 主要函數

#### 12.1 `chat(messages, stream=True)` - 串流對話
```python
# 用途：即時回傳 AI 回應（適合對話介面）
from utils.ollama_cloud_client import chat

# 串流模式（逐字顯示）
for chunk in chat(
    messages=[{"role": "user", "content": "講一個笑話"}],
    stream=True
):
    print(chunk, end="", flush=True)
# 輸出：為什麼 Python 工程師不喜歡自然界？因為 bug 太多了！
```

**什麼是 Streaming**：
```
一般模式：等待 10 秒 → 一次顯示完整回答
串流模式：即時顯示 → 就 → 像 → 打 → 字 → 一 → 樣
```

#### 12.2 `generate_text(prompt, stream=False)` - 非串流生成
```python
# 用途：等待完整回應後一次回傳
from utils.ollama_cloud_client import generate_text

full_response = generate_text(
    prompt="請寫一首關於程式設計的詩",
    stream=False
)

print(full_response)
# 輸出：鍵盤敲響如雨點，螢幕閃爍似星光...
```

### 實際應用：聊天機器人
```python
# 場景：網頁聊天介面（逐字顯示回應）
from utils.ollama_cloud_client import chat

async def chatbot_response(user_message):
    """聊天機器人（支援串流）"""
    messages = [
        {"role": "system", "content": "你是一個友善的 IT 助手"},
        {"role": "user", "content": user_message}
    ]

    # 串流模式：逐字回傳
    response_chunks = []
    for chunk in chat(messages, stream=True):
        response_chunks.append(chunk)
        # 在網頁上即時顯示
        yield chunk

    # 完整回應
    full_response = "".join(response_chunks)
    return full_response
```

</details>

<details>
<summary><b>13. save_query_context.py（64 行）⭐⭐ - RAG 查詢上下文儲存</b></summary>

### 核心功能
將 RAG 查詢結果的上下文儲存到對話歷史，支援後續 follow-up 查詢。

### 什麼是 Follow-up 查詢？
```
使用者：查詢高風險事件
系統：找到 10 筆高風險事件（儲存 context）

使用者：再篩選出電腦相關的
系統：讀取上次的 context，在高風險事件中篩選
      （不用重新搜尋所有事件）
```

### 資料結構
```
chat_history/
└── session_123.json    # 對話歷史檔案
```

### 對話歷史格式
```json
[
  {
    "role": "user",
    "content": "查詢高風險事件",
    "context": {
      "type": "semantic",
      "query": "查詢高風險事件",
      "filters": {"riskLevel": "high"},
      "summary": "找到 10 筆高風險事件"
    }
  }
]
```

### 主要函數

#### 13.1 `save_query_context(chat_id, query, result_type, filter_info, result_summary)` - 儲存查詢上下文
```python
# 用途：將查詢結果的上下文儲存到對話歷史
from utils.save_query_context import save_query_context

save_query_context(
    chat_id="session_123",
    query="查詢高風險事件",
    result_type="semantic",
    filter_info={"riskLevel": "high"},
    result_summary="找到 10 筆高風險事件"
)
# 儲存至：chat_history/session_123.json
```

### 完整應用範例
```python
# 場景：支援多輪對話的 RAG 系統
from utils.save_query_context import save_query_context
import json

def rag_with_followup(chat_id, user_query):
    # 步驟 1：讀取對話歷史
    try:
        with open(f"chat_history/{chat_id}.json") as f:
            history = json.load(f)
    except:
        history = []

    # 步驟 2：檢查是否為 follow-up 查詢
    is_followup = False
    previous_context = None

    if history and "再" in user_query or "篩選" in user_query:
        is_followup = True
        previous_context = history[-1].get("context", {})

    # 步驟 3：執行查詢
    if is_followup:
        # 使用上次的 filter 繼續篩選
        print(f"繼續篩選：{previous_context.get('filters')}")
        result = "在之前的結果中篩選..."
    else:
        # 全新查詢
        print("執行新查詢")
        result = "搜尋所有資料..."

    # 步驟 4：儲存上下文
    save_query_context(
        chat_id=chat_id,
        query=user_query,
        result_type="semantic",
        filter_info={"new_filter": "value"},
        result_summary=result
    )

    return result

# 測試多輪對話
print(rag_with_followup("session_123", "查詢高風險事件"))
# → 執行新查詢

print(rag_with_followup("session_123", "再篩選出電腦相關的"))
# → 繼續篩選：{'riskLevel': 'high'}
```

</details>

<details>
<summary><b>14. kb_loader.py（106 行）⭐⭐⭐ - 知識庫載入器</b></summary>

### 核心功能
系統啟動時執行，載入 FAISS 向量庫與 SQLite 資料庫，是 RAG 系統的基石。

### 執行流程
```
1. 檢查知識庫檔案是否存在
   ├── kb_index.faiss（FAISS 向量索引）
   └── kb_texts.pkl（文本資料）

2. 確保 SQLite metadata 資料表存在

3. 同步 Excel → SQLite
   ├── 步驟 1：備份 SQLite 資料庫
   ├── 步驟 2：Excel 資料同步到 SQLite
   └── 步驟 3：移除本地多餘資料

4. 載入 FAISS 向量庫
   ├── 載入 SentenceTransformer 模型
   ├── 載入 FAISS 索引
   └── 載入文本資料
```

### 主要函數

#### 14.1 `load_kb()` - 載入知識庫
```python
# 用途：系統啟動時執行，載入知識庫
from utils.kb_loader import load_kb

model, index, kb_texts = load_kb()

if model:
    print(f"✅ 知識庫已載入，共 {len(kb_texts)} 筆資料")
else:
    print("⚠️ 知識庫未載入，RAG 功能停用")
```

### 時間開銷
```
Excel 開啟/關閉：    ~10 秒
SQLite 備份：         ~2 秒
Excel → SQLite 同步： ~8 秒
FAISS 索引載入：      ~2 秒
──────────────────────────
總計：               ~22 秒
```

### 鎖定機制
```python
# 使用 kb_building.lock 防止同時建立知識庫
if os.path.exists("kb_building.lock"):
    print("⚠️ 知識庫正在建立中，請稍後...")
    return
```

### 完整應用範例
```python
# 場景：Flask 應用程式啟動時載入知識庫
from flask import Flask
from utils.kb_loader import load_kb

app = Flask(__name__)

# 全域變數儲存知識庫
KB_MODEL = None
KB_INDEX = None
KB_TEXTS = None

def init_knowledge_base():
    """初始化知識庫"""
    global KB_MODEL, KB_INDEX, KB_TEXTS

    print("正在載入知識庫...")
    KB_MODEL, KB_INDEX, KB_TEXTS = load_kb()

    if KB_MODEL:
        print(f"✅ 知識庫已準備就緒（{len(KB_TEXTS)} 筆資料）")
    else:
        print("⚠️ 知識庫載入失敗，RAG 功能將停用")

# 應用程式啟動時執行
if __name__ == "__main__":
    init_knowledge_base()
    app.run(debug=True)
```

### 常見問題排除
```python
# 問題 1：知識庫檔案不存在
# 解決方案：執行 build_kb.py 重建知識庫
python build_kb.py

# 問題 2：Excel 檔案被鎖定
# 解決方案：手動關閉 Excel
# Windows: taskkill /F /IM EXCEL.EXE
# macOS: killall Excel

# 問題 3：同步失敗
# 解決方案：檢查 Excel 檔案路徑是否正確
from utils.config_utils import get_sync_target_path
print(get_sync_target_path())
```

</details>

---

## 🔗 模組間的關聯與呼叫流程

### 流程圖 1：Excel 處理流程
```
excel_utils.py
    ↓
is_file_locked()（檢查鎖定）
    ↓
close_excel_if_open()（關閉檔案）
    ↓
apply_excel_formatting_local()（套用格式）
    ↓
cluster_utils.py
    ↓
apply_excel_formatting_cluster()（分群結果格式化）
```

### 流程圖 2：AI 呼叫流程（三層 fallback）
```
ai_utils.py → summarize_with_fallback()
    ↓
    ├─ 1️⃣ ollama_cloud_client.py（雲端 Ollama）
    │     成功 → 回傳結果
    │     失敗 ↓
    │
    ├─ 2️⃣ Power Automate AI Builder（雲端）
    │     成功 → 回傳結果
    │     失敗 ↓
    │
    └─ 3️⃣ ollama_client.py（本地 Ollama）
          成功 → 回傳結果
          失敗 → 回傳錯誤
```

### 流程圖 3：向量檢索流程（語義搜尋）
```
使用者查詢："電腦無法開機"
    ↓
vector_utils.py → text_to_embedding()
    ↓ 轉換為向量
[0.12, -0.34, 0.56, ..., 0.78]
    ↓
kb_loader.py → 載入 FAISS 索引
    ↓
FAISS 搜尋最相似的向量
    ↓
找到相似案例
    ↓
vector_utils.py → cosine_similarity()
    ↓
計算相似度：92%
    ↓
回傳結果："檢查電源線是否插好"
```

### 流程圖 4：資料驗證流程
```
使用者上傳檔案："report.xlsx"（5MB）
    ↓
validation_utils.py
    ├─ is_allowed_file()（檢查副檔名）
    │   ✅ .xlsx 允許
    │
    ├─ validate_file_size()（檢查大小）
    │   ✅ 5MB < 10MB
    │
    └─ validate_non_empty()（檢查欄位）
        ✅ 所有必填欄位都有值
    ↓
data_utils.py
    ├─ safe_value()（清理 NaN 值）
    ├─ deduplicate_by_id_and_time()（去重）
    └─ make_json_serializable()（序列化）
    ↓
儲存到 SQLite / 匯出 Excel
```

---

## 💡 新手實作專案

### 專案 1：檔案上傳檢查器（難度：⭐）
```python
# 檔案：file_upload_checker.py
from utils.validation_utils import is_allowed_file, validate_file_size
from utils.file_utils import validate_file_in_directory

def check_upload(filename, file_size, file_path, allowed_dir):
    """
    完整的檔案上傳檢查

    檢查項目：
    1. 檔案類型
    2. 檔案大小
    3. 路徑安全性
    """
    # 檢查 1：檔案類型
    if not is_allowed_file(filename):
        return False, "只允許 .xlsx 檔案"

    # 檢查 2：檔案大小
    if not validate_file_size(file_size, max_size_mb=10):
        return False, "檔案大小超過 10MB"

    # 檢查 3：路徑安全性
    if not validate_file_in_directory(file_path, allowed_dir):
        return False, "非法路徑（可能是路徑遍歷攻擊）"

    return True, "檔案合法"

# 測試
print(check_upload("data.xlsx", 5_000_000, "/app/data/file.xlsx", "/app/data"))
# (True, "檔案合法")

print(check_upload("hack.exe", 1_000, "/app/data/hack.exe", "/app/data"))
# (False, "只允許 .xlsx 檔案")
```

### 專案 2：智慧搜尋引擎（難度：⭐⭐⭐）
```python
# 檔案：semantic_search_engine.py
from utils.vector_utils import text_to_embedding, cosine_similarity, batch_encode

class SemanticSearchEngine:
    """語義搜尋引擎"""

    def __init__(self, knowledge_base):
        """
        初始化搜尋引擎

        Args:
            knowledge_base: 知識庫列表 ["文字1", "文字2", ...]
        """
        self.knowledge_base = knowledge_base
        print("正在建立向量索引...")
        self.vectors = batch_encode(knowledge_base, batch_size=32)
        print(f"✅ 索引建立完成（{len(self.vectors)} 筆資料）")

    def search(self, query, top_k=3):
        """
        搜尋最相似的結果

        Args:
            query: 查詢文字
            top_k: 回傳前 k 筆結果

        Returns:
            [(文字, 相似度), ...]
        """
        # 步驟 1：將查詢轉換為向量
        query_vector = text_to_embedding(query)

        # 步驟 2：計算與每筆知識的相似度
        similarities = []
        for i, kb_vector in enumerate(self.vectors):
            similarity = cosine_similarity(query_vector, kb_vector)
            similarities.append((self.knowledge_base[i], similarity))

        # 步驟 3：排序並取出 top_k
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]

# 使用範例
if __name__ == "__main__":
    # 知識庫（IT 問題案例）
    kb = [
        "電腦無法開機，檢查電源線是否插好",
        "印表機卡紙，開啟後蓋取出卡紙",
        "網路斷線，重啟路由器即可恢復",
        "螢幕沒有畫面，檢查 HDMI 線是否鬆脫",
        "鍵盤打字沒反應，更換 USB 插槽",
        "滑鼠游標不動，檢查電池是否沒電",
        "軟體無法安裝，確認是否有管理員權限",
        "檔案無法開啟，檢查檔案是否損毀"
    ]

    # 建立搜尋引擎
    engine = SemanticSearchEngine(kb)

    # 搜尋測試
    queries = [
        "主機啟動不了",
        "列印機卡住了",
        "上不了網"
    ]

    for query in queries:
        print(f"\n查詢：{query}")
        results = engine.search(query, top_k=2)
        for text, score in results:
            print(f"  {score:.2%} - {text}")

# 執行結果：
# 查詢：主機啟動不了
#   92.34% - 電腦無法開機，檢查電源線是否插好
#   23.45% - 螢幕沒有畫面，檢查 HDMI 線是否鬆脫
#
# 查詢：列印機卡住了
#   94.56% - 印表機卡紙，開啟後蓋取出卡紙
#   18.23% - 鍵盤打字沒反應，更換 USB 插槽
```

### 專案 3：離線聊天機器人（難度：⭐⭐）
```python
# 檔案：offline_chatbot.py
from utils.ollama_client import chat_text

class OfflineChatbot:
    """離線聊天機器人（使用本地 Ollama）"""

    def __init__(self, system_prompt="你是一個友善的 IT 助手"):
        self.system_prompt = system_prompt
        self.history = []

    def chat(self, user_message):
        """
        與機器人對話

        Args:
            user_message: 使用者訊息

        Returns:
            機器人回應
        """
        # 步驟 1：加入使用者訊息
        self.history.append({
            "role": "user",
            "content": user_message
        })

        # 步驟 2：建立完整對話歷史
        messages = [{"role": "system", "content": self.system_prompt}]
        messages.extend(self.history)

        # 步驟 3：呼叫 Ollama
        try:
            response = chat_text(messages, model="llama3.2")

            # 步驟 4：加入機器人回應到歷史
            self.history.append({
                "role": "assistant",
                "content": response
            })

            return response
        except Exception as e:
            return f"❌ 錯誤：{e}"

    def reset(self):
        """重設對話歷史"""
        self.history = []

# 使用範例
if __name__ == "__main__":
    bot = OfflineChatbot(system_prompt="你是一個專業的 Python 程式教學助手")

    print("離線聊天機器人（輸入 'quit' 結束）")
    print("-" * 50)

    while True:
        user_input = input("你：")
        if user_input.lower() == 'quit':
            break

        response = bot.chat(user_input)
        print(f"機器人：{response}\n")

# 對話範例：
# 你：什麼是 list comprehension？
# 機器人：List comprehension 是 Python 的語法糖，可以用一行程式碼建立列表...
#
# 你：給我一個範例
# 機器人：當然，這是一個簡單的範例：
#         numbers = [x**2 for x in range(10)]
#         這會建立一個包含 0 到 9 的平方數的列表...
```

---

## 🚨 常見問題與解決方案

### Q1：為什麼有些函數只支援 Windows？
**A**：Excel COM 自動化功能（如 `save_and_close_excel`）依賴 `win32com` 套件，這是 Windows 專用的 COM 介面。macOS 和 Linux 無法使用 COM，只能透過 `openpyxl` 進行基本讀寫。

**解決方案**：
```python
import platform

if platform.system() == "Windows":
    # Windows：使用 COM 自動化
    from utils.excel_utils import ensure_excel_opened
    ensure_excel_opened("data.xlsx")
else:
    # macOS/Linux：提示使用者手動刷新
    print("請手動開啟 Excel 並重新整理資料後再上傳")
```

### Q2：三層 fallback 是什麼意思？
**A**：系統在呼叫 AI 時會依序嘗試：
1. **雲端 Ollama**（最快、最強大）
2. **Power Automate AI Builder**（次選）
3. **本地 Ollama**（最後手段、離線可用）

如果第一層失敗，自動切換到下一層，確保系統穩定。

### Q3：為什麼需要語義快取（semantic cache）？
**A**：因為 LLM API 呼叫很昂貴（時間 + 費用）。

**範例**：
```
第 1 次查詢：「電腦無法開機」→ 呼叫 LLM（花 3 秒 + $0.01）
第 2 次查詢：「主機無法啟動」→ 檢查快取（發現 92% 相似）→ 直接回傳（0.1 秒 + $0）
```

語義快取可節省 **80% 以上**的 API 呼叫。

### Q4：FAISS 索引是什麼？
**A**：FAISS（Facebook AI Similarity Search）是 Meta 開發的向量檢索引擎。

**比喻**：
```
傳統搜尋（關鍵字）：
  查詢「開機」→ 只能找到包含「開機」的文章

FAISS（語義搜尋）：
  查詢「開機」→ 可以找到「啟動」、「開機」、「電源」等相關文章
  （因為它理解「意思」而非「字面」）
```

### Q5：如何選擇使用哪個工具模組？
**A**：根據需求對照：

| 需求 | 使用的模組 |
|------|-----------|
| 檢查檔案格式 | validation_utils.py |
| 開啟檔案 | file_utils.py |
| 讀寫設定檔 | config_utils.py |
| 處理 Excel | excel_utils.py |
| 清理資料 | data_utils.py |
| 呼叫 AI | ai_utils.py |
| 計算相似度 | vector_utils.py |
| 管理提示詞 | prompt_utils.py |
| 管理關鍵字 | sentence_utils.py |
| 分群分析 | cluster_utils.py |
| 儲存對話 | save_query_context.py |
| 載入知識庫 | kb_loader.py |

---

## 📚 延伸學習資源

### Python 套件文件
- **openpyxl**：https://openpyxl.readthedocs.io/ - Excel 讀寫
- **sentence-transformers**：https://www.sbert.net/ - 文字向量化
- **FAISS**：https://github.com/facebookresearch/faiss - 向量檢索
- **requests**：https://requests.readthedocs.io/ - HTTP 請求
- **pandas**：https://pandas.pydata.org/ - 資料處理

### 技術概念
- **COM (Component Object Model)**：Windows 程式間通訊技術
- **Cosine Similarity**：餘弦相似度（向量夾角計算）
- **Semantic Search**：語義搜尋（理解意思而非關鍵字）
- **Path Traversal Attack**：路徑遍歷攻擊（駭客技巧）
- **Streaming Response**：串流回應（即時回傳 AI 結果）

### 推薦閱讀順序
1. **基礎 Python**：先確保熟悉 Python 基本語法
2. **函數式編程**：理解如何寫可重複使用的函數
3. **物件導向**：了解 class 和 object 的概念
4. **向量數學**：基礎線性代數（向量、內積、餘弦）
5. **自然語言處理**：文字預處理、分詞、向量化

---

## 📝 總結

### `utils/` 資料夾是整個系統的**基礎設施層**

提供了 14 個工具模組，涵蓋：
- ✅ **資料驗證**（validation_utils.py）
- ✅ **檔案操作**（file_utils.py, excel_utils.py）
- ✅ **設定管理**（config_utils.py, prompt_utils.py, sentence_utils.py）
- ✅ **資料處理**（data_utils.py, cluster_utils.py）
- ✅ **AI 整合**（ai_utils.py, ollama_client.py, ollama_cloud_client.py）
- ✅ **向量運算**（vector_utils.py）
- ✅ **知識庫管理**（kb_loader.py, save_query_context.py）

### 設計原則
1. **單一職責**：每個模組只負責一件事
2. **可重複使用**：被多個上層模組呼叫
3. **跨平台支援**：盡可能在 Windows, macOS, Linux 都能執行
4. **錯誤處理**：完善的異常處理與降級機制
5. **效能優化**：快取、批次處理、三層 fallback

### 給新手的建議
1. **不要一次學完所有模組**：選擇一個簡單的開始（如 validation_utils.py）
2. **動手實作**：複製範例程式碼到 Python 中執行
3. **閱讀測試檔案**：`tests/unit/utils/` 有大量實際使用範例
4. **逐步進階**：從簡單到複雜，建立信心後再挑戰進階模組
5. **理解概念**：不只是背函數名稱，要理解「為什麼需要這個工具」

**最重要的是**：這些工具都是為了**解決實際問題**而設計，不是憑空想像的。當你遇到類似問題時，就會理解它們的價值！

---

**文件版本**：v2.0
**最後更新**：2025-11-15
**維護者**：KAI Mind Team
**適用版本**：Phase 1 完成後（2025-11-05）

**相關文檔**：
- 專案總覽：`/CLAUDE.md`
- 系統架構：`/docs/schedule-mustupdate/README.md`
- 測試說明：`/tests/README.md`
