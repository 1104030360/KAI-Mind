# 釐清問題

text欄位的合併邏輯是否有優先順序規則?哪些欄位參與合併?

# 定位

ERM: Ticket實體的text屬性

相關實體: FieldPriorityConfiguration (欄位優先順序配置)

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 按照FieldPriorityConfiguration的priority_order合併多個Excel欄位 |
| B | 固定欄位合併順序,如:Description + Short description + Work notes |
| C | 將所有非空欄位無優先順序拼接 |
| D | text直接對應Excel某單一欄位,無合併邏輯 |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- **工單上傳功能**: 影響Excel檔案讀取與text欄位生成邏輯
- **問題摘要提取功能**: text是AI提取摘要的輸入來源,影響摘要品質
- **解決方案提取功能**: text包含問題描述,影響解決方案匹配準確性
- **知識庫同步功能**: text儲存至SQLite並生成FAISS向量,影響語意檢索效果
- **資料模型關聯**: 釐清FieldPriorityConfiguration實體的使用方式

# 優先級

High

理由:
- **影響**: text是核心屬性,幾乎所有AI功能都依賴此欄位
- **不確定性**: ERM僅說明"由多個欄位合併而成",但未明確合併邏輯
- **阻礙性**: 不釐清將無法正確實現工單上傳的資料處理流程
