# 釐清問題

impactScore加權平均的權重配置儲存在哪裡?是否為WeightConfiguration實體?還是另有配置?

# 定位

ERM: Ticket實體的跨屬性不變條件

相關內容: "impactScore = severityScore * weight_severity + frequencyScore * weight_frequency"

相關實體: WeightConfiguration (風險評分權重配置)

# 多選題

| 選項 | 描述 |
|--------|-------------|
| A | 使用WeightConfiguration實體儲存weight_severity和weight_frequency |
| B | 另有獨立的ImpactWeightConfiguration實體 |
| C | 權重硬編碼於程式中(如固定0.5/0.5) |
| D | 使用者每次分析時動態輸入權重 |
| Short | 提供其他簡短答案(<=5字) |

# 影響範圍

- **風險評分功能**: 影響impactScore計算邏輯的實現方式
- **系統配置管理功能**: 影響權重是否可透過UI調整
- **資料模型關聯**: 釐清WeightConfiguration實體的職責範圍
- **風險評分feature**: 需補充權重配置的讀取與驗證規則

注意: WeightConfiguration目前定義了6個權重(keyword, multi_user等),但不包含weight_severity/weight_frequency

# 優先級

High

理由:
- **影響**: impactScore是風險評估的最終輸出,權重來源不明確會阻礙實現
- **不確定性**: ERM提到權重但未指明儲存位置,與WeightConfiguration的關係不清
- **阻礙性**: 不釐清將無法設計系統配置管理功能的權重調整UI
