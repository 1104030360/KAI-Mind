# 釐清問題

text欄位的合併邏輯為何?

# 定位

ERM：Ticket實體的text屬性 (line 11)
描述為「完整案例描述,由多個欄位合併而成」,但未明確指出合併來源欄位、順序、分隔符號。

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 從subcategory + configurationItem + roleComponent + location四欄位以空格合併 |
| B | 從Excel原始描述欄位(Description/Short description)直接讀取,不做合併 |
| C | 從問題摘要(problem) + 配置項(configurationItem) + 解決方案(solution)合併 |
| D | 從多個Excel欄位(依優先順序)合併,並包含時間戳與分類資訊 |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- 影響Ticket實體的text欄位生成邏輯
- 影響FAISS向量索引的文本語料來源
- 影響語意搜尋的檢索品質
- 影響工單上傳功能的資料處理流程

# 優先級

High
- 阻礙資料建模與FAISS索引建構的明確定義
- 直接影響RAG系統的檢索效果

---
# 解決記錄

- **回答**：D - 使用者可自訂欄位合併，預設必須包含 opened 欄位，分隔符號與合併順序由系統決定
- **更新的規格檔**：spec/erm.dbml
- **變更內容**：
  - 更新 Ticket.text 屬性的 note，明確說明為「由使用者自訂欄位合併而成,預設必須包含opened欄位,合併順序與分隔符號由系統決定」
  - 在 FieldPriorityConfiguration 實體中新增 text_priority 欄位類型
  - 補充範例：text_priority = ["opened", "Description", "Short description"]
