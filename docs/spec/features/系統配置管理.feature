Feature: 系統配置管理
  作為IT人員
  我想要調整系統配置參數
  以便優化分析結果與行為

  Rule: 權重配置變更即時生效於新分析
    Example: 調整權重後的新分析使用新配置
      Given 當前權重配置為
        | 因素 | 權重 |
        | keyword | 0.2 |
        | multi_user | 0.15 |
      When IT人員修改權重配置為
        | 因素 | 權重 |
        | keyword | 0.3 |
        | multi_user | 0.1 |
      And 上傳新的工單檔案
      Then 新分析使用權重 keyword=0.3
      And 新分析使用權重 multi_user=0.1

  Rule: 提示詞變更即時生效於下次分析
    Example: 修改問題摘要提示詞
      Given 當前ai_summary提示詞為 "請簡潔總結問題"
      When IT人員修改提示詞為 "用一句話描述核心問題"
      And 分析新工單
      Then AI使用新提示詞 "用一句話描述核心問題"
      And 生成問題摘要

  Rule: 語句資料庫新增後即時生效
    Example: 新增高風險關鍵字
      Given 高風險詞庫包含 ["fire", "electrical"]
      When IT人員新增關鍵字 "explosion"
      Then 高風險詞庫包含 ["fire", "electrical", "explosion"]
      And 下次分析時使用更新後詞庫

  Rule: 刪除語句前顯示確認對話框
    Example: 刪除語句需二次確認
      Given 高風險詞庫包含關鍵字 "fire"
      When IT人員點擊刪除 "fire"
      Then 系統顯示確認對話框
      And 對話框內容包含 "確定要刪除此語句嗎?"

  Rule: 同步路徑必須通過可寫入測試
    Example: 設定有效的同步路徑
      Given IT人員設定同步路徑為 "C:\Users\test\OneDrive\IT_Tickets"
      And 該路徑存在且可寫入
      When 系統驗證路徑
      Then 路徑驗證成功
      And 儲存配置到 "StorageAddress/SyncAddress.json"

    Example: 拒絕無效的同步路徑
      Given IT人員設定同步路徑為 "Z:\Invalid\Path"
      And 該路徑不存在
      When 系統驗證路徑
      Then 操作失敗
      And 系統顯示錯誤訊息 "路徑不存在或無法寫入"

  Rule: 欄位優先順序可透過拖曳調整(前端拖曳+後端批次更新)
    Example: 調整問題摘要欄位優先順序
      Given 當前summary_priority順序為 ["Short description", "Description"]
      When IT人員在前端拖曳調整順序為 ["Description", "Short description"]
      Then 前端UI即時更新顯示
      And IT人員點擊儲存按鈕
      And 前端呼叫配置更新API
      And 後端批次更新配置
      And 配置持久化儲存

    Note: 純前端UI實作拖曳功能,拖曳完成後呼叫現有配置更新API,不需專用拖曳端點

  Rule: 多個配置獨立儲存不保證原子性
    Example: 部分配置更新成功部分失敗
      Given IT人員同時修改權重配置、提示詞配置
      And 權重配置更新成功
      And 提示詞配置因驗證失敗
      When 系統儲存配置
      Then 權重配置已生效
      And 提示詞配置保持原值
      And 系統顯示提示詞錯誤訊息

    Note: 各配置獨立儲存於不同JSON檔案或資料表,不使用資料庫事務,使用者需逐一修改或接受部分成功結果
