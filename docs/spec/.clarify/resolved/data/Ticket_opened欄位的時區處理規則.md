# 釐清問題

opened與analysisTime欄位的時區處理規則為何?

# 定位

ERM：Ticket實體的opened屬性 (line 16) 與analysisTime屬性 (line 17)
描述為「ISO 8601格式」,但未明確時區處理(UTC? 本地時區? 混合?)。

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 統一使用UTC時區儲存,顯示時轉換為本地時區 |
| B | 使用本地時區儲存,不做時區轉換 |
| C | opened使用原始Excel的時區,analysisTime使用系統本地時區 |
| D | 儲存時保留時區資訊(ISO 8601 with timezone offset) |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- 影響Ticket實體的opened與analysisTime欄位定義
- 影響知識庫同步功能的增量同步邏輯(比較analysisTime)
- 影響時間範圍查詢的準確性(例如「最近一週」)
- 影響跨時區系統的資料一致性

# 優先級

Medium
- 影響時間相關查詢的準確性
- 不影響核心功能但可能導致邊界條件錯誤
---
# 解決記錄

- **回答**：A (題7)、A (題8)、A (題9)、A (題10)、B (題11)
- **更新的規格檔**：spec/erm.dbml
- **變更內容**：已更新相關屬性定義與Note說明
