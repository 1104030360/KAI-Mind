# 釐清問題

端到端回應時間少於10秒的規則缺少Example,10秒是否包含所有查詢類型(SQL/Semantic/Hybrid)?

# 定位

Feature: RAG對話查詢

Rule: 端到端回應時間少於10秒 #TODO

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 所有查詢類型都必須<10秒(SQL/Semantic/Hybrid) |
| B | 僅Semantic查詢<10秒,SQL和Hybrid可更長 |
| C | 簡單查詢<10秒,複雜查詢(如Hybrid多步驟)可更長 |
| D | 不同查詢類型有不同SLA(如SQL<5s, Semantic<10s, Hybrid<15s) |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- **RAG對話查詢功能**: 影響各Agent的效能設計
- **SLA定義**: 影響服務水平協議的承諾範圍
- **使用者體驗**: 影響查詢超時設定和載入提示設計
- **測試案例**: 需補充不同查詢類型的效能測試Example

使用情境:
- SQL查詢: 通常較快(資料庫查詢)
- Semantic查詢: 中等(FAISS檢索+Cross-Encoder+LLM摘要)
- Hybrid查詢: 較慢(多步驟Pipeline,SQL→Semantic或Semantic→SQL)

# 優先級

High

理由:
- **影響**: #TODO標記的規則缺少Example,影響功能完整性
- **不確定性**: 不同查詢類型的複雜度差異大,統一SLA可能不合理
- **阻礙性**: 不釐清將無法設計效能測試和超時處理邏輯
---

# 釐清結果

**釐清時間**: 2025-10-30
