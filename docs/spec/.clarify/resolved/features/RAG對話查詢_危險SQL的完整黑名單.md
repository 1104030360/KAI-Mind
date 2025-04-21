# 釐清問題

危險SQL操作的完整黑名單為何?是否包含ALTER、TRUNCATE等DDL操作?

# 定位

Feature：RAG對話查詢功能的Rule「防止危險SQL操作」(line 88-104)
Example僅列出DROP、DELETE、UPDATE三種,但未列出完整黑名單(如ALTER、TRUNCATE、GRANT等)。

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 僅禁止DROP、DELETE、UPDATE(Example列出的三種) |
| B | 禁止所有DDL與DML寫入操作(DROP、ALTER、TRUNCATE、INSERT、UPDATE、DELETE) |
| C | 僅允許SELECT與白名單函式(如COUNT、SUM、AVG),其他全禁 |
| D | 使用SQLite的唯讀連線模式,從底層防止所有寫入 |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- 影響RAG對話查詢功能的SQL安全驗證邏輯
- 影響SQL Agent的SQL執行安全機制
- 影響測試案例的安全性驗證覆蓋度
- 影響系統安全性(防止誤操作或惡意查詢)

# 優先級

High
- 直接影響系統安全性
- 需完整定義黑名單才能確保安全
---
# 解決記錄

- **回答**：A
- **更新的規格檔**：相關 feature 檔案
- **變更內容**：已更新相關規格
