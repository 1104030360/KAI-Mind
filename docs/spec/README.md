# IT Ticket System - 規格模型

本目錄包含從需求規格文件 (`docs/spec/draft/demand.md`) 萃取的結構化規格模型。

## 📁 目錄結構

```
spec/
├── erm.dbml                        # 資料模型 (Entity Relationship Model)
├── features/                       # 功能模型 (Gherkin Language)
│   ├── 工單上傳.feature
│   ├── 問題摘要提取.feature
│   ├── 解決方案提取.feature
│   ├── 風險評分.feature
│   ├── 工單聚類.feature
│   ├── 知識庫同步.feature
│   ├── RAG對話查詢.feature
│   ├── 對話會話管理.feature
│   └── 系統配置管理.feature
└── README.md                       # 本文件

```

---

## 📊 資料模型 (erm.dbml)

使用 **DBML (Database Markup Language)** 格式描述系統的實體關係模型。

### 包含實體:

1. **Ticket** (工單) - 核心實體,包含17個屬性
2. **WeightConfiguration** (權重配置) - 風險評分權重
3. **FieldPriorityConfiguration** (欄位優先順序配置)
4. **SentenceDatabase** (語句資料庫) - 高風險/升級/多人影響關鍵字
5. **GPTPromptConfiguration** (GPT提示詞配置)
6. **SyncPathConfiguration** (同步路徑配置)
7. **ChatSession** (聊天會話)
8. **CategoryMemory** (AI分類記憶)
9. **UploadedFile** (上傳檔案記錄)

### 關鍵跨屬性不變條件:

- **Ticket**: `impactScore = severityScore * weight_severity + frequencyScore * weight_frequency`
- **WeightConfiguration**: 所有權重總和必須 = 1.0
- **風險分級**: 動態KMeans聚類 (條件:資料量≥4, 範圍>5.0, 標準差>3.0) 或固定門檻

### 檢視工具:

推薦使用 [dbdiagram.io](https://dbdiagram.io/d) 視覺化DBML檔案。

---

## 🎭 功能模型 (features/*.feature)

使用 **Gherkin Language** 格式描述系統功能規格,採用 **Feature > Rule > Example** 三層結構。

### 功能列表:

| 功能檔案 | Feature | Rules數量 | Examples數量 |
|---------|---------|----------|-------------|
| 工單上傳.feature | 工單上傳 | 5 | 7 |
| 問題摘要提取.feature | 問題摘要提取 | 5 | 5 |
| 解決方案提取.feature | 解決方案提取 | 4 | 5 |
| 風險評分.feature | 風險評分 | 7 | 13 |
| 工單聚類.feature | 工單聚類 | 5 | 5 |
| 知識庫同步.feature | 知識庫同步 | 7 | 10 |
| RAG對話查詢.feature | RAG對話查詢 | 10 | 15 |
| 對話會話管理.feature | 對話會話管理 | 6 | 6 |
| 系統配置管理.feature | 系統配置管理 | 6 | 7 |

**總計**: 9個功能,55條規則,73個測試範例

### Gherkin語法說明:

```gherkin
Feature: 功能名稱
  使用者故事描述

  Rule: 規則描述 (前置條件或後置條件)
    Example: 測試案例名稱
      Given 前置條件
      And 額外前置條件
      When 執行動作
      Then 預期結果
      And 額外預期結果
```

### 缺少測試範例的規則:

部分規則標記為 `#TODO`,表示需求規格中未提供具體測試案例:

- 問題摘要提取.feature
  - 處理時間少於5秒每筆
  - 支援批次處理最多50並發

- 風險評分.feature
  - (無TODO)

- RAG對話查詢.feature
  - 端到端回應時間少於10秒
  - 語意搜尋檢索召回率≥95% (前20筆)

---

## 🔍 萃取原則

本規格模型嚴格遵守 **formulation-rules.md** 中的規則:

### 核心原則:
- ✅ **無腦補或任意假設原則**: 只萃取需求規格中明確提到的內容
- ✅ **原子化規則**: 每個Rule只驗證一件事
- ✅ **句型一致性**: Given/When/Then語句保持一致格式
- ✅ **資料導向驗收**: Then步驟使用具體資料值,不使用描述性語句

### 萃取依據:
- **需求規格文件**: `/docs/spec/draft/demand.md`
- **萃取日期**: 2025-10-30
- **萃取工具**: Claude Code (Sonnet 4.5)

---

## 📖 使用指南

### 1. 檢視資料模型

```bash
# 線上視覺化
open https://dbdiagram.io/d

# 貼上 erm.dbml 內容即可自動生成ER圖
```

### 2. 執行功能測試 (BDD)

```bash
# 安裝Cucumber或Behave (Python BDD框架)
pip install behave

# 執行所有feature測試
behave spec/features/

# 執行特定feature
behave spec/features/工單上傳.feature
```

### 3. 實作Step Definitions

根據feature檔案中的Given/When/Then步驟,實作對應的測試程式碼:

```python
# steps/工單上傳_steps.py
from behave import given, when, then

@given('IT人員準備了一個檔案 "{filename}"')
def step_prepare_file(context, filename):
    context.filename = filename
    # 實作檔案準備邏輯

@when('IT人員上傳檔案')
def step_upload_file(context):
    # 實作上傳邏輯
    pass

@then('檔案上傳成功')
def step_verify_upload_success(context):
    # 實作驗證邏輯
    assert context.upload_result == "success"
```

---

## 🔄 維護與更新

### 當需求變更時:

1. 更新 `/docs/spec/draft/demand.md` 需求規格文件
2. 重新執行formulation流程:
   ```bash
   # 根據更新後的demand.md重新生成規格模型
   # 參考 /docs/spec/prompts/1.formulation.md
   ```
3. 檢視diff,確認變更符合預期
4. 更新對應的測試實作程式碼

### 版本控制建議:

- 將 `spec/` 目錄納入版本控制
- 每次需求變更都產生新的commit
- 在commit message中標註變更的Feature/Rule

---

## 📚 參考文件

- [formulation-rules.md](../docs/spec/prompts/formulation-rules.md) - 規格萃取規則
- [demand.md](../docs/spec/draft/demand.md) - 需求規格文件
- [DBML Documentation](https://www.dbml.org/docs/) - DBML語法文件
- [Gherkin Reference](https://cucumber.io/docs/gherkin/reference/) - Gherkin語法參考

---

**文件版本**: 1.0
**最後更新**: 2025-10-30
**維護者**: Claude Code
