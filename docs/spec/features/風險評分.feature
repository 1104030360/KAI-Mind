Feature: 風險評分
  作為IT人員
  我想要系統自動計算工單的風險分數
  以便優先處理高風險工單

  Rule: 分數標準化至0-100區間
    Example: 計算標準化後的風險分數
      Given 工單的原始severityScore為 0.8
      And 工單的原始frequencyScore為 0.6
      When 系統標準化分數
      Then 工單的severityScore為 80
      And 工單的frequencyScore為 60

  Rule: impactScore等於severityScore與frequencyScore的加權平均
    Example: 使用預設權重計算impactScore
      Given 工單的severityScore為 80
      And 工單的frequencyScore為 60
      And 嚴重性權重為 0.5
      And 頻率權重為 0.5
      When 系統計算impactScore
      Then 工單的impactScore為 70

    Example: 使用自訂權重計算impactScore
      Given 工單的severityScore為 80
      And 工單的frequencyScore為 60
      And 嚴重性權重為 0.7
      And 頻率權重為 0.3
      When 系統計算impactScore
      Then 工單的impactScore為 74

  Rule: 權重總和必須等於1.0
    Example: 驗證合法權重配置
      Given 使用者設定底下權重
        | 因素 | 權重 |
        | keyword | 0.2 |
        | multi_user | 0.15 |
        | escalated | 0.15 |
        | config_frequency | 0.2 |
        | component_frequency | 0.15 |
        | cluster_size | 0.15 |
      When 系統驗證權重配置
      Then 權重總和為 1.0
      And 配置驗證成功

    Example: 拒絕不合法權重配置
      Given 使用者設定底下權重
        | 因素 | 權重 |
        | keyword | 0.3 |
        | multi_user | 0.2 |
        | escalated | 0.2 |
        | config_frequency | 0.2 |
        | component_frequency | 0.15 |
        | cluster_size | 0.15 |
      When 系統驗證權重配置
      Then 權重總和為 1.2
      And 操作失敗
      And 系統顯示錯誤訊息包含 "權重總和必須為1.0"

  Rule: 高風險關鍵字使用語意相似度偵測
    Example: 偵測語意相近的高風險關鍵字
      Given 高風險詞庫包含 "fire"
      And 工單描述包含 "起火"
      And 語意相似度為 0.85
      And 相似度閾值為 0.7
      When 系統偵測高風險關鍵字
      Then 判定為包含高風險關鍵字
      And keyword分數增加

    Example: 語意相似度不足未命中
      Given 高風險詞庫包含 "fire"
      And 工單描述包含 "網路中斷"
      And 語意相似度為 0.2
      And 相似度閾值為 0.7
      When 系統偵測高風險關鍵字
      Then 判定為不包含高風險關鍵字

  Rule: 滿足聚類條件時動態劃分風險等級
    Example: 使用KMeans動態劃分等級(K=4)
      Given 系統有 100 筆工單
      And impactScore最大值為 95
      And impactScore最小值為 10
      And impactScore標準差為 25
      When 系統判斷聚類條件
      Then 資料量 >= 4
      And 分數範圍為 85 > 5.0
      And 標準差為 25 > 3.0
      And 三個條件全部滿足
      And 系統使用KMeans聚類劃分等級
      And K值固定為 4 (對應高/中/低/忽略四個等級)

    Example: 不滿足條件時使用固定門檻
      Given 系統有 3 筆工單
      When 系統判斷聚類條件
      Then 資料量 < 4
      And 聚類條件未全部滿足
      And 系統使用固定門檻劃分等級

  Rule: 固定門檻規則(左閉右開)
    Example: 高風險等級
      Given 工單的impactScore為 70
      And 使用固定門檻模式
      When 系統劃分風險等級
      Then 工單的riskLevel為 "高風險"
      And 高風險區間為 [70, 100]

    Example: 中風險等級(包含50,不包含70)
      Given 工單的impactScore為 50
      And 使用固定門檻模式
      When 系統劃分風險等級
      Then 工單的riskLevel為 "中風險"
      And 中風險區間為 [50, 70)

    Example: 中風險邊界(69.9屬於中風險)
      Given 工單的impactScore為 69.9
      And 使用固定門檻模式
      When 系統劃分風險等級
      Then 工單的riskLevel為 "中風險"

    Example: 低風險等級(包含30,不包含50)
      Given 工單的impactScore為 30
      And 使用固定門檻模式
      When 系統劃分風險等級
      Then 工單的riskLevel為 "低風險"
      And 低風險區間為 [30, 50)

    Example: 忽略等級
      Given 工單的impactScore為 20
      And 使用固定門檻模式
      When 系統劃分風險等級
      Then 工單的riskLevel為 "忽略"
      And 忽略區間為 [0, 30)
