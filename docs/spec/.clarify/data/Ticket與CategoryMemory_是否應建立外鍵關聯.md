# 釐清問題

Ticket與CategoryMemory是否應建立明確的外鍵關聯?還是僅透過應用層邏輯關聯?

# 定位

ERM: Ticket實體與CategoryMemory實體

目前關聯方式: "Ticket與CategoryMemory透過configurationItem關聯"(應用層邏輯)

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 建立外鍵關聯Ticket.configurationItem → CategoryMemory.configurationItem |
| B | 僅應用層邏輯關聯,不建立外鍵(目前設計) |
| C | 建立中間表TicketCategoryMapping |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- **資料完整性**: 外鍵約束可防止configurationItem不一致
- **AI分類記憶管理**: 影響CategoryMemory的新增/刪除邏輯
- **效能**: 外鍵索引可提升查詢效能,但增加寫入成本

注意: CategoryMemory是AI記憶實體,一個configurationItem可能對應多個category

# 優先級

Medium

理由:
- **影響**: 影響資料一致性和查詢效能
- **不確定性**: ERM說明關聯但未明確是否需要外鍵
- **阻礙性**: 中等,不影響功能實現但影響資料庫設計
