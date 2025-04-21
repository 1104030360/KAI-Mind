Feature: 對話會話管理
  作為IT人員
  我想要管理我的對話會話
  以便查看歷史對話與繼續之前的討論

  Rule: 會話ID格式為chat_YYYYMMDD_HHMMSS
    Example: 建立新會話時生成符合格式的ID
      Given 當前時間為 "2025-10-30 14:30:25"
      When IT人員建立新對話會話
      Then 會話ID為 "chat_20251030_143025"

  Rule: 對話記錄每輪對話後自動儲存
    Example: 儲存完整對話輪次
      Given 會話ID為 "chat_20251030_143000"
      And IT人員發送訊息 "Teams問題"
      And 系統回覆包含 "找到10筆相關記錄"
      When 對話輪次完成
      Then 檔案 "chat_history/chat_20251030_143000.json" 包含
        | role | content |
        | user | Teams問題 |
        | assistant | 找到10筆相關記錄 |

  Rule: 會話列表支援分頁與搜尋
    Example: 顯示會話列表(按時間倒序)
      Given 系統有底下會話
        | id | timestamp |
        | chat_20251029_100000 | 2025-10-29T10:00:00 |
        | chat_20251030_090000 | 2025-10-30T09:00:00 |
        | chat_20251030_140000 | 2025-10-30T14:00:00 |
      When IT人員查看會話列表
      Then 會話列表順序為
        | id |
        | chat_20251030_140000 |
        | chat_20251030_090000 |
        | chat_20251029_100000 |

    Example: 分頁顯示(每頁20筆)
      Given 系統有 50 個會話
      When IT人員查看第1頁
      Then 顯示最新的 20 個會話
      And 顯示分頁控制項(第1頁,共3頁)

    Example: 按標題搜尋會話
      Given 系統有會話標題 "Teams登入問題"
      And 系統有會話標題 "Outlook同步問題"
      When IT人員搜尋 "Teams"
      Then 搜尋結果僅顯示標題包含 "Teams" 的會話

    Example: 按日期範圍篩選會話
      Given 系統有多個會話分佈於不同日期
      When IT人員篩選 "2025-10-01" 到 "2025-10-31" 的會話
      Then 僅顯示該日期範圍內建立的會話

    Note: 每頁顯示20個會話,支援按標題關鍵字搜尋與日期範圍篩選

  Rule: 支援重命名會話標題(限制100字,禁止特殊字元)
    Example: 重命名會話
      Given 會話ID為 "chat_20251030_143000"
      And 當前標題為 "對話 2025-10-30"
      When IT人員重命名會話標題為 "Teams登入問題討論"
      Then 會話標題更新為 "Teams登入問題討論"
      And 更新儲存到JSON檔案

    Example: 拒絕包含特殊字元的標題
      Given IT人員輸入標題 "Teams問題/解決方案:測試"
      When 系統驗證標題
      Then 操作失敗
      And 系統顯示錯誤訊息 "標題不可包含特殊字元 / \\ : * ? \" < > |"

    Example: 拒絕超過100字的標題
      Given IT人員輸入標題長度為 120 字
      When 系統驗證標題
      Then 操作失敗
      And 系統顯示錯誤訊息 "標題長度不可超過100字"

    Note: 允許中文、英文、數字、空格、常見標點符號(。,、!?),禁止檔名非法字元

  Rule: 刪除會話需二次確認
    Example: 刪除會話前彈出確認對話框
      Given 會話ID為 "chat_20251030_143000"
      And 檔案 "chat_history/chat_20251030_143000.json" 存在
      When IT人員點擊刪除會話
      Then 系統顯示確認對話框
      And 對話框內容包含 "確定要刪除此會話嗎?"
      And IT人員確認後才刪除
      And 檔案 "chat_history/chat_20251030_143000.json" 被刪除
      And 會話列表不再顯示該會話

    Example: 取消刪除操作
      Given IT人員點擊刪除會話
      And 系統顯示確認對話框
      When IT人員點擊取消
      Then 會話保留不刪除
      And 檔案維持不變

    Note: 不支援軟刪除或回收站機制,刪除後無法復原

  Rule: 載入歷史會話可繼續對話
    Example: 載入舊會話並追加新對話
      Given 會話 "chat_20251029_100000" 包含 3 輪對話
      When IT人員載入該會話
      Then 顯示 3 輪歷史對話內容
      And IT人員可以繼續提問
      And 新對話追加到該會話檔案
