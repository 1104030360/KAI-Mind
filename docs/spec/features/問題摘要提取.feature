Feature: 問題摘要提取
  作為IT人員
  我想要系統自動提取工單的問題摘要
  以便快速了解問題核心

  Rule: 摘要長度不超過50字
    Example: 從長描述提取簡潔摘要
      Given 工單描述為 "使用者反應無法登入Microsoft Teams桌面應用程式,嘗試輸入密碼後顯示錯誤訊息,已重新啟動電腦但問題依然存在,影響日常工作會議進行"
      When 系統提取問題摘要
      Then 摘要結果長度 <= 50 字
      And 摘要結果包含核心問題

  Rule: 單筆序列處理的平均時間少於5秒
    Example: 序列處理10筆工單的平均時間
      Given 系統有 10 筆工單需要提取問題摘要
      When 系統序列處理這些工單
      Then 總處理時間 < 50 秒
      And 單筆平均時間 < 5 秒

    Example: 不包含批次並行的時間節省
      Given 效能測量範圍為單一工單的完整處理流程
      And 包含快取查詢、AI模型呼叫、結果寫入等所有步驟
      When 計算平均處理時間
      Then 以序列處理方式計算平均值
      And 不考慮並行處理的時間優化

  Rule: 雲端服務失敗時自動切換本地模型
    Example: Power Automate服務無回應
      Given Power Automate服務狀態為 "無回應"
      And 工單描述為 "網路連線中斷"
      When 系統提取問題摘要
      Then 系統使用Ollama模型 "llama3.2"
      And 成功生成摘要

  Rule: 支援批次處理最多50並發(Power Automate限制)
    Example: 批次處理50筆工單
      Given 系統有 50 筆工單需要提取問題摘要
      When 系統批次處理
      Then 同時發送50個並發請求到Power Automate
      And 使用semaphore控制並發數量

    Example: 超過50筆時分批處理
      Given 系統有 120 筆工單需要提取問題摘要
      When 系統批次處理
      Then 第一批處理50筆
      And 第二批處理50筆
      And 第三批處理20筆

    Note: 並發數量固定為50,受Power Automate API rate limit限制,不可調整(gpt_utils.py:34 PA_MAX_CONCURRENCY)

  Rule: 語意相似度≥0.92時使用快取(啟動時清空)
    Example: 相似問題命中快取
      Given 快取中存在描述 "Teams登入失敗" 的摘要 "Teams無法登入"
      And 新工單描述為 "Teams不能登入"
      And 兩者語意相似度為 0.95
      When 系統提取問題摘要
      Then 直接返回快取摘要 "Teams無法登入"
      And 不調用AI模型

    Example: 相似度不足未命中快取
      Given 快取中存在描述 "Teams登入失敗" 的摘要
      And 新工單描述為 "Outlook無法開啟"
      And 兩者語意相似度為 0.3
      When 系統提取問題摘要
      Then 調用AI模型生成新摘要
      And 將新摘要加入快取

    Example: 系統啟動時清空所有快取
      Given cache目錄包含10個semantic_cache_*.json檔案
      When 系統啟動(Analysis.py執行)
      Then 刪除cache目錄下所有JSON檔案
      And 清空快取數量顯示於console

    Note: 快取每次啟動時清空(Analysis.py:121-135),單檔限制3000筆,超過時自動輪換新檔
